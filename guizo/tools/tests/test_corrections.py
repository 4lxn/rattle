# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from guizo_tools import corrections  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
LIB, OTHER, TESTS = "antt/src/lib.rs", "antt/src/other.rs", "antt/tests/all.rs"
ENTRY = {
    "id": "E1",
    "fault": "Fault E1 of the record.",
    "title": "One that was lost",
    "part": "The checker",
    "base": "It was lost.",
    "here": "It is kept.",
    "credit": "The correction is by Somebody.",
    "author": "Somebody",
    "from": ["https://example.org/commit/1"],
    "patch_ids": ["a" * 40],
    "commit": "c" * 40,
    "tests": "-p one --test 'two words'",
    "fails": ["one_holds"],
}

# Stands for cargo: the test NAME_holds passes when a file of `src` has the line `mended NAME`.
CARGO = """import pathlib, sys
said = " ".join(sys.argv[1:])
assert said.startswith("test --no-fail-fast "), said
text = "".join(it.read_text() for it in sorted(pathlib.Path("src").iterdir()))
if "broken" in text:
    print("error: cannot find `mended`")
    sys.exit("error: could not compile `one`")
failed = 0
for name in ["always", *sys.argv[3:]]:
    holds = name == "always" or f"mended {name}\\n" in text
    failed += not holds
    print(f"test {name}_holds ... {'ok' if holds else 'FAILED'}")
print(f"test result: {'FAILED' if failed else 'ok'}. {len(sys.argv) - 2 - failed} passed; {failed} failed; "
      "0 ignored; 0 measured; 0 filtered out; finished in 0.00s")
sys.exit(101 if failed else 0)
"""


def reason(*names):
    return f"Corrections {' and '.join(names)} of {corrections.REGISTRY}: what they do."


def lib(**mended):
    """A file of 20 lines, with a line that says that NAME is mended after the line of the number given for it."""
    lines = [f"line {number}\n" for number in range(20)]
    for name, after in sorted(mended.items(), key=lambda it: -it[1]):
        lines.insert(after + 1, f"mended {name}\n")
    return "".join(lines)


def written(*entries):
    """The registry with these entries, as a text."""
    return "schema = 1\n" + "".join(
        "\n[[correction]]\n" + "".join(f"{name} = {json.dumps(it)}\n" for name, it in entry.items()) for entry in entries
    )


