# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""What the runs of guizo/ci/upstream-tests.sh left behind, read into one record.

The script runs tests that items of the upstream tracker bring, on a copy of the sources. For each
run it keeps three files in a folder: `VARIANT.command`, `VARIANT.status` and `VARIANT.log`. Beside
them it keeps `facts.tsv`, one name and one value to a line. This module reads such a folder. It also
cuts the changes of a pull request down to chosen hunks, so that the tests of a pull request can be
laid over the sources without its fix.
"""

from __future__ import annotations

import re
from pathlib import Path

SCHEMA = 1

# The order of the runs of one case. A name that is not here comes after these, by its spelling.
VARIANTS = ["probes", "base", "tests-only", "whole"]

# The fields of `gh run view --json` that the record keeps.
RUN_JSON_FIELDS = "databaseId,url,headSha,headBranch,event,createdAt,conclusion,workflowName"

_FILE = re.compile(r"^diff --git a/(\S+) b/(\S+)$")
_TEST = re.compile(r"^test (.+?) \.\.\. (ok|FAILED|ignored)(?:, .*)?$")
_RESULT = re.compile(
    r"^test result: (?:ok|FAILED)\. (\d+) passed; (\d+) failed; (\d+) ignored; (\d+) measured; (\d+) filtered out"
)
_ERROR = re.compile(r"^(error(?:\[E\d+\])?: .+)$")
_NOT_AN_ERROR_OF_THE_CODE = re.compile(r"^error: (could not compile|test failed|aborting due to|\d+ targets? failed)")
_ANSWER = re.compile(r"GUIZO-ANSWER (\S+) (.*)$")
_FAILURE = re.compile(r"^---- (.+?) stdout ----$")
# A panic names its thread, and newer toolchains add the thread's number, which differs in each run.
_THREAD_NUMBER = re.compile(r"^(thread '[^']*') \(\d+\) ")
_SAID_LIMIT = 600


def select_hunks(diff: str, wanted: dict[str, list[int]]) -> str:
    """The changes of `diff` to the files of `wanted`, each with only the hunks numbered there, from 1."""
    files: list[tuple[str, list[str], list[list[str]]]] = []
    # Split at the line feed alone: a hunk may hold other characters that end a line elsewhere.
    for line in re.findall(r"[^\n]*\n|[^\n]+", diff):
        named = _FILE.match(line.rstrip("\n"))
        if named:
            files.append((named.group(2), [line], []))
        elif not files:
            raise ValueError("the changes do not start with a line `diff --git`")
        elif line.startswith("@@ "):
            files[-1][2].append([line])
        elif files[-1][2]:
            files[-1][2][-1].append(line)
        else:
            if line.startswith(("GIT binary patch", "Binary files ")):
                raise ValueError(f"{files[-1][0]} is a binary file, and its changes have no hunks")
            files[-1][1].append(line)

    touched = [path for path, _, _ in files]
    for path in wanted:
        if path not in touched:
            raise ValueError(f"the changes do not touch {path}")

    kept: list[str] = []
    for path, header, hunks in files:
        if path not in wanted:
            continue
        numbers = wanted[path]
        if not numbers:
            raise ValueError(f"no hunk of {path} was asked for")
        for number in numbers:
            if not 1 <= number <= len(hunks):
                raise ValueError(f"{path} has {len(hunks)} hunk(s), and hunk {number} was asked for")
        kept += header
        for number in sorted(set(numbers)):
            kept += hunks[number - 1]
    return "".join(kept)


def parse_selection(words: list[str]) -> dict[str, list[int]]:
    """`PATH:1,3` for each file, as the command line gives it."""
    wanted: dict[str, list[int]] = {}
    for word in words:
        path, colon, numbers = word.rpartition(":")
        if not colon or not path or not re.fullmatch(r"\d+(,\d+)*", numbers):
            raise ValueError(f"{word!r} is not PATH:HUNK[,HUNK...]")
        wanted.setdefault(path, []).extend(int(number) for number in numbers.split(","))
    return wanted


def read_log(text: str) -> dict:
    """What the output of one `cargo test` says: whether it compiled, each test's end, and each answer."""
    lines = text.splitlines()
    tests: dict[str, str] = {}
    answers: dict[str, str] = {}
    errors: list[str] = []
    failures: dict[str, str] = {}
    compiled = True
    passed = failed = ignored = filtered_out = binaries = 0

    for index, line in enumerate(lines):
        if line.startswith("error: could not compile"):
            compiled = False
        ended = _TEST.match(line)
        if ended:
            tests[ended.group(1)] = ended.group(2)
        result = _RESULT.match(line)
        if result:
            binaries += 1
            passed += int(result.group(1))
            failed += int(result.group(2))
            ignored += int(result.group(3))
            filtered_out += int(result.group(5))
        error = _ERROR.match(line)
        if error and not _NOT_AN_ERROR_OF_THE_CODE.match(line) and error.group(1) not in errors:
            errors.append(error.group(1))
        answer = _ANSWER.search(line)
        if answer:
            answers[answer.group(1)] = answer.group(2).strip()
        failure = _FAILURE.match(line)
        if failure:
            failures[failure.group(1)] = _said(lines[index + 1 :])

    read: dict = {
        "compiled": compiled,
        "test_binaries": binaries,
        "passed": passed,
        "failed": failed,
        "ignored": ignored,
        "filtered_out": filtered_out,
        "tests": dict(sorted(tests.items())),
    }
    if errors:
        read["errors"] = errors
    if failures:
        read["failures"] = dict(sorted(failures.items()))
    if answers:
        read["answers"] = dict(sorted(answers.items()))
    return read


