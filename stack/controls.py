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
    ("ui-state", "ui-state/src/context.rs",
     "values.insert(TypeId::of::<T>(), Rc::new(value));", "values.entry(TypeId::of::<T>()).or_insert(Rc::new(value));",
     "context::descendants_read_the_nearest_provider_of_each_type"),
    ("ui-state", "ui-state/src/context.rs",
     "Missing(type_name::<T>())", "Missing(type_name::<Self>())",
     "context::missing_context_names_the_requested_type"),
    ("ui-state", "ui-state/src/signals.rs",
     "if !self.woken.contains(&reader) {", "if true {",
     "signals_wake_exactly_their_readers_in_order"),
    ("ui-state", "ui-state/src/boundary.rs",
     "if self.child.is_ok() {", "if true {",
     "boundary::a_failed_child_waits_for_retry_and_reports_the_latest_error"),
    ("ui-state", "ui-state/src/boundary.rs",
     "if self.child.is_err() {", "if true {",
     "boundary::retry_ignores_a_healthy_child"),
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
    ("ui-state", "ui-state/src/lifecycle.rs",
     "        self.children.clear();", "",
     "lifecycle::nested_hooks_run_once_children_first"),
    ("ui-state", "ui-state/src/lifecycle.rs",
     "if self.on_mount.is_some() {", "if false {",
     "lifecycle::new_children_mount_only_once_and_reusing_a_removed_key_starts_fresh"),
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
    ("http", "http/src/response.rs",
     '|| name.eq_ignore_ascii_case("transfer-encoding")', "|| false",
     "streamed_responses_are_chunked_or_until_close_and_never_have_a_length"),
    ("http", "http/src/response.rs",
     "if piece.is_empty() {", "if false {",
     "streamed_responses_are_chunked_or_until_close_and_never_have_a_length"),
    ("http", "http/src/response.rs",
     "if !bodyless && self.pieces.is_some() {", "if self.pieces.is_some() {",
     "streamed_responses_are_chunked_or_until_close_and_never_have_a_length"),
    ("server", "server/src/lib.rs",
     "if decoder.is_done() {\n            return", "if decoder.is_done() {\n            buffer.clear();\n            return",
     "a_chunked_body_reaches_the_handler_decoded_and_the_next_request_is_answered"),
    ("server", "server/src/lib.rs",
     "chunked::Limits::new(MAX_BODY)", "chunked::Limits::new(MAX_BODY * 2)",
     "a_chunked_body_that_is_refused_closes_the_connection_and_never_reaches_a_handler"),
    ("server", "server/src/lib.rs",
     "let has_body = !head && response.has_body();", "let has_body = !(head && false) && response.has_body();",
     "a_streamed_response_reads_nothing_for_head_204_and_304"),
    ("server", "server/src/lib.rs",
     "Some(Err(_)) => return Ok(false),", "Some(Err(_)) => return Ok(true),",
     "a_streamed_body_that_fails_is_cut_with_no_end_and_the_connection_closes"),
    ("server", "server/src/lib.rs",
     "if request.version == (1, 0) { response.until_close() }", "if false { response.until_close() }",
     "a_streamed_response_is_chunked_for_http_1_1_and_until_close_for_http_1_0"),
    ("server", "server/src/lib.rs",
     "if let Some(Some(Err(_))) = next {", "if false {",
     "a_failure_in_the_first_piece_gives_a_clean_500_not_a_cut_200"),
    ("server", "server/src/lib.rs",
     "if length > MAX_BODY {", "if length > MAX_BODY * 2 {",
     "refused_requests_get_their_status_and_never_reach_a_handler"),
    ("server", "server/src/lib.rs",
     "let keep = framing == Framing::Length(0) && !request.wants_close();", "let keep = !request.wants_close();",
     "after_a_refusal_or_an_unread_body_the_connection_closes"),
    ("server", "server/src/lib.rs",
     "answer.keep && served < MAX_REQUESTS", "answer.keep && served <= MAX_REQUESTS",
     "the_last_allowed_request_is_answered_with_close_and_the_next_is_not"),
    ("client", "client/src/url.rs",
     "if authority.contains('@') {", "if false {",
     "urls_that_are_not_plain_http_are_refused"),
    ("client", "client/src/url.rs",
     "let rest = rest.split('#').next().unwrap_or(\"\");", "let rest = rest;",
     "urls_split_into_host_port_and_target"),
    ("client", "client/src/url.rs",
     ".filter(|p| *p != 0)", ".filter(|_| true)",
     "urls_that_are_not_plain_http_are_refused"),
    ("client", "client/src/url.rs",
     "(0x21..=0x7e).contains(&b)", "(0x20..=0x7e).contains(&b)",
     "urls_that_are_not_plain_http_are_refused"),
    ("client", "client/src/url.rs",
     "format!(\"/{target}\")", "target.to_string()",
     "urls_split_into_host_port_and_target"),
    ("client", "client/src/request.rs",
     "(b < b' ' && b != b'\\t') || b == 0x7f", "(b < b' ' && b != b'\\t' && b != 0) || b == 0x7f",
     "nothing_the_caller_gives_can_split_or_add_a_request"),
    ("client", "client/src/request.rs",
     "\"content-length\", \"transfer-encoding\", \"connection\"]", "\"content-length\", \"connection\"]",
     "nothing_the_caller_gives_can_split_or_add_a_request"),
    ("client", "client/src/request.rs",
     " || self.method == \"PUT\"", "",
     "requests_are_written_with_the_real_length_and_close"),
    ("client", "client/src/response.rs",
     "if status < 100 {", "if false {",
     "malformed_heads_are_refused"),
    ("client", "client/src/response.rs",
     "if lengths.next().is_some() {", "if lengths.next().is_some() && false {",
     "ambiguous_or_unsupported_framing_is_refused"),
    ("client", "client/src/response.rs",
     "head.status == 204 || head.status == 304", "head.status == 204",
     "the_body_ends_where_the_status_method_and_fields_say"),
    ("client", "client/src/response.rs",
     "self.size.checked_mul(16).and_then(|s| s.checked_add(digit))", "Some(self.size.wrapping_mul(16).wrapping_add(digit))",
     "bad_chunked_bodies_are_refused"),
    ("client", "client/src/response.rs",
     "self.trailers > self.limits.max_headers", "self.trailers > 1_000_000",
     "bad_chunked_bodies_are_refused"),
    ("client", "client/src/response.rs",
     "if self.line > self.limits.max_head {", "if false {",
     "bad_chunked_bodies_are_refused"),
    ("client", "client/src/response.rs",
     "(State::Extension, b'\\n') => return Err(bad),", "(State::Extension, b'\\n') => State::Extension,",
     "bad_chunked_bodies_are_refused"),
    ("client", "client/src/lib.rs",
     "if body.len() > options.max_body {", "if body.len() >= options.max_body {",
     "answers_over_a_limit_are_too_large"),
    ("client", "client/src/lib.rs",
     "return Err(Error::Malformed(\"the body ended early\"));", "break;",
     "a_body_that_ends_early_is_an_error_never_a_short_answer"),
    ("client", "client/src/lib.rs",
     "if interim > MAX_INTERIM {", "if interim >= MAX_INTERIM {",
     "interim_answers_are_skipped_up_to_a_limit"),
    ("client", "client/src/lib.rs",
     "if answer.is_err() { written.and(answer) } else { answer }", "written.and(answer)",
     "an_answer_sent_before_the_body_was_read_still_counts"),
    ("client", "client/src/lib.rs",
     "receive(&mut within, request.method(), options)", "receive(&mut within, \"GET\", options)",
     "a_peer_is_read_the_same_all_at_once_and_a_byte_at_a_time"),
    ("client", "client/src/lib.rs",
     "        self.stream.read(buf)\n", "        let n = self.stream.read(buf)?;\n        self.deadline = Instant::now() + Duration::from_millis(250);\n        Ok(n)\n",
     "refusals_timeouts_and_a_trickling_peer_are_told_apart"),
    ("http", "http/src/response.rs",
     "if let Some(length) = self.length {", "if let Some(length) = self.length.filter(|_| !head_only) {",
     "a_streamed_response_of_known_length_has_that_length_and_no_chunks"),
    ("http", "http/src/response.rs",
     "response.length = Some(length);", "response.chunked = true;\n        response.length = Some(length);",
     "a_streamed_response_of_known_length_has_that_length_and_no_chunks"),
    ("server", "server/src/lib.rs",
     "promised.is_some_and(|promised| sent > promised)", "promised.is_some_and(|promised| sent > promised + 1)",
     "a_sized_stream_is_written_as_it_is_and_cut_when_its_pieces_miss_the_length"),
    ("server", "server/src/lib.rs",
     "promised.is_some_and(|promised| sent < promised)", "promised.is_some_and(|promised| sent + 1 < promised)",
     "a_sized_stream_is_written_as_it_is_and_cut_when_its_pieces_miss_the_length"),
    ("files", "files/src/path.rs",
     r'"\\:*?\"<>|".contains(c)', r'":*?\"<>|".contains(c)',
     "absolute_paths_nul_controls_and_backslashes_are_refused"),
    ("files", "files/src/path.rs",
     "if name.is_empty() || name ==", "if name ==",
     "absolute_paths_nul_controls_and_backslashes_are_refused"),
    ("files", "files/src/path.rs",
     '"AUX" | "NUL" |', '"AUX" | "NULL" |',
     "windows_names_are_refused_on_every_system"),
    ("files", "files/src/path.rs",
     "(hidden(name, i == 0) && !dotfiles)", "(hidden(name, i == 0) && !dotfiles && false)",
     "names_that_start_with_a_dot_are_hidden_except_well_known_first"),
    ("files", "files/src/condition.rs",
     "    } else if get_or_head {", "    }\n    if get_or_head {",
     "preconditions_are_evaluated_in_the_order_of_13_2_2"),
    ("files", "files/src/condition.rs",
     "!a.weak && !b.weak && a.opaque == b.opaque", "a.opaque == b.opaque",
     "etags_compare_strongly_for_if_match_and_if_range_and_weakly_for_if_none_match"),
    ("files", "files/src/condition.rs",
     "strong: now - secs >= SETTLE,", "strong: true,",
     "a_file_changed_a_moment_ago_has_a_weak_etag_and_a_settled_one_a_strong_one"),
    ("files", "files/src/condition.rs",
     "last_modified: secs.min(now.max(0)),", "last_modified: secs,",
     "last_modified_is_never_later_than_now_or_before_the_epoch"),
    ("files", "files/src/range.rs",
     "n.saturating_mul(10).saturating_add(", "n.wrapping_mul(10).wrapping_add(",
     "numbers_that_overflow_do_not_wrap_or_panic"),
    ("files", "files/src/plan.rs",
     '"GET" | "HEAD" => None,', '"GET" | "HEAD" | "PUT" => None,',
     "only_get_and_head_are_served_everything_else_is_405_with_allow"),
    ("files", "files/src/plan.rs",
     'request.method == "GET" && if_range_ok', "if_range_ok",
     "range_is_for_get_only_and_comes_after_the_preconditions"),
    ("files", "files/src/date.rs",
     "year % 4 == 0 && (year % 100 != 0 || year % 400 == 0)", "year % 4 == 0 && year % 100 != 0",
     "http_dates_are_read_in_all_three_formats_and_written_in_one"),
    ("files", "files/src/date.rs",
     "if t > fifty_years_after(now) {", "if t > fifty_years_after(now) && false {",
     "http_dates_are_read_in_all_three_formats_and_written_in_one"),
    ("files", "files/src/serve.rs",
     "self.left.min(PIECE as u64) as usize", "self.left.min(PIECE as u64 * 4) as usize",
     "a_file_is_sent_in_pieces_and_never_read_whole"),
    ("files", "files/src/serve.rs",
     'return Some(Err(io::Error::new(io::ErrorKind::UnexpectedEof, "the file got shorter while it was sent")));', "return None;",
     "a_file_that_shrinks_while_it_is_sent_is_an_error_and_one_that_grows_is_cut_at_its_length"),
    ("files", "files/src/serve.rs",
     "real.strip_prefix(&self.root) else { return Err(404) };", "real.strip_prefix(&self.root) else { return Ok(real) };",
     "a_link_that_leads_out_of_the_folder_is_not_followed_and_one_that_stays_in_is"),
    ("files", "files/src/serve.rs",
     "if hides && !self.dotfiles {", "if hides && !self.dotfiles && false {",
     "a_link_inside_the_folder_cannot_reach_a_hidden_file"),
    ("notes", "notes/src/lib.rs",
     "n if n > MAX_NOTE =>", "n if n > MAX_NOTE + 1 =>",
     "bad_notes_are_refused_and_change_nothing"),
    ("notes", "notes/src/lib.rs",
     "        notes.remove(0);\n", "        notes.pop();\n",
     "the_list_keeps_only_the_newest_notes"),
    ("crypto", "crypto/src/sha2.rs",
     "0x428a2f98d728ae22,", "0x428a2f98d728ae23,",
     "sha512_fips_vectors"),
    ("crypto", "crypto/src/sha2.rs",
     "if self.buf.len() < 64 {", "if self.buf.len() <= 64 {",
     "sha256_of_every_length_in_pieces_of_any_size"),
    ("crypto", "crypto/src/sha2.rs",
     "let blocks = data.chunks_exact(64);", "self.buf.reserve(data.len()); let blocks = data.chunks_exact(64);",
     "a_large_update_is_read_where_it_lies"),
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


IGNORED = {"darwin": {"an_answer_sent_before_the_body_was_read_still_counts"}}


def main():
    wanted = set(sys.argv[1:])
    controls = [c for c in CONTROLS if not wanted or c[0] in wanted]
    # (tests ignored on this system: see each test's cfg_attr)
    controls = [c for c in controls if c[4] not in IGNORED.get(sys.platform, ())]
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
