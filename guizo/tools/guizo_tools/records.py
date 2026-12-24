# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""The records of the runs, in guizo/measurements, and the last one of a kind.

A record is a file KIND-run-NUMBER.json, where the number is that of the run on the forge. Some have a word more
behind the number. The numbers grow with time, so the record with the greatest is the last. What reads the last
record, and not one that it names, says what is true today without an edit when a new record comes.
"""

from __future__ import annotations

import json
import re
import tomllib
from collections.abc import Iterator
from functools import lru_cache
from pathlib import Path
from typing import Any

FOLDER = "guizo/measurements"
RELEASED = "guizo/toolchain/released.toml"


@lru_cache(maxsize=256)
def _read(path: Path, _size: int, _changed: int) -> dict:
    text = path.read_text(encoding="utf-8")
    return json.loads(text) if path.suffix == ".json" else tomllib.loads(text)


def load(path: Path) -> dict:
    """A file of JSON or of TOML. It is read again only when it changed. Nobody may write into what this gives."""
    about = path.stat()
    return _read(path, about.st_size, about.st_mtime_ns)


def number(name: str) -> int:
    """The number of the run that a record is of."""
    found = re.search(r"-run-(\d+)", name)
    if not found:
        raise ValueError(f"{name} is not the name of a record of a run")
    return int(found[1])


def at(found: Any, place: str) -> Any:
    """What stands at a place: the names of the keys, with dots between them. In a list, a key is asked of each entry."""
    for key in place.split("."):
        found = [it[key] for it in found] if isinstance(found, list) else found[key]
    return found


def has(record: dict, place: str) -> bool:
    try:
        at(record, place)
    except (KeyError, TypeError):
        return False
    return True


def released(root: Path) -> dict:
    """The record of the run that packed the compiler that the site offers."""
    return load(root / FOLDER / load(root / RELEASED)["record"])


def of_the_kind(root: Path, kind: str) -> Iterator[tuple[str, dict]]:
    """The records of a kind, the last one first."""
    names = [it.name for it in (root / FOLDER).glob(f"{kind}-run-*.json")]
    for name in sorted(names, key=number, reverse=True):
        yield name, load(root / FOLDER / name)


def newest(root: Path, kind: str, place: str | None = None, compiler: str | None = None) -> tuple[str, dict]:
    """The last record of a kind, with its name. With `place`, it has to have something there. With `compiler`, which
    names a place too, every compiler named there has to be the one that the site offers."""
    offered = {released(root)["build_info"]["compiler_sha256"]} if compiler else set()

    def fits(record: dict) -> bool:
        if place and not has(record, place):
            return False
        if not compiler:
            return True
        asked = at(record, compiler) if has(record, compiler) else []
        return (set(asked) if isinstance(asked, list) else {asked}) == offered

    for name, record in of_the_kind(root, kind):
        if fits(record):
            return name, record
    wanted = [f"the kind {kind}", *([f"with {place}"] if place else []), *(["of the compiler that the site offers"] if compiler else [])]
    raise LookupError(f"{FOLDER} has no record of {' '.join(wanted)}")


def chosen(root: Path, wanted: str | dict) -> tuple[str, dict]:
    """A record that a list names: by its file, or as the one that released.toml has under a key, `{ released = KEY }`,
    or as the last one of a kind, `{ newest = KIND }`, with `has` for a place that it must have, and with `compiler` for
    the place of a compiler that has to be the one that the site offers."""
    if isinstance(wanted, dict) and set(wanted) == {"released"}:
        wanted = load(root / RELEASED)[wanted["released"]]
    if isinstance(wanted, str):
        return wanted, load(root / FOLDER / wanted)
    if unknown := set(wanted) - {"newest", "has", "compiler"}:
        raise ValueError(f"a record cannot be chosen by {', '.join(sorted(unknown))}")
    return newest(root, wanted["newest"], wanted.get("has"), wanted.get("compiler"))


def day(record: dict) -> str:
    """The day on which the run of a record began, in UTC."""
    return record["run"]["createdAt"][:10]


def last_day(root: Path) -> str:
    """The day of the last run that has a record."""
    kinds = {it.name.partition("-run-")[0] for it in (root / FOLDER).glob("*-run-*.json")}
    return max(day(record) for kind in kinds for _, record in of_the_kind(root, kind) if has(record, "run.createdAt"))
