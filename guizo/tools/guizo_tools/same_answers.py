# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0
"""Compares a program in Guizo with the Python rule that it was written from.

`check_windows_paths` has a proof that it says what `specs/Rules.antt` says. Nothing proves that
those rules are the ones of `windows_paths.py`, which people read and wrote twice. So this gives the
program and the Python rule the same lists of paths, and asks for the same lines and the same exit
status. A comparison can miss a difference. It is here to find one, and not to show that there is none.

The program has the rules about the spelling of a path. The two rules of `windows_paths.refused` that
look at more than one path, about upper case and about folders, are still in Python only.
"""

from __future__ import annotations

import random
import subprocess
from collections.abc import Iterable, Iterator
from pathlib import Path

from . import windows_paths

EMPTY = b"no path was listed, so nothing was checked\n"
# What the program is given when nobody asks for more.
ROUNDS, SEED = 2000, 20261222
# Most names that Windows refuses are near one that it takes, so a drawn path is made of these.
PIECES = (
    *("con", "Con", "CON", "prn", "aux", "nul", "com", "lpt", "COM", "Lpt", "co", "n", "a", "x", "naïve", "ſ", "ı"),
    *"0123456789",
    *("0", "9", "¹", "²", "."),
    *(".", "..", " ", "/", "/", "/", "-", "_", "~", "\x1f", "\x7f", "\t", "\n"),
    *'<>:"\\|?*',
)


def expected(data: bytes) -> tuple[int, bytes]:
    """The exit status and the lines that the Python rule gives for a list of paths."""
    if not data:
        return 2, EMPTY
    out = []
    for path in data.split(b"\0"):
        # A path that is not UTF-8 goes through Python and back with the same bytes.
        parts = path.decode("utf-8", "surrogateescape").split("/")
        reason = next(filter(None, map(windows_paths.why_refused, parts)), None)
        if reason:
            out.append(path + f": {reason}: Windows cannot check this path out\n".encode())
    return (2 if out else 0), b"".join(out)


def chosen() -> Iterator[bytes]:
    """Lists that a person chose, each with a reason to go wrong."""
    yield from (b"", b"\0", b"\0\0\0", b"/", b"//\0", b"a", b"a\0", b"con", b"a\0con", b"con\0a", b"con\0con\0")
    names = sorted(windows_paths.RESERVED)
    stems = [*names, *(name[:-1] for name in names), *(f"{name}0" for name in names), *(f"x{name}" for name in names)]
    for stem in stems:
        for name in (stem, stem.lower(), stem.capitalize(), f"{stem}.txt", f"{stem}.tar.gz", f"{stem} .txt", f".{stem}"):
            yield b"\0".join(path.encode() for path in (name, f"{name}/a", f"a/{name}", f"a/{name}/b", f"{name}:")) + b"\0"
    for byte in range(1, 256):
        one = bytes([byte])
        yield b"\0".join((one, one + b"a", b"a" + one, b"a" + one + b"b", b"a/" + one + b"/b", b"com" + one, b"con" + one)) + b"\0"
    yield b"a/" * 5000 + b"con\0" + b"b" * 70000 + b".\0"


def drawn(rounds: int, seed: int) -> Iterator[bytes]:
    """Lists drawn from PIECES, the same ones for the same seed."""
    # Not for a secret: the seed makes a failure repeat.
    draw = random.Random(seed)
    for _ in range(rounds):
        paths = ["".join(draw.choices(PIECES, k=draw.randint(0, 9))).encode() for _ in range(draw.randint(1, 30))]
        yield b"\0".join(paths) + draw.choice((b"", b"\0"))


def tracked(root: Path) -> Iterator[bytes]:
    """The files of this repository, as the check gives them to the program."""
    yield subprocess.run(["git", "-C", str(root), "ls-files", "-z"], capture_output=True, check=True).stdout


def lists(root: Path, rounds: int, seed: int) -> Iterator[tuple[str, Iterable[bytes]]]:
    """The lists to compare, by the name of their kind."""
    yield "chosen lists", chosen()
    yield f"lists drawn with the seed {seed}", drawn(rounds, seed)
    yield "the files of this repository", tracked(root)


def difference(command: list[str], data: bytes, timeout: float = 60) -> str | None:
    """How the program's answer to a list differs from the Python one, or None."""
    done = subprocess.run(command, input=data, capture_output=True, timeout=timeout, check=False)
    status, lines = expected(data)
    if done.returncode == status and done.stdout == lines:
        return None
    if done.returncode != status:
        return f"for {_short(data)} the exit status is {done.returncode}, and in Python it is {status}"
    ours, theirs = done.stdout.split(b"\n"), lines.split(b"\n")
    at = next(i for i in range(max(len(ours), len(theirs))) if ours[i : i + 1] != theirs[i : i + 1])
    return f"for {_short(data)} line {at + 1} is {_short(b''.join(ours[at : at + 1]))}, and in Python it is {_short(b''.join(theirs[at : at + 1]))}"


def _short(data: bytes, most: int = 200) -> str:
    return repr(data) if len(data) <= most else f"{data[:most]!r}... ({len(data)} bytes)"


def differences(command: list[str], lists: Iterable[bytes], most: int = 5) -> tuple[int, list[str]]:
    """How many lists were compared, and the first differences. It stops at the last one it keeps."""
    count, found = 0, []
    for data in lists:
        count += 1
        difference_found = difference(command, data)
        if difference_found:
            found.append(difference_found)
            if len(found) == most:
                break
    return count, found
