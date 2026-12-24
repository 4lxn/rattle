# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Tests of the mechanical check of the citations of the project's Markdown pages."""

from __future__ import annotations

import contextlib
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from guizo_tools import citations, cli  # noqa: E402


def numbered(count: int) -> str:
    return "\n".join(f"line {number} of the file" for number in range(1, count + 1))


def tree(files: dict[str, str]) -> citations.Tree:
    return citations.Tree(files, lambda name: files[name].split("\n"))


def check(page: str, files: dict[str, str]) -> citations.Report:
    return citations.check_page("page.md", page, tree(files))


def kinds(report: citations.Report) -> list[str]:
    return [finding.kind for finding in report.findings]


class Lines(unittest.TestCase):
    def test_a_path_of_the_tree_with_its_lines_inside_it_is_no_finding(self) -> None:
        report = check("See `a/b.rt:2-3`.", {"a/b.rt": numbered(5)})
        self.assertEqual(kinds(report), [])
        self.assertEqual((report.pages, report.citations), (1, 1))
        self.assertEqual(report.read_by, {citations.EXACT: 1})

    def test_lines_past_the_end_of_the_file_are_a_defect(self) -> None:
        report = check("See `a/b.rt:4-6`.", {"a/b.rt": numbered(5)})
        self.assertEqual(kinds(report), ["lines-outside"])
        self.assertEqual(report.findings[0].detail, {"file_has": 5})
        self.assertEqual(report.defects(), report.findings)
        self.assertEqual(str(report.findings[0]), "page.md:1: lines-outside: a/b.rt:4-6, file has 5")

    def test_the_last_line_of_the_file_is_inside_it(self) -> None:
        self.assertEqual(kinds(check("`a/b.rt:5`, `a/b.rt:1-5`", {"a/b.rt": numbered(5)})), [])

    def test_line_zero_and_a_range_that_runs_backwards_are_outside(self) -> None:
        self.assertEqual(kinds(check("`a/b.rt:0`, `a/b.rt:4-2`", {"a/b.rt": numbered(5)})),
                         ["lines-outside", "lines-outside"])

    def test_each_piece_of_a_list_of_ranges_is_checked(self) -> None:
        files = {"a/b.rt": numbered(5)}
        self.assertEqual(kinds(check("`a/b.rt:1-2,4`", files)), [])
        self.assertEqual(kinds(check("`a/b.rt:1, 9`", files)), ["lines-outside"])

    def test_a_path_that_names_no_file_is_a_defect(self) -> None:
        report = check("See `a/missing.rt:1`.", {"a/b.rt": numbered(5)})
        self.assertEqual(kinds(report), ["path-not-found"])
        self.assertEqual(report.defects(), report.findings)


class BareLineNumbers(unittest.TestCase):
    def test_a_bare_line_number_is_in_the_file_of_the_citation_before_it(self) -> None:
        report = check("`a/b.rt:1`, then `:5` and `:6`", {"a/b.rt": numbered(5)})
        self.assertEqual(kinds(report), ["lines-outside"])
        self.assertEqual(report.findings[0].cited, ":6")
        self.assertEqual(report.read_by, {citations.EXACT: 1, citations.BEFORE: 2})

    def test_a_bare_line_number_with_no_citation_before_it_on_its_line_is_a_defect(self) -> None:
        report = check("`a/b.rt:1`\nthen `:3`", {"a/b.rt": numbered(5)})
        self.assertEqual(kinds(report), ["no-citation-before"])
        self.assertEqual(report.findings[0].line, 2)

    def test_a_citation_that_names_no_file_leaves_none_for_the_next(self) -> None:
        report = check("`a/b.rt:1`, `a/missing.rt:1`, `:2`", {"a/b.rt": numbered(5)})
        self.assertEqual(kinds(report), ["path-not-found", "no-citation-before"])


