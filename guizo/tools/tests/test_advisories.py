# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from guizo_tools import advisories  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
LOCK = f"""
version = 4

[[package]]
name = "own"
version = "0.1.0"

[[package]]
name = "two"
version = "2.0.0"
source = "{advisories.CRATES}"

[[package]]
name = "one"
version = "1.0.0"
source = "{advisories.CRATES}"

[[package]]
name = "elsewhere"
version = "3.0.0"
source = "git+https://example.org/elsewhere"
"""
ONE, TWO = ("one", "1.0.0"), ("two", "2.0.0")
KNOWN = {"id": "A-1", "package": "one", "version": "1.0.0", "reason": "Nothing here calls it."}


class AdvisoriesTest(unittest.TestCase):
    def test_only_the_packages_of_the_registry_are_asked_about(self) -> None:
        self.assertEqual(advisories.pinned(LOCK), [ONE, TWO])
        self.assertEqual(advisories.pinned("version = 4\n"), [])

    def test_each_answer_belongs_to_the_package_at_its_place(self) -> None:
        asked = []

        def answer(packages: list[advisories.Package]) -> list[dict]:
            asked.append(packages)
            return [{}, {"vulns": [{"id": "A-2"}, {"id": "A-1"}]}]

        self.assertEqual(advisories.fitting([ONE, TWO], answer), {TWO: ["A-1", "A-2"]})
        self.assertEqual(asked, [[ONE, TWO]])

    def test_without_a_package_nothing_is_asked(self) -> None:
        self.assertEqual(advisories.fitting([], lambda packages: self.fail("it asked")), {})

    def test_an_answer_that_is_not_whole_is_an_error(self) -> None:
        for answers in ([], [{}], [{}, {}, {}], [{}, {"vulns": [{"id": "A-1"}], "next_page_token": "more"}]):
            with self.subTest(answers), self.assertRaises(ValueError):
                advisories.fitting([ONE, TWO], lambda packages, answers=answers: answers)

    def test_an_advisory_that_is_not_known_is_a_problem(self) -> None:
        self.assertEqual(advisories.problems({ONE: ["A-1"]}, [KNOWN]), [])
        self.assertEqual(advisories.problems({ONE: ["A-1", "A-2"]}, [KNOWN]),
                         ["one 1.0.0: A-2 fits it: https://osv.dev/vulnerability/A-2"])

    def test_a_known_advisory_that_fits_nothing_any_more_is_a_problem(self) -> None:
        for found in ({}, {("one", "1.0.1"): []}, {ONE: []}):
            with self.subTest(found):
                self.assertEqual(advisories.problems(found, [KNOWN]),
                                 ["one 1.0.0: A-1 is in guizo/registry/advisories.toml and fits nothing here"])

    def test_a_known_advisory_needs_a_reason(self) -> None:
        self.assertEqual(advisories.problems({ONE: ["A-1"]}, [{**KNOWN, "reason": " "}]),
                         ["one 1.0.0: A-1 has no reason in guizo/registry/advisories.toml"])

    def test_the_known_ones_are_of_packages_that_the_tree_pins(self) -> None:
        listed = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z", "--", "*Cargo.lock"], capture_output=True, check=True)
        locks = [name for name in listed.stdout.decode().split("\0") if name]
        pinned = {it for name in locks for it in advisories.pinned((ROOT / name).read_text(encoding="utf-8"))}
        self.assertTrue(pinned)
        for it in advisories.load(ROOT):
            with self.subTest(it["id"]):
                self.assertIn((it["package"], it["version"]), pinned)


if __name__ == "__main__":
    unittest.main()
