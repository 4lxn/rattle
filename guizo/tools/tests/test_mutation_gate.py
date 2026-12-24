# Copyright 2026 xWuWux
# SPDX-License-Identifier: Apache-2.0

import contextlib
import dataclasses
import io
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from guizo_tools import cli, mutation_gate  # noqa: E402

SAMPLE = """#!/usr/bin/env bash
set -euo pipefail
check_ok() {
  echo "expected-shell-failure" >&2
  return 1
}
if [ "${MODE:-ok}" = "bad" ]; then
  check_ok
fi
"""
SELFTEST = """#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
out=$(MODE=bad bash "$here/sample.sh" 2>&1) && {
  echo "error: sample-check accepted bad input" >&2
  exit 1
}
case $out in
  *expected-shell-failure*) ;;
  *) echo "error: wrong failure text" >&2; exit 1 ;;
esac
echo "selftest: ok"
"""
DIAG = """#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
if grep -q 'return 0' "$here/sample.sh"; then
  echo "diag-obligation-broken" >&2
  exit 1
fi
exit 0
"""
CALC = """def is_valid(x: int) -> bool:
    return x > 0
"""
TEST_CALC = """import unittest
from guizo_tools import calc

class CalcTest(unittest.TestCase):
    def test_zero_rejected(self):
        self.assertFalse(calc.is_valid(0), "zero-must-fail")

    def test_one_accepted(self):
        self.assertTrue(calc.is_valid(1))
"""
FILES = {
    "README.md": "A file that no row uses.\n",
    "guizo/ci/sample.sh": SAMPLE,
    "guizo/ci/sample-selftest.sh": SELFTEST,
    "guizo/ci/sample-diag.sh": DIAG,
    "guizo/tools/guizo_tools/__init__.py": "",
    "guizo/tools/guizo_tools/calc.py": CALC,
    "guizo/tools/tests/__init__.py": "",
    "guizo/tools/tests/test_calc.py": TEST_CALC,
}
SHELL = mutation_gate.Row(2, "sh1", "shell", "guizo/ci/sample.sh", "return 1", "return 0",
                          "guizo/ci/sample-selftest.sh", "sample-check accepted bad input", "Accept bad input")
DIAG_ROW = dataclasses.replace(SHELL, row_id="dg1", kind="diag", target="guizo/ci/sample-diag.sh",
                               expect="diag-obligation-broken")
UNIT = mutation_gate.Row(2, "py1", "unit", "guizo/tools/guizo_tools/calc.py", "return x > 0", "return x >= 0",
                         "tests.test_calc.CalcTest.test_zero_rejected", "zero-must-fail", "Accept zero")
HEADER = "\t".join(mutation_gate.REQUIRED_COLUMNS)


def line(row: mutation_gate.Row) -> str:
    return "\t".join((row.row_id, row.kind, row.file, row.before, row.after, row.target, row.expect, row.description))


def tree(root: Path) -> dict[str, bytes]:
    return {path.relative_to(root).as_posix(): path.read_bytes() for path in root.rglob("*") if path.is_file()}


class Repository(unittest.TestCase):
    """A small repository in a folder of its own, with one check of each kind."""

    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.root = self.folder / "repo"
        for name, text in FILES.items():
            self.write(name, text)
        (self.root / "guizo/ci/sample-diag.sh").chmod(0o755)

    def write(self, name: str, text: str) -> None:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")

    def table(self, *lines: str) -> Path:
        path = self.folder / "table.tsv"
        path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        return path

    def command(self, *args: str) -> tuple[int, str]:
        said = io.StringIO()
        with contextlib.redirect_stdout(said), contextlib.redirect_stderr(said):
            status = cli.main(["--root", str(self.root), "mutation-gate", *args])
        return status, said.getvalue()