class ShortNames(unittest.TestCase):
    def test_a_name_the_page_declares_is_the_file_it_declares(self) -> None:
        files = {"a/b.rt": numbered(5), "x/b.rt": numbered(2)}
        report = check("`b.rt` is `a/b.rt`.\n\nAs `b.rt:4` says.", files)
        self.assertEqual(kinds(report), [])
        self.assertEqual(report.read_by[citations.DECLARATION], 1)

    def test_names_declared_in_a_folder_and_a_folder_declared_by_a_short_name(self) -> None:
        files = {"long/way/b.rt": numbered(5), "long/way/c.rt": numbered(5), "long/way/deep/d.rt": numbered(5)}
        page = "`b.rt` and `c.rt` are in `long/way/`; `W/` stands for `long/way/`.\n`b.rt:5`, `c.rt:5`, `W/deep/d.rt:5`"
        report = check(page, files)
        self.assertEqual(kinds(report), [])
        self.assertEqual(report.read_by, {citations.DECLARATION: 3})

    def test_a_declaration_of_something_outside_the_tree_counts_for_nothing(self) -> None:
        files = {"a/b.rt": numbered(5), "x/b.rt": numbered(5)}
        report = check("`b.rt` is `nowhere/b.rt`.\n`a/b.rt` is the one.\n`b.rt:1`", files)
        self.assertEqual(kinds(report), [])
        self.assertEqual(report.read_by, {citations.PAGE_NAME: 1})
        report = check("`b.rt` is `nowhere/b.rt`.\n`b.rt:1`", files)
        self.assertEqual(kinds(report), ["path-not-found"])
        self.assertEqual(report.findings[0].detail, {})

    def test_the_same_name_on_the_same_line_comes_before_a_path_of_the_tree(self) -> None:
        files = {"LICENSE": numbered(3), "third_party/x/LICENSE": numbered(20)}
        report = check("A copy, `third_party/x/LICENSE:1`, keeps the notice at `LICENSE:9`.", files)
        self.assertEqual(kinds(report), [])
        self.assertEqual(report.read_by[citations.LINE_NAME], 1)

    def test_a_row_about_copies_of_one_text_cites_each_copy(self) -> None:
        files = {"p/NOTICE": numbered(3), "q/NOTICE": numbered(9)}
        report = check("`p/NOTICE:1` and `q/NOTICE:1` say it at `NOTICE:7`.", files)
        self.assertEqual(kinds(report), ["lines-outside"])
        self.assertEqual(report.findings[0].detail, {"file_has": 3, "read_as": "p/NOTICE"})

    def test_a_short_name_in_the_folder_of_a_file_named_on_its_line(self) -> None:
        files = {"r/s/thread.rt": numbered(50), "r/s/launch.rt": numbered(5)}
        report = check("`r/s/thread.rt:48` calls `launch.rt:4`.", files)
        self.assertEqual(kinds(report), [])
        self.assertEqual(report.read_by[citations.LINE_FOLDER], 1)

    def test_a_short_name_is_the_nearest_file_of_that_name_named_above(self) -> None:
        files = {"p/q/g.antt": numbered(5), "t/u/g.antt": numbered(10)}
        report = check("`p/q/g.antt` first.\n\n`t/u/g.antt` then.\n\nSo `g.antt:7`.", files)
        self.assertEqual(kinds(report), [])
        self.assertEqual(report.read_by[citations.PAGE_NAME], 1)

    def test_a_short_name_with_no_file_above_and_two_below_is_ambiguous(self) -> None:
        files = {"p/q/g.antt": numbered(5), "t/u/g.antt": numbered(10)}
        report = check("So `g.antt:1`.\n`p/q/g.antt` and\n`t/u/g.antt`.", files)
        self.assertEqual(kinds(report), ["path-ambiguous"])
        self.assertEqual(report.findings[0].detail, {"could_be": ["p/q/g.antt", "t/u/g.antt"]})

    def test_a_short_name_with_one_file_of_that_name_on_the_page_is_that_file(self) -> None:
        report = check("So `g.antt:1`.\n`t/u/g.antt` says it.", {"t/u/g.antt": numbered(10), "g/g.antt": numbered(1)})
        self.assertEqual(kinds(report), [])
        self.assertEqual(report.read_by[citations.PAGE_NAME], 1)

    def test_a_short_name_in_a_folder_named_anywhere_on_the_page(self) -> None:
        files = {"m/n/x.rt": numbered(5), "m/n/y.rt": numbered(5)}
        report = check("`m/n/x.rt` is here.\n\nAnd `y.rt:2` there.", files)
        self.assertEqual(kinds(report), [])
        self.assertEqual(report.read_by[citations.PAGE_FOLDER], 1)


class Quotes(unittest.TestCase):
    files = {"a/b.rt": "first line\nthe second line says so\nthird line\nthe fourth line says more"}

    def test_a_quote_inside_the_cited_lines_is_found(self) -> None:
        report = check('It says "the second line says so" (`a/b.rt:2`).', self.files)
        self.assertEqual(kinds(report), [])
        self.assertEqual((report.quotes, report.quotes_found), (1, 1))

    def test_a_quote_cut_with_an_ellipsis_is_found_piece_by_piece(self) -> None:
        report = check('It says "the second line ... says so" (`a/b.rt:2-3`).', self.files)
        self.assertEqual(report.quotes_found, 1)

    def test_a_quote_elsewhere_in_the_cited_file_is_a_candidate(self) -> None:
        report = check('It says "the fourth line says more" (`a/b.rt:2`).', self.files)
        self.assertEqual(kinds(report), ["quote-elsewhere-in-file"])
        self.assertEqual(report.findings[0].detail, {"in": ["a/b.rt"]})
        self.assertEqual((report.defects(), report.candidates()), ([], report.findings))

    def test_a_quote_in_no_cited_file_is_a_candidate(self) -> None:
        report = check('It says "nothing of this kind at all" (`a/b.rt:2`).', self.files)
        self.assertEqual(kinds(report), ["quote-not-in-cited-files"])
        self.assertEqual(report.defects(), [])

    def test_a_quote_with_no_citation_on_its_line_is_only_counted(self) -> None:
        report = check('It says "the second line says so", somewhere.', self.files)
        self.assertEqual(kinds(report), [])
        self.assertEqual((report.quotes, report.quotes_without_citation), (1, 1))

    def test_a_short_quote_is_not_a_quote(self) -> None:
        self.assertEqual(check('A "short one" (`a/b.rt:2`).', self.files).quotes, 0)