def unread_ends(text: str, read: dict) -> int:
    """How many tests the results of `text` count, and `read_log` did not find a line for."""
    found = sum(1 for line in text.splitlines() if _TEST.match(line))
    return read["passed"] + read["failed"] + read["ignored"] - found


def _said(lines: list[str]) -> str:
    """What a failed test printed, up to the empty line that ends it, without the hint about backtraces."""
    said: list[str] = []
    for line in lines:
        if not line.strip():
            if said:
                break
            # Newer toolchains leave an empty line under the heading.
            continue
        if line.startswith("note: run with `RUST_BACKTRACE"):
            continue
        said.append(_THREAD_NUMBER.sub(r"\1 ", line))
    return "\n".join(said)[:_SAID_LIMIT]


def read_case(folder: Path) -> dict:
    """One case: its facts and each of its runs, in the order of VARIANTS."""
    facts_file = folder / "facts.tsv"
    if not facts_file.is_file():
        raise ValueError(f"{folder} has no facts.tsv, so no case ran there")
    facts: dict[str, str] = {}
    for line in facts_file.read_text(encoding="utf-8").splitlines():
        name, tab, value = line.partition("\t")
        if not tab or not name:
            raise ValueError(f"{facts_file}: the line {line!r} is not NAME<tab>VALUE")
        facts[name] = value
    if "case" not in facts:
        raise ValueError(f"{facts_file} does not name its case")

    names = sorted(path.name.removesuffix(".status") for path in folder.glob("*.status"))
    names.sort(key=lambda name: (VARIANTS.index(name) if name in VARIANTS else len(VARIANTS), name))
    runs: list[dict] = []
    for name in names:
        status = (folder / f"{name}.status").read_text(encoding="utf-8").strip()
        if not re.fullmatch(r"\d+", status):
            raise ValueError(f"{folder}: the status of {name} is {status!r}, not a number")
        log = folder / f"{name}.log"
        command = folder / f"{name}.command"
        if not log.is_file() or not command.is_file():
            raise ValueError(f"{folder}: the run {name} has a status but no log or no command")
        runs.append({
            "variant": name,
            "command": command.read_text(encoding="utf-8").strip(),
            "exit_status": int(status),
            **read_log(log.read_text(encoding="utf-8", errors="replace")),
        })
    if not runs:
        raise ValueError(f"{folder} has no run")
    return {"case": facts.pop("case"), "facts": facts, "runs": runs}


def record(folders: list[Path], run: dict | None = None) -> dict:
    """The record of one run of the workflow: every case that the folders hold, by name."""
    cases = sorted((read_case(folder) for folder in folders), key=lambda case: case["case"])
    names = [case["case"] for case in cases]
    for name in names:
        if names.count(name) > 1:
            raise ValueError(f"the case {name} was given more than once")
    made: dict = {
        "schema": SCHEMA,
        "what": "tests of upstream tracker items, run on a copy of the sources",
        "label": "MEASURED",
    }
    if run is not None:
        made["run"] = {name: run.get(name) for name in RUN_JSON_FIELDS.split(",")}
    made["cases"] = cases
    return made


def differences(new: dict, old: dict) -> list[str]:
    """Where what the tests did now is not what the written record says they did.

    Only what a test did is compared: whether each run compiled, how it ended, each test's end and each
    answer. What a failed test printed is left out, because it holds paths that differ in each run.
    """
    found: list[str] = []
    written = {case["case"]: case for case in old.get("cases", [])}
    for case in new.get("cases", []):
        name = case["case"]
        if name not in written:
            found.append(f"{name}: the record has no such case")
            continue
        before = {run["variant"]: run for run in written[name]["runs"]}
        for run in case["runs"]:
            where = f"{name}, {run['variant']}"
            if run["variant"] not in before:
                found.append(f"{where}: the record has no such run")
                continue
            then = before.pop(run["variant"])
            for field in ("compiled", "exit_status", "passed", "failed", "ignored"):
                if run.get(field) != then.get(field):
                    found.append(f"{where}: {field} is {run.get(field)!r}, and the record says {then.get(field)!r}")
            for field in ("tests", "answers"):
                now, was = run.get(field, {}), then.get(field, {})
                for key in sorted(set(now) | set(was)):
                    if now.get(key) != was.get(key):
                        found.append(
                            f"{where}: {field[:-1]} {key} is {now.get(key)!r}, and the record says {was.get(key)!r}"
                        )
        found += [f"{name}, {variant}: the record has this run, and it did not happen now" for variant in before]
    return found


def markdown(made: dict) -> str:
    """The record as tables for a reader: one for each case."""
    out: list[str] = []
    for case in made["cases"]:
        out += [f"### Upstream tests: {case['case']}", ""]
        out += ["| Fact | Value |", "|---|---|"]
        out += [f"| {name} | `{value}` |" for name, value in case["facts"].items()]
        out += ["", "| Run | Command | Exit status | Compiled | Passed | Failed | Ignored |", "|---|---|---|---|---|---|---|"]
        for run in case["runs"]:
            out.append(
                f"| {run['variant']} | `{run['command']}` | {run['exit_status']} | "
                f"{'yes' if run['compiled'] else 'no'} | {run['passed']} | {run['failed']} | {run['ignored']} |"
            )
        for run in case["runs"]:
            notes = [f"- did not compile: `{error}`" for error in run.get("errors", [])]
            notes += [f"- failed: `{name}`" for name, end in run["tests"].items() if end == "FAILED"]
            notes += [f"- answer {name}: `{value}`" for name, value in run.get("answers", {}).items()]
            if notes:
                out += ["", f"{run['variant']}:", "", *notes]
        out.append("")
    return "\n".join(out)
