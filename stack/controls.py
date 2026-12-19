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
    ("ui-state", "ui-state/src/reactive.rs",
     "if self.values.peek(memo.output) != Some(&next) {", "if true {",
     "memos::equal_memo_values_do_not_wake_readers"),
    ("ui-state", "ui-state/src/reactive.rs",
     "            effect.clean();\n", "",
     "effects::effect_runs_after_apply_and_cleans_up_before_rerun_and_removal"),
    ("ui-state", "ui-state/src/reactive.rs",
     "self.check_writes(id, &writes, &causes)?;",
     "self.check_writes(id, &writes, &BTreeMap::new())?;",
     "effects::effects_cannot_feed_each_other"),
    ("ui-state", "ui-state/src/reactive.rs",
     "if let Some(old) = targets.remove(&id) {",
     "if let Some(old) = targets.remove(&id).filter(|_| !writes.is_empty()) {",
     "effects::a_discarded_dependency_does_not_close_a_cycle"),
    ("ui-state", "ui-state/src/reactive.rs",
     "causes.entry(signal).or_default().insert(id);",
     "causes.insert(signal, BTreeSet::from([id]));",
     "effects::effects_cannot_feed_each_other"),
    ("ui-state", "ui-state/src/reactive.rs",
     "causes.entry(signal).or_default().insert(id);",
     "if self.peek(signal) != Some(&value) { causes.entry(signal).or_default().insert(id); }",
     "effects::effects_cannot_feed_each_other"),
    ("ui-state", "ui-state/src/signals.rs",
     "if signal.store != self.store {\n            return None;", "if false {\n            return None;",
     "effects::handles_from_another_component_cannot_alias_local_slots"),
    ("ui-state", "ui-state/src/signals.rs",
     "if signal.store != self.store {\n            return Err(Dropped(signal));",
     "if false {\n            return Err(Dropped(signal));",
     "a_foreign_handle_cannot_mutate_or_drop_the_same_slot"),
    ("ui-state", "ui-state/src/reactive.rs",
     "if handle.store != self.values.store() {", "if false {",
     "effects::handles_from_another_component_cannot_alias_local_slots"),
    ("ui-state", "ui-state/src/reactive.rs",
     "self.values.set(signal, value)?;\n                }",
     "self.values.set(signal, value)?; self.settle()?;\n                }",
     "memos::a_memo_sees_all_writes_from_one_effect_together"),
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
     "if length > MAX_BODY {", "if length > MAX_BODY * 2 {",
     "refused_requests_get_their_status_and_never_reach_a_handler"),
    ("server", "server/src/lib.rs",
     "let keep = length == 0 && !request.wants_close();", "let keep = !request.wants_close();",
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
    ("crypto", "crypto/src/sha2.rs",
     "0x428a2f98d728ae22,", "0x428a2f98d728ae23,",
     "sha512_fips_vectors"),
    ("crypto", "crypto/src/hmac.rs",
     "let h = sha256(key);", "let h = [0u8; 32];",
     "hmac_long_key_is_hashed"),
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
    failed = re.findall(r"^(?:\w+::)?tests::(\w+(?:::\w+)*) --- FAILED$", log, re.M)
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