def git(root: Path, *arguments: str, given: str | None = None) -> str:
    done = subprocess.run(["git", "-C", str(root), *arguments], input=given, capture_output=True, text=True, check=True)
    return done.stdout.strip()


class TreeOfACheckout(unittest.TestCase):
    def setUp(self) -> None:
        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name)
        git(self.root, "init", "-q")
        (self.root / "docs").mkdir()
        (self.root / "docs" / "real.md").write_text("one\ntwo\nthree\n", encoding="utf-8")
        git(self.root, "add", "docs/real.md")
        kept = git(self.root, "hash-object", "-w", "--stdin", given="only\nin the tree\n")
        git(self.root, "update-index", "--add", "--cacheinfo", f"100644,{kept},sparse/kept.rt")
        link = git(self.root, "hash-object", "-w", "--stdin", given="../docs/real.md")
        git(self.root, "update-index", "--add", "--cacheinfo", f"120000,{link},links/to-real.md")

    def tearDown(self) -> None:
        self.folder.cleanup()

    def entries(self) -> str:
        return subprocess.run(["git", "-C", str(self.root), "ls-files", "-s", "-z"], capture_output=True,
                              check=True).stdout.decode("utf-8")

    def test_a_file_missing_from_the_checkout_is_read_from_the_tree(self) -> None:
        self.assertEqual(citations.tree_of(self.root, self.entries()).lines("sparse/kept.rt"), ["only", "in the tree"])

    def test_a_link_is_followed_to_its_target(self) -> None:
        found = citations.tree_of(self.root, self.entries())
        self.assertEqual(found.lines("links/to-real.md"), ["one", "two", "three"])
        self.assertIn("docs", found.folders)

    def test_a_name_outside_the_tree_has_no_lines(self) -> None:
        self.assertIsNone(citations.tree_of(self.root, self.entries()).lines("docs/none.md"))

    def test_the_command_fails_on_a_defect_and_passes_without_one(self) -> None:
        page = self.root / "notes" / "page.md"
        page.parent.mkdir()
        page.write_text("See `docs/real.md:9` and `links/to-real.md:3`.\n", encoding="utf-8")
        git(self.root, "add", "notes/page.md")
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(["--root", str(self.root), "citation-check", "--under", "notes"])
        self.assertEqual(code, 1)
        self.assertIn("notes/page.md:1: lines-outside: docs/real.md:9, file has 3", err.getvalue())
        self.assertIn("1 page(s), 2 citation(s)", out.getvalue())

        page.write_text("See `docs/real.md:3` and `links/to-real.md:3`.\n", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(cli.main(["--root", str(self.root), "citation-check", "--under", "notes"]), 0)

    def commit(self) -> str:
        git(self.root, "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "-m", "one")
        return git(self.root, "rev-parse", "HEAD")

    def test_a_page_with_a_baseline_is_read_at_that_commit(self) -> None:
        then = self.commit()
        (self.root / "docs" / "real.md").write_text("zero\n", encoding="utf-8")
        (self.root / "docs" / "new.md").write_text("new\nfile\n", encoding="utf-8")
        page = self.root / "notes" / "page.md"
        page.parent.mkdir()
        said = "See `docs/real.md:3`, `links/to-real.md:2` and `docs/new.md:2`.\n"
        page.write_text(f"- Baseline commit: `{then}` (a fork)\n\n{said}", encoding="utf-8")
        git(self.root, "add", "docs/real.md", "docs/new.md", "notes/page.md")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(cli.main(["--root", str(self.root), "citation-check", "--under", "notes"]), 0)

        page.write_text(said, encoding="utf-8")
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            self.assertEqual(cli.main(["--root", str(self.root), "citation-check", "--under", "notes"]), 1)
        self.assertIn("notes/page.md:1: lines-outside: docs/real.md:3, file has 1", err.getvalue())
        self.assertNotIn("docs/new.md", err.getvalue())

    def test_the_lines_of_a_baseline_are_its_own_and_not_those_of_the_checkout(self) -> None:
        then = self.commit()
        (self.root / "docs" / "real.md").write_text("zero\none\n", encoding="utf-8")
        git(self.root, "add", "docs/real.md")
        found = citations.tree_at(self.root, then, self.entries())
        self.assertEqual(found.lines("docs/real.md"), ["one", "two", "three"])
        self.assertEqual(citations.tree_of(self.root, self.entries()).lines("docs/real.md"), ["zero", "one"])

    def test_a_baseline_that_the_clone_does_not_have_is_a_finding(self) -> None:
        page = self.root / "notes" / "page.md"
        page.parent.mkdir()
        page.write_text(f"- Baseline commit: `{'1' * 40}`\n", encoding="utf-8")
        git(self.root, "add", "notes/page.md")
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            self.assertEqual(cli.main(["--root", str(self.root), "citation-check", "--under", "notes"]), 1)
        self.assertIn(f"notes/page.md: its baseline commit {'1' * 40} is not in this clone", err.getvalue())


if __name__ == "__main__":
    unittest.main()