class RegistryTest(unittest.TestCase):
    def refused(self, words, *entries, schema=1):
        found, errors = corrections.parse({"schema": schema, "correction": list(entries)})
        self.assertIn(words, "\n".join(errors))
        return found

    def test_an_entry_that_has_everything(self):
        found, errors = corrections.parse({"schema": 1, "correction": [ENTRY, dict(ENTRY, id="7", changed="A word.")]})
        self.assertEqual(errors, [])
        self.assertEqual([(it.id, it.changed) for it in found], [("E1", ""), ("7", "A word.")])
        self.assertEqual(found[0].tests, ("-p", "one", "--test", "two words"))

    def test_an_entry_that_was_written_here_was_taken_from_nowhere(self):
        found, errors = corrections.parse({"schema": 1, "correction": [{**ENTRY, "from": [], "patch_ids": []}]})
        self.assertEqual((errors, found[0].sources, found[0].patch_ids), ([], (), ()))
        self.refused("has its patch id", dict(ENTRY, patch_ids=[]))
        self.refused("has its patch id", {**ENTRY, "from": []})

    def test_what_is_wrong_with_an_entry_is_said(self):
        self.refused("schema must be 1", ENTRY, schema=2)
        self.refused("correction E1: needs the keys", {name: it for name, it in ENTRY.items() if name != "fails"})
        self.refused("needs the keys", dict(ENTRY, more="x"))
        self.refused("correction 1: needs the keys", "E1")
        self.refused("has a text that is not empty", dict(ENTRY, author=" "))
        self.refused("lists of texts", dict(ENTRY, fails=[]))
        self.refused("lists of texts", dict(ENTRY, fails="one_holds"))
        self.refused("an id is a letter", dict(ENTRY, id="E1 "))
        self.refused("written whole", dict(ENTRY, commit="c" * 9))
        self.refused("written whole", dict(ENTRY, patch_ids=["a" * 39]))
        self.refused("has its patch id", dict(ENTRY, patch_ids=["a" * 40, "b" * 40]))
        self.assertEqual(len(self.refused("no two are alike", ENTRY, ENTRY)), 1)

    def test_an_entry_has_what_the_site_says_of_it(self):
        found, errors = corrections.parse({"schema": 1, "correction": [dict(ENTRY, home=True, anchor="lost")]})
        self.assertEqual((errors, len(found)), ([], 1))
        for word in ("title", "part", "base", "here", "credit"):
            self.refused("needs the keys", {name: it for name, it in ENTRY.items() if name != word})
            self.refused("has a text that is not empty", {**ENTRY, word: ""})
        self.refused("home and unsound are true or are left out", dict(ENTRY, home=False))
        self.refused("home and unsound are true or are left out", dict(ENTRY, unsound="yes"))
        for credit in ("It is by Somebody.", "The correction is by Somebody. The correction was changed.", "The corrections are."):
            self.refused("says “The correction” once", dict(ENTRY, credit=credit))

    def test_only_the_record_of_upstream_says_that_a_fault_let_a_false_statement_pass(self):
        self.refused("unsound is what upstream's record says", dict(ENTRY, unsound=True))
        told = dict(ENTRY, unsound=True, fault="Fault E1 of upstream's record (a.md:3).")
        self.assertEqual(corrections.parse({"schema": 1, "correction": [told]})[1], [])

    def test_a_way_to_a_false_statement_is_shut_by_a_whole_correction_alone(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            for path, text in {
                corrections.RECORD: "- E1, by the command: a\n- C2, a class: b\n- E3, for hosts: c\n- E4, for hosts: d\n\n| E5 | no way |\n- not one\n",
                corrections.REGISTRY: written(dict(ENTRY, fault="Fault E1 of upstream's record (a.md:3)."),
                                              dict(ENTRY, id="C2", fault="A part of fault C2 of upstream's record (a.md:4).")),
                corrections.EARLIER: '[[fault]]\nsource = "Fault E3 of upstream\'s record, corrected by upstream pull request 9"\n',
            }.items():
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_text(text, encoding="utf-8")
            self.assertEqual(corrections.open_ways(root), ["C2", "E4"])

    def test_the_tests_of_a_correction_may_be_targets_of_bazel(self):
        """Then `fails` says for each of those that must fail what it says without the correction."""
        entry = dict(ENTRY, id="two-words", asks="bazel", tests="//tests/errors:a/one_test //tests/two:two_test",
                     fails=["//tests/errors:a/one_test is not refused"])
        found, errors = corrections.parse({"schema": 1, "correction": [ENTRY, entry]})
        self.assertEqual(errors, [])
        self.assertEqual([it.asks for it in found], ["cargo", "bazel"])
        self.assertEqual(found[1].words, {"//tests/errors:a/one_test": "is not refused"})
        self.assertEqual([it.id for it in corrections.asked_of(found, "bazel")], ["two-words"])
        self.refused("asks is cargo or bazel", dict(entry, asks="make"))
        self.refused("labels of Bazel", dict(entry, tests="//tests/errors:a/one_test tests/two:two_test"))
        self.refused("each of them once", dict(entry, tests="//tests/errors:a/one_test //tests/errors:a/one_test"))
        self.refused("one of the tests, a space", dict(entry, fails=["//tests/errors:a/one_test"]))
        self.refused("one of the tests, a space", dict(entry, fails=["//tests/errors:another_test is not refused"]))
        self.refused("names a test twice", dict(entry, fails=[*entry["fails"], "//tests/errors:a/one_test says more"]))

    def test_an_id_may_be_words_with_hyphens(self):
        found, errors = corrections.parse({"schema": 1, "correction": [dict(ENTRY, id="long-tuple-default")]})
        self.assertEqual((errors, found[0].id), ([], "long-tuple-default"))
        for wrong in ("word", "Two-words", "two--words", "two-words-", "two words"):
            self.refused("words with hyphens", dict(ENTRY, id=wrong))
        said = f"corrections E291, two-words, 143 and three-more-words of {corrections.REGISTRY}. Correction 7 of {corrections.REGISTRY}"
        self.assertEqual(corrections.named_in(said), ["E291", "two-words", "143", "three-more-words", "7"])
        self.assertEqual(corrections.named_in(f"the corrections of {corrections.REGISTRY}"), [])

    def test_parts_have_each_correction_of_the_fork_once(self):
        found = corrections.load(ROOT)
        parts = [corrections.part_of(found, f"{part}/3") for part in (1, 2, 3)]
        self.assertEqual(sorted(it.id for part in parts for it in part), sorted(it.id for it in found))
        for wrong in ("0/3", "4/3", "1", "a/b", "1/3 "):
            with self.assertRaisesRegex(corrections.Unfit, "is not a part"):
                corrections.part_of(found, wrong)


class HistoryTest(unittest.TestCase):
    def setUp(self):
        # On Windows a program that was stopped for its time leaves a child, which holds the folder for a while.
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=os.name == "nt")
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.root = self.folder / "fork"
        subprocess.run(["git", "init", "-q", "-b", "main", str(self.root)], check=True)

    def history(self, *states):
        """Makes commits one after another, each with the files that it changes, or takes out, and gives their names."""
        said, marks = [], self.folder / "marks"
        for mark, files in enumerate(states, start=1):
            said.append(f"commit refs/heads/main\nmark :{mark}\ncommitter T <t@example.org> {mark} +0000\ndata 0\n")
            said += [f"D {name}\n" if text is None else f"M 100644 inline {name}\ndata {len(text)}\n{text}\n"
                     for name, text in files.items()]
        command = ["git", "-C", str(self.root), "fast-import", "--quiet", f"--export-marks={marks}"]
        subprocess.run(command, input="".join(said).encode("ascii"), check=True)
        made = dict(line.split() for line in marks.read_text(encoding="ascii").splitlines())
        return [made[f":{mark}"] for mark in range(1, len(states) + 1)]

    def entry(self, name, commit, **changed):
        item = {**ENTRY, "id": name, "commit": commit, "tests": name, "fails": [f"{name}_holds"], **changed}
        found, errors = corrections.parse({"schema": 1, "correction": [item]})
        self.assertEqual(errors, [])
        return found[0]

    def two(self):
        """Two corrections of one file, each with a change of the tests."""
        self.base, first, second = self.history(
            {LIB: lib(), TESTS: "none\n"},
            {LIB: lib(E1=3), TESTS: "E1\n"},
            {LIB: lib(E1=3, E2=15), TESTS: "E1 E2\n"},
        )
        return [self.entry("E1", first), self.entry("E2", second)]

    def measure(self, entries, cargo=CARGO, limit=60):
        script = self.folder / "cargo.py"
        script.write_text(cargo, encoding="utf-8")
        return corrections.measure(self.root, entries, self.folder / "out", cargo=(sys.executable, str(script)), limit=limit)

    def test_one_correction_is_taken_out_and_the_other_stays(self):
        first, second = self.two()
        self.assertEqual(corrections.without(self.root, first), {LIB: lib(E2=15).encode()})
        self.assertEqual(corrections.without(self.root, second), {LIB: lib(E1=3).encode()})

    def test_a_file_that_a_correction_brought_goes_with_it(self):
        _, made, _ = self.history({LIB: lib()}, {LIB: lib(E1=3), OTHER: "new\n"}, {OTHER: "new, and marked later\n"})
        self.assertEqual(corrections.without(self.root, self.entry("E1", made)), {LIB: lib().encode(), OTHER: None})

    def test_a_correction_whose_lines_changed_again_is_not_taken_out(self):
        _, first, _, brought, _ = self.history(
            {LIB: lib()},
            {LIB: lib(E1=3)},
            {LIB: lib(E1=3).replace("mended E1\n", "mended otherwise\n")},
            {OTHER: "new\n"},
            {OTHER: None},
        )
        with self.assertRaisesRegex(corrections.Unfit, f"E1: a later change touches the same lines of {LIB}"):
            corrections.without(self.root, self.entry("E1", first))
        with self.assertRaisesRegex(corrections.Unfit, f"E2: {OTHER} came or went"):
            corrections.without(self.root, self.entry("E2", brought))

    def test_a_correction_that_was_undone_is_noticed(self):
        _, made, _ = self.history({LIB: lib()}, {LIB: lib(E1=3)}, {LIB: lib()})
        with self.assertRaisesRegex(corrections.Unfit, "E1: taking it out changes nothing"):
            corrections.without(self.root, self.entry("E1", made))

    def test_the_reason_of_each_file_names_its_corrections(self):
        taken = self.two()
        reasons = {LIB: reason("E1", "E2"), TESTS: reason("E1", "E2")}
        self.assertEqual(corrections.check(self.root, taken, reasons, self.base), [])
        for changed, words in (
            ({LIB: reason("E1")}, f"E2: the reason that policy.toml gives for {LIB} does not name it"),
            ({TESTS: "Another reason."}, f"E1: the reason that policy.toml gives for {TESTS} does not name it"),
            ({LIB: reason("E1", "E2", "E9")}, f"{LIB}: the registry has no correction E9"),
        ):
            self.assertIn(words, "\n".join(corrections.check(self.root, taken, reasons | changed, self.base)))

    def test_a_file_that_is_as_in_the_base_again_needs_no_reason(self):
        base, first, second = self.history(
            {LIB: lib(), OTHER: "as it was\n"},
            {LIB: lib(E1=3), OTHER: "mended\n"},
            {LIB: lib(E1=3, E2=15), OTHER: "as it was\n"},
        )
        taken, reasons = [self.entry("E1", first), self.entry("E2", second)], {LIB: reason("E1", "E2")}
        self.assertEqual(corrections.check(self.root, taken, reasons, base), [])
        # Where it differs from the base, its reason is missing.
        self.assertEqual(corrections.check(self.root, taken, reasons, first), [
            f"{name}: the reason that policy.toml gives for {OTHER} does not name it" for name in ("E1", "E2")])

    def test_the_day_of_a_correction_is_that_of_its_commit(self):
        first, second = self.history({LIB: lib()}, {LIB: lib(E1=2)})
        registry = self.root / corrections.REGISTRY
        registry.parent.mkdir(parents=True)
        registry.write_text("schema = 1\n", encoding="utf-8")
        self.assertEqual(corrections.days(self.root), {})
        registry.write_text(written(ENTRY | {"commit": second}, ENTRY | {"id": "E2", "commit": first}), encoding="utf-8")
        self.assertEqual(corrections.days(self.root), {"E1": "1970-01-01", "E2": "1970-01-01"})
        self.assertEqual(corrections.within(self.root, first), ["E2"])
        self.assertEqual(corrections.within(self.root, second), ["E1", "E2"])

    def test_the_commit_of_a_correction_is_in_the_history_and_changes_code(self):
        base, made = self.history({LIB: lib()}, {TESTS: "two\n"})
        lost, only = self.entry("E1", "d" * 40), self.entry("E2", made)
        self.assertEqual(corrections.check(self.root, [lost], {}, base), [f"E1: the commit {'d' * 40} is not in the history"])
        said = corrections.check(self.root, [only], {TESTS: reason("E2")}, base)
        self.assertEqual(said, [f"E2: the commit {made} changes nothing but tests"])

    def test_each_correction_is_shown_by_its_own_tests(self):
        results = self.measure(self.two())
        self.assertEqual([it["problems"] for it in results], [[], []])
        self.assertEqual(results[0]["with"]["tests"], {"E1_holds": "ok", "always_holds": "ok"})
        self.assertEqual(results[1]["without"]["tests"], {"E2_holds": "FAILED", "always_holds": "ok"})
        self.assertEqual((results[1]["command"], results[1]["taken_out_of"]), ("cargo test --no-fail-fast E2", [LIB]))
        self.assertIn("E2_holds ... FAILED", (self.folder / "out/E2.without.log").read_text(encoding="utf-8"))
        self.assertIn("| E1 | 2 pass, 0 fail | 1 pass, 1 fail: `E1_holds` | shown |", corrections.markdown(results))

    def test_what_does_not_show_a_correction_is_said(self):
        # E1 is mended in a second place too, nothing mends E3, and the sources do not compile without E4.
        _, first, second, fourth = self.history(
            {LIB: lib(), OTHER: "broken\n"},
            {LIB: lib(E1=3)},
            {LIB: lib(E1=3, E2=15)},
            {OTHER: "mended E1\nmended E4\n"},
        )
        results = self.measure([self.entry("E1", first), self.entry("E2", second, tests="E2 E3"), self.entry("E4", fourth)])
        self.assertEqual([it["problems"] for it in results], [
            ["without it, E1_holds does not fail"],
            ["with it, the tests end with 101", "without it, E3_holds fails too, and the registry does not say so"],
            ["without it, the tests do not compile, so none of them shows the fault"],
        ])
        self.assertIn("| E1 | 2 pass, 0 fail | none fails | without it, E1_holds does not fail |", corrections.markdown(results))

    def test_an_error_written_into_the_line_of_a_test_does_not_hide_its_end(self):
        plain = """    print(f"test {name}_holds ... {'ok' if holds else 'FAILED'}")\n"""
        self.assertIn(plain, CARGO)
        split = """    print(f"test {name}_holds ... ", end="", flush=True)
    print("one: the program under test says this", file=sys.stderr, flush=True)
    print('ok' if holds else 'FAILED', flush=True)\n"""
        results = self.measure(self.two(), cargo=CARGO.replace(plain, split))
        self.assertEqual([it["problems"] for it in results], [[], []])
        self.assertNotIn("unread", results[0]["with"])
        self.assertIn("the program under test says this", (self.folder / "out/E1.with.log").read_text(encoding="utf-8"))

    def test_a_test_whose_end_was_not_read_is_said(self):
        # E3 fails without its correction and with it. Its line is lost, but the result counts it.
        lost = CARGO.replace("    print(f\"test {name}", "    name == 'E3' or print(f\"test {name}")
        self.assertNotEqual(lost, CARGO)
        first, _ = self.two()
        results = self.measure([self.entry("E1", first.commit, tests="E1 E3")], cargo=lost)
        self.assertEqual(results[0]["problems"], [
            "with it, 1 of the tests that ran have no line that says how they ended",
            "without it, 1 of the tests that ran have no line that says how they ended",
            "with it, the tests end with 101",
        ])

    def test_a_run_that_takes_too_long_is_not_a_result(self):
        with self.assertRaisesRegex(corrections.Unfit, "not done after 1 seconds"):
            self.measure(self.two()[:1], cargo="import time\ntime.sleep(60)\n", limit=1)


