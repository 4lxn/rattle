# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Takes the libraries of crates.txt from a checkout of Open Rattle, or compares them with it.

Each source gets a note that says where it came from. Any other file is data of a test, and
stays as it is. Nothing else is changed here, so `--check` can take the note away and compare every file
with the origin, byte for byte. A change to a file is in EDITS, which this script makes, and the note of the
file says it.

Usage: python3 guizo/stack/take.py CHECKOUT_OF_OPEN_RATTLE [--commit COMMIT] [--check]
"""

from __future__ import annotations

import argparse
import io
import subprocess
import sys
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
# The files that get a note. The proved text of http's reader is an .rt file.
SOURCES = (".rs", ".rt")
COMMIT = "a0582d826dd6f805ca2345c12ac156852eceab3c"
# FILE: what the note says of the change, and the pairs of the text of the origin, which stands there once, and ours.
EDITS: dict[str, tuple[str, list[tuple[str, str]]]] = {
    "toml/src/tests.rs": (
        "this note was added, and a comment after each address of the example, for leak-scan",
        [
            ('  ip = "10.0.0.1"\n', '  ip = "10.0.0.1" # leakscan:allow private-ipv4\n'),  # leakscan:allow private-ipv4
            ('  ip = "10.0.0.2"\n', '  ip = "10.0.0.2" # leakscan:allow private-ipv4\n'),  # leakscan:allow private-ipv4
            ('Some("10.0.0.1"));\n', 'Some("10.0.0.1")); // leakscan:allow private-ipv4\n'),  # leakscan:allow private-ipv4
        ],
    ),
}
# A test formats the first of these and wants the second, so both have the same note, which names their folder.
ONE_NOTE = {f"ui/src/tests/golden/page.{it}.rs": "ui/src/tests/golden" for it in ("in", "out")}
# A test compares the code of this file with another one, and passes over comments that begin so.
INNER_NOTE = frozenset({"http/src/head.rt"})
# What a crate has beside src/ that its tests read.
BESIDE = {"ui": ["editor"]}
NOTE = """\
// SPDX-License-Identifier: Apache-2.0
//
// From Open Rattle (https://github.com/openrattleorg/rattle), {path}, commit
// {commit}, under Apache-2.0.
// Modified by the Guizo project: {changes}.

"""
ONLY_THE_NOTE = "this note was added, and nothing else changed"


def crates() -> list[str]:
    """The folders that crates.txt names."""
    lines = (HERE / "crates.txt").read_text(encoding="utf-8").splitlines()
    return [line.split(":")[0] for line in lines if line and not line.startswith("#")]


def folders_of(name: str) -> list[str]:
    return ["src", *BESIDE.get(name, [])]


def origin(checkout: Path, commit: str, names: list[str]) -> dict[str, bytes]:
    """The files of those crates at the commit, by their path under stack/."""
    folders = [f"stack/{name}/{folder}" for name in names for folder in folders_of(name)]
    done = subprocess.run(["git", "-C", str(checkout), "archive", commit, *folders], capture_output=True, check=True)
    with tarfile.open(fileobj=io.BytesIO(done.stdout)) as archive:
        return {it.name.removeprefix("stack/"): archive.extractfile(it).read() for it in archive if it.isfile()}


def ours(name: str, data: bytes, commit: str) -> bytes:
    """A file of the origin as it is here."""
    changes, edits = EDITS.get(name, (ONLY_THE_NOTE, []))
    for old, new in edits:
        if data.count(old.encode("utf-8")) != 1:
            raise SystemExit(f"{name} of the origin does not have {old!r} once: look at EDITS")
        data = data.replace(old.encode("utf-8"), new.encode("utf-8"))
    if not name.endswith(SOURCES):
        return data
    note = NOTE.format(path=f"stack/{ONE_NOTE.get(name, name)}", commit=commit, changes=changes)
    if name in INNER_NOTE:
        note = note.replace("//", "//!").replace("https://!", "https://")
    return note.encode("utf-8") + data


def differences(files: dict[str, bytes], names: list[str]) -> list[str]:
    """Where the folder and what this script would write do not agree."""
    here = {path.relative_to(HERE).as_posix() for name in names for folder in folders_of(name)
            for path in (HERE / name / folder).rglob("*") if path.is_file()}
    found = [f"{name} is not in the origin" for name in sorted(here - set(files))]
    found += [f"{name} is not here" for name in sorted(set(files) - here)]
    return found + [f"{name} is not what the origin has" for name in sorted(here & set(files))
                    if (HERE / name).read_bytes() != files[name]]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("--commit", default=COMMIT, help="a full commit id")
    parser.add_argument("--check", action="store_true", help="write nothing, and compare")
    args = parser.parse_args()
    names = crates()
    files = {name: ours(name, data, args.commit) for name, data in origin(args.checkout, args.commit, names).items()}
    if args.check:
        found = differences(files, names)
        print("\n".join(found) or f"{len(files)} files of {len(names)} libraries are those of the origin, but for the "
              f"notes and the edits of {len(EDITS)} file(s)")
        return 1 if found else 0
    for name, data in files.items():
        path = HERE / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    print(f"{len(files)} files of {len(names)} libraries")
    return 0


if __name__ == "__main__":
    sys.exit(main())
