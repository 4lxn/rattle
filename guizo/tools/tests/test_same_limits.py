# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Tests of the comparison between run_with_limit and timeout.

No command runs here, and neither of the two programs is needed. Made-up runs take their places, right or with one
mistake.
"""

from __future__ import annotations

import sys
import unittest
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))

from guizo_tools import same_limits  # noqa: E402
from guizo_tools.same_limits import Case, Ended  # noqa: E402

CASE = Case("is over the limit", ("sleep", "30"), 124, "0.5", lasts=0.5)
RIGHT = Ended(124, b"said\n", b"", False, 0.51)
IN_TIME = Ended(0, b"done\n", seconds=0.06)


class Cases(unittest.TestCase):
    def setUp(self) -> None:
        self.cases = list(same_limits.cases(Path("folder")))

    def test_each_has_a_name_of_its_own(self) -> None:
        self.assertEqual(len({case.name for case in self.cases}), len(self.cases))

    def test_both_programs_get_the_same(self) -> None:
        for case in self.cases:
            with self.subTest(case.name):
                self.assertEqual(same_limits.with_timeout(case),
                                 ["timeout", "-k", case.grace, case.limit, *case.command])
                self.assertEqual(same_limits.with_guizo("it", case), ["it", case.limit, case.grace, *case.command])

    def test_every_status_that_timeout_has_comes_up(self) -> None:
        self.assertLessEqual({0, 1, 124, 125, 126, 127, 137, 255}, {case.status for case in self.cases})

    def test_a_file_that_a_case_names_is_made(self) -> None:
        named = {Path(case.command[0]).name for case in self.cases if case.command and "folder" in case.command[0]}
        self.assertEqual(named, {"folder", *(name for name, _, _ in same_limits.FILES)})


class Reading(unittest.TestCase):
    def test_a_signal_counts_as_in_a_shell(self) -> None:
        self.assertEqual([same_limits.status(code) for code in (0, 7, 255, -9, -15)], [0, 7, 255, 137, 143])

    def test_what_the_two_say_of_themselves_is_left_out(self) -> None:
        said = (b"timeout: missing operand\nTry 'timeout --help' for more information.\nsh: 1: x: not found\n"
                b"run_with_limit: the program can't be started\nusage: run_with_limit [--alone FILE] LIMIT\nthe end")
        self.assertEqual(same_limits.without_own(said), b"sh: 1: x: not found\nthe end")


class Differences(unittest.TestCase):
    def test_the_same_run_has_none(self) -> None:
        self.assertEqual(same_limits.differences(CASE, RIGHT, RIGHT), [])
        self.assertEqual(same_limits.differences(CASE, RIGHT, replace(RIGHT, seconds=1.4)), [])

    def test_each_part_is_compared(self) -> None:
        for other in (replace(RIGHT, status=0), replace(RIGHT, output=b""), replace(RIGHT, errors=b"x"),
                      replace(RIGHT, leaves=True), replace(RIGHT, seconds=0.49), replace(RIGHT, seconds=1.6)):
            with self.subTest(other):
                self.assertEqual(len(same_limits.differences(CASE, RIGHT, other)), 1)
                self.assertEqual(len(same_limits.differences(CASE, other, RIGHT)), 1)

    def test_a_mistake_of_both_is_found(self) -> None:
        both = replace(RIGHT, status=0)
        self.assertEqual(len(same_limits.differences(CASE, both, both)), 2)

    def test_a_known_difference_has_to_be_there(self) -> None:
        case = Case("has a limit of 0", ("true",), 0, "0", apart=125)
        self.assertEqual(same_limits.differences(case, Ended(0, b"ran\n"), Ended(125)), [])
        self.assertEqual(len(same_limits.differences(case, Ended(0), Ended(0))), 1)
        self.assertEqual(len(same_limits.differences(case, Ended(125), Ended(125))), 1)

    def test_what_is_apart_is_named(self) -> None:
        self.assertEqual(same_limits.apart("it", (123, b""), (123, b"")), [])
        self.assertEqual(same_limits.apart("it", (0, b"ran\n"), (123, b"")),
                         ["it gives (0, b'ran\\n'), and it has to be (123, b'')"])


class JustInTime(unittest.TestCase):
    def test_both_ends_are_fine_and_are_counted(self) -> None:
        ends = iter([IN_TIME, Ended(124, seconds=0.051), Ended(124, b"done\n", seconds=0.06), IN_TIME])
        found, note = same_limits.just_in_time("it", 2, lambda command: next(ends))
        self.assertEqual(found, [])
        self.assertEqual(note, "run_with_limit ended 1 time(s) with 0, run_with_limit ended 1 time(s) with 124, "
                               "timeout ended 1 time(s) with 0, timeout ended 1 time(s) with 124")

    def test_the_limit_goes_from_too_short_to_too_long(self) -> None:
        limits = []

        def run(command: Sequence[str]) -> Ended:
            if command[0] == "it":
                limits.append(float(command[1]))
            return IN_TIME

        same_limits.just_in_time("it", 20, run)
        self.assertEqual(limits, [round(0.05 + place / 1000, 3) for place in range(10)] * 2)

    def test_anything_else_is_found(self) -> None:
        for wrong in (replace(IN_TIME, status=137), Ended(0, seconds=0.06), replace(IN_TIME, leaves=True),
                      replace(IN_TIME, errors=b"x"), Ended(124, seconds=0.01), Ended(124, seconds=2.0)):
            with self.subTest(wrong):
                found, _ = same_limits.just_in_time("it", 1, lambda command: wrong if command[0] == "it" else IN_TIME)
                self.assertEqual(len(found), 1)


if __name__ == "__main__":
    unittest.main()
