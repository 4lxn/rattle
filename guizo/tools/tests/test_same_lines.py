# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Tests of the comparison between the lines of a program in Guizo and those of grep.

Neither the program nor grep runs here. A small Python program takes the place of each: it prints the lines that match,
or makes one mistake.
"""

from __future__ import annotations

import re
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))

from guizo_tools import same_lines  # noqa: E402

DOUBLE = """
import re, sys
data = sys.stdin.buffer.read()
try:
    wanted = re.compile(sys.argv[1].encode())
except re.error:
    sys.exit(2)
lines = data.split(b"\\n")
if not lines[-1]:
    lines.pop()
found = [line + b"\\n" for line in lines if wanted.search(line)]
status = 0 if found else 1
{mistake}
sys.stdout.buffer.write(b"".join(found))
sys.exit(status)
"""
ASKED = [(b"a", b"b\na"), (b"a", b"a\nb\nab\n"), (b"x", b"a\n"), (b"b", b"b\nb\n")]


class Questions(unittest.TestCase):
    def test_the_same_seed_draws_the_same_questions(self) -> None:
        self.assertEqual(list(same_lines.drawn(20, 7)), list(same_lines.drawn(20, 7)))
        self.assertNotEqual(list(same_lines.drawn(20, 7)), list(same_lines.drawn(20, 8)))

    def test_each_kind_has_questions(self) -> None:
        self.assertEqual([len(list(asked)) for _, asked in same_lines.questions(9, 1)], [len(same_lines.WRITTEN), 9])

    def test_the_drawn_patterns_are_patterns(self) -> None:
        for wanted, _ in same_lines.drawn(300, 1):
            with self.subTest(wanted):
                re.compile(wanted)

    def test_some_texts_match_and_some_do_not(self) -> None:
        answers = {bool(re.search(wanted, given)) for wanted, given in same_lines.drawn(300, 1)}
        self.assertEqual(answers, {True, False})

    def test_no_text_has_the_byte_that_grep_treats_in_its_own_way(self) -> None:
        self.assertFalse([given for _, given in same_lines.drawn(300, 1) if b"\0" in given])


class Differences(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def double(self, name: str, mistake: str) -> tuple[str, str]:
        program = self.folder / f"{name}.py"
        program.write_text(DOUBLE.format(mistake=mistake), encoding="utf-8")
        return sys.executable, str(program)

    def compared(self, mistake: str, most: int = 5) -> tuple[int, list[str]]:
        return same_lines.differences(list(self.double("ours", mistake)), ASKED, most, self.double("grep", ""))

    def test_a_program_with_the_same_lines_has_none(self) -> None:
        self.assertEqual(self.compared(""), (len(ASKED), []))

    def test_each_mistake_is_noticed(self) -> None:
        for mistake, wanted in (
            ("status = 0", "b'x'"),
            ("found = found[:1]", "b'a\\nab\\n'"),
            ("found = sorted(set(found))", "b'b\\nb\\n'"),
            ("found = found[::-1]", "b'ab\\na\\n'"),
            ("found = [b''.join(found).rstrip()]", "gives 0 and b'a', and grep gives 0 and b'a\\n'"),
        ):
            with self.subTest(mistake):
                count, found = self.compared(mistake)
                self.assertEqual(count, len(ASKED))
                self.assertTrue(found, mistake)
                self.assertIn(wanted, " ".join(found))

    def test_it_stops_at_the_last_difference_it_keeps(self) -> None:
        count, found = self.compared("status = 9", most=2)
        self.assertEqual((count, len(found)), (2, 2))

    def test_a_pattern_that_is_not_refused_is_told(self) -> None:
        self.assertEqual(same_lines.not_refused(list(self.double("strict", "found, status = [], 2"))), [])
        told = same_lines.not_refused(list(self.double("ours", "")))
        self.assertIn("b'^a' is no pattern, and the program gives 0 and b'a\\n'", told)


if __name__ == "__main__":
    unittest.main()
