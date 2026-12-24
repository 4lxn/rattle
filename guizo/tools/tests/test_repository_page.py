# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Tests of the page that the forge shows for the repository, .github/README.md, and of its pictures.

The page is written by hand, and what it says is said elsewhere first. Each test compares a part of it with
the file that the part comes from, so that a page that fell behind is noticed. The links to the pages of the
site are tested in test_site.py, where the site is built.
"""

from __future__ import annotations

import io
import json
import re
import sys
import tempfile
import tomllib
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FOLDER = ROOT / ".github"
PAGE = FOLDER / "README.md"
sys.path.insert(0, str(ROOT / "guizo/site"))

import banner  # noqa: E402
import build  # noqa: E402


def printed(page: str | None = None) -> dict[str, bytes]:
    """The pictures that the program prints today, by name. `page` is put in their folder first, for the program to read."""
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        if page is not None:
            (folder / "README.md").write_text(page, encoding="utf-8")
        with redirect_stdout(io.StringIO()):
            banner.main(folder)
        return {it.name: it.read_bytes() for it in folder.glob("*.svg")}


class Pictures(unittest.TestCase):
    def test_they_are_what_the_program_prints(self) -> None:
        kept = {it.name: it.read_bytes() for it in FOLDER.glob("*.svg")}
        fresh = printed()
        self.assertEqual(sorted(kept), sorted(fresh))
        old = [name for name in sorted(kept) if kept[name] != fresh[name]]
        self.assertEqual(old, [], "print them again: python3 guizo/site/banner.py .github")

    def test_the_page_shows_each_one_in_the_light_and_in_the_dark(self) -> None:
        page = PAGE.read_text(encoding="utf-8")
        shown = re.findall(r'<source media="\(prefers-color-scheme: dark\)" srcset="([\w-]+)\.svg">\s*<img src="([\w-]+)\.svg"[^>]* alt="[^"]+"', page)
        self.assertEqual([dark for dark, _ in shown], [f"{light}-dark" for _, light in shown])
        self.assertEqual(sorted(f"{name}.svg" for pair in shown for name in pair), sorted(it.name for it in FOLDER.glob("*.svg")))

    def test_a_page_with_another_number_stops_the_program(self) -> None:
        with self.assertRaisesRegex(SystemExit, "says 3 faults corrected, and faults.toml has"):
            printed("Guizo does: 3 faults corrected so far.")


class Words(unittest.TestCase):
    """What the page says, against where it is said first."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.page = PAGE.read_text(encoding="utf-8")
        _, cls.said = build.released()
        offered = tomllib.loads((ROOT / "guizo/toolchain/released.toml").read_text(encoding="utf-8"))
        cls.record = json.loads((ROOT / "guizo/measurements" / offered["record"]).read_text(encoding="utf-8"))

    def blocks(self, language: str) -> list[str]:
        return re.findall(rf"^```{language}\n(.*?)\n```$", self.page, re.S | re.M)

    def test_the_number_of_faults(self) -> None:
        faults = tomllib.loads((ROOT / "guizo/site/faults.toml").read_text(encoding="utf-8"))["fault"]
        self.assertEqual(re.findall(r"(\d+) faults corrected", self.page), [str(len(faults))])

    def test_the_commands_are_those_of_the_page_of_the_toolchain(self) -> None:
        self.assertEqual(self.blocks("sh"), [f"{build.told('Install')}\n{build.told('Use')}", build.told("See a proof fail"), build.told("Write your own")])

    def test_the_promise_is_that_of_the_example(self) -> None:
        source = (ROOT / "guizo/examples/installments/src/main.rt").read_text(encoding="utf-8")
        [promise] = self.blocks("rust")
        self.assertIn(f"\n{promise}\n{{\n", source)

    def test_the_refusal_is_the_one_that_was_recorded(self) -> None:
        [shown] = self.blocks("text")
        error, dots, goal = shown.splitlines()
        self.assertEqual((error, dots), (self.record["refused"]["error"], "..."))
        self.assertTrue(goal.endswith(" ..."), goal)
        self.assertTrue(self.record["refused"]["goal"].startswith(goal.strip().removesuffix(" ...")), goal)

    def test_the_numbers_of_the_package(self) -> None:
        self.assertIn(f"{self.said['archive_mb']} MB to download, {self.said['installed_gb']} GB on disk", self.page)
        systems = build.in_words(len(self.record["tried"]))
        self.assertIn(f"took {self.said['prove_seconds']} seconds on {systems} systems", self.page)
        self.assertIn(f"names what is not proved yet, in {self.said['check_seconds']} seconds", self.page)

    def test_the_numbers_of_the_tests(self) -> None:
        evidence = {it["id"]: it for it in tomllib.loads((ROOT / "guizo/site/evidence.toml").read_text(encoding="utf-8"))["evidence"]}
        said = re.search(
            r"\*\*None failed\.\*\* The compiler that you download passed all ([\d,]+) of Rattle's own tests, in \[a public run\]\([^)]*\)\. The checker has ([\d,]+) more, and passed them too\.",
            self.page,
        )
        self.assertIsNotNone(said)
        [name] = evidence["original-tests"]["records"]
        tests = json.loads((ROOT / "guizo/measurements" / name).read_text(encoding="utf-8"))
        self.assertEqual(tests["totals"]["tests"], {"PASSED": int(said[1].replace(",", ""))})
        self.assertEqual([tests["totals"][it] for it in ("parts_not_whole", "targets_not_built", "targets_left_out")], [[], 0, 0])
        # The run has to be of the compiler that the site offers, and not of an earlier one.
        asked = {it["facts"]["compiler_sha256"] for it in tests["parts"]}
        self.assertEqual(asked, {self.record["build_info"]["compiler_sha256"]})
        self.assertTrue(any(f"On the fork {said[2]} passed and none failed" in it["text"] for it in evidence.values()))

    def test_how_far_the_checker_can_be_trusted(self) -> None:
        for said, path, source in (
            (r"can still be fooled\]\([^)]*\) in (\w+) known ways", "guizo/site/pages/home.html", r"and (\w+) of them are open here too"),
            (r"By Rattle's own record, (\w+) of the faults let a false statement pass", "guizo/docs/STATUS.md", r"By upstream's record, (\w+) of the \w+ let a false statement be accepted"),
        ):
            with self.subTest(path):
                self.assertEqual(re.findall(said, self.page), re.findall(source, (ROOT / path).read_text(encoding="utf-8")))
                self.assertEqual(len(re.findall(said, self.page)), 1)


if __name__ == "__main__":
    unittest.main()