class Tables(Repository):
    def refusal(self, *lines: str) -> str:
        with self.assertRaises(ValueError) as caught:
            mutation_gate.parse_table(self.table(*lines))
        return str(caught.exception)

    def found(self, **changes: str) -> list[str]:
        return mutation_gate.validate_rows(self.root, [dataclasses.replace(SHELL, **changes)])

    def test_a_table_is_read_and_its_comments_are_not_rows(self) -> None:
        self.assertEqual(mutation_gate.parse_table(self.table(HEADER, line(SHELL), "", "# a comment")), [SHELL])

    def test_the_number_of_a_line_counts_comments_and_blank_lines(self) -> None:
        bad = dataclasses.replace(SHELL, row_id="bad1", kind="other")
        self.assertEqual(self.refusal("# one", "# two", "", HEADER, line(bad)), "line 5 (bad1): unknown kind 'other'")

    def test_a_table_without_rows_or_with_another_header_is_refused(self) -> None:
        self.assertIn("mutation table is empty: ", self.refusal("# only a comment"))
        self.assertIn("mutation table has a header but no rows: ", self.refusal(HEADER))
        self.assertIn("line 1: invalid TSV header ", self.refusal(line(SHELL)))

    def test_a_row_that_says_too_little_or_nothing_new_is_refused(self) -> None:
        empty = dataclasses.replace(SHELL, expect="")
        self.assertEqual(self.refusal(HEADER, line(empty)), "line 2 (sh1): empty field(s): ['expect']")
        same = dataclasses.replace(SHELL, after=SHELL.before)
        self.assertEqual(self.refusal(HEADER, line(same)), "line 2 (sh1): before and after are identical")
        self.assertEqual(self.refusal(HEADER, line(SHELL), line(SHELL)), "line 3: duplicate id 'sh1'")
        self.assertEqual(self.refusal(HEADER, line(SHELL) + "\tmore"), "line 2: extra tab-separated columns")

    def test_the_fragment_must_occur_exactly_once(self) -> None:
        self.assertEqual(self.found(before="return 7"),
                         ["line 2 (sh1): 'before' occurs 0 time(s) in guizo/ci/sample.sh (expected 1)"])
        self.write("guizo/ci/sample.sh", "aaa\n")
        self.assertEqual(self.found(before="aa"),
                         ["line 2 (sh1): 'before' occurs 2 time(s) in guizo/ci/sample.sh (expected 1)"])

    def test_a_file_or_a_target_that_is_not_there_is_refused(self) -> None:
        self.assertEqual(self.found(file="guizo/ci/missing.sh"),
                         ["line 2 (sh1): missing source file: guizo/ci/missing.sh"])
        self.assertEqual(self.found(target="guizo/ci/missing-selftest.sh"),
                         ["line 2 (sh1): missing target file: guizo/ci/missing-selftest.sh"])

    def test_a_path_that_leaves_the_repository_is_refused(self) -> None:
        self.assertEqual(self.found(file="/etc/passwd"),
                         ["line 2 (sh1): file must be a relative path inside the repository: '/etc/passwd'"])
        self.assertEqual(self.found(file="guizo/../../outside.sh"),
                         ["line 2 (sh1): file must not contain '..': 'guizo/../../outside.sh'"])
        self.assertEqual(self.found(target="../outside.sh"),
                         ["line 2 (sh1): target must not contain '..': '../outside.sh'"])

    def test_only_what_the_rows_use_is_copied(self) -> None:
        self.assertEqual(mutation_gate.needed([SHELL, UNIT]), ["guizo"])
        self.assertEqual(mutation_gate.needed([SHELL, dataclasses.replace(SHELL, file="README.md")]),
                         ["README.md", "guizo"])
        self.write("guizo/tools/__pycache__/calc.pyc", "left out")
        mutation_gate.copy_needed(self.root, self.folder / "copy", [SHELL])
        self.assertEqual(sorted(tree(self.folder / "copy")), sorted(name for name in FILES if name != "README.md"))

    def test_the_command_only_reads_with_check(self) -> None:
        good = self.table(HEADER, line(SHELL))
        self.assertEqual(self.command("--check", str(good)), (0, "mutation tables: ok\n"))
        stale = self.table(HEADER, line(dataclasses.replace(SHELL, before="return 7")))
        status, said = self.command(str(stale))
        self.assertEqual(status, 1)
        self.assertIn("table.tsv: line 2 (sh1): 'before' occurs 0 time(s)", said)


