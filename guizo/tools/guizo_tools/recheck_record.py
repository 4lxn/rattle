# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""What a job of the workflow antt-recheck showed, read into one record.

The job checks AnTT's standard library into an empty cache, has the proved kernel check every item
again, and tries a control that must fail (guizo/ci/antt-recheck.sh). Its artifact keeps `summary.md`,
`check.log`, `recheck.log`, `control.log` and `control-removed.txt`. The log of the job holds the table
that guizo/ci/machine-facts.sh prints and, when the job built the checker, the `metrics.json` that
guizo/ci/antt-build.sh prints. This module reads them into the record that guizo/measurements keeps,
and says where a written record and a new draft disagree.
"""

from __future__ import annotations

import datetime
import json
import re
from pathlib import Path
from typing import Any

SCHEMA = 1

# The fields of `gh run view --json` that the draft reads. The record keeps all but `jobs`.
RUN_JSON_FIELDS = "databaseId,url,headSha,headBranch,event,createdAt,conclusion,workflowName,jobs"
_RUN_KEPT = ("databaseId", "url", "headSha", "headBranch", "event", "createdAt", "conclusion", "workflowName")

WHAT = ("AnTT's standard library checked into an empty cache, then checked again by the proved kernel, "
        "with a control that must fail")

# Where the binaries came from. The workflow looks in the cache unless the run is on the schedule or
# was started by hand with `clean`; actions/cache/restore says in the log what it found.
CACHE_HIT = "Cache restored from key: "
CACHE_MISS = "Cache not found for input keys: "
BUILT_CLEAN = "built in this run from the sources of the commit, with the input clean, so no cache was read"
BUILT_ON_SCHEDULE = ("built in this run from the sources of the commit, as every run on the schedule is, "
                     "so no cache was read")
BUILT_AFTER_MISS = ("built in this run from the sources of the commit, because the cache that antt-build keeps "
                    "had no binary for them")
CACHED = ("taken from the cache that antt-build keeps for the same sources and the same build script; "
          "not built in this run")

# The fields that a draft measures, and that --compare holds a written record to.
MEASURED_FIELDS: tuple[tuple[str, ...], ...] = (
    ("run", "databaseId"), ("run", "headSha"), ("run", "event"), ("run", "conclusion"),
    ("commit",), ("antt_tree",), ("binaries",), ("lane",), ("job", "databaseId"),
    ("build", "seconds_measured"), ("build", "metrics", "seconds"),
    ("build", "metrics", "peak_rss_kib_of_largest_process"), ("build", "metrics", "antt_bytes"),
    ("build", "metrics", "antt_core_bytes"), ("build", "metrics", "antt_sha256"),
    ("check", "exit_status"), ("check", "modules"), ("check", "declarations_admitted"),
    ("check", "declarations_not_admitted"), ("check", "seconds_reported"), ("check", "seconds_measured"),
    ("cache", "files"), ("cache", "bytes"),
    ("recheck", "exit_status"), ("recheck", "last_line"), ("recheck", "modules_checked"),
    ("recheck", "items_checked"), ("recheck", "shown"), ("recheck", "shown_rests_on_items"),
    ("recheck", "native_answers"), ("recheck", "axioms"), ("recheck", "seconds_measured"),
    ("control", "exit_status"), ("control", "removed_files"), ("control", "said"),
    ("machine", "Kernel"), ("machine", "Processor"), ("machine", "Logical processors"), ("machine", "Memory"),
)
_ABSENT = object()

STAMP = re.compile(r"^\d{4}-\d\d-\d\dT[\d:.]+Z ?(.*)$")
_TEMPORARY = re.compile(r"/tmp/tmp\.\w+")


def lines_of_job(text: str, job: str | None = None) -> list[str]:
    """The lines of the log of one job, without the job, the step and the time stamp.

    A line of `gh run view --log` is the job, the step and the stamped line, separated by tabs. With
    no job named, every line counts.
    """
    found: list[str] = []
    for raw in text.splitlines():
        parts = raw.split("\t", 2)
        if len(parts) != 3 or (job is not None and parts[0] != job):
            continue
        # The first line of every step begins with a byte order mark.
        text = parts[2].lstrip("\ufeff")
        stamped = STAMP.match(text)
        found.append(stamped.group(1) if stamped else text)
    return found


def binaries(lines: list[str], built: bool, event: str | None) -> str:
    """Where the job's binaries came from, by what the log shows."""
    restored = any(line.startswith(CACHE_HIT) for line in lines)
    if not built:
        if not restored:
            raise ValueError("the log shows neither a build nor a binary restored from the cache")
        return CACHED
    if restored:
        raise ValueError("the log shows a build and also a binary restored from the cache")
    if any(line.startswith(CACHE_MISS) for line in lines):
        return BUILT_AFTER_MISS
    if event == "schedule":
        return BUILT_ON_SCHEDULE
    if event == "workflow_dispatch":
        return BUILT_CLEAN
    raise ValueError(f"the log shows a build but no look into the cache, on a run of the event {event!r}")