class RecordTest(unittest.TestCase):
    def setUp(self):
        self.taken, _ = corrections.parse({"schema": 1, "correction": [dict(ENTRY, id=name) for name in ("E1", "E2", "E3")]})

    def part(self, *names, **changed):
        return {"commit": "c", "antt_tree": "t", "toolchain": "rustc 1", "corrections": [{"id": it} for it in names]} | changed

    def test_the_parts_become_one_record_in_the_order_of_the_registry(self):
        made = corrections.record([self.part("E3"), self.part("E1", "E2")], self.taken, {"databaseId": 5, "more": 1})
        self.assertEqual([it["id"] for it in made["corrections"]], ["E1", "E2", "E3"])
        self.assertEqual((made["commit"], made["run"]["databaseId"], "more" in made["run"]), ("c", 5, False))

    def test_a_record_has_each_correction_once_and_one_commit(self):
        for parts in ([self.part("E1", "E2")], [self.part("E1", "E2", "E3"), self.part("E1")]):
            with self.assertRaisesRegex(corrections.Unfit, "the registry has others"):
                corrections.record(parts, self.taken)
        with self.assertRaisesRegex(corrections.Unfit, "do not have the same commit: c, d"):
            corrections.record([self.part("E1", "E2"), self.part("E3", commit="d")], self.taken)


