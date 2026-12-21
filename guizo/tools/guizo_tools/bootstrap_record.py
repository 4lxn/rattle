# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""The measured fields of the record of one run of the bootstrap-probe workflow.

A record in guizo/measurements holds two kinds of field: those read from the run, and the prose that
says what they mean. This module reads the first kind from three inputs: the log of the run, as
`gh run view --log` prints it; the artifact of the run, unpacked into a folder; and, if given, the
JSON of the run, as `gh run view --json` prints it. It writes no prose. What its inputs did not hold
is listed under `not_measured`, never guessed.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import re
from pathlib import Path
from typing import Any

STAMP = re.compile(r"^\ufeff?\d{4}-\d\d-\d\dT[\d:.]+Z ?(.*)$", re.S)
TIMING = re.compile(r"^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ)\t([\w-]+)\t(\d+)\t(.*)$")
CHECKSUM = re.compile(r"^([0-9a-f]{64})  (.+)$")
RESTORE_STEP = "Restore the state of an earlier run"
INSTALLED = r"^\s*(\S+?)-x86_64-unknown-linux-gnu installed - (rustc .+)$"
RUN_JSON_FIELDS = "url,event,attempt,headBranch,headSha,createdAt,conclusion,jobs"

# The fields that a draft and a written record must agree on, by their path in the record.
MEASURED_FIELDS: tuple[tuple[str, ...], ...] = (
    ("run",), ("job",), ("event",), ("attempt",), ("conclusion",), ("branch",), ("commit",),
    ("run_created_utc",), ("job_started_utc",), ("job_finished_utc",),
    ("inputs", "budget_minutes"), ("inputs", "continue_runs"),
    ("machine", "kernel"), ("machine", "system"), ("machine", "processor"),
    ("machine", "logical_processors"), ("machine", "avx2"), ("machine", "memory"), ("machine", "swap"),
    ("machine", "free_disk"), ("machine", "runner_image"), ("machine", "runner_version"),
    ("machine", "after_preparation", "free_g"), ("machine", "after_preparation", "df_h"),
    ("toolchain", "channel"), ("toolchain", "rustc"),
    ("status_json",), ("timings_tsv",),
    ("compiler", "bytes"), ("compiler", "sha256"), ("compiler", "rattle_sha256_file"),
    ("files_sha256", "lines"), ("files_sha256", "bytes"), ("files_sha256", "sha256_of_the_list"),
    ("state_saved", "cache_key"), ("state_saved", "bytes"),
    ("artifact", "id"), ("artifact", "files"), ("artifact", "bytes"), ("artifact", "sha256"),
)
_ABSENT = object()


def log_by_step(text: str) -> dict[str, list[str]]:
    """The lines of each step of the log, without the time stamp the forge puts before each line.

    A line of `gh run view --log` is the job, the step and the stamped line, separated by tabs.
    """
    steps: dict[str, list[str]] = {}
    for raw in text.splitlines():
        parts = raw.split("\t", 2)
        if len(parts) != 3:
            continue
        stamped = STAMP.match(parts[2])
        steps.setdefault(parts[1], []).append(stamped.group(1) if stamped else parts[2])
    return steps


def _first(lines: list[str], pattern: str, group: int = 1) -> str | None:
    rx = re.compile(pattern)
    for line in lines:
        found = rx.search(line)
        if found:
            return found.group(group)
    return None


def _every(lines: list[str], pattern: str, group: int = 1) -> list[str]:
    rx = re.compile(pattern)
    return [found.group(group) for found in (rx.search(line) for line in lines) if found]


def _utc(text: str) -> datetime.datetime:
    return datetime.datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.UTC)


