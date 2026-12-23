# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Tests of the comparison between the digests of a program in Guizo and those of hashlib.

No compiler runs here. A small Python program takes the place of the one in Guizo: it writes the right
digest, or that digest with one mistake.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))

from guizo_tools import same_digests  # noqa: E402

DOUBLE = """
import hashlib, sys
data, status = sys.stdin.buffer.read(), 0
line = hashlib.sha256(data).hexdigest() + "\\n"
{mistake}
sys.stdout.buffer.write(line.encode())
sys.exit(status)
"""
MESSAGES = [same_digests.in_python(message) for message in (b"", b"abc", b"\0" * 55, b"\0" * 56, bytes(range(256)))]


class Messages(unittest.TestCase):
    def test_hashlib_gives_the_published_digests(self) -> None:
        for message, digest in same_digests.PUBLISHED:
            with self.subTest(length=len(message)):
                self.assertEqual(same_digests.in_python(message), (message, digest))

    def test_the_published_messages_have_the_lengths_of_the_standard(self) -> None:
        self.assertEqual([8 * len(message) for message, _ in same_digests.PUBLISHED], [0, 24, 448, 8_000_000])

    def test_there_is_a_message_of_each_length(self) -> None:
        self.assertEqual([len(message) for message, _ in same_digests.each_length()], list(range(201)))

    def test_the_same_seed_draws_the_same_messages(self) -> None:
        self.assertEqual(list(same_digests.drawn(20, 7)), list(same_digests.drawn(20, 7)))
        self.assertNotEqual(list(same_digests.drawn(20, 7)), list(same_digests.drawn(20, 8)))

    def test_the_drawn_messages_are_short_and_long(self) -> None:
        lengths = {len(message) for message, _ in same_digests.drawn(300, 1)}
        self.assertLess(min(lengths), 64)
        self.assertGreater(max(lengths), 65536)

    def test_each_kind_has_messages(self) -> None:
        self.assertEqual([len(list(messages)) for _, messages in same_digests.messages(9, 1)], [4, 201, 9])


class Differences(unittest.TestCase):
    def compared(self, mistake: str) -> tuple[int, list[str]]:
        with tempfile.TemporaryDirectory() as folder:
            program = Path(folder, "program.py")
            program.write_text(DOUBLE.format(mistake=mistake), encoding="utf-8")
            return same_digests.differences([sys.executable, str(program)], MESSAGES)

    def test_a_program_with_the_right_digests_has_none(self) -> None:
        self.assertEqual(self.compared(""), (len(MESSAGES), []))

    def test_each_mistake_is_noticed(self) -> None:
        for mistake, said in (
            ("status = 2", "for a message of 0 bytes that starts with b'' the exit status is 2, and it has to be 0"),
            ("line = line.upper()", "the program wrote b'E3B0C442"),
            ("line = line.strip()", "the digest is e3b0c442"),
            ("line = ''", "the program wrote b'', and the digest is e3b0c442"),
            ("line = line + line", "the program wrote b'e3b0c442"),
            ("line = hashlib.sha256(data[:55]).hexdigest() + '\\n'", "for a message of 56 bytes"),
            ("line = hashlib.sha512(data).hexdigest()[:64] + '\\n'", "for a message of 0 bytes"),
        ):
            with self.subTest(mistake):
                count, found = self.compared(mistake)
                self.assertEqual(count, len(MESSAGES))
                self.assertTrue(found, mistake)
                self.assertIn(said, found[0])

    def test_it_stops_at_the_last_difference_it_keeps(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            program = Path(folder, "program.py")
            program.write_text("import sys\nsys.exit(9)\n", encoding="utf-8")
            count, found = same_digests.differences([sys.executable, str(program)], MESSAGES, most=3)
        self.assertEqual((count, len(found)), (3, 3))


if __name__ == "__main__":
    unittest.main()