class ShownTest(unittest.TestCase):
    """What the records of guizo/measurements say of the corrections, for the site."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.keep(corrections.REGISTRY, written(ENTRY, ENTRY | {"id": "two-words"}))

    def keep(self, name, text):
        (self.root / name).parent.mkdir(parents=True, exist_ok=True)
        (self.root / name).write_text(text, encoding="utf-8")

    def record(self, name, run, **told):
        self.keep(f"{corrections.MEASUREMENTS}/{name}-run-{run}.json", json.dumps({"run": {"databaseId": run}, **told}))

    def of_cargo(self, run, failed, passed, **changed):
        it = {"id": "E1", "commit": "c" * 40, "with": {"passed": passed}, "without": {"failed": failed}, "problems": []}
        self.record("corrections", run, corrections=[it | changed])

    def of_bazel(self, run, without, whole, **changed):
        def half(name, ends):
            it = {"id": "two-words", "commit": "c" * 40, "tests": dict(zip("abc", ends)), "problems": []}
            return {"half": name, "corrections": [it | (changed if name == "without" else {})]}

        self.record("compiler-correction", run, halves=[{"half": "control"}, half("without", without), half("with", whole)])

    def shown(self):
        return {name: (it.run, it.failed, it.tests) for name, it in corrections.shown(self.root).items()}

    def test_the_last_record_of_a_correction_counts(self):
        self.assertEqual(self.shown(), {})
        # (by the number of the run, and not by the name of the file)
        self.of_cargo(9, 1, 3)
        self.of_cargo(10, 2, 3)
        self.assertEqual(self.shown(), {"E1": (10, 2, 3)})

    def test_a_record_that_does_not_show_a_correction_is_none_of_it(self):
        self.of_cargo(1, 1, 3)
        self.of_cargo(2, 2, 3, commit="d" * 40)
        self.of_cargo(3, 2, 3, problems=["without it, one_holds passes"])
        self.of_cargo(4, 2, 3, id="E9")
        self.assertEqual(self.shown(), {"E1": (1, 1, 3)})

    def test_the_two_halves_of_the_compiler_show_a_correction(self):
        self.record("compiler-correction", 1, halves=[{"half": "with"}])
        self.of_bazel(2, ["PASSED", "FAILED", "FAILED TO BUILD"], ["PASSED"] * 3)
        self.assertEqual(self.shown(), {"two-words": (2, 2, 3)})
        self.of_bazel(3, ["FAILED"], ["PASSED"], problems=["without it, a has to fail"])
        self.of_bazel(4, ["FAILED"], ["PASSED"], id="another-one")
        self.assertEqual(self.shown(), {"two-words": (2, 2, 3)})

    def test_what_the_tests_did_is_said(self):
        for (failed, tests), words in {
            (1, 1): "Without the correction its test fails. With it the test passes.",
            (2, 2): "Without the correction both of its tests fail. With it they pass.",
            (3, 3): "Without the correction all 3 of its tests fail. With it they pass.",
            (1, 2): "Without the correction 1 of its 2 tests fails. With it both pass.",
            (1, 3): "Without the correction 1 of its 3 tests fails. With it all 3 pass.",
            (2, 3): "Without the correction 2 of its 3 tests fail. With it all 3 pass.",
        }.items():
            self.assertEqual(corrections.Shown(1, failed, tests).words, words)


if __name__ == "__main__":
    unittest.main()
