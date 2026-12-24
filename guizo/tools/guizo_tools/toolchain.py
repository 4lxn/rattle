# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""What the installed toolchain is made of: the files that prove and build one program, without Bazel.

Adapted by the Guizo project from `tools/freeze.py` and `tools/check-tree.py` of rattleup
(https://github.com/mikamika06/rattleup) at commit 42b966a2ca8f69924090d3b66606c5a963564931, Copyright 2026
the rattleup authors, under Apache-2.0. The idea is theirs: ask Bazel for the three commands that prove and
build a small probe program and for the files that each command reads, copy those files out of Bazel's folder
at the same relative paths, and keep the commands with blanks where the probe was. What changed: the parts are
functions with tests, a file that is missing is reported with all the others, and the check covers what this
fork's archive holds.

The layout stays the one of rattleup, because hiss (https://github.com/mikamika06/hiss), which builds projects
of more than one crate, reads it: `bin/rattle`, `toolchain/root` and `toolchain/steps`.
"""

from __future__ import annotations

import filecmp
import json
import os
import re
import shutil
from pathlib import Path

LIBRARY = ("core", "os", "access", "heap", "global", "alloc", "std")
UNSLICED = ("bump", "arena")
CODE = ("rti", "rtc", "rts", "rto", "rtb", "rtg")
CONTRACTS = ("contracts", "contracts.below", "contracts.layouts", "contracts.records")
# What only some crates have.
OPTIONAL = ("baseline.rto", "rtm", "theorem", "typing", "test-list")
STEPS = {"RattleBodies": "bodies", "RattleTheorem": "theorem", "RattleVerdict": "verdict"}
COMMANDS = ("rattle", "guizo")
TOP = (
    "BUILD-INFO", "COMMIT", "LICENSE", "NOTICE", "UPSTREAM_COMMIT", "examples/hello.rt",
    "examples/installments/mistake.diff", "examples/installments/proofs/Lib.antt",
    "examples/installments/src/main.rt", "new/proofs/Lib.antt", "new/src/main.rt", "notices/README.md",
)
CRATE = re.compile(r"[a-z_][a-z0-9_]*")
RUN_JSON_FIELDS = "databaseId,url,headSha,headBranch,event,createdAt,conclusion,workflowName"


class Broken(Exception):
    """What Bazel said does not have the shape that this module knows."""


class Actions:
    """What `bazel aquery --output=jsonproto` says: commands, and the files that they read and write."""

    def __init__(self, data: dict) -> None:
        self.fragments = {it["id"]: it for it in data.get("pathFragments", [])}
        self.artifacts = {it["id"]: it["pathFragmentId"] for it in data.get("artifacts", [])}
        self.sets = {it["id"]: it for it in data.get("depSetOfFiles", [])}
        self.labels = {it["id"]: it["label"] for it in data.get("targets", [])}
        self.actions = data.get("actions", [])

    def path(self, artifact: int) -> str:
        parts, fragment = [], self.fragments[self.artifacts[artifact]]
        while True:
            parts.append(fragment["label"])
            if not fragment.get("parentId"):
                return "/".join(reversed(parts))
            fragment = self.fragments[fragment["parentId"]]

    def inputs(self, action: dict) -> list[str]:
        seen: set[int] = set()
        found: set[str] = set()
        stack = list(action.get("inputDepSetIds", []))
        while stack:
            one = stack.pop()
            if one not in seen:
                seen.add(one)
                found.update(self.path(it) for it in self.sets[one].get("directArtifactIds", []))
                stack.extend(self.sets[one].get("transitiveDepSetIds", []))
        return sorted(found)

    def steps_of(self, label: str) -> dict[str, dict]:
        """The action of each step for the target."""
        found: dict[str, dict] = {}
        for action in self.actions:
            step = STEPS.get(action["mnemonic"])
            if step and self.labels[action["targetId"]] == label:
                if step in found:
                    raise Broken(f"two {step} actions for {label}")
                found[step] = action
        missing = [step for step in STEPS.values() if step not in found]
        if missing:
            raise Broken(f"no {' and no '.join(missing)} action for {label}")
        return found


def template(arguments: list[str], root: str, prefix: str, step: str) -> list[str]:
    """The words of a command after the program, with blanks for the name, the source and the outputs."""
    if len(arguments) < 2 or arguments[1] != step:
        raise Broken(f"the {step} action runs {arguments[1:2]}")
    words: list[str] = []
    before = ""
    for word in arguments[1:]:
        if "\n" in word or "@" in word and re.search(r"@(NAME|ROOT|OUT|EXTRA)@", word):
            raise Broken(f"a word of the {step} action cannot be kept: {word!r}")
        if before == "--crate-name":
            words.append("@NAME@")
        elif word == root:
            words.append("@ROOT@")
        elif word.startswith(prefix):
            words.append("@OUT@." + word.removeprefix(prefix))
        else:
            if word == "--untracked" and step == "theorem":
                words.append("@EXTRA@")
            words.append(word)
        before = word
    wanted = {"@NAME@"} | ({"@ROOT@"} if step != "verdict" else set()) | ({"@EXTRA@"} if step == "theorem" else set())
    if not wanted <= set(words) or not any(word.startswith("@OUT@.") for word in words):
        raise Broken(f"the {step} action does not name the crate, its source and its outputs where they were looked for")
    return words


def _copy(source: Path, target: Path) -> bool:
    """Copies a file or a folder, with what its links stand for. False when there is nothing to copy."""
    if not os.path.lexists(target):
        if source.is_dir():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(source, target, symlinks=False)
        elif source.is_file():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
        else:
            return False
    return True


def freeze(data: dict, execroot: Path, out: Path, package: str, name: str) -> tuple[int, list[str]]:
    """Fills `out` with the files and the commands of the probe `//package:name`.

    Says how many files and folders the three steps read, and what was missing.
    """
    graph = Actions(data)
    steps = graph.steps_of(f"//{package}:{name}")
    suffix = f"/{package}/{name}.rtb"
    bodies = [path for path in map(graph.path, steps["bodies"]["outputIds"]) if path.endswith(suffix)]
    if len(bodies) != 1:
        raise Broken(f"{len(bodies)} outputs of the bodies action end in {suffix}")
    folder = bodies[0].removesuffix(suffix)
    root, texts = out / "root", out / "steps"
    root.mkdir(parents=True)
    texts.mkdir()

    missing: list[str] = []
    read: set[str] = set()
    for step, action in steps.items():
        words = template(action["arguments"], f"{package}/src/main.rt", f"{folder}/{package}/{name}.", step)
        (texts / f"{step}.args").write_text("\n".join(words) + "\n", encoding="utf-8", newline="\n")
        own = (f"{package}/", f"{folder}/{package}/")
        read.update(path for path in graph.inputs(action) if not path.startswith(own) and path != f"{folder}/rattle")
    for path in sorted(read):
        if not _copy(execroot / path, root / path):
            missing.append(path)

    for crate in LIBRARY + UNSLICED:
        stem = f"{folder}/library/{crate}/{crate}"
        for extension in (*CODE, *CONTRACTS, "typing" if crate in UNSLICED else "theorem"):
            if not _copy(execroot / f"{stem}.{extension}", root / f"{stem}.{extension}"):
                missing.append(f"{stem}.{extension}")
        for extension in OPTIONAL:
            _copy(execroot / f"{stem}.{extension}", root / f"{stem}.{extension}")
        # A crate of the library has one object for both kinds of build.
        fast, small = root / f"{stem}.rto", root / f"{stem}.rts"
        if fast.is_file() and small.is_file() and not small.is_symlink() and filecmp.cmp(fast, small, shallow=False):
            small.unlink()
            small.symlink_to(fast.name)

    below = [Path(word).name.removesuffix(".rti") for word in steps["bodies"]["arguments"] if word.endswith(".rti")]
    (texts / "layout").write_text(f"BIN={folder}\nLIBRARY={','.join(LIBRARY)}\nDEPS={','.join(below)}\n",
                                  encoding="utf-8", newline="\n")
    return len(read), sorted(set(missing))


def _layout(steps: Path) -> dict[str, str]:
    try:
        lines = (steps / "layout").read_text(encoding="utf-8").splitlines()
    except OSError:
        return {}
    return {key: value for key, _, value in (line.partition("=") for line in lines)}


def _step_problems(root: Path, path: Path, step: str) -> list[str]:
    """What the command of a step names and the toolchain does not have."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return [f"toolchain/steps/{step}.args is missing"]
    words = text.rstrip("\n").split("\n")
    out = []
    if not text.endswith("\n") or words[0] != step:
        out.append(f"{step}.args does not begin with {step}, or does not end its last line")
    blanks = ["@NAME@", "--threads"] + ["@ROOT@"] * (step != "verdict") + ["@EXTRA@"] * (step == "theorem")
    out += [f"{step}.args has no {blank}" for blank in blanks if blank not in words]
    if not any(word.startswith("@OUT@.") for word in words):
        out.append(f"{step}.args has no @OUT@")
    logic = [word for before, word in zip([""] + words, words) if before == "--logic"]
    if step != "bodies" and not (logic and "--logic-hashes" in words and "--checked-logic" in words):
        out.append(f"{step}.args does not name the logic, its hashes and what was recorded of it")
    for before, word in zip([""] + words, words):
        if word.startswith(("@", "-")) or before in ("--threads", "--crate-name"):
            continue
        folder = word.partition("=")[2] if before == "--logic" else word if before == "--checked-logic" else None
        if folder is not None:
            if not folder or not (root / folder).is_dir():
                out.append(f"{step}.args names the folder {folder!r}, which is missing")
        elif "/" in word and not (root / word).is_file():
            out.append(f"{step}.args names {word}, which is missing")
        if before == "--contracts" and not (root / f"{word}.below").is_file():
            out.append(f"{step}.args needs {word}.below, which is missing")
    return out


def problems(home: Path) -> list[str]:
    """What a toolchain at `home` lacks to prove, build and run a program."""
    root, steps = home / "toolchain" / "root", home / "toolchain" / "steps"
    out = [f"bin/{name} is missing, or is no program" for name in COMMANDS
           if not ((home / "bin" / name).is_file() and os.access(home / "bin" / name, os.X_OK))]
    out += [f"{name} is missing" for name in TOP if not (home / name).is_file()]
    layout = _layout(steps)
    folder = layout.get("BIN", "")
    if not folder or folder.startswith("/") or ".." in folder.split("/") or not (root / folder).is_dir():
        return out + [f"toolchain/steps/layout gives no folder of the built files: {folder!r}"]
    if layout.get("LIBRARY", "").split(",") != list(LIBRARY):
        out.append("toolchain/steps/layout does not list the crates of the library")
    below = layout.get("DEPS", "").split(",")
    if not all(CRATE.fullmatch(it) for it in below) or not set(below) <= set(LIBRARY):
        out.append(f"toolchain/steps/layout names what a program is built on, and {layout.get('DEPS')!r} is not of the library")
    for step in STEPS.values():
        out += _step_problems(root, steps / f"{step}.args", step)
    for crate in LIBRARY + UNSLICED:
        for extension in (*CODE, *CONTRACTS, "typing" if crate in UNSLICED else "theorem"):
            if not (root / folder / "library" / crate / f"{crate}.{extension}").is_file():
                out.append(f"library/{crate}/{crate}.{extension} is missing")
    for place, _, names in os.walk(home):
        out += [f"{Path(place, name).relative_to(home).as_posix()} is a link to nothing"
                for name in names if Path(place, name).is_symlink() and not Path(place, name).exists()]
    return out


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _rows(path: Path, *names: str) -> list[dict]:
    """The lines of a file of the scripts, each with the names of its fields. A number stays one."""
    out = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        fields = line.split("\t")
        if len(fields) != len(names):
            raise Broken(f"{path}: line {number} has {len(fields)} field(s) and not {len(names)}")
        out.append({name: int(value) if value.isdigit() else value for name, value in zip(names, fields)})
    if not out:
        raise Broken(f"{path} is empty")
    return out


def _refusal(path: Path) -> dict:
    """How the compiler refused the program with the mistake: its first error, the place in the source, and the goal that it could not prove."""
    said = path.read_text(encoding="utf-8").splitlines()
    begins = [number for number, line in enumerate(said) if line.startswith("error")]
    first = said[begins[0] : begins[1] if len(begins) > 1 else None] if begins else []
    goal = next((line.strip() for line in first if line.lstrip().startswith("goal ")), "")
    # (the folder of the program is all that is kept of where it was: the rest is a temporary one)
    place = re.search(r"--> (?:.*/)?([^/]+/src/main\.rt:\d+:\d+)$", first[1]) if goal else None
    if place is None:
        raise Broken(f"{path}: the first error does not name a place and a goal")
    return {"error": first[0], "place": place[1], "goal": goal}


def record(package: Path, tried: list[Path], run: dict) -> dict:
    """The record of a run of the workflow `toolchain`, from what package.sh and each try.sh left."""
    lines = (package / "BUILD-INFO").read_text(encoding="utf-8").splitlines()
    systems = []
    for folder in [package / "try", *tried]:
        said = (folder / "system.txt").read_text(encoding="utf-8").strip()
        if (folder / "failures.txt").exists():
            raise Broken(f"something went wrong on {said}: {folder / 'failures.txt'} says what")
        # (a container has the kernel of its machine, and an image that the workflow names)
        about = {name: (folder / f"{name}.txt").read_text(encoding="utf-8").strip() for name in ("kernel", "image")
                 if name == "kernel" or (folder / "image.txt").exists()}
        systems.append({"system": said, **about, "commands": _rows(folder / "tried.tsv", "command", "seconds", "exit_status")})
    return {
        "schema": 1,
        "what": "the compiler of an earlier run with the library that it proved and compiled here, packed, and tried on "
                "systems that never saw the sources: guizo/toolchain/try.sh has the commands",
        "label": "MEASURED",
        "run": {name: run[name] for name in RUN_JSON_FIELDS.split(",")},
        "build_info": dict(line.split(": ", 1) for line in lines),
        "steps": _rows(package / "steps.tsv", "step", "seconds", "exit_status", "free_disk"),
        "files": _rows(package / "files.tsv", "file", "bytes", "sha256"),
        # (the first line of `du -k`, sorted by size, is the whole folder)
        "installed_kib": _rows(package / "sizes.txt", "kib", "path")[0]["kib"],
        "tried": systems,
        "refused": _refusal(package / "try/page-mistake.log"),
    }
