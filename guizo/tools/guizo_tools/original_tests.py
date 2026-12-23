# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""What the runs of guizo/ci/original-tests.sh left behind, read into one record.

The script runs one part of the two test commands of the upstream project, and keeps `facts.tsv`, one
name and one value to a line, and the events that Bazel wrote, one JSON object to a line. The events
say how each target and each test ended, so nothing here is read out of the text that Bazel prints.

A record holds every test by its name under the way it ended, and every target that was not built
with the reason that Bazel gives. A part that did not get to its end says so.
"""

from __future__ import annotations

import gzip
import json
from pathlib import Path

SCHEMA = 1

# The parts, in the order of the script. A name that is not here comes after these, by its spelling.
PARTS = [
    "rest", "compiler", "compiler-backend", "compiler-proving", "examples", "library", "tests",
    "tests-dialect", "tests-language", "tests-programs", "proved", "verdicts", "verdicts-bootstrap",
    "verdicts-rattle", "verdicts-verified",
]

# The ways a Bazel that got to the end can end: all passed, a target was not built, a test failed, and
# there was no test among the targets.
ENDS = {0, 1, 3, 4}

# The fields of `gh run view --json` that the record keeps.
RUN_JSON_FIELDS = "databaseId,url,headSha,headBranch,event,createdAt,conclusion,workflowName"

# What a target is called when Bazel left it out because it is not for this platform.
LEFT_OUT = "aborted: SKIPPED"

_WHY_LIMIT = 300


def _events(folder: Path) -> tuple[list[dict], bool]:
    """The events of a folder, and whether the last of them is whole."""
    packed, plain = folder / "events.json.gz", folder / "events.json"
    if packed.is_file():
        data = gzip.decompress(packed.read_bytes())
    elif plain.is_file():
        data = plain.read_bytes()
    else:
        raise ValueError(f"{folder} has no events of Bazel")
    lines = [line for line in data.decode("utf-8", errors="replace").split("\n") if line.strip()]
    events: list[dict] = []
    for number, line in enumerate(lines, 1):
        try:
            events.append(json.loads(line))
        except ValueError as error:
            if number == len(lines):
                # A Bazel that was killed leaves its last line cut.
                return events, False
            raise ValueError(f"{folder}: line {number} of the events is not JSON") from error
    return events, True


def _why(completed: dict) -> str:
    """Why a target was not built, in the words of Bazel and on one line."""
    message = completed.get("failureDetail", {}).get("message", "")
    return " ".join(message.split())[:_WHY_LIMIT] or "failed"


def read_events(events: list[dict]) -> dict:
    """How each target and each test ended, and the status that Bazel says it ends with."""
    targets: dict[str, str] = {}
    tests: dict[str, str] = {}
    status: int | None = None

    def keep(ends: dict[str, str], label: str, end: str) -> None:
        if ends.setdefault(label, end) != end:
            raise ValueError(f"{label} ended twice, once as {ends[label]!r} and once as {end!r}")

    for event in events:
        named = event.get("id", {})
        if "targetCompleted" in named:
            label = named["targetCompleted"]["label"]
            if "aborted" in event:
                keep(targets, label, f"aborted: {event['aborted'].get('reason', 'UNKNOWN')}")
            else:
                completed = event.get("completed", {})
                # JSON of a protocol buffer leaves a false field out.
                keep(targets, label, "built" if completed.get("success") else _why(completed))
        elif "testSummary" in named:
            label = named["testSummary"]["label"]
            if "aborted" in event:
                keep(tests, label, f"aborted: {event['aborted'].get('reason', 'UNKNOWN')}")
            else:
                keep(tests, label, event.get("testSummary", {}).get("overallStatus", "NO_STATUS"))
        elif "buildFinished" in named and "finished" in event:
            status = int(event["finished"].get("exitCode", {}).get("code", 0))
    return {"targets": targets, "tests": tests, "exit_status": status}


def _grouped(ends: dict[str, str]) -> dict[str, list[str]]:
    """The names under each end, both in order."""
    groups: dict[str, list[str]] = {}
    for name, end in sorted(ends.items()):
        groups.setdefault(end, []).append(name)
    return dict(sorted(groups.items()))


def read_part(folder: Path) -> dict:
    """One part: its facts, whether Bazel got to the end, its targets and its tests."""
    facts_file = folder / "facts.tsv"
    if not facts_file.is_file():
        raise ValueError(f"{folder} has no facts.tsv, so no part ran there")
    facts: dict[str, str] = {}
    for line in facts_file.read_text(encoding="utf-8").splitlines():
        name, tab, value = line.partition("\t")
        if not tab or not name:
            raise ValueError(f"{facts_file}: the line {line!r} is not NAME<tab>VALUE")
        facts[name] = value
    for name in ("part", "exit_status"):
        if name not in facts:
            raise ValueError(f"{facts_file} does not say the {name.replace('_', ' ')}")
    if not facts["exit_status"].isdigit():
        raise ValueError(f"{facts_file}: the exit status is {facts['exit_status']!r}, not a number")

    events, whole = _events(folder)
    read = read_events(events)
    said, seen = read["exit_status"], int(facts["exit_status"])
    if said is not None and said != seen and seen in ENDS:
        raise ValueError(f"{folder}: Bazel ended with {seen}, and its events say {said}")
    built = sorted(label for label, end in read["targets"].items() if end == "built")
    left_out = sorted(label for label, end in read["targets"].items() if end == LEFT_OUT)
    return {
        "part": facts.pop("part"),
        "facts": facts,
        "whole": whole and said is not None and seen in ENDS,
        "targets": {"asked": len(read["targets"]), "built": len(built), "left_out": len(left_out)},
        "not_built": {
            label: end for label, end in sorted(read["targets"].items()) if end not in ("built", LEFT_OUT)
        },
        "tests": _grouped(read["tests"]),
    }


def totals(parts: list[dict]) -> dict:
    """The counts of all the parts together. A test that two parts ran is counted in each."""
    tests: dict[str, int] = {}
    for part in parts:
        for end, names in part["tests"].items():
            tests[end] = tests.get(end, 0) + len(names)
    return {
        "parts": len(parts),
        "parts_not_whole": sorted(part["part"] for part in parts if not part["whole"]),
        "targets": sum(part["targets"]["asked"] for part in parts),
        "targets_built": sum(part["targets"]["built"] for part in parts),
        "targets_left_out": sum(part["targets"]["left_out"] for part in parts),
        "targets_not_built": sum(len(part["not_built"]) for part in parts),
        "tests": dict(sorted(tests.items())),
    }


def record(folders: list[Path], run: dict | None = None) -> dict:
    """The record of one run of the workflow: every part that the folders hold, in the order of the script."""
    parts = [read_part(folder) for folder in folders]
    names = [part["part"] for part in parts]
    for name in names:
        if names.count(name) > 1:
            raise ValueError(f"the part {name} was given more than once")
    parts.sort(key=lambda part: (PARTS.index(part["part"]) if part["part"] in PARTS else len(PARTS), part["part"]))
    made: dict = {
        "schema": SCHEMA,
        "what": "the two test commands of rattle/README.md, run in parts",
        "label": "MEASURED",
    }
    if run is not None:
        made["run"] = {name: run.get(name) for name in RUN_JSON_FIELDS.split(",")}
    made["totals"] = totals(parts)
    made["parts"] = parts
    return made


def _ends(part: dict) -> dict[str, str]:
    """Each test of a part and how it ended."""
    return {name: end for end, names in part["tests"].items() for name in names}


def differences(new: dict, old: dict) -> list[str]:
    """Where what the tests did now is not what the written record says they did.

    Only the ends are compared. Times and memory differ in each run, and so do the words of a failure.
    """
    found: list[str] = []
    written = {part["part"]: part for part in old.get("parts", [])}
    for part in new.get("parts", []):
        name = part["part"]
        if name not in written:
            found.append(f"{name}: the record has no such part")
            continue
        then = written[name]
        if part["whole"] != then["whole"]:
            found.append(f"{name}: whole is {part['whole']!r}, and the record says {then['whole']!r}")
        now, was = _ends(part), _ends(then)
        for test in sorted(set(now) | set(was)):
            if now.get(test) != was.get(test):
                found.append(f"{name}: the test {test} is {now.get(test)!r}, and the record says {was.get(test)!r}")
        for label in sorted(set(part["not_built"]) ^ set(then["not_built"])):
            now_built = "is not built" if label in part["not_built"] else "is built"
            found.append(f"{name}: {label} {now_built} now, and the record says otherwise")
    return found


def markdown(made: dict) -> str:
    """The record as a table for a reader, and below it whatever did not pass or was not built."""
    out = [
        "### The original tests",
        "",
        "| Part | Whole | Targets | Built | Not built | Passed | Did not pass | Minutes | Exit status |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for part in made["parts"]:
        passed = len(part["tests"].get("PASSED", []))
        others = sum(len(names) for end, names in part["tests"].items() if end != "PASSED")
        seconds = part["facts"].get("seconds", "")
        minutes = f"{int(seconds) / 60:.1f}" if seconds.isdigit() else "not said"
        out.append(
            f"| {part['part']} | {'yes' if part['whole'] else 'no'} | {part['targets']['asked']} | "
            f"{part['targets']['built']} | {len(part['not_built'])} | {passed} | {others} | {minutes} | "
            f"{part['facts']['exit_status']} |"
        )
    for part in made["parts"]:
        notes = [
            f"- {end}: `{name}`" for end, names in part["tests"].items() if end != "PASSED" for name in names
        ]
        notes += [f"- not built: `{label}`: {why}" for label, why in part["not_built"].items()]
        if notes:
            out += ["", f"{part['part']}:", "", *notes]
    out.append("")
    return "\n".join(out)
