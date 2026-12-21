# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Tests of the check of paths that Git for Windows cannot check out.

The two cases of file and folder come from the test of Open Rattle's check, which windows_paths.py names.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from guizo_tools import windows_paths  # noqa: E402


class Parts(unittest.TestCase):
    def test_reserved_device_names_are_refused_with_or_without_an_extension(self) -> None:
        for part in ("CON", "con.rs", "Con.antt", "aux", "NUL.txt", "prn", "COM0", "com9.log", "LPT1", "lpt9.x.y"):
            self.assertEqual(windows_paths.why_refused(part), "reserved device name", part)

    def test_names_that_only_begin_like_a_device_are_taken(self) -> None:
        for part in ("console.rs", "icon.rs", "COM10", "LPT", "auxiliary", "null", "conf"):
            self.assertIsNone(windows_paths.why_refused(part), part)

    def test_each_character_windows_refuses(self) -> None:
        for character in '<>:"\\|?*\x00\x01\x1f':
            self.assertEqual(windows_paths.why_refused(f"a{character}b"), "character Windows refuses", repr(character))

    def test_a_name_that_ends_in_a_dot_or_a_space(self) -> None:
        self.assertEqual(windows_paths.why_refused("name."), "ends in a dot or a space")
        self.assertEqual(windows_paths.why_refused("name "), "ends in a dot or a space")
        self.assertIsNone(windows_paths.why_refused(".hidden"))
        self.assertIsNone(windows_paths.why_refused("a b"))


class Paths(unittest.TestCase):
    def test_a_refused_part_anywhere_refuses_the_path(self) -> None:
        found = windows_paths.refused(["src/aux/lib.rs", "src/ok.rs", "docs/what?.md"])
        self.assertEqual(found, {"src/aux/lib.rs": "reserved device name", "docs/what?.md": "character Windows refuses"})

    def test_paths_that_differ_only_in_case(self) -> None:
        found = windows_paths.refused(["src/Read.md", "src/README.md", "src/read.md"])
        self.assertEqual(set(found), {"src/Read.md", "src/read.md"})

    def test_a_file_also_needed_as_a_folder(self) -> None:
        found = windows_paths.refused(["Docs/Intro", "docs/INTRO/examples/demo.rt"])
        self.assertEqual(set(found), {"Docs/Intro", "docs/INTRO/examples/demo.rt"})

    def test_shared_folders_and_partial_prefixes_are_taken(self) -> None:
        self.assertEqual(windows_paths.refused(["Docs/one.rt", "docs/two.rt", "Doc", "DocsExtra/three.rt"]), {})


class Problems(unittest.TestCase):
    def test_a_known_path_that_is_still_refused_is_no_problem(self) -> None:
        known = frozenset({"a/con.rs"})
        self.assertEqual(windows_paths.problems(["a/con.rs", "a/b.rs"], known), [])

    def test_a_new_refused_path_is_a_problem(self) -> None:
        found = windows_paths.problems(["a/con.rs", "a/x*.rs"], frozenset({"a/con.rs"}))
        self.assertEqual(len(found), 1)
        self.assertTrue(found[0].startswith("a/x*.rs: character Windows refuses"), found)

    def test_a_known_path_that_was_fixed_must_leave_the_list(self) -> None:
        found = windows_paths.problems(["a/constructors.rs"], frozenset({"a/con.rs"}))
        self.assertEqual(found, ["a/con.rs: known, and no longer refused: take it out of KNOWN"])

    def test_an_empty_list_is_a_problem(self) -> None:
        self.assertEqual(len(windows_paths.problems([], frozenset())), 1)

    def test_the_known_paths_are_refused_by_the_rules(self) -> None:
        # A path in KNOWN that the rules take would hide nothing, and would fail on the real tree.
        self.assertEqual(set(windows_paths.refused(sorted(windows_paths.KNOWN))), set(windows_paths.KNOWN))


if __name__ == "__main__":
    unittest.main()
