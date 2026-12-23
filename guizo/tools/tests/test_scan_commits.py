# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Tests of the leak scan that reads each line that each commit adds."""

from __future__ import annotations

import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path[:0] = [str(folder) for folder in Path(__file__).resolve().parents[:2]]

from guizo_tools import cli, scan  # noqa: E402
from test_fonts import font  # noqa: E402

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

    def test_the_name_of_a_file_does_not_decide_whether_it_is_read(self) -> None:
        # Git ends a name with a space in it by a tab, and puts one with other letters in quotes.
        for name, old, new in (("a.rs", "a/a.rs", "b/a.rs"), ("a.png", "a/a.png", "b/a.png"),
                               ("a b.md", "a/a b.md", "b/a b.md"), (r"\303\247.md", r'"a/\303\247.md"', r'"b/\303\247.md"')):
            with self.subTest(name=name):
                tab = "\t" if " " in name else ""
                log = commit(FIRST, f"diff --git {old} {new}", f"--- {old}{tab}", f"+++ {new}{tab}", "@@ -1,0 +2 @@",
                             f"+the token {TOKEN}")
                found = scan.scan_commits(log, [])
                self.assertEqual(len(found), 1, found)
                self.assertTrue(found[0].startswith(f"{FIRST[:12]}:{name}:2: github-token: "), found)

    def test_a_file_that_git_takes_for_binary_is_a_finding(self) -> None:
        log = commit(FIRST, "diff --git a/a.png b/a.png", "new file mode 100644", "index 0000000..1111111",
                     "Binary files /dev/null and b/a.png differ")
        self.assertEqual(scan.scan_commits(log, []), [f"{FIRST[:12]}:a.png: {scan.NOT_TEXT}"])

    def test_a_binary_file_that_a_commit_takes_out_is_none(self) -> None:
        log = commit(FIRST, "diff --git a/a.png b/a.png", "deleted file mode 100644", "index 1111111..0000000",
                     "Binary files a/a.png and /dev/null differ")
        self.assertEqual(scan.scan_commits(log, []), [])

    def test_the_known_findings_name_a_commit_a_file_and_a_line(self) -> None:
        for known in scan.KNOWN_COMMIT_LEAKS:
            self.assertRegex(known, r"^[0-9a-f]{12}:[^:]+:\d+: [a-z-]+: ")


