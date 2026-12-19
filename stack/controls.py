#!/usr/bin/env python3
# Copyright 2026 Open Rattle contributors
# SPDX-License-Identifier: Apache-2.0
"""Negative controls for stack/: each plants one bug a real change could
make, in a copy of stack/, and requires that exactly the named test fails.

A control passes only when the crate still builds and the named test is
reported FAILED by the test runner. A build error, a different failing test
or no failure at all fails the control. The checkout is never touched.

    stack/controls.py            # every control
    stack/controls.py http json  # only those crates' controls
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

STACK = os.path.dirname(os.path.abspath(__file__))

# (crate folder, file, exact text, replacement, the test that must fail)
CONTROLS = [
    ("ui-state", "ui-state/src/signals.rs",
     "if !self.woken.contains(&reader) {", "if true {",
     "signals_wake_exactly_their_readers_in_order"),
    ("ui-state", "ui-state/src/runtime.rs",
     "queue.pop_front()", "queue.pop_back()",
     "follow_up_messages_run_first_in_first_out"),
    ("http", "http/src/request.rs",
     "if length.is_some_and(|l| l != n) {", "if false {",
     "malformed_heads_are_refused"),
    ("http", "http/src/request.rs",
     "b <= b' ' || b >= 0x7f) {", "b <= b' ' || b == 0x7f) {",
     "the_parser_takes_nothing_the_grammar_refuses"),
    ("http", "http/src/response.rs",
     "b == b'\\r' || b == b'\\n' || b == 0", "b == b'\\r' || b == 0",
     "responses_carry_the_real_length_and_refuse_split_headers"),
    ("http", "http/src/router.rs",
     "Segment::Literal(literal) if literal == have => {}",
     "Segment::Literal(literal) if have.starts_with(literal.as_str()) => {}",
     "routes_match_whole_segments_first_route_wins"),
    ("http", "http/src/request.rs",
     '.eq_ignore_ascii_case("close")', '== "close"',
     "connection_close_is_read_in_any_case_field_and_list_item_and_http_1_0_closes"),
    ("http", "http/src/response.rs",
     "100..=199 | 204 | 304", "100..=199 | 204",
     "bodyless_answers_have_no_body_and_204_and_304_no_length"),
    ("http", "http/src/response.rs",
     "self.write(true)", "self.write(false)",
     "bodyless_answers_have_no_body_and_204_and_304_no_length"),
    ("http", "http/src/chunked.rs",
     "if self.size > self.limits.max_body - self.body.len() {", "if self.size > self.limits.max_body {",
     "chunked_sizes_and_lines_past_the_limits_are_refused_before_their_data"),
    ("http", "http/src/chunked.rs",
     "self.size.checked_mul(16)", "Some(self.size.wrapping_mul(16))",
     "chunked_sizes_and_lines_past_the_limits_are_refused_before_their_data"),
    ("http", "http/src/chunked.rs",
     "(State::Extension, _) if !control => State::Extension,", "(State::Extension, _) => State::Extension,",
     "a_body_that_is_not_chunked_the_way_the_standard_says_is_refused"),
    ("http", "http/src/chunked.rs",
     "while i < input.len() && !self.is_done() {", "while i < input.len() {",
     "a_chunked_body_is_the_chunks_joined_and_stops_where_it_ends"),
    ("http", "http/src/request.rs",
     "if self.version == (1, 0) ||", "if false ||",
     "a_body_is_chunked_only_as_one_chunked_in_http_1_1_with_no_length"),
    ("http", "http/src/request.rs",
     ".is_some_and(|i| i + 1 != codings.len())", ".is_some_and(|_| false)",
     "a_body_is_chunked_only_as_one_chunked_in_http_1_1_with_no_length"),
    ("http", "http/src/request.rs",
     'self.header("content-length").is_some()',
     'self.headers.first().is_some_and(|(n, _)| n.eq_ignore_ascii_case("content-length"))',
     "a_length_beside_transfer_encoding_is_refused_in_any_order"),
    ("http", "http/src/chunked.rs",
     "self.line = 0;\n                State::Data(self.size)", "State::Data(self.size)",
     "chunked_sizes_and_lines_past_the_limits_are_refused_before_their_data"),
    ("http", "http/src/chunked.rs",
     "if self.excess > MAX_EXCESS {", "if false {",
     "tiny_chunks_in_long_lines_are_refused_and_tiny_chunks_alone_are_not"),
    ("json", "json/src/decode.rs",
     "0..=0x1f) {", "0..=0x1e) {",
     "string_runs_stop_at_escapes_controls_and_end_of_input"),
    ("json", "json/src/decode.rs",
     "if entries.iter().any(|(k, _)| *k == key) {", "if false {",
     "what_is_not_json_is_refused"),
    ("json", "json/src/decode.rs",
     "n if n > 1 && self.bytes[int_start] == b'0' => {",
     "n if n > 2 && self.bytes[int_start] == b'0' => {",
     "what_is_not_json_is_refused"),
    ("server", "server/src/lib.rs",
     "if decoder.is_done() {\n            return", "if decoder.is_done() {\n            buffer.clear();\n            return",
     "a_chunked_body_reaches_the_handler_decoded_and_the_next_request_is_answered"),
    ("server", "server/src/lib.rs",
     "chunked::Limits::new(MAX_BODY)", "chunked::Limits::new(MAX_BODY * 2)",
     "a_chunked_body_that_is_refused_closes_the_connection_and_never_reaches_a_handler"),
    ("server", "server/src/lib.rs",
     "if length > MAX_BODY {", "if length > MAX_BODY * 2 {",
     "refused_requests_get_their_status_and_never_reach_a_handler"),
    ("server", "server/src/lib.rs",
     "let keep = framing == Framing::Length(0) && !request.wants_close();", "let keep = !request.wants_close();",
     "after_a_refusal_or_an_unread_body_the_connection_closes"),
    ("server", "server/src/lib.rs",
     "answer.keep && served < MAX_REQUESTS", "answer.keep && served <= MAX_REQUESTS",
     "the_last_allowed_request_is_answered_with_close_and_the_next_is_not"),
    ("notes", "notes/src/lib.rs",
     "n if n > MAX_NOTE =>", "n if n > MAX_NOTE + 1 =>",
     "bad_notes_are_refused_and_change_nothing"),
    ("notes", "notes/src/lib.rs",
     "        notes.remove(0);\n", "        notes.pop();\n",
     "the_list_keeps_only_the_newest_notes"),
]


def run(control, work):
    crate, path, old, new, test = control
    source = os.path.join(work, path)
    with open(source) as f:
        text = f.read()
    if text.count(old) != 1:
        return "errored: the text to change is not in %s exactly once" % path
    with open(source, "w") as f:
        f.write(text.replace(old, new))
    try:
        result = subprocess.run(
            [os.path.join(work, "test.sh"), crate],
            env=dict(os.environ, STACK_OUT=os.path.join(work, ".out")),
            capture_output=True, text=True, timeout=600)
    finally:
        with open(source, "w") as f:
            f.write(text)
    log = result.stdout + result.stderr
    failed = re.findall(r"^tests::(\w+) --- FAILED$", log, re.M)
    if not failed:
        built = "test result:" in log
        return "undetected: every test passed" if built else "errored: did not build\n" + log[-2000:]
    if failed != [test]:
        return "errored: wanted only %s to fail, got %s" % (test, failed)
    return None


def main():
    wanted = set(sys.argv[1:])
    controls = [c for c in CONTROLS if not wanted or c[0] in wanted]
    bad = 0
    with tempfile.TemporaryDirectory() as tmp:
        work = os.path.join(tmp, "stack")
        shutil.copytree(STACK, work, ignore=shutil.ignore_patterns(".out"))
        for control in controls:
            problem = run(control, work)
            print("%s %s: %s -> %s" % ("ok  " if problem is None else "FAIL", control[1],
                                       control[3].strip() or "(deleted)", control[4]))
            if problem:
                bad += 1
                print("     " + problem)
    print("controls: %d of %d caught" % (len(controls) - bad, len(controls)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
