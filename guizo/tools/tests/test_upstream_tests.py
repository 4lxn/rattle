# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

import copy
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from guizo_tools import upstream_tests  # noqa: E402

DIFF = """diff --git a/src/one.rs b/src/one.rs
index 1111111..2222222 100644
--- a/src/one.rs
+++ b/src/one.rs
@@ -1,3 +1,4 @@
 fn fix() {
+    mended();
 }

@@ -20,3 +21,7 @@ mod tests {
     fn old() {}
+
+    #[test]
+    fn new() {}
 }

diff --git a/src/two.rs b/src/two.rs
index 3333333..4444444 100644
--- a/src/two.rs
+++ b/src/two.rs
@@ -5,2 +5,3 @@
 a
+b
 c
"""

PASSING = """   Compiling thing v0.0.0 (/tmp/x/thing)
    Finished `test` profile [unoptimized + debuginfo] target(s) in 4.20s
     Running unittests src/lib.rs (target/debug/deps/thing-0123456789abcdef)

running 3 tests
test tests::first ... ok
test tests::second - should panic ... ok
test tests::third ... ignored, needs a large machine

test result: ok. 2 passed; 0 failed; 1 ignored; 0 measured; 4 filtered out; finished in 0.01s

     Running tests/far.rs (target/debug/deps/thing_far-0123456789abcdef)

running 1 test
test reaches_far ... ok

test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 1.50s
"""

FAILING = """running 2 tests
test session::tests::keeps ... ok
test session::tests::refuses ... FAILED

failures:

---- session::tests::refuses stdout ----

thread 'session::tests::refuses' (4321) panicked at crates/thing/src/session.rs:12:9:
assertion failed: removed.is_ok()
note: run with `RUST_BACKTRACE=1` environment variable to display a backtrace


failures:
    session::tests::refuses

test result: FAILED. 1 passed; 1 failed; 0 ignored; 0 measured; 9 filtered out; finished in 0.02s

error: test failed, to rerun pass `-p thing --lib`
"""

NOT_COMPILING = """   Compiling thing v0.0.0 (/tmp/x/thing)
error[E0425]: cannot find function `fit_u32` in this scope
    --> kernels/proved/src/grammar.rs:1005:20
     |
1005 |         assert_eq!(fit_u32(0), Some(0));
     |                    ^^^^^^^ not found in this scope

error[E0425]: cannot find function `fit_u32` in this scope
    --> kernels/proved/src/grammar.rs:1006:20

error[E0425]: cannot find function `list_u32` in this scope
    --> kernels/proved/src/grammar.rs:1008:20

error: could not compile `thing` (lib test) due to 3 previous errors
"""

ANSWERING = """running 1 test
test guizo_probe_193 ... GUIZO-ANSWER 193.1 true
GUIZO-ANSWER 193.2 false
GUIZO-ANSWER 376.2 refused: "a `$name` would match anything in a pattern; compare with it instead"
ok

test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
"""


def case_folder(root: Path, name: str, runs: dict[str, tuple[int, str]]) -> Path:
    folder = root / name
    folder.mkdir()
    (folder / "facts.tsv").write_text(f"case\t{name}\ncommit\tabc123\ntoolchain\trustc 1.0.0\n", encoding="utf-8")
    for variant, (status, log) in runs.items():
        (folder / f"{variant}.command").write_text(f"cargo test -p {variant}\n", encoding="utf-8")
        (folder / f"{variant}.status").write_text(f"{status}\n", encoding="utf-8")
        (folder / f"{variant}.log").write_text(log, encoding="utf-8")
    return folder


