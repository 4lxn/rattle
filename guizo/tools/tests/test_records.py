# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from guizo_tools import records  # noqa: E402


class RecordsTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.keep("toolchain-run-50.json", {"build_info": {"compiler_sha256": "offered"}})
        self.write(records.RELEASED, 'record = "toolchain-run-50.json"\nbuilt_again = "build-run-9.json"\n')

    def write(self, name: str, text: str) -> None:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def keep(self, name: str, found: dict, day: int = 20) -> None:
        run = {"databaseId": records.number(name), "createdAt": f"2026-12-{day}T23:59:59Z"}
        self.write(f"{records.FOLDER}/{name}", json.dumps({"run": run, **found}))

    def test_the_last_record_is_that_of_the_greatest_run(self) -> None:
        for name in ("suite-run-9.json", "suite-run-100.json", "suite-run-20.json", "suite-extra-run-900.json"):
            self.keep(name, {"suites": {"fork": 1}})
        self.assertEqual(records.newest(self.root, "suite")[0], "suite-run-100.json")
        self.assertEqual([name for name, _ in records.of_the_kind(self.root, "suite")], ["suite-run-100.json", "suite-run-20.json", "suite-run-9.json"])

    def test_a_word_behind_the_number_changes_nothing(self) -> None:
        self.keep("suite-run-9.json", {})
        self.keep("suite-run-10-arm64.json", {})
        self.assertEqual(records.newest(self.root, "suite")[0], "suite-run-10-arm64.json")

    def test_a_record_without_the_place_is_passed_over(self) -> None:
        self.keep("suite-run-1.json", {"suites": {"base": {"passed": 3}}})
        self.keep("suite-run-2.json", {"suites": {"fork": {"passed": 4}}})
        self.keep("suite-run-3.json", {"suites": ["base"]})
        self.assertEqual(records.newest(self.root, "suite", "suites.base")[0], "suite-run-1.json")
        self.assertEqual(records.newest(self.root, "suite", "suites.fork.passed")[0], "suite-run-2.json")

    def test_a_record_of_another_compiler_is_passed_over(self) -> None:
        self.keep("tests-run-1.json", {"parts": [{"compiler": "offered"}, {"compiler": "offered"}]})
        self.keep("tests-run-2.json", {"parts": [{"compiler": "offered"}, {"compiler": "a later one"}]})
        self.keep("tests-run-3.json", {"parts": [{"compiler": "a later one"}]})
        self.keep("tests-run-4.json", {"parts": []})
        self.keep("tests-run-5.json", {})
        self.assertEqual(records.newest(self.root, "tests", compiler="parts.compiler")[0], "tests-run-1.json")
        self.keep("one-run-1.json", {"compiler": "offered"})
        self.assertEqual(records.newest(self.root, "one", compiler="compiler")[0], "one-run-1.json")

    def test_no_record_of_the_kind_is_an_error_that_says_what_was_asked(self) -> None:
        self.keep("suite-run-1.json", {"compiler": "a later one"})
        with self.assertRaisesRegex(LookupError, "guizo/measurements has no record of the kind none$"):
            records.newest(self.root, "none")
        with self.assertRaisesRegex(LookupError, "no record of the kind suite with suites of the compiler that the site offers$"):
            records.newest(self.root, "suite", "suites", "compiler")

    def test_a_list_names_a_record_in_three_ways(self) -> None:
        self.keep("suite-run-1.json", {"suites": {"base": 1}})
        self.keep("suite-run-2.json", {"suites": {"fork": 1}})
        self.keep("build-run-9.json", {})
        for name, wanted in (
            ("suite-run-1.json", "suite-run-1.json"),
            ("suite-run-2.json", {"newest": "suite"}),
            ("suite-run-1.json", {"newest": "suite", "has": "suites.base"}),
            ("toolchain-run-50.json", {"released": "record"}),
            ("build-run-9.json", {"released": "built_again"}),
        ):
            with self.subTest(wanted):
                found, record = records.chosen(self.root, wanted)
                self.assertEqual((found, record["run"]["databaseId"]), (name, records.number(name)))
        with self.assertRaisesRegex(ValueError, "a record cannot be chosen by oldest"):
            records.chosen(self.root, {"newest": "suite", "oldest": "suite"})

    def test_a_file_that_changed_is_read_again(self) -> None:
        self.write("a.toml", "x = 1\n")
        self.assertEqual(records.load(self.root / "a.toml"), {"x": 1})
        self.write("a.toml", "x = 1000\n")
        self.assertEqual(records.load(self.root / "a.toml"), {"x": 1000})

    def test_the_last_day_is_that_of_the_last_run_of_any_kind(self) -> None:
        self.keep("suite-run-1.json", {}, day=23)
        self.keep("build-run-9.json", {}, day=22)
        # The older records of a bootstrap have a text there.
        self.write(f"{records.FOLDER}/bootstrap-run-3.json", json.dumps({"run": "3"}))
        self.assertEqual(records.last_day(self.root), "2026-12-23")

    def test_a_name_without_a_run_is_none(self) -> None:
        with self.assertRaises(ValueError):
            records.number("notes.json")


if __name__ == "__main__":
    unittest.main()
