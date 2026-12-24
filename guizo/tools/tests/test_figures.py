# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from guizo_tools import figures  # noqa: E402

COUNTED = {"name": "changes", "file": "list.toml", "at": "change"}
FILES = {
    "list.toml": '[[change]]\nkind = "added"\n[[change]]\nkind = "modified"\n[[change]]\nkind = "modified"\npaths = ["a", "b"]\n',
    "guizo/site/evidence.toml": '[[evidence]]\nid = "tests"\nrecords = ["old.json", "new.json"]\n',
    "guizo/measurements/old.json": json.dumps({"totals": {"passed": 7}}),
    "guizo/measurements/new.json": json.dumps({"totals": {"passed": 1234, "machine": "a"}}),
    "parts/one.yml": "",
    "parts/two.yml": "",
    "parts/two.txt": "",
}


class FiguresTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for name, text in FILES.items():
            self.write(name, text)

    def write(self, name: str, text: str) -> None:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def problems(self, page: str, words: str, figure: dict | None = None) -> list[str]:
        self.write("page.md", page)
        return figures.problems(self.root, [{**(figure or COUNTED), "said": [{"page": "page.md", "words": words}]}])

    def test_each_place_gives_its_number(self) -> None:
        for number, figure in (
            (3, COUNTED),
            (2, {**COUNTED, "where": {"kind": ["modified"]}}),
            (3, {**COUNTED, "where": {"kind": ["added", "modified"]}}),
            (4, {**COUNTED, "each": "paths"}),
            (3, {**COUNTED, "each": "paths", "where": {"kind": ["modified"]}}),
            (1234, {"evidence": "tests", "at": "totals.passed"}),
            (2, {"files": ["parts/*.yml"]}),
            (3, {"files": ["parts/*.yml", "parts/*.txt"]}),
        ):
            with self.subTest(figure):
                self.assertEqual(figures.value(self.root, figure), number)

    def test_the_numbers_of_several_places_are_added(self) -> None:
        places = [{"file": "list.toml", "at": "change"}, {"file": "list.toml", "at": "change", "where": {"kind": "added"}}]
        self.assertEqual(figures.value(self.root, {"name": "all", "places": places}), 4)

    def test_a_page_with_the_right_number_is_accepted(self) -> None:
        tests = {"name": "tests", "evidence": "tests", "at": "totals.passed"}
        for page, words, figure in (
            ("There are 3 changes.", "{n} changes", COUNTED),
            ("There are three changes.", "{words} changes", COUNTED),
            ("Three changes are in.", "{Words} changes", COUNTED),
            ("All 1,234 passed.", "All {n} passed", tests),
            ("All 1,234 passed.", "All {words} passed", tests),
        ):
            with self.subTest(page):
                self.assertEqual(self.problems(page, words, figure), [])

    def test_another_number_is_a_problem(self) -> None:
        self.assertEqual(self.problems("There are 4 changes.", "{n} changes"),
                         ["changes: page.md says 4 where it has to say 3: “{n} changes”"])
        self.assertEqual(self.problems("Three changes are in. Sixteen changes are in.", "{Words} changes are in"),
                         ["changes: page.md says Sixteen where it has to say Three: “{Words} changes are in”"])

    def test_a_page_that_does_not_say_it_is_a_problem(self) -> None:
        for page in ("There are changes.", "There are 3 tests.", "There are 13x changes."):
            with self.subTest(page):
                self.assertEqual(self.problems(page, "{n} changes"), ["changes: page.md does not say “3 changes”"])

    def test_a_part_of_a_word_or_of_a_number_is_not_the_number(self) -> None:
        self.assertEqual(self.problems("There are 1,003 changes and 13 changes.", "{n} changes"),
                         ["changes: page.md says 1,003 where it has to say 3: “{n} changes”",
                          "changes: page.md says 13 where it has to say 3: “{n} changes”"])
        self.assertEqual(self.problems("The number is sixteen", "is {words}"),
                         ["changes: page.md says sixteen where it has to say three: “is {words}”"])
        self.assertEqual(self.problems("There are none changes.", "{words} changes"),
                         ["changes: page.md does not say “three changes”"])

    def test_the_words_have_one_place_for_the_number(self) -> None:
        for words in ("three changes", "{n} and {n} changes", "{n} and {words} changes"):
            with self.subTest(words):
                self.assertEqual(self.problems("three changes", words),
                                 [f"changes: “{words}” has to have one of {{n}}, {{words}}, {{Words}}, once"])

    def test_a_place_without_a_number_is_a_problem(self) -> None:
        for figure in ({"file": "none.toml", "at": "change"}, {"file": "list.toml", "at": "none"},
                       {"evidence": "none", "at": "totals.passed"}, {"evidence": "tests", "at": "totals.machine"},
                       {"evidence": "tests", "at": "totals"}, {**COUNTED, "where": {"none": ["added"]}}):
            with self.subTest(figure):
                [problem] = self.problems("There are 3 changes.", "{n} changes", {"name": "changes", **figure})
                self.assertTrue(problem.startswith("changes: its number cannot be read: "), problem)

    def test_a_page_that_is_not_there_is_a_problem(self) -> None:
        [problem] = figures.problems(self.root, [{**COUNTED, "said": [{"page": "none.md", "words": "{n} changes"}]}])
        self.assertTrue(problem.startswith("changes: none.md cannot be read: "), problem)


if __name__ == "__main__":
    unittest.main()
