# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Tests of the count of the lines that have to be right."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
ROOT = TOOLS.parents[1]
sys.path.insert(0, str(TOOLS))

from guizo_tools import records, trusted_base  # noqa: E402


class Lines(unittest.TestCase):
    def test_a_line_counts_if_something_is_left_of_it_without_comments(self) -> None:
        for text, suffix, lines in (
            ("// one\nlet a = 1; // two\n\n/* three\n   four */ let b = 2;\n", ".rs", 2),
            # The signs of a comment in a text or a character are no comment.
            ('let a = "// no";\nlet b = r#"/* "no" "#;\nlet c = \'"\'; // yes\nlet d = 1;\n', ".rs", 4),
            ('let a = "one\n// two\n";\n', ".rt", 3),
            ("-- one\na : Nat -- two\n\n  -- three\n", ".antt", 1),
            ("# one\nload()\n", ".bzl", 1),
        ):
            with self.subTest(text):
                self.assertEqual(trusted_base.code_lines(text, suffix), lines)


class Parts(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for name, text in (("a/src/one.rs", "fn a() {}\nfn b() {}\n"), ("a/src/tests/two.rs", "fn c() {}\n"), ("a/src/proofs/three.rs", "fn d() {}\n"),
                           ("b/src/four.rs", "fn e() {}\n"), (trusted_base.FILE, "")):
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_text(text, encoding="utf-8")

    def test_tests_and_proofs_are_left_out_and_a_file_counts_once(self) -> None:
        part = {"name": "a", "files": ["a/**/*.rs", "a/src/*.rs"], "trusted": True}
        self.assertEqual(trusted_base.count(self.root, part), ("a", True, 1, 2))

    def test_a_link_counts_as_the_file_that_it_leads_to(self) -> None:
        # (as git writes one where it can't make it)
        (self.root / "a/src/link.rs").write_text("../../b/src/four.rs", encoding="utf-8")
        both = {"name": "ab", "files": ["a/src/*.rs", "b/src/*.rs"], "trusted": True}
        self.assertEqual(trusted_base.count(self.root, both), ("ab", True, 2, 3))

    def test_a_part_without_a_file_is_an_error(self) -> None:
        with self.assertRaisesRegex(ValueError, "“gone” has no file"):
            trusted_base.count(self.root, {"name": "gone", "files": ["c/*.rs"], "trusted": True})

    def test_the_sum_has_only_what_is_trusted(self) -> None:
        (self.root / trusted_base.FILE).write_text(
            '[[part]]\nname = "One"\nfiles = ["a/src/*.rs"]\ntrusted = true\n[[part]]\nname = "Two"\nfiles = ["b/src/*.rs"]\ntrusted = false\n',
            encoding="utf-8")
        self.assertEqual(trusted_base.table(self.root).splitlines()[2:], [
            "| One | Yes | 1 | 2 |", "| Two | No | 1 | 1 |", "| All that is trusted here | | 1 | 2 |"])


class TheList(unittest.TestCase):
    def test_no_file_pattern_stands_in_two_parts(self) -> None:
        named = [it for part in records.load(ROOT / trusted_base.FILE)["part"] for it in part["files"]]
        self.assertEqual(sorted(named), sorted(set(named)))


if __name__ == "__main__":
    unittest.main()
