# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Tests of the comparison between a program in Guizo and the Python rule that it was written from.

No compiler runs here. A small Python program takes the place of the one in Guizo: it gives the answers of
the rule, or those answers with one mistake.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))

from guizo_tools import same_answers  # noqa: E402

DOUBLE = """
import sys
sys.path.insert(0, {tools!r})
from guizo_tools import same_answers
data = sys.stdin.buffer.read()
status, out = same_answers.expected(data)
lines = out.splitlines(keepends=True)
{mistake}
sys.stdout.buffer.write(b"".join(lines))
sys.exit(status)
"""
LISTS = (b"", b"a\0b\0", b"con\0a\0b.\0", b"a:\0", b"x\0y/aux.txt")


class Answers(unittest.TestCase):
    def test_nothing_to_say_about_paths_that_windows_takes(self) -> None:
        self.assertEqual(same_answers.expected(b"a/b.txt\0c\0"), (0, b""))

    def test_a_line_for_each_refused_path_in_the_order_of_the_list(self) -> None:
        status, lines = same_answers.expected(b"b/aux.c\0a\0a?\0b/aux.c")
        self.assertEqual(status, 2)
        self.assertEqual(lines.splitlines(), [
            b"b/aux.c: reserved device name: Windows cannot check this path out",
            b"a?: character Windows refuses: Windows cannot check this path out",
            b"b/aux.c: reserved device name: Windows cannot check this path out",
        ])

    def test_the_first_refused_part_gives_the_reason(self) -> None:
        self.assertIn(b": ends in a dot or a space: ", same_answers.expected(b"a./con")[1])

    def test_an_empty_list_is_not_a_clean_one(self) -> None:
        self.assertEqual(same_answers.expected(b""), (2, same_answers.EMPTY))

    def test_a_path_that_is_not_utf_8_keeps_its_bytes(self) -> None:
        self.assertTrue(same_answers.expected(b"\xff\xfe:")[1].startswith(b"\xff\xfe:: "))


class Lists(unittest.TestCase):
    def test_the_same_seed_draws_the_same_lists(self) -> None:
        self.assertEqual(list(same_answers.drawn(20, 7)), list(same_answers.drawn(20, 7)))
        self.assertNotEqual(list(same_answers.drawn(20, 7)), list(same_answers.drawn(20, 8)))

    def test_the_chosen_lists_bring_out_each_answer_of_the_rule(self) -> None:
        answers = [same_answers.expected(data) for data in same_answers.chosen()]
        self.assertEqual({status for status, _ in answers}, {0, 2})
        said = b"".join(lines for _, lines in answers)
        for reason in (b"reserved device name", b"character Windows refuses", b"ends in a dot or a space"):
            self.assertIn(b": " + reason + b": ", said)

    def test_the_drawn_lists_have_refused_paths_and_paths_that_are_not(self) -> None:
        self.assertEqual({same_answers.expected(data)[0] for data in same_answers.drawn(200, 1)}, {0, 2})


class Differences(unittest.TestCase):
    def compared(self, mistake: str) -> tuple[int, list[str]]:
        with tempfile.TemporaryDirectory() as folder:
            program = Path(folder, "program.py")
            program.write_text(DOUBLE.format(tools=str(TOOLS), mistake=mistake), encoding="utf-8")
            return same_answers.differences([sys.executable, str(program)], LISTS)

    def test_a_program_with_the_answers_of_the_rule_has_none(self) -> None:
        self.assertEqual(self.compared(""), (len(LISTS), []))

    def test_each_mistake_is_noticed(self) -> None:
        for mistake, said in (
            ("status = 0", "the exit status is 0, and in Python it is 2"),
            ("lines = lines[:1]", "line 2 is"),
            ("lines = lines[::-1]", "line 1 is"),
            ("lines = [line.replace(b'device', b'') for line in lines]", "line 1 is"),
            ("lines = [line.rstrip() for line in lines]", "is"),
            ("lines = lines + lines[-1:]", "is"),
        ):
            with self.subTest(mistake):
                count, found = self.compared(mistake)
                self.assertEqual(count, len(LISTS))
                self.assertTrue(found, mistake)
                self.assertIn(said, found[0])

    def test_it_stops_at_the_last_difference_it_keeps(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            program = Path(folder, "program.py")
            program.write_text("import sys\nsys.exit(9)\n", encoding="utf-8")
            count, found = same_answers.differences([sys.executable, str(program)], [b"a"] * 9, most=3)
        self.assertEqual((count, len(found)), (3, 3))


if __name__ == "__main__":
    unittest.main()
