# Copyright 2026 xWuWux
# SPDX-License-Identifier: Apache-2.0

"""The gate of targeted mutations: a change that a check must notice, and a run that shows it does.

Each row of a table names one replacement in one file and the one check that must fail because of it. The
gate refuses a path that leaves the repository or goes through a link, and a fragment that does not occur
exactly once. It copies the folders that the rows use, runs the check on the copy as it is, which must
pass, makes the replacement, runs the check again, which must fail as the row says, and puts the file back.

The table-driven pattern follows an unlicensed script by the same contributor; this implementation is
written from scratch under Apache-2.0 and shares conventions with guizo/ci/antt-broken.sh.

A table has these columns, separated by tabs, after a header row. Blank lines and lines that begin with
`#` are ignored, and a value has one line:

    id  kind  file  before  after  target  expect  description

The kinds of check:

    shell  `bash TARGET`. It must exit 0 before the replacement, and after it exit 1 and print EXPECT.
    unit   `python3 -W error -m unittest -v TARGET` in guizo/tools, with exactly one test and no skip. After
           the replacement the test must fail an assertion, not end in an error, and print EXPECT.
    diag   The executable TARGET, with the same rule as `shell`.
"""

from __future__ import annotations

import csv
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from queue import SimpleQueue

REQUIRED_COLUMNS = ("id", "kind", "file", "before", "after", "target", "expect", "description")
VALID_KINDS = frozenset({"shell", "unit", "diag"})
SKIP_DIRS = frozenset({".git", "__pycache__", ".pytest_cache", ".mypy_cache"})
RAN_RE = re.compile(r"^Ran (\d+) tests? in ", re.MULTILINE)
FAIL_RE = re.compile(r"^FAILED \(failures=[1-9][0-9]*\)$", re.MULTILINE)
UNIT_SKIP_RE = re.compile(r"^(?:OK|FAILED) \(.*skipped=", re.MULTILINE)
TAP_SKIP_RE = re.compile(r"^ok\s+\d+\s+.*#\s*skip\b", re.IGNORECASE | re.MULTILINE)


@dataclass(frozen=True)
class Row:
    line_no: int
    row_id: str
    kind: str
    file: str
    before: str
    after: str
    target: str
    expect: str
    description: str


def count_overlapping(text: str, needle: str) -> int:
    if not needle:
        return 0
    return sum(1 for _ in re.finditer(f"(?=({re.escape(needle)}))", text))


def resolve_contained_path(root: Path, rel: str, label: str) -> tuple[Path | None, str | None]:
    pure = PurePosixPath(rel)
    if not rel or pure.is_absolute() or os.path.isabs(rel):
        return None, f"{label} must be a relative path inside the repository: {rel!r}"
    if ".." in pure.parts:
        return None, f"{label} must not contain '..': {rel!r}"
    candidate = root / Path(*pure.parts)
    root_resolved = root.resolve()
    # Reject symlinks anywhere along the relative path so edits never escape the root.
    current = root
    for part in pure.parts:
        current = current / part
        if current.is_symlink():
            return None, f"{label} traverses symlink: {rel!r}"
    try:
        resolved = candidate.resolve()
        resolved.relative_to(root_resolved)
    except ValueError:
        return None, f"{label} escapes repository root: {rel!r}"
    return candidate, None


