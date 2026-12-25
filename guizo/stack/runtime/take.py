#!/usr/bin/env python3
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Takes the sources of `runtime` from Open Rattle, and says what changed here.

Each file that comes from there starts with a note of its project, its path and its commit. The rest has the
bytes of the origin, and then what `changes.patch` changes. So the difference between the two projects is one
file, and a new commit of the origin can be taken without losing what is ours.

Usage, in a checkout that has the commit of the origin (git fetch https://github.com/openrattleorg/rattle.git COMMIT):

    take.py check    compare src/ with the origin and changes.patch
    take.py write    write src/ again from the origin and changes.patch
    take.py record   write changes.patch from what src/ is now
    take.py ready    compare src/ready.rs with ready/src/ready.rt, and this needs no commit of the origin

src/ready.rs is ours. It is ready/src/ready.rt, which is proved, without its contracts. `write` and `record` write it.
"""

import difflib
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REPOSITORY = "https://github.com/openrattleorg/rattle"
COMMIT = "a0582d826dd6f805ca2345c12ac156852eceab3c"
FOLDER = "stack/runtime"
HERE = Path(__file__).resolve().parent
PATCH = HERE / "changes.patch"
# What is not said here was not changed.
CHANGED = {
    "src/executor.rs": "the queue and the generations are those of `ready`",
    "src/lib.rs": "it has the modules `branches` and `ready`, and says that there is UDP and what a panic does",
    "src/net.rs": "it has the module `udp`",
    "src/future.rs": "the table of what is cancel-safe names `UdpSocket` and `select!`",
    "src/tests.rs": "it has the tests of `branches` and `udp`",
}

NOTE = """\
// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Open Rattle contributors
//
// From Open Rattle, {repository},
// {path}, commit {commit}, under Apache-2.0.
// Modified by the Guizo project: {what}.

"""


def git(*words: str) -> bytes:
    return subprocess.run(["git", "-C", str(HERE), *words], check=True, capture_output=True).stdout


def origin() -> dict[str, str]:
    """Each source of the origin, with its note, by its path in this folder."""
    names = git("ls-tree", "-r", "--name-only", "--full-tree", COMMIT, f"{FOLDER}/src").decode().splitlines()
    out = {}
    for path in names:
        name = path.removeprefix(f"{FOLDER}/")
        what = CHANGED.get(name)
        what = f"this note was added, and {what}" if what else "this note was added, and nothing else changed"
        note = NOTE.format(repository=REPOSITORY, path=path, commit=COMMIT, what=what)
        out[name] = note + git("show", f"{COMMIT}:{path}").decode("utf-8")
    if not out:
        raise SystemExit(f"error: {COMMIT} has no {FOLDER}/src")
    return out


def put(files: dict[str, str], folder: Path) -> None:
    for name, text in files.items():
        target = folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")


def difference(files: dict[str, str]) -> str:
    """What this folder has in place of the origin's files, as a patch."""
    out = []
    for name, text in sorted(files.items()):
        ours = (HERE / name).read_text(encoding="utf-8")
        if ours != text:
            out += difflib.unified_diff(text.splitlines(True), ours.splitlines(True), f"a/{name}", f"b/{name}")
    return "".join(out)


def without_contracts() -> str:
    """ready/src/ready.rt as Rust: with no clause, no `ghost` line and no `derive(Drop)`, which is for Rattle only."""
    text = (HERE / "ready/src/ready.rt").read_text(encoding="utf-8")
    text = re.sub(r"^ *(requires|ensures) .*\}\n", "", text, flags=re.M)
    text = re.sub(r"^ghost \{.*\};\n\n", "", text, flags=re.M)
    text = re.sub(r"^#\[derive\(Drop\)\]\n", "", text, flags=re.M)
    return re.sub(r"\n +\{\n", " {\n", text)


def main() -> int:
    command = sys.argv[1] if len(sys.argv) == 2 else ""
    if command not in ("check", "write", "record", "ready"):
        print(__doc__, file=sys.stderr)
        return 2
    ready = HERE / "src/ready.rs"
    if command in ("write", "record"):
        ready.write_text(without_contracts(), encoding="utf-8", newline="\n")
    elif not ready.exists() or ready.read_text(encoding="utf-8") != without_contracts():
        print("error: src/ready.rs is not ready/src/ready.rt without its contracts", file=sys.stderr)
        return 1
    if command == "ready":
        print("src/ready.rs is ready/src/ready.rt without its contracts.")
        return 0
    files = origin()
    if command == "write":
        put(files, HERE)
        if PATCH.exists() and PATCH.stat().st_size:
            with tempfile.TemporaryDirectory() as folder:
                put(files, Path(folder))
                subprocess.run(["git", "apply", "--unidiff-zero", str(PATCH)], cwd=folder, check=True)
                put({name: (Path(folder) / name).read_text(encoding="utf-8") for name in files}, HERE)
        return 0
    found = difference(files)
    if command == "record":
        PATCH.write_text(found, encoding="utf-8", newline="\n")
        return 0
    if found != (PATCH.read_text(encoding="utf-8") if PATCH.exists() else ""):
        print("error: src/ is not the origin with changes.patch", file=sys.stderr)
        return 1
    changed = found.count("\n+++ ") + found.startswith("+++ ")
    print(f"{len(files)} files are those of {COMMIT}, and changes.patch has what differs in {changed} of them.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
