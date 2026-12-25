#!/usr/bin/env python3
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0
#
# About the port of the runtime of Open Rattle, https://github.com/openrattleorg/rattle,
# commit a0582d826dd6f805ca2345c12ac156852eceab3c. This script is ours, and has nothing of it.

"""Writes the record of a run of the workflow `async`, from the artifact that the run left.

`passed` has the name of each test that passed with the compiler of Guizo, `reconnect` for the example, and `ready`
for the proof of the queue. A run that failed is refused, and so is a folder of another commit, of another compiler
than the one that its commit offers, or with other programs or mistakes than its commit has.

    gh run view RUN --json conclusion,createdAt,databaseId,event,headBranch,headSha,url,workflowName > run.json
    gh run download RUN --name async --dir FOLDER
    python3 guizo/stack/runtime/record.py FOLDER run.json

It writes guizo/measurements/async-run-RUN.json.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MEASUREMENTS = "guizo/measurements"
CRATE = "guizo/stack/runtime"
RUN = ("conclusion", "createdAt", "databaseId", "event", "headBranch", "headSha", "url", "workflowName")
COMPILERS = ("guizo", "rustc")


class Unfit(ValueError):
    """The folder is not what a good run of that commit leaves."""


def git(*arguments: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *arguments], capture_output=True, check=True).stdout.decode("utf-8")


def table(path: Path) -> list[list[str]]:
    return [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines()]


def record(folder: Path, run: dict) -> dict:
    run = {key: run[key] for key in RUN}
    commit, out = run["headSha"], folder / "out"
    if run["workflowName"] != "async" or run["conclusion"] != "success" or (out / "failures.txt").exists():
        raise Unfit("it is no good run of the workflow `async`")
    facts = dict(table(out / "facts.tsv"))
    offered = tomllib.loads(git("show", f"{commit}:guizo/toolchain/released.toml"))["record"]
    built = json.loads(git("show", f"{commit}:{MEASUREMENTS}/{offered}"))["build_info"]
    if facts["commit"] != commit or facts["compiler_sha256"] != built["compiler_sha256"]:
        raise Unfit(f"the folder is of another commit, or of another compiler than that of {offered}")

    tests: dict[str, dict[str, str]] = {who: {} for who in COMPILERS}
    for who, name, said in table(out / "results.tsv"):
        if name in tests[who]:
            raise Unfit(f"{who} has {name} twice")
        tests[who][name] = said
    if set(tests["guizo"]) != set(tests["rustc"]) or not tests["guizo"]:
        raise Unfit("the two compilers have other tests")
    if failed := [name for name, said in tests["rustc"].items() if said != "ok"]:
        raise Unfit(f"{failed[0]} did not pass with rustc")

    paths = git("ls-tree", "-r", "--name-only", commit, "--", CRATE).splitlines()
    examples = {found[1] for path in paths if (found := re.fullmatch(rf"{CRATE}/examples/([^/]+)/main\.rs", path))}
    mistakes = {found[1] for path in paths if (found := re.fullmatch(rf"{CRATE}/ready/mistakes/(.+)\.diff", path))}
    ran = {(who, name): said for who, name, said, _ in table(out / "programs.tsv")}
    if ran != {(who, name): "ok" for who in COMPILERS for name in examples}:
        raise Unfit("the examples are not those of the commit, or one did not print what it should")
    proofs = {name: int(status) for name, status, _ in table(folder / "proof" / "proofs.tsv")}
    if proofs != {"ready": 0, **dict.fromkeys(mistakes, 1)}:
        raise Unfit("the proof was not accepted, or the mistakes that were refused are not those of the commit")

    passed = {name for name, said in tests["guizo"].items() if said == "ok"}
    return {
        "schema": 1,
        "what": "The async runtime of guizo/stack/runtime, its tests and its example with the compiler to download and "
                "with rustc, and the proof of its queue. The runtime is tested, and only that queue is proved",
        "label": "MEASURED",
        "run": run,
        "commands": ["guizo/ci/async.sh OUTPUT_FOLDER", "guizo/ci/async-proof.sh OUTPUT_FOLDER"],
        "compiler": {"version": facts["version"], "record": f"{MEASUREMENTS}/{offered}", "sha256": facts["compiler_sha256"]},
        "rustc": facts["rustc"],
        "kernel": facts["kernel"],
        "tree": git("rev-parse", f"{commit}:{CRATE}").strip(),
        "tests": {"with_guizo": len(passed), "with_rustc": len(tests["rustc"])},
        "passed": sorted(passed | examples | {"ready"}),
        "passed_only_with_rustc": {name: said for name, said in sorted(tests["guizo"].items()) if said != "ok"},
        "mistakes_refused": sorted(mistakes),
        "not_measured": ["another system than Linux on x86-64", "how fast it is"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Writes the record of a run of the workflow `async`.")
    parser.add_argument("folder", type=Path, help="the artifact `async` of the run")
    parser.add_argument("run", type=Path, help="what `gh run view --json` says of the run")
    asked = parser.parse_args()
    try:
        new = record(asked.folder, json.loads(asked.run.read_text(encoding="utf-8")))
    except (KeyError, OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"async record: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    name = f"{MEASUREMENTS}/async-run-{new['run']['databaseId']}.json"
    (ROOT / name).write_text(json.dumps(new, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"{name}: {new['tests']['with_guizo']} of {new['tests']['with_rustc']} tests passed with Guizo")
    return 0


if __name__ == "__main__":
    sys.exit(main())
