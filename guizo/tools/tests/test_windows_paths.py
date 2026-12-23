# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Tests of the check of paths that Git for Windows cannot check out.

The two cases of file and folder come from the test of Open Rattle's check, which windows_paths.py names.
"""

from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))

from guizo_tools import cli, windows_paths  # noqa: E402

# No compiler runs here, so this takes the place of the proved program.
DOUBLE = """
import sys
sys.path.insert(0, {tools!r})
from guizo_tools import same_answers
status, out = same_answers.expected(sys.stdin.buffer.read())
lines = out.splitlines(keepends=True)
{mistake}
sys.stdout.buffer.write(b"".join(lines))
sys.exit(status)
"""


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


class Program(unittest.TestCase):
    PATHS = ["a/con.rs", "b.txt", "c?", "naïve/d. "]

    def asked(self, mistake: str = "") -> dict[str, str]:
        with tempfile.TemporaryDirectory() as folder:
            program = Path(folder, "program.py")
            program.write_text(DOUBLE.format(tools=str(TOOLS), mistake=mistake), encoding="utf-8")
            return windows_paths.asked([sys.executable, str(program)], self.PATHS)

    def test_its_answer_is_read_as_it_was_said(self) -> None:
        self.assertEqual(self.asked(), {
            "a/con.rs": "reserved device name",
            "c?": "character Windows refuses",
            "naïve/d. ": "ends in a dot or a space",
        })

    def test_what_is_no_answer_is_an_error(self) -> None:
        for mistake, said in (
            ("lines = lines[::-1]", "not about the next refused path"),
            ("lines = lines + [b'and more']", "not about the next refused path"),
            ("lines = [line.replace(b'device', b'') for line in lines]", "not about the next refused path"),
            ("status = 0", r"refused 3 path\(s\) and ended with the exit status 0"),
            ("lines = []", r"refused 0 path\(s\) and ended with the exit status 2"),
            ("lines, status = [], 1", r"refused 0 path\(s\) and ended with the exit status 1"),
        ):
            with self.subTest(mistake), self.assertRaisesRegex(ValueError, said):
                self.asked(mistake)

    def test_what_is_wrong_with_a_spelling_is_what_it_said(self) -> None:
        self.assertEqual(windows_paths.refused(["a", "con"], {"a": "reserved device name"}), {"a": "reserved device name"})

    def test_the_rules_about_more_than_one_path_are_still_asked(self) -> None:
        self.assertEqual(set(windows_paths.refused(["a", "A", "b"], {})), {"a", "A"})

    def test_a_difference_from_the_rules_is_a_problem(self) -> None:
        self.assertEqual(windows_paths.problems(["a", "con"], frozenset(), {}), [
            "con: the program says None of its spelling, and the rule in Python 'reserved device name'",
        ])

    def test_the_same_answer_as_the_rules_adds_no_problem(self) -> None:
        said = {"a/con.rs": "reserved device name"}
        self.assertEqual(windows_paths.problems(["a/con.rs", "b"], frozenset(said), said), [])

    def test_the_command_fails_without_the_program_it_is_told_to_ask(self) -> None:
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed):
            code = cli.main(["windows-paths", "--program", "no-such-program"])
        self.assertEqual(code, 1)
        self.assertIn("no-such-program", printed.getvalue())


if __name__ == "__main__":
    unittest.main()
