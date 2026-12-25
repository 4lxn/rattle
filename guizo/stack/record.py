# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Writes the record of a run of the workflow `stack`, from the artifact that the run left.

`passed` has the name of each test that passed with the compiler of Guizo. A run that failed is refused, and so is a
folder that has other libraries than its commit, other counts than its lists, or another compiler than the record names.

    gh run view RUN --json conclusion,createdAt,databaseId,event,headBranch,headSha,url,workflowName > run.json
    gh run download RUN --name stack --dir FOLDER
    python3 guizo/stack/record.py FOLDER run.json

It writes guizo/measurements/stack-run-RUN.json.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MEASUREMENTS = "guizo/measurements"
RUN = ("conclusion", "createdAt", "databaseId", "event", "headBranch", "headSha", "url", "workflowName")
KINDS = {"guizo": "with_guizo", "rust": "with_rustc"}


class Unfit(ValueError):
    """The folder is not what a good run of that commit leaves."""


def git(*arguments: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *arguments], capture_output=True, check=True).stdout.decode("utf-8")


def passed(log: Path) -> set[str]:
    """The tests of a list, where every one has to say `ok`."""
    lines = [line.split(" ", 1) for line in log.read_text(encoding="utf-8").splitlines()]
    if bad := [name for state, name in lines if state != "ok"]:
        raise Unfit(f"{log.name}: {bad[0]} did not pass")
    if len({name for _, name in lines}) != len(lines):
        raise Unfit(f"{log.name} has a test twice")
    return {name for _, name in lines}


def record(folder: Path, run: dict) -> dict:
    run = {key: run[key] for key in RUN}
    commit, out = run["headSha"], folder / "out"
    if run["workflowName"] != "stack" or run["conclusion"] != "success" or (out / "problems.txt").read_text(encoding="utf-8"):
        raise Unfit("it is no good run of the workflow `stack`")
    listed = [line.split(":") for line in git("show", f"{commit}:guizo/stack/crates.txt").splitlines()
              if line.strip() and not line.startswith("#")]
    names = {it[0]: it[1] for it in listed}
    with (out / "results.tsv").open(encoding="utf-8", newline="") as file:
        rows = {(row["crate"], row["compiler"]): row for row in csv.DictReader(file, delimiter="\t", quoting=csv.QUOTE_NONE)}
    if set(rows) != {(crate, kind) for crate in names for kind in KINDS}:
        raise Unfit("the run and its commit have other libraries")
    tests: dict[str, set[str]] = {kind: set() for kind in KINDS}
    counts: dict[str, dict[str, int]] = {crate: {} for crate in names}
    for (crate, kind), row in rows.items():
        found = passed(out / "log" / f"{names[crate]}.{kind}.results")
        if [row[key] for key in ("library", "tests", "passed", "failed", "ignored")] != ["built", "ran", str(len(found)), "0", "0"]:
            raise Unfit(f"{crate} with {kind}: the table and the list of the tests don't agree")
        tests[kind] |= found
        counts[crate][KINDS[kind]] = len(found)
    if only := sorted(tests["guizo"] - tests["rust"]):
        raise Unfit(f"{only[0]} passed with Guizo and not with rustc")

    said = re.search(r"^Compiler: (\S+)\. The other one: (rustc .+?\))\.", (out / "summary.md").read_text(encoding="utf-8"), re.MULTILINE)
    offered = tomllib.loads(git("show", f"{commit}:guizo/toolchain/released.toml"))["record"]
    built = json.loads(git("show", f"{commit}:{MEASUREMENTS}/{offered}"))["build_info"]
    if not said or said[1] != built["version"]:
        raise Unfit(f"the run took another compiler than that of {offered}")
    return {
        "schema": 1,
        "what": "The libraries of guizo/stack, built from one source with the compiler to download and with rustc, and "
                "their tests with both. They are tested, not proved",
        "label": "MEASURED",
        "run": run,
        "command": "guizo/ci/stack.sh TOOLCHAIN guizo/stack guizo/stack/crates.txt OUTPUT_FOLDER",
        "compiler": {"version": said[1], "record": f"{MEASUREMENTS}/{offered}", "sha256": built["compiler_sha256"]},
        "rustc": said[2],
        "tree": git("rev-parse", f"{commit}:guizo/stack").strip(),
        "libraries": counts,
        "passed": sorted(tests["guizo"]),
        "passed_only_with_rustc": sorted(tests["rust"] - tests["guizo"]),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Writes the record of a run of the workflow `stack`.")
    parser.add_argument("folder", type=Path, help="the artifact `stack` of the run")
    parser.add_argument("run", type=Path, help="what `gh run view --json` says of the run")
    asked = parser.parse_args()
    try:
        new = record(asked.folder, json.loads(asked.run.read_text(encoding="utf-8")))
    except (KeyError, OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"stack record: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    name = f"{MEASUREMENTS}/stack-run-{new['run']['databaseId']}.json"
    (ROOT / name).write_text(json.dumps(new, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"{name}: {len(new['passed'])} test(s) passed with Guizo, {len(new['passed_only_with_rustc'])} more with rustc")
    return 0


if __name__ == "__main__":
    sys.exit(main())