def summary_rows(text: str) -> dict[str, str]:
    """The rows of the table of `summary.md`: the fact, then its value."""
    rows: dict[str, str] = {}
    for line in text.splitlines():
        if not line.startswith("| ") or line.startswith("| Fact"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        rows[cells[0]] = "|".join(cells[1:]).strip()
    return rows


def build_metrics(lines: list[str]) -> dict[str, Any] | None:
    """The `metrics.json` that antt-build.sh printed, or None when the job did not build."""
    for at, line in enumerate(lines):
        if line.strip() == "{" and any('"what": "antt release build"' in later for later in lines[at + 1:at + 4]):
            end = next((index for index in range(at, len(lines)) if lines[index].strip() == "}"), None)
            if end is None:
                raise ValueError("the metrics of the build begin in the log but do not end")
            return json.loads("\n".join(lines[at:end + 1]))
    return None


def machine_facts(lines: list[str]) -> dict[str, str]:
    """The table that machine-facts.sh printed, the first time it did."""
    if "### Machine" not in lines:
        raise ValueError("the log holds no table of the machine")
    facts: dict[str, str] = {}
    for line in lines[lines.index("### Machine") + 1:]:
        if line.startswith("| ") and not line.startswith("| Fact"):
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            facts[cells[0]] = cells[1] if len(cells) > 1 else ""
        elif facts and not line.startswith("|"):
            break
    return facts


def _search(pattern: str, text: str, what: str) -> re.Match[str]:
    found = re.search(pattern, text)
    if found is None:
        raise ValueError(f"no {what}")
    return found


def _utc(text: str) -> datetime.datetime:
    return datetime.datetime.fromisoformat(text.replace("Z", "+00:00"))


def _job(run: dict[str, Any], job: str | None) -> dict[str, Any]:
    jobs = [one for one in run.get("jobs", []) if job is None or one.get("name") == job]
    if len(jobs) != 1:
        raise ValueError(f"the run has {len(jobs)} job(s) named {job!r}; name one with --job")
    return jobs[0]


def draft(log_text: str, artifact: Path, run: dict[str, Any], job: str | None = None,
          lane: str | None = None) -> dict[str, Any]:
    """The record of one job of antt-recheck, from its log, its artifact and what the forge says of its run.

    `run` is what `gh run view --json` gives for RUN_JSON_FIELDS; `job` names the job when the run has
    more than one, and `lane` is the name the record gives to the job's machine.
    """
    one = _job(run, job)
    lines = lines_of_job(log_text, one.get("name"))
    if not lines:
        raise ValueError(f"the log holds no line of the job {one.get('name')!r}")
    rows = summary_rows((artifact / "summary.md").read_text(encoding="utf-8"))
    check_log = (artifact / "check.log").read_text(encoding="utf-8").splitlines()
    recheck_log = (artifact / "recheck.log").read_text(encoding="utf-8")
    control_log = (artifact / "control.log").read_text(encoding="utf-8").strip()
    removed = [line.strip() for line in (artifact / "control-removed.txt").read_text(encoding="utf-8").splitlines()
               if line.strip()]

    check_row = rows.get("`antt check lib` into an empty cache", "")
    recheck_name = next((name for name in rows if name.startswith("`antt-core")), None)
    control_name = next((name for name in rows if name.startswith("Control")), None)
    if recheck_name is None or control_name is None:
        raise ValueError("summary.md lacks the row of the recheck or of the control")
    checked = _search(r"status (\d+), (\d+) s", check_row, "status of the check in summary.md")
    admitted = _search(r"(\d+) module\(s\), (\d+) declaration\(s\) admitted, (\d+) not, in ([0-9.]+) s",
                       check_log[-1] if check_log else "", "last line of check.log")
    cache = _search(r"(\d+), (\d+) bytes", rows.get("Files in the cache", ""), "size of the cache in summary.md")
    rechecked = _search(r"status (\d+), last line `([^`]*)`, (\d+) s", rows[recheck_name],
                        "status of the recheck in summary.md")
    rests = _search(r"rests on (\d+) other items; items that took an answer from native code: (\d+); axioms: (\w+)",
                    recheck_log, "line of what the shown item rests on in recheck.log")

    metrics = build_metrics(lines)
    made: dict[str, Any] = {"schema": SCHEMA, "what": WHAT, "label": "MEASURED"}
    made["run"] = {key: run.get(key) for key in _RUN_KEPT}
    made["commit"] = rows.get("Commit", "").strip("`")
    made["antt_tree"] = rows.get("Tree of `antt`", "").strip("`")
    made["binaries"] = binaries(lines, metrics is not None, run.get("event"))
    if metrics is not None:
        seconds = None
        for step in one.get("steps", []):
            if step.get("name") == "Build" and step.get("conclusion") == "success":
                seconds = round((_utc(step["completedAt"]) - _utc(step["startedAt"])).total_seconds())
        made["build"] = {"step": "Build", "seconds_measured": seconds, "metrics": metrics}
    made["check"] = {
        "command": "antt check lib", "exit_status": int(checked[1]), "modules": int(admitted[1]),
        "declarations_admitted": int(admitted[2]), "declarations_not_admitted": int(admitted[3]),
        "seconds_reported": float(admitted[4]), "seconds_measured": int(checked[2])}
    made["cache"] = {"files": int(cache[1]), "bytes": int(cache[2])}
    made["recheck"] = {
        "command": recheck_name.strip("`") + " CACHE", "exit_status": int(rechecked[1]), "last_line": rechecked[2],
        "modules_checked": int(_search(r"(\d+) modules checked", recheck_log, "count of modules in recheck.log")[1]),
        "items_checked": int(_search(r"checked: (\d+) items", recheck_log, "count of items in recheck.log")[1]),
        "shown": _search(r"--show (\S+)", recheck_name, "shown item")[1].strip("`"),
        "shown_rests_on_items": int(rests[1]), "native_answers": int(rests[2]), "axioms": rests[3],
        "seconds_measured": int(rechecked[3])}
    made["control"] = {
        "removed_files": removed,
        "exit_status": int(_search(r"status (\d+)", rows[control_name], "status of the control in summary.md")[1]),
        "said": _TEMPORARY.sub("TMP", control_log)}
    if lane is not None:
        made["lane"] = lane
    made["job"] = {"databaseId": one.get("databaseId"), "name": one.get("name")}
    made["machine"] = machine_facts(lines)
    return made


def _dig(document: Any, path: tuple[str, ...]) -> Any:
    for key in path:
        if not isinstance(document, dict) or key not in document:
            return _ABSENT
        document = document[key]
    return document


def differences(new: dict[str, Any], record: dict[str, Any]) -> list[str]:
    """Where a draft and a written record disagree, for every field the draft measured."""
    found: list[str] = []
    for path in MEASURED_FIELDS:
        value = _dig(new, path)
        if value is _ABSENT or value is None:
            continue
        written = _dig(record, path)
        if written != value:
            shown = "absent" if written is _ABSENT else repr(written)
            found.append(f"{'.'.join(path)}: the draft has {value!r}, the record has {shown}")
    if ("build" in new) != ("build" in record):
        found.append("build: the draft and the record do not agree on whether the run built the checker")
    return found