def parse_table(path: Path) -> list[Row]:
    if not path.is_file():
        raise ValueError(f"mutation table not found: {path}")
    numbered: list[tuple[int, str]] = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if line.strip() and not line.lstrip().startswith("#"):
            numbered.append((line_no, line))
    if not numbered:
        raise ValueError(f"mutation table is empty: {path}")

    header_line, header_text = numbered[0]
    header = next(csv.reader([header_text], delimiter="\t", quoting=csv.QUOTE_NONE))
    if tuple(header) != REQUIRED_COLUMNS:
        raise ValueError(
            f"line {header_line}: invalid TSV header {header!r}; expected {list(REQUIRED_COLUMNS)!r}"
        )

    rows: list[Row] = []
    seen_ids: set[str] = set()
    for line_no, line_text in numbered[1:]:
        fields = next(csv.reader([line_text], delimiter="\t", quoting=csv.QUOTE_NONE))
        if len(fields) > len(REQUIRED_COLUMNS):
            raise ValueError(f"line {line_no}: extra tab-separated columns")
        if len(fields) < len(REQUIRED_COLUMNS):
            fields = fields + [""] * (len(REQUIRED_COLUMNS) - len(fields))
        values = dict(zip(REQUIRED_COLUMNS, fields))
        missing = [col for col, val in values.items() if not val]
        if missing:
            raise ValueError(
                f"line {line_no} ({values['id'] or 'unnamed'}): empty field(s): {missing}"
            )
        if values["kind"] not in VALID_KINDS:
            raise ValueError(f"line {line_no} ({values['id']}): unknown kind {values['kind']!r}")
        if values["before"] == values["after"]:
            raise ValueError(f"line {line_no} ({values['id']}): before and after are identical")
        if values["id"] in seen_ids:
            raise ValueError(f"line {line_no}: duplicate id {values['id']!r}")
        seen_ids.add(values["id"])
        rows.append(
            Row(
                line_no=line_no,
                row_id=values["id"],
                kind=values["kind"],
                file=values["file"],
                before=values["before"],
                after=values["after"],
                target=values["target"],
                expect=values["expect"],
                description=values["description"],
            )
        )
    if not rows:
        raise ValueError(f"mutation table has a header but no rows: {path}")
    return rows


