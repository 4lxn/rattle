# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Tests of the leak scan that reads each line that each commit adds."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from guizo_tools import scan  # noqa: E402

TOKEN = "ghp_" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8"
FIRST = "1111111111111111111111111111111111111111"
SECOND = "2222222222222222222222222222222222222222"


def commit(sha: str, *parts: str) -> str:
    return "\n".join([f"{scan.COMMIT_MARK}{sha}", "", *parts])


ADDED_THEN_REMOVED = "\n".join(
    [
        commit(
            FIRST,
            "diff --git a/notes.md b/notes.md",
            "new file mode 100644",
            "index 0000000..1111111",
            "--- /dev/null",
            "+++ b/notes.md",
            "@@ -0,0 +1,3 @@",
            "+a first line",
            f"+the token {TOKEN}",
            "+a third line",
        ),
        commit(
            SECOND,
            "diff --git a/notes.md b/notes.md",
            "index 1111111..2222222 100644",
            "--- a/notes.md",
            "+++ b/notes.md",
            "@@ -2 +1,0 @@",
            f"-the token {TOKEN}",
            "@@ -7,0 +7,2 @@",
            "++++ a line that begins with three plus signs",
            "+write to someone@example.com",
        ),
    ]
)


class AddedLines(unittest.TestCase):
    def test_each_added_line_with_its_commit_file_and_number(self) -> None:
        lines = list(scan.added_lines(ADDED_THEN_REMOVED))
        self.assertEqual(
            lines,
            [
                (FIRST, "notes.md", 1, "a first line"),
                (FIRST, "notes.md", 2, f"the token {TOKEN}"),
                (FIRST, "notes.md", 3, "a third line"),
                (SECOND, "notes.md", 7, "+++ a line that begins with three plus signs"),
                (SECOND, "notes.md", 8, "write to someone@example.com"),
            ],
        )

    def test_a_deleted_file_adds_nothing(self) -> None:
        log = commit(FIRST, "diff --git a/gone.md b/gone.md", "deleted file mode 100644", "--- a/gone.md",
                     "+++ /dev/null", "@@ -1 +0,0 @@", f"-the token {TOKEN}")
        self.assertEqual(list(scan.added_lines(log)), [])


class ScanCommits(unittest.TestCase):
    def test_a_secret_that_a_later_commit_removed_is_still_found(self) -> None:
        found = scan.scan_commits(ADDED_THEN_REMOVED, ["example.com"])
        self.assertEqual(len(found), 1, found)
        self.assertTrue(found[0].startswith(f"{FIRST[:12]}:notes.md:2: github-token: "), found)

    def test_an_address_outside_the_allowed_domains(self) -> None:
        found = scan.scan_commits(ADDED_THEN_REMOVED, [])
        self.assertIn(f"{SECOND[:12]}:notes.md:8: email: someone@example.com", found)

    def test_a_line_may_opt_out_of_one_rule(self) -> None:
        log = commit(FIRST, "diff --git a/a.md b/a.md", "--- a/a.md", "+++ b/a.md", "@@ -1,0 +1 @@",
                     f"+the token {TOKEN} leakscan:allow github-token")
        self.assertEqual(scan.scan_commits(log, []), [])

    def test_a_file_that_is_not_text_is_left_out(self) -> None:
        log = commit(FIRST, "diff --git a/a.png b/a.png", "--- a/a.png", "+++ b/a.png", "@@ -1,0 +1 @@",
                     f"+the token {TOKEN}")
        self.assertEqual(scan.scan_commits(log, []), [])

    def test_the_known_findings_name_a_commit_a_file_and_a_line(self) -> None:
        for known in scan.KNOWN_COMMIT_LEAKS:
            self.assertRegex(known, r"^[0-9a-f]{12}:[^:]+:\d+: [a-z-]+: ")


if __name__ == "__main__":
    unittest.main()
