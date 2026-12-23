# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Tracked paths that Git for Windows cannot check out.

Translated by the Guizo project from the check of Open Rattle, a modified version of Rattle maintained by
the Open Rattle contributors (https://github.com/openrattleorg/rattle): `.github/scripts/windows_paths.py`
and `.github/scripts/test_windows_paths.py` at commit b94634a9b8349d0854829228b49b74d6ac1ad92e, under
Apache-2.0. The rules are theirs. What changed: the paths come in as a list, so that the rules are tested
without a repository; the findings are returned, not printed in the forge's format; and KNOWN holds the
paths of the upstream base, which the fork keeps as upstream wrote them.

Windows refuses reserved device names (CON, PRN, AUX, NUL, COM0 to COM9 and LPT0 to LPT9, with or without
an extension), the characters < > : " \\ | ? * and the control characters, and names that end in a dot or
a space. Two paths that differ only in case are one path there, and a file cannot also be a folder. One
such path makes the whole checkout fail.
"""

from __future__ import annotations

import re
import subprocess

# The paths of the upstream base that Windows refuses. Renaming them would change upstream files, which
# the fork has not done. Never add a path here to let a change through: rename the new file instead.
KNOWN = frozenset(
    {
        "antt/crates/antt-refiner/src/con.rs",
        "antt/mathlib/third_party/mathlib/src/Names/Con.antt",
        "antt/port/cubical/overrides/Cubical.Hits.Pushout.Properties/pushout_iso*.antt",
        "antt/third_party/cubical/overrides/Cubical.Hits.Pushout.Properties/pushout_iso*.antt",
    }
)

RESERVED = frozenset({"CON", "PRN", "AUX", "NUL"} | {f"{kind}{number}" for kind in ("COM", "LPT") for number in range(10)})
BAD_CHARACTER = re.compile(r'[<>:"\\|?*\x00-\x1f]')
# What why_refused() can say. The program check_windows_paths says it in the same words.
REASONS = ("reserved device name", "character Windows refuses", "ends in a dot or a space")


def why_refused(part: str) -> str | None:
    """Why Windows refuses one part of a path, or None when it takes it."""
    if part.split(".")[0].upper() in RESERVED:
        return "reserved device name"
    if BAD_CHARACTER.search(part):
        return "character Windows refuses"
    if part.endswith((".", " ")):
        return "ends in a dot or a space"
    return None


def misspelled(paths: list[str]) -> dict[str, str]:
    """Each path with a part that Windows refuses, with the reason of the first such part."""
    reasons = ((path, next(filter(None, map(why_refused, path.split("/"))), None)) for path in paths)
    return {path: reason for path, reason in reasons if reason}


def asked(program: list[str], paths: list[str], timeout: float = 60) -> dict[str, str]:
    """What misspelled() gives, as the program check_windows_paths says it.

    The program is in guizo/programs and has a proof. It prints a line for each refused path, in the order
    of the list. A ValueError says that it ended in another way, or printed anything else.
    """
    data = b"".join(path.encode() + b"\0" for path in paths)
    done = subprocess.run(program, input=data, capture_output=True, timeout=timeout, check=False)
    rest, found = done.stdout, {}
    for path in paths:
        for reason in REASONS:
            line = f"{path}: {reason}: Windows cannot check this path out\n".encode()
            if rest.startswith(line):
                found[path], rest = reason, rest[len(line):]
                break
    if rest:
        raise ValueError(f"the program printed what is not about the next refused path: {rest[:200]!r}")
    if done.returncode != (2 if found else 0):
        raise ValueError(f"the program refused {len(found)} path(s) and ended with the exit status {done.returncode}")
    return found


def refused(paths: list[str], spelling: dict[str, str] | None = None) -> dict[str, str]:
    """Each path that Windows cannot check out, with the first reason found for it.

    `spelling` is what asked() gave for the paths. Without it, the rules above say it.
    """
    found = dict(misspelled(paths) if spelling is None else spelling)
    by_case: dict[str, list[str]] = {}
    for path in paths:
        by_case.setdefault(path.lower(), []).append(path)
    for group in by_case.values():
        if len(group) > 1:
            for path in group:
                found.setdefault(path, "differs from another path only in case")
    for key, group in by_case.items():
        parent = key.rpartition("/")[0]
        while parent:
            if parent in by_case:
                for path in by_case[parent] + group:
                    found.setdefault(path, "a file is also needed as a folder, ignoring case")
            parent = parent.rpartition("/")[0]
    return found


def problems(paths: list[str], known: frozenset[str] = KNOWN, spelling: dict[str, str] | None = None) -> list[str]:
    """Each refused path that is not known, and each known path that is no longer refused.

    With `spelling`, also each path about which the program and the rules above do not say the same.
    """
    if not paths:
        return ["no path was listed, so nothing was checked"]
    found = refused(paths, spelling)
    out = [f"{path}: {reason}: Windows cannot check this path out" for path, reason in sorted(found.items()) if path not in known]
    out += [f"{path}: known, and no longer refused: take it out of KNOWN" for path in sorted(known - found.keys())]
    if spelling is not None:
        rules = misspelled(paths)
        out += [f"{path}: the program says {spelling.get(path)!r} of its spelling, and the rule in Python {rules.get(path)!r}"
                for path in sorted(rules.keys() | spelling.keys()) if rules.get(path) != spelling.get(path)]
    return out