@unittest.skipUnless(os.name == "posix", "the gate runs shell scripts and ends a whole group of processes")
class Verdicts(Repository):
    def verdict(self, row: mutation_gate.Row, timeout_s: int = 30) -> tuple[str, str]:
        self.assertEqual(mutation_gate.validate_rows(self.root, [row]), [])
        [(_row, verdict, detail)] = mutation_gate.run_rows(self.root, [row], timeout_s)
        return verdict, detail

    def test_a_change_that_each_kind_of_check_notices(self) -> None:
        """The second row needs the file as it was, so it also shows that the first change was taken back."""
        before = tree(self.root)
        results = mutation_gate.run_rows(self.root, [SHELL, DIAG_ROW, UNIT], 30)
        self.assertEqual([(row.row_id, verdict, detail) for row, verdict, detail in results],
                         [(name, "killed", "matched failure") for name in ("sh1", "dg1", "py1")])
        self.assertEqual(mutation_gate.problems(results), [])
        self.assertEqual(tree(self.root), before)

    def test_rows_that_run_at_once_have_a_copy_each(self) -> None:
        """Each check first waits for the other, so the two end only when they run at the same time."""
        rows = []
        for name, other in (("a", "b"), ("b", "a")):
            target = f"guizo/ci/{name}-selftest.sh"
            self.write(target, f"pwd > '{self.folder}/{name}'\n"
                               f"until [ -s '{self.folder}/{other}' ]; do sleep 0.05; done\n" + SELFTEST)
            rows.append(dataclasses.replace(SHELL, row_id=name, target=target))
        results = mutation_gate.run_rows(self.root, rows, 20, jobs=2)
        self.assertEqual([(row.row_id, verdict) for row, verdict, _detail in results],
                         [("a", "killed"), ("b", "killed")])
        self.assertNotEqual((self.folder / "a").read_text(), (self.folder / "b").read_text())

    def test_a_change_that_a_check_does_not_notice(self) -> None:
        self.write("guizo/ci/sample-selftest.sh", "exit 0\n")
        self.assertEqual(self.verdict(SHELL), ("survived", "check still passed"))
        one = dataclasses.replace(UNIT, after="return x > -1", target="tests.test_calc.CalcTest.test_one_accepted")
        self.assertEqual(self.verdict(one), ("survived", "unit test still passed"))

    def test_a_check_that_ends_with_another_status(self) -> None:
        self.write("guizo/ci/sample-selftest.sh",
                   'MODE=bad bash "$(dirname "$0")/sample.sh" && { echo "sample-check accepted bad input"; exit 2; }\n'
                   "exit 0\n")
        self.assertEqual(self.verdict(SHELL), ("error", "unexpected exit status 2 (expected 1)"))

    def test_a_check_that_fails_for_another_reason(self) -> None:
        for row in (SHELL, DIAG_ROW, UNIT):
            with self.subTest(kind=row.kind):
                self.assertEqual(self.verdict(dataclasses.replace(row, expect="not-present-text")),
                                 ("error", "missing expected text: not-present-text"))

    def test_an_error_in_a_unit_test_is_not_a_failure(self) -> None:
        self.assertEqual(self.verdict(dataclasses.replace(UNIT, after='raise RuntimeError("zero-must-fail")')),
                         ("error", "unit runner did not report FAILED (failures=N) (rc=1)"))

    def test_a_target_of_unit_names_one_test(self) -> None:
        for target, reason in (("tests.test_calc.CalcTest", "must select exactly 1 test"),
                               ("tests.test_calc.CalcTest.test_zero", "failed to resolve")):
            with self.subTest(target=target):
                self.assertEqual(mutation_gate.validate_rows(self.root, [dataclasses.replace(UNIT, target=target)]),
                                 [f"line 2 (py1): unit target {reason}: {target}"])

    def test_a_test_that_is_skipped_checks_nothing(self) -> None:
        self.write("guizo/tools/tests/test_calc.py",
                   TEST_CALC.replace("    def test_zero", '    @unittest.skip("later")\n    def test_zero'))
        self.assertEqual(self.verdict(UNIT), ("error", "baseline skipped"))

    def test_a_text_that_speaks_of_a_skip_is_not_a_skip(self) -> None:
        text = TEST_CALC.replace('"zero-must-fail"', '"zero-must-fail with skipped=0"')
        self.write("guizo/tools/tests/test_calc.py", text.replace(
            "test_zero_rejected(self):\n", 'test_zero_rejected(self):\n        """A text with skipped=0."""\n'))
        self.assertEqual(self.verdict(UNIT), ("killed", "matched failure"))

    def test_a_test_may_fail_in_more_than_one_part(self) -> None:
        self.write("guizo/tools/tests/test_calc.py", TEST_CALC.replace(
            '        self.assertFalse(calc.is_valid(0), "zero-must-fail")\n',
            "        for x in (0, -1):\n"
            "            with self.subTest(x=x):\n"
            '                self.assertFalse(calc.is_valid(x), "zero-must-fail")\n'))
        self.assertEqual(self.verdict(dataclasses.replace(UNIT, after="return x >= -1")),
                         ("killed", "matched failure"))

    def test_a_check_that_always_fails_shows_nothing(self) -> None:
        self.write("guizo/ci/sample-selftest.sh", 'echo "error: sample-check accepted bad input"\nexit 1\n')
        self.assertEqual(self.verdict(SHELL), ("error", "baseline failed (rc=1)"))

    def test_a_target_of_diag_must_be_executable(self) -> None:
        (self.root / DIAG_ROW.target).chmod(0o644)
        self.assertEqual(mutation_gate.validate_rows(self.root, [DIAG_ROW]),
                         [f"line 2 (dg1): diag target is not executable: {DIAG_ROW.target}"])

    def test_a_path_through_a_link_is_refused(self) -> None:
        (self.root / "guizo/ci/link.sh").symlink_to("sample.sh")
        (self.root / "guizo/linked").symlink_to("ci", target_is_directory=True)
        for name in ("guizo/ci/link.sh", "guizo/linked/sample.sh"):
            with self.subTest(name=name):
                self.assertEqual(mutation_gate.validate_rows(self.root, [dataclasses.replace(SHELL, file=name)]),
                                 [f"line 2 (sh1): file traverses symlink: '{name}'"])

    def test_a_check_that_takes_too_long_ends_with_all_it_started(self) -> None:
        marker = self.folder / "alive"
        self.write("guizo/ci/sample-selftest.sh", f"( sleep 2; echo alive > '{marker}' ) &\nsleep 10\n")
        begin = time.monotonic()
        self.assertEqual(self.verdict(SHELL, timeout_s=1), ("error", "baseline timeout"))
        time.sleep(max(0.0, 2.5 - (time.monotonic() - begin)))
        self.assertFalse(marker.exists())

    def test_a_file_that_cannot_be_put_back_ends_the_run(self) -> None:
        self.write("guizo/ci/parts/value.txt", "FLAG=ok\n")
        self.write("guizo/ci/parts-selftest.sh",
                   'here=$(cd "$(dirname "$0")" && pwd)\n'
                   'grep -q FLAG=ok "$here/parts/value.txt" && exit 0\n'
                   'rm -r "${here:?}/parts"\n'
                   'echo "the flag is wrong"\n'
                   "exit 1\n")
        row = dataclasses.replace(SHELL, file="guizo/ci/parts/value.txt", before="FLAG=ok", after="FLAG=bad",
                                  target="guizo/ci/parts-selftest.sh", expect="the flag is wrong")
        for jobs in (1, 2):
            with self.subTest(jobs=jobs), \
                    self.assertRaisesRegex(OSError, "^sh1: the copy could not be changed or put back: "):
                mutation_gate.run_rows(self.root, [row, UNIT], 30, jobs)
        status, said = self.command(str(self.table(HEADER, line(row))))
        self.assertEqual(status, 1)
        self.assertIn("sh1: the copy could not be changed or put back: ", said)

    def test_the_command_reports_every_verdict(self) -> None:
        report = self.folder / "report.md"
        report.write_text("What was there.\n", encoding="utf-8")
        status, said = self.command("--markdown", str(report), str(self.table(HEADER, line(SHELL), line(UNIT))))
        self.assertEqual((status, said), (0, "mutation gate: ok\n  2 mutation(s), each noticed\n"))
        self.write("guizo/ci/sample-selftest.sh", "exit 0\n")
        status, said = self.command("--markdown", str(report), str(self.table(HEADER, line(SHELL), line(UNIT))))
        self.assertEqual((status, said), (1, "mutation gate: 1 problem(s)\n"
                                             "  sh1: survived: check still passed (Accept bad input)\n"))
        text = report.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("What was there.\n### Targeted mutations\n"))
        self.assertIn("Killed: **2**, survived: **0**, errors: **0**.\n", text)
        self.assertIn("| **survived** | check still passed |\n", text)
        self.assertTrue(text.endswith("Killed: **1**, survived: **1**, errors: **0**.\n"))


if __name__ == "__main__":
    unittest.main()