class TheCommand(unittest.TestCase):
    """The scan of a repository: what git is asked for decides what the scan gets to read."""

    def setUp(self) -> None:
        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name)
        self.git("init", "-q", "-b", "trunk")
        self.commit("base", {"policy.toml": b'owned = ["guizo/"]\n', "guizo/a.md": b"one\ntwo\n"})
        self.base = self.git("rev-parse", "HEAD")

    def tearDown(self) -> None:
        self.folder.cleanup()

    def git(self, *arguments: str) -> str:
        environment = {**os.environ, "GIT_AUTHOR_NAME": "A", "GIT_AUTHOR_EMAIL": "a@example.org",
                       "GIT_COMMITTER_NAME": "C", "GIT_COMMITTER_EMAIL": "c@example.org",
                       "GIT_CONFIG_GLOBAL": str(self.root / "no-global-config"), "GIT_CONFIG_NOSYSTEM": "1"}
        done = subprocess.run(["git", "-C", str(self.root), *arguments], capture_output=True, check=True, env=environment)
        return done.stdout.decode("utf-8").strip()

    def commit(self, message: str, files: dict[str, bytes | None]) -> str:
        """Commit the files, where None takes one out, and give the start of the commit's name."""
        for name, data in files.items():
            path = self.root / name
            if data is None:
                path.unlink()
            else:
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(data)
        self.git("add", "--all")
        self.git("commit", "-q", "-m", message)
        return self.git("rev-parse", "HEAD")[:12]

    def scan(self, *options: str) -> tuple[int, str]:
        errors = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(errors):
            code = cli.main(["--root", str(self.root), "leak-scan", "--policy", "policy.toml", *options])
        return code, errors.getvalue()

    def scan_commits(self) -> tuple[int, str]:
        return self.scan("--commits", "--base", self.base)

    def test_every_file_is_read_whatever_its_name(self) -> None:
        names = ["guizo/a.rs", "guizo/a b.md", "guizo/ação.md", "guizo/a.unknown"]
        self.commit("four leaks", {name: f"{TOKEN}\n".encode() for name in names})
        for scanned in (self.scan(), self.scan_commits()):
            self.assertEqual((scanned[0], scanned[1].count(":1: github-token: ")), (1, 4), scanned[1])

    def test_a_file_that_is_not_text_is_a_finding_until_the_history_is_free_of_it(self) -> None:
        added = self.commit("a picture", {"guizo/a.png": b"\x89PNG\0"})
        self.assertEqual(self.scan(), (1, f"leak scan: 1 problem(s)\n  guizo/a.png: {scan.NOT_TEXT}\n"))
        self.commit("no picture", {"guizo/a.png": None})
        self.assertEqual(self.scan(), (0, ""))
        self.assertEqual(self.scan_commits(),
                         (1, f"leak scan of commits: 1 problem(s)\n  {added}:guizo/a.png: {scan.NOT_TEXT}\n"))

    def test_a_font_is_read_in_the_commit_that_brings_it(self) -> None:
        for name in ("guizo/a.woff", "guizo/ação.woff"):
            with self.subTest(name=name):
                self.commit("a font", {name: font((b"name", b"\0\1 nothing to hide"))})
                self.assertEqual(self.scan(), (0, ""))
        # (git writes the second name in another way, and what is not found is not read)
        code, errors = self.scan_commits()
        self.assertEqual((code, errors.count(scan.NOT_TEXT)), (1, 1), errors)

    def test_a_leak_in_a_font_is_found_until_the_history_is_free_of_it(self) -> None:
        added = self.commit("a font with a leak", {"guizo/a.woff": font((b"name", f"\0{TOKEN}".encode()))})
        self.commit("the font without it", {"guizo/a.woff": font((b"name", b"\0\1 nothing to hide"))})
        self.assertEqual(self.scan(), (0, ""))
        code, errors = self.scan_commits()
        self.assertEqual((code, errors.count("github-token")), (1, 1), errors)
        self.assertIn(f"{added}:guizo/a.woff:1: github-token: ", errors)

    def test_a_secret_that_a_branch_took_out_again_before_it_was_merged(self) -> None:
        self.git("checkout", "-q", "-b", "side")
        added = self.commit("a leak", {"guizo/b.md": f"{TOKEN}\n".encode()})
        self.commit("no leak", {"guizo/b.md": None})
        self.git("checkout", "-q", "trunk")
        self.git("merge", "-q", "--no-ff", "-m", "a merge that changes nothing", "side")
        code, errors = self.scan_commits()
        self.assertEqual(code, 1)
        self.assertIn(f"{added}:guizo/b.md:1: github-token: ", errors)

    def test_a_secret_that_only_a_merge_brings(self) -> None:
        self.git("checkout", "-q", "-b", "side")
        self.commit("one side", {"guizo/b.md": b"b\n"})
        self.git("checkout", "-q", "trunk")
        self.commit("the other side", {"guizo/c.md": b"c\n"})
        self.git("merge", "-q", "--no-ff", "--no-commit", "side")
        merge = self.commit("a merge with a line of its own", {"guizo/a.md": f"one\n{TOKEN}\n".encode()})
        code, errors = self.scan_commits()
        self.assertEqual(code, 1)
        self.assertIn(f"{merge}:guizo/a.md:2: github-token: ", errors)

    def test_a_merge_of_more_than_two_branches_is_a_finding(self) -> None:
        for name in ("left", "right"):
            self.git("checkout", "-q", "-b", name, self.base)
            self.commit(name, {f"guizo/{name}.md": b"x\n"})
        self.git("checkout", "-q", "trunk")
        self.commit("the third side", {"guizo/c.md": b"c\n"})
        self.git("merge", "-q", "--no-commit", "left", "right")
        merge = self.commit("a merge with a file of its own", {"guizo/d.md": f"{TOKEN}\n".encode()})
        self.assertEqual(self.scan_commits(), (1, f"leak scan of commits: 1 problem(s)\n  {merge}: {scan.MANY_BRANCHES}\n"))

    def test_a_secret_in_a_message_even_of_a_commit_that_changes_no_file_of_the_fork(self) -> None:
        changed = self.commit(f"a title\n\nthe token {TOKEN}", {"outside.md": b"x\n"})
        code, errors = self.scan_commits()
        self.assertEqual(code, 1)
        self.assertIn(f"{changed}:message:3: github-token: ", errors)

    def test_a_history_without_leaks_passes(self) -> None:
        self.commit("a change", {"guizo/a.rs": b"// nothing\n", "outside.png": b"\0"})
        self.assertEqual((self.scan(), self.scan_commits()), ((0, ""), (0, "")))


if __name__ == "__main__":
    unittest.main()