def split_timings(lines: list[str]) -> tuple[list[str], list[str]]:
    """The lines of earlier runs and the lines of the run that wrote the file.

    guizo/ci/bootstrap-resumable.sh appends to timings.tsv, and every run opens its own lines with
    one of kind stage1-work. A run that went on from a saved state finds the lines of the run that
    saved it, so the lines of the last run start at the last line of that kind.
    """
    bad = [line for line in lines if not TIMING.match(line)]
    if bad:
        raise ValueError(f"{len(bad)} line(s) of timings.tsv are not timings, the first: {bad[0][:80]!r}")
    opens = [at for at, line in enumerate(lines) if line.split("\t")[1] == "stage1-work"]
    if not opens:
        raise ValueError("no line of kind stage1-work opens a run in timings.tsv")
    return lines[: opens[-1]], lines[opens[-1]:]


def stage_seconds(own: list[str], resumed: bool) -> dict[str, int]:
    """The seconds of each finished stage of one run, and of all its stages."""
    seconds: dict[str, int] = {}
    for line in own:
        found = TIMING.match(line)
        if found is None:
            raise ValueError(f"not a line of timings: {line[:80]!r}")
        kind, value, what = found.group(2), int(found.group(3)), found.group(4)
        if re.fullmatch(r"stage\d", kind) and what == "finished":
            if kind in seconds:
                raise ValueError(f"{kind} finished twice in one run")
            seconds[kind] = value
        elif kind == "finish":
            seconds["all_stages_of_this_run" if resumed else "all_stages"] = value
    return seconds


def read_checksums(text: str) -> dict[str, str]:
    """A list in the form of sha256sum: one line a file, the SHA-256, two spaces and the path."""
    entries: dict[str, str] = {}
    for number, line in enumerate(text.splitlines(), 1):
        found = CHECKSUM.match(line)
        if found is None:
            raise ValueError(f"line {number} of the list is not a SHA-256, two spaces and a path: {line[:80]!r}")
        if found.group(2) in entries:
            raise ValueError(f"line {number} of the list repeats the path {found.group(2)}")
        entries[found.group(2)] = found.group(1)
    return entries


def by_folder(paths: Any) -> dict[str, int]:
    counts: dict[str, int] = {}
    for path in paths:
        folder = path.split("/", 1)[0] if "/" in path else "(top)"
        counts[folder] = counts.get(folder, 0) + 1
    return dict(sorted(counts.items()))


def compare_checksums(one: dict[str, str], other: dict[str, str], shown: int = 20) -> dict[str, Any]:
    """Two lists of checksums compared path by path."""
    both = one.keys() & other.keys()
    only = sorted(one.keys() ^ other.keys())
    changed = sorted(path for path in both if one[path] != other[path])
    return {
        "paths_in_each_list": len(both),
        "paths_in_one_list_only": len(only),
        "paths_with_another_checksum": len(changed),
        "equal": not only and not changed,
        "paths_by_folder": by_folder(both),
        "first_paths_that_differ": (only + changed)[:shown],
    }


def _sha256_of_file(path: Path) -> tuple[int, str]:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return path.stat().st_size, digest.hexdigest()


def _machine(setup: list[str], room: list[str]) -> dict[str, Any]:
    def fact(name: str) -> str | None:
        return _first(room, r"^\| " + re.escape(name) + r" \| (.*) \|$")

    image = version = None
    at = next((index for index, line in enumerate(setup) if line.strip() == "##[group]Runner Image"), None)
    if at is not None:
        image = _first(setup[at:at + 6], r"^Image: (.+)$")
        version = _first(setup[at:at + 6], r"^Version: (.+)$")
    free_g = df_h = None
    memory, swap = _first(room, r"^Mem:\s+(.*)$"), _first(room, r"^Swap:\s+(.*)$")
    if memory and swap:
        m, s = memory.split(), swap.split()
        free_g = (f"Mem: total {m[0]}, used {m[1]}, free {m[2]}, shared {m[3]}, buff/cache {m[4]}, available {m[5]}; "
                  f"Swap: total {s[0]}, used {s[1]}, free {s[2]}")
    at = next((index for index, line in enumerate(room) if line.startswith("Filesystem")), None)
    if at is not None and at + 1 < len(room):
        d = room[at + 1].split()
        df_h = f"{d[0]} {d[1]} size, {d[2]} used, {d[3]} available, {d[4]} used, mounted on {d[5]}"
    processors = fact("Logical processors")
    avx2 = fact("AVX2")
    return {
        "kernel": fact("Kernel"), "system": fact("System"), "processor": fact("Processor"),
        "logical_processors": int(processors) if processors else None,
        "avx2": None if avx2 is None else avx2 == "yes",
        "memory": fact("Memory"), "swap": fact("Swap"), "free_disk": fact("Free disk here"),
        "after_preparation": {"free_g": free_g, "df_h": df_h},
        "runner_image": f"{image}, version {version}" if image and version else None,
        "runner_version": _first(setup, r"Current runner version: '([^']+)'"),
    }


