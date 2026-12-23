# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Tests of the check that a checkout holds the files that git recorded."""

from __future__ import annotations

import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))

from guizo_tools import checkout, cli  # noqa: E402

TEXT = b"one\ntwo\n"


def entry(mode: str, data: bytes, path: str) -> bytes:
    return f"{mode} {checkout.blob_id(data)} 0\t{path}\0".encode()


class Files(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def said(self, mode: str = "100644", data: bytes = TEXT) -> list[str]:
        return checkout.problems(self.root, entry(mode, data, "file ℕ.txt"))

    def test_the_id_is_the_one_that_git_gives(self) -> None:
        self.assertEqual(checkout.blob_id(b""), "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")
        self.assertEqual(checkout.blob_id(b"hello\n"), "ce013625030ba8dba906f756967f9e9ca394464a")

    def test_a_file_as_it_was_recorded(self) -> None:
        (self.root / "file ℕ.txt").write_bytes(TEXT)
        self.assertEqual(self.said(), [])
        self.assertEqual(self.said(mode="100755"), [])

    def test_a_file_that_was_left_out(self) -> None:
        self.assertEqual(self.said(), ["file ℕ.txt: it is not there"])

    def test_lines_that_end_in_another_way(self) -> None:
        (self.root / "file ℕ.txt").write_bytes(TEXT.replace(b"\n", b"\r\n"))
        self.assertEqual(self.said(), ["file ℕ.txt: its lines end in another way"])

    def test_other_bytes(self) -> None:
        (self.root / "file ℕ.txt").write_bytes(b"one\n")
        self.assertEqual(self.said(), ["file ℕ.txt: it has other bytes"])

    def test_a_link_that_came_as_a_file(self) -> None:
        # What git writes where it may not make a link: a file with the target in it.
        (self.root / "file ℕ.txt").write_bytes(b"../other")
        self.assertEqual(self.said("120000", b"../other"), ["file ℕ.txt: it was recorded as a symbolic link, and is none"])

    def test_a_folder_in_the_place_of_a_file(self) -> None:
        (self.root / "file ℕ.txt").mkdir()
        self.assertEqual(self.said(), ["file ℕ.txt: it was recorded as a file, and is none"])

    def test_links(self) -> None:
        link = self.root / "file ℕ.txt"
        try:
            link.symlink_to(os.path.join("..", "other"))
        except OSError as error:
            self.skipTest(f"this system does not let this user make a link: {error}")
        self.assertEqual(self.said("120000", b"../other"), [])
        self.assertEqual(self.said("120000", b"../another"), ["file ℕ.txt: it has other bytes"])
        self.assertEqual(self.said(), ["file ℕ.txt: it was recorded as a file, and is none"])

    def test_nothing_listed_is_a_failure(self) -> None:
        self.assertEqual(checkout.problems(self.root, b""), ["no file was listed, so nothing was checked"])
        folder = entry("160000", b"", "another")
        self.assertEqual(checkout.problems(self.root, folder), ["no file was listed, so nothing was checked"])


class Command(unittest.TestCase):
    def test_a_repository_with_a_file_that_changed(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            git = lambda *words: subprocess.run(["git", "-C", name, "-c", "core.autocrlf=false", *words], check=True, capture_output=True)  # noqa: E731
            git("init", "--quiet")
            file = Path(name) / "file.txt"
            file.write_bytes(TEXT)
            git("add", "file.txt")
            said, wrong = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(said), contextlib.redirect_stderr(wrong):
                self.assertEqual(cli.main(["--root", name, "checkout-check"]), 0)
                file.write_bytes(TEXT.replace(b"\n", b"\r\n"))
                self.assertEqual(cli.main(["--root", name, "checkout-check"]), 1)
            self.assertIn("1 file(s) read", said.getvalue())
            self.assertIn("file.txt: its lines end in another way", wrong.getvalue())


if __name__ == "__main__":
    unittest.main()
