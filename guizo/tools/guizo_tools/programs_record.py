# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Reads what a run of guizo/ci/programs.sh left into one record.

The artifact `programs` of a run has the machine, what each step printed and how long it took, and the first
error of the compiler with each mistake in the programs. Git has the rest: the sources that the run proved,
and what the file of each mistake says. A folder that does not agree with its commit is refused, because its
record would speak of other programs.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

STEP = ("step", "seconds", "exit_status", "least_memory_available_kb", "most_swap_in_use_kb")
MISTAKE = "mistake-"
ERROR = ".first-error.txt"
FILE = re.compile(r"guizo/programs/[^/]+/mistakes/[^/]+\.diff")
REFUSED = re.compile(r"^Refused with: (.+)$", re.MULTILINE)
PROCESSES = re.compile(r"^INFO: \d+ process(?:es)?: (.+)\.$", re.MULTILINE)
SOURCES = ("antt/lib", "rattle")


class Unfit(ValueError):
    """The folder is not what a good run of that commit leaves."""


def _git(root: Path, *arguments: str) -> str:
    done = subprocess.run(["git", "-C", str(root), *arguments], capture_output=True, check=False)
    if done.returncode != 0:
        raise Unfit(f"git {arguments[0]}: {done.stderr.decode('utf-8', 'replace').strip()}")
    return done.stdout.decode("utf-8")


def machine(text: str) -> dict[str, str]:
    """The rows of the table that guizo/ci/machine-facts.sh prints."""
    lines = [line.strip().strip("|") for line in text.splitlines() if line.startswith("|")]
    rows = [[cell.strip() for cell in line.split("|")] for line in lines[2:]]
    return {row[0].lower().replace(" ", "_"): row[1] for row in rows}


def steps(text: str) -> list[dict]:
    """The lines of steps.tsv. A step that ended at once has no numbers about the memory."""
    found = []
    for line in text.splitlines():
        name, *numbers = line.split("\t")
        found.append(dict(zip(STEP, [name, *(None if it == "-" else int(it) for it in numbers)], strict=True)))
    return found


def processes(log: str) -> dict[str, int]:
    """How Bazel came by what it built: how many actions ran, and how many results it had kept."""
    last = PROCESSES.findall(log)[-1:]
    return {kind: int(count) for count, _, kind in (part.partition(" ") for part in ", ".join(last).split(", ") if part)}


def mistakes(root: Path, commit: str, folder: Path) -> list[dict]:
    """Each mistake that the commit has, with the line of the first error that has the words of its file."""
    paths = _git(root, "ls-tree", "-r", "--name-only", commit, "--", "guizo/programs").splitlines()
    planted = {MISTAKE + Path(path).stem: path for path in paths if FILE.fullmatch(path)}
    asked = {path.name.removesuffix(ERROR) for path in folder.glob(f"{MISTAKE}*{ERROR}")}
    if asked != set(planted):
        raise Unfit(f"the run and the commit have other mistakes: {', '.join(sorted(asked ^ set(planted)))}")
    found = []
    for name, path in sorted(planted.items(), key=lambda it: it[1]):
        words = "".join(REFUSED.findall(_git(root, "show", f"{commit}:{path}"))[:1])
        lines = (folder / (name + ERROR)).read_text(encoding="utf-8").splitlines()
        said = [line.strip() for line in lines if words and words in line]
        if not said:
            raise Unfit(f"{path} is not refused with the words that it names")
        found.append({"file": path, "refused_with": words, "line_of_the_first_error": said[0]})
    return found


def record(root: Path, folder: Path, run: dict, compiler: str) -> dict:
    """The record of the run whose artifact is in the folder. `compiler` names the record of the compiler."""
    commit = run["headSha"]
    if run["conclusion"] != "success" or (folder / "failures.txt").read_text(encoding="utf-8"):
        raise Unfit("the run failed, and a record says what a good run showed")
    facts = dict(line.split("\t") for line in (folder / "facts.tsv").read_text(encoding="utf-8").splitlines())
    built = json.loads((root / compiler).read_text(encoding="utf-8"))
    if facts["compiler_sha256"] != built["compiler"]["sha256"]:
        raise Unfit(f"the programs were proved with another compiler than that of {compiler}")
    refused = mistakes(root, commit, folder)
    if facts["mistakes_refused"] != str(len(refused)):
        raise Unfit(f"the run refused {facts['mistakes_refused']} mistakes, and the commit has {len(refused)}")
    programs = [line.split("\t") for line in _git(root, "ls-tree", commit, "guizo/programs/").splitlines()]
    trees = {path: about.split()[2] for about, path in programs if about.split()[1] == "tree"}
    taken = steps((folder / "steps.tsv").read_text(encoding="utf-8"))
    others = [it["step"] for it in taken if not it["step"].startswith(MISTAKE)]
    said = {name: (folder / f"{name}.out").read_text(encoding="utf-8").splitlines() for name in others}
    return {
        "schema": 2,
        "what": "Guizo's own programs, proved with a compiler that an earlier run built, what they were compared with, "
                "and the mistakes that the proof refuses",
        "label": "MEASURED",
        "run": run,
        "command": "guizo/ci/programs.sh prove PATH_TO_COMPILER OUTPUT_FOLDER CACHE_FOLDER",
        "compiler": {"record": compiler, "sha256": facts["compiler_sha256"],
                     "is": "the checker inside it gives every verdict here, and not the sources of antt/ at this commit"},
        "machine": machine((folder / "machine.md").read_text(encoding="utf-8")),
        "trees": {**trees, **{path: _git(root, "rev-parse", f"{commit}:{path}").strip() for path in SOURCES}},
        "facts": facts,
        "actions_of_prove": processes((folder / "prove.log").read_text(encoding="utf-8")),
        "steps": taken,
        "said": {name: [line for line in lines if line.strip()] for name, lines in said.items() if any(lines)},
        "mistakes": refused,
        "not_measured": [
            "a proof again of what actions_of_prove says was in the cache: an earlier run of the same workflow checked it",
            "another machine or another system: the programs need Linux on x86-64 with AVX2",
        ],
    }
