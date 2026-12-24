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
PASSED = {"name": "tests", "newest": "suite", "at": "totals.passed"}


def record(run: int, passed: int) -> str:
    return json.dumps({
        "run": {"databaseId": run, "createdAt": "2026-12-2%dT23:30:00Z" % (run % 10)},
        "totals": {"passed": passed, "machine": "a"},
        "said": ["40 list(s) compared", "none", "1,200 list(s) compared, 3 twice"],
    })


FILES = {
    "list.toml": '[[change]]\nkind = "added"\n[[change]]\nkind = "modified"\n[[change]]\nkind = "modified"\npaths = ["a", "b"]\n',
    "guizo/measurements/suite-run-1.json": record(1, 7),
    "guizo/measurements/suite-run-12.json": record(12, 1234),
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
            (1, {**COUNTED, "where": {"paths": [["a", "b"]]}}),
            (4, {**COUNTED, "each": "paths"}),
            (3, {**COUNTED, "each": "paths", "where": {"kind": ["modified"]}}),
            (1234, PASSED),
            (2, {"newest": "suite", "at": "totals"}),
            ("2026-12-22", {"newest": "suite", "at": "run.createdAt"}),
            (1240, {"newest": "suite", "at": "said", "adds": r"^([\d,]+) list\(s\) compared"}),
            (2, {"newest": "suite", "at": "said", "adds": "compared"}),
            (2, {"files": ["parts/*.yml"]}),
            (3, {"files": ["parts/*.yml", "parts/*.txt"]}),
        ):
            with self.subTest(figure):
                self.assertEqual(figures.value(self.root, figure), number)

    def test_the_numbers_of_several_places_are_added(self) -> None:
        places = [{"file": "list.toml", "at": "change"}, {"file": "list.toml", "at": "change", "where": {"kind": "added"}}]
        self.assertEqual(figures.value(self.root, {"name": "all", "places": places}), 4)

    def test_a_page_with_the_right_number_is_accepted(self) -> None:
        for page, words, figure in (
            ("There are 3 changes.", "{n} changes", COUNTED),
            ("There are three changes.", "{words} changes", COUNTED),
            ("Three changes are in.", "{Words} changes", COUNTED),
            ("All 1,234 passed.", "All {n} passed", PASSED),
            ("All 1,234 passed.", "All {words} passed", PASSED),
            ("See runs/123456.", "runs/{run}", {"name": "run", "newest": "other", "at": "run.databaseId"}),
            ("It ran on 2026-12-22.", "on {day}.", {"name": "day", "newest": "suite", "at": "run.createdAt"}),
        ):
            self.write("guizo/measurements/other-run-123456.json", record(123456, 1))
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
                                 [f"changes: “{words}” has to have one of {{n}}, {{words}}, {{Words}}, {{run}}, {{day}}, once"])

    def test_a_day_stands_for_a_day_alone(self) -> None:
        day = {"name": "day", "newest": "suite", "at": "run.createdAt"}
        self.assertEqual(self.problems("3 days", "{n} days", day), ["day: 2026-12-22 cannot stand for {n}"])
        self.assertEqual(self.problems("on 2026-12-22", "on {day}"), ["changes: 3 cannot stand for {day}"])

    def test_a_place_without_a_number_is_a_problem(self) -> None:
        for figure in ({"file": "none.toml", "at": "change"}, {"file": "list.toml", "at": "none"},
                       {"newest": "none", "at": "totals.passed"}, {"newest": "suite", "at": "totals.machine"},
                       {"newest": "suite", "at": "said", "adds": "no such line"},
                       {**COUNTED, "where": {"none": ["added"]}}, {"counts": "none"}):
            with self.subTest(figure):
                [problem] = self.problems("There are 3 changes.", "{n} changes", {"name": "changes", **figure})
                self.assertTrue(problem.startswith("changes: its number cannot be read: "), problem)

    def test_a_page_that_is_not_there_is_a_problem(self) -> None:
        [problem] = figures.problems(self.root, [{**COUNTED, "said": [{"page": "none.md", "words": "{n} changes"}]}])
        self.assertTrue(problem.startswith("changes: none.md cannot be read: "), problem)

    def test_a_number_that_the_words_need_has_to_be_so(self) -> None:
        self.assertEqual(figures.problems(self.root, [{**COUNTED, "must": 3}]), [])
        self.assertEqual(figures.problems(self.root, [{**COUNTED, "must": 0}]), ["changes: it is 3, and it has to be 0"])

    def test_the_pages_get_the_numbers_of_today(self) -> None:
        self.write("page.md", "Four changes. Later there were 4 changes, and four tests.\nThere are 1,003 changes in it.\n")
        self.write("good.md", "3 changes")
        listed = [{**COUNTED, "said": [{"page": "page.md", "words": "{Words} changes."}, {"page": "page.md", "words": "{n} changes"},
                                       {"page": "good.md", "words": "{n} changes"}, {"page": "none.md", "words": "{n} changes"}]}]
        self.assertEqual(figures.refreshed(self.root, listed),
                         {"page.md": "Three changes. Later there were 3 changes, and four tests.\nThere are 3 changes in it.\n"})

    def test_the_marks_of_a_page_have_their_values(self) -> None:
        self.write(figures.FILE, "\n".join((
            '[[figure]]\nid = "changes"\nname = "changes"\nfile = "list.toml"\nat = "change"',
            '[[figure]]\nid = "passed"\nname = "tests"\nnewest = "suite"\nat = "totals.passed"',
            '[[figure]]\nid = "day"\nname = "day"\nnewest = "suite"\nat = "run.createdAt"',
            '[[figure]]\nname = "without an id"\nfile = "list.toml"\nat = "change"',
        )))
        self.assertEqual(figures.values(self.root), {
            "changes": "3", "changes:words": "three", "changes:Words": "Three",
            "passed": "1,234", "passed:words": "1,234", "passed:Words": "1,234", "day": "2026-12-22",
        })


if __name__ == "__main__":
    unittest.main()
