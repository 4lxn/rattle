#!/usr/bin/env bash
# Copyright 2026 xWuWux
# SPDX-License-Identifier: Apache-2.0

# Clean-room table-driven mutation gate for Guizo-owned CI scripts and Python tools.
#
# Each row of the TSV table defines one targeted single-line replacement in a single file and
# the single check that must detect it. The gate validates that every path stays inside the
# repository root without following symlinks, that every search fragment occurs exactly once
# (including overlapping matches), copies the repository into a temporary directory, confirms
# that the unmutated baseline passes with the exact expected test count and no skips, applies
# one mutation, and checks that the expected failure occurs.
#
# The table-driven mutation pattern follows an unlicensed script by the same contributor; this
# implementation is written from scratch under Apache-2.0 and shares conventions with
# guizo/ci/antt-broken.sh.
#
# TSV columns (header row required; '#' comment lines and blank lines ignored; single-line
# values only in Tier 1):
#   id  kind  file  before  after  target  expect  description
#
# Supported kinds:
#   shell  Runs `bash <work>/<target>`. Baseline must exit 0; mutant must exit 1 and print
#          `expect` in stdout or stderr.
#   unit   Runs `python3 -W error -m unittest -v <target>` inside `<work>/guizo/tools`.
#          Baseline must exit 0 with `Ran 1 test` and no skips; mutant must exit 1 with
#          `Ran 1 test`, `FAILED (failures=N)` for N >= 1 (no errors=), and `expect` in output.
#   diag   Runs executable `<work>/<target>`. Baseline must exit 0; mutant must exit 1 and
#          print `expect`.
#
# Usage:
#   mutation-gate.sh [--check] [--repo-root PATH] [--output PATH] [--timeout SECONDS] TABLE_TSV
set -euo pipefail

python3 - "$@" <<'PY'
from __future__ import annotations

import argparse
import csv
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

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


def copy_tree(src: Path, dst: Path) -> None:
    def ignore(_directory: str, names: list[str]) -> set[str]:
        return {name for name in names if name in SKIP_DIRS}

    shutil.copytree(src, dst, ignore=ignore, symlinks=True)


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


def render_markdown(results: list[tuple[Row, str, str]], counts: dict[str, int]) -> str:
    lines = [
        "### Mutation Gate Report",
        "",
        "| ID | Kind | File | Target | Verdict | Detail |",
        "|---|---|---|---|---|---|",
    ]
    for row, verdict, detail in results:
        label = f"**{verdict}**" if verdict != "killed" else "killed"
        lines.append(
            f"| `{row.row_id}` | `{row.kind}` | `{row.file}` | `{row.target}` | {label} | {detail} |"
        )
    lines.append("")
    lines.append(
        f"Killed: **{counts['killed']}**, survived: **{counts['survived']}**, "
        f"errors: **{counts['error']}**."
    )
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="mutation-gate.sh")
    parser.add_argument("table", type=Path, help="TSV mutation table path")
    parser.add_argument("--check", action="store_true", help="validate table only, do not mutate")
    parser.add_argument("--repo-root", type=Path, default=None, help="repository root to copy")
    parser.add_argument("--output", type=Path, default=None, help="write Markdown report here")
    parser.add_argument("--timeout", type=int, default=60, help="per-run timeout in seconds")
    args = parser.parse_args(argv)

    repo_root = (
        args.repo_root.resolve() if args.repo_root is not None else Path.cwd().resolve()
    )
    try:
        rows = parse_table(args.table.resolve())
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    validation_errors = validate_rows(repo_root, rows)
    if validation_errors:
        for msg in validation_errors:
            print(f"error: {msg}", file=sys.stderr)
        return 1

    if args.check:
        print(f"mutation-gate: ok, {len(rows)} row(s) validated")
        return 0

    results: list[tuple[Row, str, str]] = []
    counts = {"killed": 0, "survived": 0, "error": 0}

    with tempfile.TemporaryDirectory(prefix="guizo-mutation-") as tmp:
        work = Path(tmp) / "repo"
        copy_tree(repo_root, work)
        for row in rows:
            dst_file, err = resolve_contained_path(work, row.file, "file")
            if err is not None or dst_file is None:
                results.append((row, "error", err or "invalid file path"))
                counts["error"] += 1
                print(f"error: {row.row_id}: {err}", file=sys.stderr)
                continue

            original_bytes = (repo_root / row.file).read_bytes()
            original_text = original_bytes.decode("utf-8")

            base_rc, base_out = run_check(work, row, args.timeout)
            base_err = classify_baseline(row, base_rc, base_out)
            if base_err is not None:
                results.append((row, "error", base_err))
                counts["error"] += 1
                print(f"error: {row.row_id}: {base_err}", file=sys.stderr)
                continue

            if count_overlapping(original_text, row.before) != 1:
                results.append((row, "error", "before fragment not unique at apply time"))
                counts["error"] += 1
                continue

            mutated_bytes = original_text.replace(row.before, row.after, 1).encode("utf-8")
            try:
                dst_file.write_bytes(mutated_bytes)
                mut_rc, mut_out = run_check(work, row, args.timeout)
            except OSError as exc:
                results.append((row, "error", f"write failed: {exc}"))
                counts["error"] += 1
                print(f"error: {row.row_id}: write failed: {exc}", file=sys.stderr)
                continue
            finally:
                try:
                    dst_file.write_bytes(original_bytes)
                except OSError:
                    pass

            verdict, detail = classify_mutant(row, mut_rc, mut_out)
            results.append((row, verdict, detail))
            counts[verdict] += 1
            if verdict != "killed":
                print(f"{verdict}: {row.row_id}: {detail} ({row.description})", file=sys.stderr)

    report = render_markdown(results, counts)
    if args.output is not None:
        args.output.write_text(report, encoding="utf-8")
    else:
        print(report, end="")

    if counts["survived"] or counts["error"]:
        return 1
    print(f"mutation-gate: ok, all {counts['killed']} mutant(s) killed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
PY