def check_unit_target_exists(repo_root: Path, target: str) -> str | None:
    tools_dir = repo_root / "guizo" / "tools"
    if not tools_dir.is_dir():
        return "missing unit test root: guizo/tools"
    probe = (
        "import sys, unittest\n"
        "loader = unittest.TestLoader()\n"
        "suite = loader.loadTestsFromName(sys.argv[1])\n"
        "def has_failed(s):\n"
        "    for t in s:\n"
        "        if isinstance(t, unittest.TestSuite):\n"
        "            if has_failed(t):\n"
        "                return True\n"
        "        elif type(t).__name__ == '_FailedTest':\n"
        "            return True\n"
        "    return False\n"
        "n = suite.countTestCases()\n"
        "sys.exit(4 if (loader.errors or has_failed(suite)) else (0 if n == 1 else 2 if n == 0 else 3))\n"
    )
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    done = subprocess.run(
        [sys.executable, "-W", "error", "-c", probe, target],
        cwd=tools_dir,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if done.returncode == 0:
        return None
    if done.returncode == 4:
        return f"unit target failed to resolve: {target}"
    if done.returncode == 2:
        return f"unit target selects 0 tests: {target}"
    if done.returncode == 3:
        return f"unit target must select exactly 1 test: {target}"
    err = (done.stderr or done.stdout or "").strip().splitlines()
    tail = err[-1] if err else f"rc={done.returncode}"
    return f"unit target failed to load ({target}): {tail}"


def validate_rows(repo_root: Path, rows: list[Row]) -> list[str]:
    errors: list[str] = []
    for row in rows:
        target_file, err = resolve_contained_path(repo_root, row.file, "file")
        if err is not None or target_file is None:
            errors.append(f"line {row.line_no} ({row.row_id}): {err}")
            continue
        if not target_file.is_file():
            errors.append(f"line {row.line_no} ({row.row_id}): missing source file: {row.file}")
            continue
        try:
            text = target_file.read_bytes().decode("utf-8")
        except UnicodeDecodeError as exc:
            errors.append(
                f"line {row.line_no} ({row.row_id}): source file is not valid UTF-8: {exc}"
            )
            continue
        count = count_overlapping(text, row.before)
        if count != 1:
            errors.append(
                f"line {row.line_no} ({row.row_id}): 'before' occurs {count} time(s) in "
                f"{row.file} (expected 1)"
            )
        if row.kind in {"shell", "diag"}:
            test_path, terr = resolve_contained_path(repo_root, row.target, "target")
            if terr is not None or test_path is None:
                errors.append(f"line {row.line_no} ({row.row_id}): {terr}")
                continue
            if not test_path.is_file():
                errors.append(
                    f"line {row.line_no} ({row.row_id}): missing target file: {row.target}"
                )
            elif row.kind == "diag" and not os.access(test_path, os.X_OK):
                errors.append(
                    f"line {row.line_no} ({row.row_id}): diag target is not executable: {row.target}"
                )
        elif row.kind == "unit":
            uerr = check_unit_target_exists(repo_root, row.target)
            if uerr is not None:
                errors.append(f"line {row.line_no} ({row.row_id}): {uerr}")
    return errors


def needed(rows: list[Row]) -> list[str]:
    """The entries at the top of the repository that the rows use. The checks of `unit` read guizo/tools."""
    used = {row.file for row in rows}
    used |= {"guizo/tools" if row.kind == "unit" else row.target for row in rows}
    return sorted({PurePosixPath(name).parts[0] for name in used})


def copy_needed(src: Path, dst: Path, rows: list[Row]) -> None:
    def ignore(_directory: str, names: list[str]) -> set[str]:
        return {name for name in names if name in SKIP_DIRS}

    dst.mkdir()
    for name in needed(rows):
        if (src / name).is_dir():
            shutil.copytree(src / name, dst / name, ignore=ignore, symlinks=True)
        else:
            shutil.copy2(src / name, dst / name)


def decode_partial(data: str | bytes | None) -> str:
    if data is None:
        return ""
    if isinstance(data, bytes):
        return data.decode("utf-8", "replace")
    return data


def run_check(work: Path, row: Row, timeout_s: int) -> tuple[int, str]:
    if row.kind == "shell":
        test_path, err = resolve_contained_path(work, row.target, "target")
        if err is not None or test_path is None:
            return -2, err or "invalid target path"
        cmd = ["bash", str(test_path)]
        cwd = work
    elif row.kind == "diag":
        test_path, err = resolve_contained_path(work, row.target, "target")
        if err is not None or test_path is None:
            return -2, err or "invalid target path"
        cmd = [str(test_path)]
        cwd = work
    elif row.kind == "unit":
        cmd = [sys.executable, "-W", "error", "-m", "unittest", "-v", row.target]
        cwd = work / "guizo" / "tools"
    else:
        raise ValueError(f"unsupported kind: {row.kind}")

    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        proc = subprocess.Popen(
            cmd,
            cwd=cwd,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=True,
        )
    except OSError as exc:
        return -2, f"failed to execute target: {exc}"

    try:
        out_b, err_b = proc.communicate(timeout=timeout_s)
        return proc.returncode, decode_partial(out_b) + decode_partial(err_b)
    except subprocess.TimeoutExpired as exc:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        try:
            out_b, err_b = proc.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            out_b, err_b = exc.stdout, exc.stderr
        partial = decode_partial(out_b) + decode_partial(err_b)
        return -9, f"timeout after {timeout_s}s\n{partial}"


def has_skip(kind: str, output: str) -> bool:
    if kind == "unit":
        return bool(UNIT_SKIP_RE.search(output))
    return bool(TAP_SKIP_RE.search(output))


def classify_baseline(row: Row, rc: int, output: str) -> str | None:
    if rc == -9:
        return "baseline timeout"
    if rc == -2:
        return f"baseline execution error: {output.strip()}"
    if rc != 0:
        return f"baseline failed (rc={rc})"
    if has_skip(row.kind, output):
        return "baseline skipped"
    if row.kind == "unit":
        match = RAN_RE.search(output)
        ran = int(match.group(1)) if match else 0
        if ran != 1:
            return f"baseline ran {ran} unit test(s), expected 1"
    return None


def classify_mutant(row: Row, rc: int, output: str) -> tuple[str, str]:
    if rc == -9:
        return "error", "timeout"
    if rc == -2:
        return "error", f"execution error: {output.strip()}"
    if has_skip(row.kind, output):
        return "error", "skipped after mutation"
    if row.kind == "unit":
        match = RAN_RE.search(output)
        ran = int(match.group(1)) if match else 0
        if ran != 1:
            return "error", f"ran {ran} unit test(s), expected 1"
        if rc == 0:
            return "survived", "unit test still passed"
        if rc != 1 or not FAIL_RE.search(output):
            return "error", f"unit runner did not report FAILED (failures=N) (rc={rc})"
        if row.expect not in output:
            return "error", f"missing expected text: {row.expect}"
        return "killed", "matched failure"
    if rc == 0:
        return "survived", "check still passed"
    if rc != 1:
        return "error", f"unexpected exit status {rc} (expected 1)"
    if row.expect not in output:
        return "error", f"missing expected text: {row.expect}"
    return "killed", "matched failure"


def run_row(work: Path, row: Row, timeout_s: int) -> tuple[str, str]:
    """The verdict on one row and the reason for it. The copy is as it was when this returns."""
    path, problem = resolve_contained_path(work, row.file, "file")
    if path is None:
        return "error", problem or "invalid file path"
    original = path.read_bytes()
    problem = classify_baseline(row, *run_check(work, row, timeout_s))
    if problem is not None:
        return "error", problem
    mutated = original.decode("utf-8").replace(row.before, row.after, 1).encode("utf-8")
    try:
        path.write_bytes(mutated)
        status, output = run_check(work, row, timeout_s)
    finally:
        path.write_bytes(original)
    return classify_mutant(row, status, output)


def run_rows(repo_root: Path, rows: list[Row], timeout_s: int, jobs: int = 1) -> list[tuple[Row, str, str]]:
    """The verdict on every row, in the order of the rows. Up to `jobs` of them run at once, each in a copy that
    no other row uses meanwhile. A file of a copy that cannot be written ends the run with an `OSError`:
    every later check of that copy would read what the table does not say."""
    copies: SimpleQueue[Path] = SimpleQueue()

    def judge(row: Row) -> tuple[Row, str, str]:
        work = copies.get()
        try:
            return (row, *run_row(work, row, timeout_s))
        except OSError as error:
            raise OSError(f"{row.row_id}: the copy could not be changed or put back: {error}") from error
        finally:
            copies.put(work)

    with tempfile.TemporaryDirectory(prefix="guizo-mutation-") as folder, ThreadPoolExecutor(jobs) as pool:
        for number in range(min(jobs, len(rows))):
            work = Path(folder) / f"copy-{number}"
            copy_needed(repo_root, work, rows)
            copies.put(work)
        return list(pool.map(judge, rows))


def problems(results: list[tuple[Row, str, str]]) -> list[str]:
    return [f"{row.row_id}: {verdict}: {detail} ({row.description})"
            for row, verdict, detail in results if verdict != "killed"]


def render_markdown(results: list[tuple[Row, str, str]]) -> str:
    lines = [
        "### Targeted mutations",
        "",
        "| ID | Kind | File | Target | Verdict | Detail |",
        "|---|---|---|---|---|---|",
    ]
    for row, verdict, detail in results:
        label = verdict if verdict == "killed" else f"**{verdict}**"
        lines.append(f"| `{row.row_id}` | `{row.kind}` | `{row.file}` | `{row.target}` | {label} | {detail} |")
    counts = Counter(verdict for _row, verdict, _detail in results)
    lines += ["", f"Killed: **{counts['killed']}**, survived: **{counts['survived']}**, "
                  f"errors: **{counts['error']}**."]
    return "\n".join(lines) + "\n"