class SelectHunksTest(unittest.TestCase):
    def test_one_hunk_of_one_file_keeps_its_header_and_nothing_else(self):
        chosen = upstream_tests.select_hunks(DIFF, {"src/one.rs": [2]})
        self.assertTrue(chosen.startswith("diff --git a/src/one.rs b/src/one.rs\nindex 1111111..2222222 100644\n"))
        self.assertIn("@@ -20,3 +21,7 @@ mod tests {\n", chosen)
        self.assertIn("+    fn new() {}\n", chosen)
        self.assertNotIn("mended", chosen)
        self.assertNotIn("src/two.rs", chosen)
        self.assertEqual(chosen.count("@@ -"), 1)

    def test_every_hunk_of_every_file_gives_the_changes_back(self):
        self.assertEqual(upstream_tests.select_hunks(DIFF, {"src/one.rs": [1, 2], "src/two.rs": [1]}), DIFF)

    def test_hunks_come_out_in_the_order_of_the_file_and_once(self):
        chosen = upstream_tests.select_hunks(DIFF, {"src/one.rs": [2, 1, 2]})
        self.assertEqual(chosen, DIFF[: DIFF.index("diff --git a/src/two.rs")])

    def test_a_file_that_the_changes_do_not_touch_is_refused(self):
        with self.assertRaisesRegex(ValueError, "do not touch src/three.rs"):
            upstream_tests.select_hunks(DIFF, {"src/three.rs": [1]})

    def test_a_hunk_that_is_not_there_is_refused(self):
        for number in (0, 3):
            with self.subTest(number=number), self.assertRaisesRegex(ValueError, "has 2 hunk"):
                upstream_tests.select_hunks(DIFF, {"src/one.rs": [number]})

    def test_text_that_is_not_a_diff_is_refused(self):
        with self.assertRaisesRegex(ValueError, "do not start with"):
            upstream_tests.select_hunks("hello\n", {"src/one.rs": [1]})

    def test_a_carriage_return_inside_a_hunk_does_not_split_its_line(self):
        odd = DIFF.replace("+b\n", "+b\r@@ not a hunk\n")
        self.assertEqual(upstream_tests.select_hunks(odd, {"src/two.rs": [1]}).count("@@ "), 2)
        self.assertIn("+b\r@@ not a hunk\n", upstream_tests.select_hunks(odd, {"src/two.rs": [1]}))

    def test_the_selection_is_read_from_words(self):
        self.assertEqual(upstream_tests.parse_selection(["a/b.rs:9", "c.rs:1,2", "a/b.rs:3"]),
                         {"a/b.rs": [9, 3], "c.rs": [1, 2]})
        for word in ("a/b.rs", "a/b.rs:", ":1", "a/b.rs:x", "a/b.rs:1,"):
            with self.subTest(word=word), self.assertRaisesRegex(ValueError, "PATH:HUNK"):
                upstream_tests.parse_selection([word])


class ReadLogTest(unittest.TestCase):
    def test_a_passing_run_counts_every_binary(self):
        read = upstream_tests.read_log(PASSING)
        self.assertTrue(read["compiled"])
        self.assertEqual((read["test_binaries"], read["passed"], read["failed"], read["ignored"]), (2, 3, 0, 1))
        self.assertEqual(read["filtered_out"], 4)
        self.assertEqual(read["tests"], {
            "reaches_far": "ok",
            "tests::first": "ok",
            "tests::second - should panic": "ok",
            "tests::third": "ignored",
        })
        self.assertNotIn("errors", read)
        self.assertNotIn("failures", read)

    def test_a_failing_test_keeps_what_it_said_without_the_number_of_its_thread(self):
        read = upstream_tests.read_log(FAILING)
        self.assertTrue(read["compiled"])
        self.assertEqual((read["passed"], read["failed"]), (1, 1))
        self.assertEqual(read["tests"]["session::tests::refuses"], "FAILED")
        said = read["failures"]["session::tests::refuses"]
        self.assertEqual(said, "thread 'session::tests::refuses' panicked at crates/thing/src/session.rs:12:9:\n"
                               "assertion failed: removed.is_ok()")
        # `error: test failed` is how cargo ends such a run, not an error of the code.
        self.assertNotIn("errors", read)

    def test_code_that_does_not_compile_is_told_apart_from_a_failing_test(self):
        read = upstream_tests.read_log(NOT_COMPILING)
        self.assertFalse(read["compiled"])
        self.assertEqual(read["tests"], {})
        self.assertEqual(read["test_binaries"], 0)
        self.assertEqual(read["errors"], [
            "error[E0425]: cannot find function `fit_u32` in this scope",
            "error[E0425]: cannot find function `list_u32` in this scope",
        ])

    def test_answers_are_read_wherever_they_stand_in_a_line(self):
        read = upstream_tests.read_log(ANSWERING)
        self.assertEqual(read["answers"], {
            "193.1": "true",
            "193.2": "false",
            "376.2": 'refused: "a `$name` would match anything in a pattern; compare with it instead"',
        })
        self.assertEqual((read["passed"], read["failed"]), (1, 0))


class RecordTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def test_a_case_is_read_with_its_runs_in_the_order_of_the_script(self):
        folder = case_folder(self.root, "pull-1", {"whole": (0, PASSING), "base": (0, PASSING),
                                                    "tests-only": (101, NOT_COMPILING)})
        case = upstream_tests.read_case(folder)
        self.assertEqual(case["case"], "pull-1")
        self.assertEqual(case["facts"], {"commit": "abc123", "toolchain": "rustc 1.0.0"})
        self.assertEqual([run["variant"] for run in case["runs"]], ["base", "tests-only", "whole"])
        self.assertEqual([run["exit_status"] for run in case["runs"]], [0, 101, 0])
        self.assertEqual(case["runs"][1]["command"], "cargo test -p tests-only")
        self.assertFalse(case["runs"][1]["compiled"])

    def test_the_record_holds_the_cases_by_name_and_the_run_it_came_from(self):
        second = case_folder(self.root, "pull-2", {"whole": (101, FAILING)})
        first = case_folder(self.root, "facade", {"probes": (0, ANSWERING)})
        run = {"databaseId": 7, "url": "https://example.org/run/7", "headSha": "abc", "jobs": ["left out"]}
        made = upstream_tests.record([second, first], run)
        self.assertEqual((made["schema"], made["label"]), (1, "MEASURED"))
        self.assertEqual([case["case"] for case in made["cases"]], ["facade", "pull-2"])
        self.assertEqual(made["run"]["databaseId"], 7)
        self.assertNotIn("jobs", made["run"])
        self.assertNotIn("run", upstream_tests.record([first]))

    def test_a_folder_that_holds_no_case_is_refused(self):
        empty = self.root / "empty"
        empty.mkdir()
        with self.assertRaisesRegex(ValueError, "no facts.tsv"):
            upstream_tests.read_case(empty)
        (empty / "facts.tsv").write_text("case\tx\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "has no run"):
            upstream_tests.read_case(empty)
        (empty / "base.status").write_text("0\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "no log or no command"):
            upstream_tests.read_case(empty)
        (empty / "base.status").write_text("killed\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "not a number"):
            upstream_tests.read_case(empty)

    def test_the_same_case_twice_is_refused(self):
        one = case_folder(self.root, "facade", {"probes": (0, ANSWERING)})
        other = self.root / "again"
        other.mkdir()
        for path in one.iterdir():
            (other / path.name).write_bytes(path.read_bytes())
        with self.assertRaisesRegex(ValueError, "more than once"):
            upstream_tests.record([one, other])

    def test_the_tables_name_what_failed_and_what_was_answered(self):
        made = upstream_tests.record([case_folder(self.root, "facade", {"probes": (0, ANSWERING)}),
                                      case_folder(self.root, "pull-1", {"tests-only": (101, NOT_COMPILING),
                                                                         "whole": (101, FAILING)})])
        text = upstream_tests.markdown(made)
        self.assertIn("### Upstream tests: facade", text)
        self.assertIn("- answer 193.2: `false`", text)
        self.assertIn("| tests-only | `cargo test -p tests-only` | 101 | no | 0 | 0 | 0 |", text)
        self.assertIn("- did not compile: `error[E0425]: cannot find function `fit_u32` in this scope`", text)
        self.assertIn("- failed: `session::tests::refuses`", text)


class DifferencesTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        root = Path(self.temporary.name)
        self.record = upstream_tests.record([
            case_folder(root, "facade", {"probes": (0, ANSWERING)}),
            case_folder(root, "pull-1", {"tests-only": (101, FAILING), "whole": (0, PASSING)}),
        ])

    def test_a_record_agrees_with_itself(self):
        self.assertEqual(upstream_tests.differences(self.record, copy.deepcopy(self.record)), [])

    def test_what_a_failed_test_printed_is_not_compared(self):
        old = copy.deepcopy(self.record)
        old["cases"][1]["runs"][0]["failures"]["session::tests::refuses"] = "another path"
        old["cases"][1]["facts"]["commit"] = "def456"
        self.assertEqual(upstream_tests.differences(self.record, old), [])

    def test_each_change_of_what_a_test_did_is_found(self):
        def changed(change):
            old = copy.deepcopy(self.record)
            change(old)
            return upstream_tests.differences(self.record, old)

        def an_answer(old):
            old["cases"][0]["runs"][0]["answers"]["193.2"] = "true"

        def a_test(old):
            old["cases"][1]["runs"][0]["tests"]["session::tests::refuses"] = "ok"

        def a_missing_test(old):
            del old["cases"][1]["runs"][1]["tests"]["reaches_far"]

        def a_status(old):
            old["cases"][1]["runs"][0]["exit_status"] = 0

        def not_compiled(old):
            old["cases"][1]["runs"][1]["compiled"] = False

        def a_missing_run(old):
            del old["cases"][1]["runs"][1]

        def an_extra_run(old):
            old["cases"][1]["runs"].append({**old["cases"][1]["runs"][1], "variant": "base"})

        def a_missing_case(old):
            del old["cases"][0]

        expected = {
            an_answer: "facade, probes: answer 193.2 is 'false', and the record says 'true'",
            a_test: "pull-1, tests-only: test session::tests::refuses is 'FAILED', and the record says 'ok'",
            a_missing_test: "pull-1, whole: test reaches_far is 'ok', and the record says None",
            a_status: "pull-1, tests-only: exit_status is 101, and the record says 0",
            not_compiled: "pull-1, whole: compiled is True, and the record says False",
            a_missing_run: "pull-1, whole: the record has no such run",
            an_extra_run: "pull-1, base: the record has this run, and it did not happen now",
            a_missing_case: "facade: the record has no such case",
        }
        for change, line in expected.items():
            with self.subTest(change=change.__name__):
                self.assertEqual(changed(change), [line])


if __name__ == "__main__":
    unittest.main()