def draft(log_text: str, artifact: Path, run: dict[str, Any] | None = None) -> dict[str, Any]:
    """The measured fields of a record, from the log, the unpacked artifact and the JSON of the run."""
    steps = log_by_step(log_text)
    missing: list[str] = []

    def step(name: str) -> list[str]:
        if name not in steps:
            missing.append(f"the log has no step named {name!r}")
        return steps.get(name, [])

    setup, room, tool = step("Set up job"), step("Machine and room"), step("Toolchain")
    boot, save = step("Bootstrap"), step("Save the state")
    restore = steps.get(RESTORE_STEP)
    upload = next((lines for name, lines in steps.items() if name.startswith("Run actions/upload-artifact@")), None)
    if upload is None:
        missing.append("the log has no step that uploads the artifact")
        upload = []

    channel = _first(tool, INSTALLED, 1)
    rustc = _first(tool, INSTALLED, 2)
    settings = steps.get("Inputs are numbers", []) + boot
    budget = _first(settings, r"^\s*BUDGET_MINUTES: (\d+)$")
    runs = _first(settings, r"^\s*CONTINUE_RUNS: (\d+)$")

    folder = artifact / "guizo-bootstrap"
    status_file, timings_file = folder / "status.json", folder / "timings.tsv"
    status = json.loads(status_file.read_text(encoding="utf-8")) if status_file.is_file() else None
    if status is None:
        missing.append("the artifact has no guizo-bootstrap/status.json")
    earlier: list[str] = []
    own: list[str] = []
    if timings_file.is_file():
        earlier, own = split_timings(timings_file.read_text(encoding="utf-8").splitlines())
    else:
        missing.append("the artifact has no guizo-bootstrap/timings.tsv")
    in_the_log = [line for line in boot if TIMING.match(line)]
    seconds: dict[str, Any] = stage_seconds(own, resumed=bool(earlier))

    compiler = None
    sha_file = folder / "rattle.sha256"
    if (artifact / "rattle").is_file():
        size, sha = _sha256_of_file(artifact / "rattle")
        written = sha_file.read_text(encoding="utf-8").strip() if sha_file.is_file() else None
        logged = _first(boot, r"^([0-9a-f]{64}  build/rattle)$")
        compiler = {
            "bytes": size, "sha256": sha, "rattle_sha256_file": written, "sha_line_in_the_log": logged,
            "the_three_agree": written == logged == f"{sha}  build/rattle",
        }
    else:
        missing.append("the artifact has no compiler, rattle")

    files_sha256 = None
    list_file = folder / "files.sha256"
    if list_file.is_file():
        listing = list_file.read_bytes()
        entries = read_checksums(listing.decode("utf-8"))
        files_sha256 = {
            "lines": len(entries), "bytes": len(listing), "sha256_of_the_list": hashlib.sha256(listing).hexdigest(),
            "lines_by_folder": by_folder(entries),
            "antt_of_stage0": entries.get("cargo/release/antt"),
            "image": entries.get("cargo/x86_64-unknown-linux-musl/release/image"),
            "stage1_bootstrap": entries.get("stage1/bootstrap"),
            "stage_rattle": {f"stage{n}": entries.get(f"stage{n}/rattle") for n in (2, 3, 4, 5)},
        }
        if compiler is not None and entries.get("rattle") not in (None, compiler["sha256"]):
            missing.append("the list of checksums gives the compiler another SHA-256 than the file in the artifact")
    else:
        missing.append("the artifact has no guizo-bootstrap/files.sha256")

    sent = _every(save, r"^Sent \d+ of (\d+) ")
    final = " ".join(_every(upload, r"^(Artifact .*|SHA256 .*)$"))
    artifact_id = re.search(r"Artifact ID is (\d+)", final)
    final_size = re.search(r"Final size is (\d+) bytes", final)
    artifact_sha = re.search(r"SHA256 digest of uploaded artifact(?: zip)? is ([0-9a-f]{64})", final)
    artifact_name = re.search(r"Artifact (\S+) has been successfully uploaded", final)
    uploaded_files = _first(upload, r"there will be (\d+) files? uploaded")

    record: dict[str, Any] = {}
    if run is not None:
        job = run["jobs"][0]
        record.update({
            "run": run["url"], "job": job["url"], "event": run["event"], "attempt": run["attempt"],
            "conclusion": run["conclusion"], "branch": run["headBranch"], "commit": run["headSha"],
            "run_created_utc": run["createdAt"], "job_started_utc": job["startedAt"],
            "job_finished_utc": job["completedAt"],
            "steps": [[item["name"], item["conclusion"]] for item in job.get("steps", [])],
        })
        seconds["waiting_for_a_machine"] = int((_utc(job["startedAt"]) - _utc(run["createdAt"])).total_seconds())
        seconds["job"] = int((_utc(job["completedAt"]) - _utc(job["startedAt"])).total_seconds())
    else:
        missing.append("no JSON of the run was given: the run, the job, their times and the seconds of waiting "
                       "and of the job are not in this draft")
    record.update({
        "inputs": {"budget_minutes": int(budget) if budget else None, "continue_runs": int(runs) if runs else None},
        "restore_step": None if restore is None else _every(restore, r"^(Cache (?:not found|restored|hit).*)$"),
        "machine": _machine(setup, room),
        "toolchain": {"channel": channel, "rustc": rustc},
        "status_json": status,
        "timings_tsv_of_the_earlier_run": earlier,
        "timings_tsv": own,
        "timings_in_the_log_equal_the_lines_of_this_run": in_the_log == own,
        "seconds": seconds,
        "compiler": compiler,
        "files_sha256": files_sha256,
        "state_saved": {"cache_key": _first(save, r"^Cache saved with key: (.+)$"),
                        "bytes": int(sent[-1]) if sent else None},
        "artifact": {"name": artifact_name.group(1) if artifact_name else None,
                     "id": int(artifact_id.group(1)) if artifact_id else None,
                     "files": int(uploaded_files) if uploaded_files else None,
                     "bytes": int(final_size.group(1)) if final_size else None,
                     "sha256": artifact_sha.group(1) if artifact_sha else None},
    })
    if in_the_log != own:
        missing.append("the lines of timings that the log printed are not the lines of this run in timings.tsv")
    for path in MEASURED_FIELDS:
        if path[0] in ("compiler", "files_sha256", "status_json") and record[path[0]] is None:
            continue
        if path[0] in record and _dig(record, path) is None:
            missing.append(f"{'.'.join(path)} was not found in the inputs")
    record["not_measured"] = missing
    return record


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
    if new.get("timings_tsv_of_the_earlier_run", []) != record.get("timings_tsv_of_the_earlier_run", []):
        found.append("timings_tsv_of_the_earlier_run: the draft and the record do not hold the same lines")
    for key, value in new.get("seconds", {}).items():
        written = record.get("seconds", {}).get(key, _ABSENT)
        if written != value:
            shown = "absent" if written is _ABSENT else repr(written)
            found.append(f"seconds.{key}: the draft has {value!r}, the record has {shown}")
    return found
