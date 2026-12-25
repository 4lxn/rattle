# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Loads and checks the registry of ports (a TOML file with [[port]] tables).

The registry is the provenance record that PORTING_POLICY.md asks for: one entry per component that
came from another project. Each entry is compared with the files that it is about. So it cannot name
a commit that the files do not name, and it cannot forget a program that uses the component.
"""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Iterable

from .registry import LABELS, Upstream, date_ok, license_ok

# The levels of PORTING_POLICY.md, from the lowest to the highest.
LEVELS = ("PORTED", "VALIDATED", "PROVEN")
TEXTS = (
    "name",
    "origin",
    "commit",
    "licence",
    "licence_file",
    "changes",
    "level",
    "property",
    "classification",
    "ported",
    "compared",
)
LISTS = ("paths", "evidence", "used_by")
FLAGS = ("cryptographic",)
# The Bazel module that holds the ports. A label starts at its folder.
PROGRAMS = "guizo/programs"
# The libraries that the compiler builds without Bazel. They are written in Rust, and have no proof.
LIBRARIES = "guizo/stack"
# The command in the style of Cargo, which is a script and its tests.
COMMANDS = "guizo/cargo"
# The files of a port that must say where they came from. A script without a suffix is one too.
SOURCES = frozenset({".rt", ".antt", ".rs", ".py", ".sh"})
# The notice of the fork, which names what came from other projects.
NOTICE = "guizo/NOTICE"

_NAME = re.compile(r"^[a-z0-9]+(_[a-z0-9]+)*$")
_COMMIT = re.compile(r"^[0-9a-f]{40}$")


@dataclass(frozen=True)
class Port:
    """One entry whose fields are well formed."""

    name: str
    origin: str
    commit: str
    licence: str
    licence_file: str
    changes: str
    level: str
    property: str
    classification: str
    ported: str
    compared: str
    paths: list[str]
    evidence: list[str]
    used_by: list[str]
    cryptographic: bool


def _shape(item: dict) -> list[str]:
    """What is wrong with the keys of an entry and with the kind of value that each one has."""
    problems = [f"missing key {key}" for key in (*TEXTS, *LISTS, *FLAGS) if key not in item]
    problems += [f"unknown key {key}" for key in sorted(set(item) - {*TEXTS, *LISTS, *FLAGS})]
    problems += [f"{key} must be a string" for key in TEXTS if key in item and not isinstance(item[key], str)]
    problems += [f"{key} must be true or false" for key in FLAGS if key in item and not isinstance(item[key], bool)]
    for key in LISTS:
        value = item.get(key, [])
        if not isinstance(value, list) or not all(isinstance(one, str) for one in value):
            problems.append(f"{key} must be a list of strings")
        elif len(set(value)) != len(value):
            problems.append(f"{key} names something twice")
    return problems


def _fields(port: Port, origins: dict[str, Upstream]) -> list[str]:
    """What is wrong with the values of an entry, before any file is read."""
    problems = []
    if not _NAME.match(port.name):
        problems.append("name must be lower case words joined by underscores")
    if not _COMMIT.match(port.commit):
        problems.append("commit must be a full commit id")
    if port.licence in ("n/a", "UNKNOWN") or not license_ok(port.licence):
        problems.append(f"licence {port.licence!r} is not an SPDX expression")
    if port.origin not in origins:
        problems.append(f"origin {port.origin!r} is not in the registry of upstreams")
    elif origins[port.origin].license not in ("UNKNOWN", port.licence):
        problems.append(f"licence {port.licence!r} is not the origin's, {origins[port.origin].license!r}")
    if port.level not in LEVELS:
        problems.append(f"level {port.level!r} is not one of {', '.join(LEVELS)}")
    if port.level == "PROVEN" and not port.property.strip():
        problems.append("a port that is PROVEN must name the property")
    if port.classification not in LABELS:
        problems.append(f"classification {port.classification!r} is not a fact label")
    elif port.cryptographic and port.classification != "EXPERIMENTAL":
        problems.append("a cryptographic port is EXPERIMENTAL, whatever its level")
    for key in ("ported", "compared"):
        if not date_ok(getattr(port, key)):
            problems.append(f"{key} must be a date written YYYY-MM-DD")
    if date_ok(port.ported) and date_ok(port.compared) and port.compared < port.ported:
        problems.append("compared is before ported")
    if not port.changes.strip():
        problems.append("changes is empty")
    problems += [f"{key} is empty" for key in ("paths", "evidence") if not getattr(port, key)]
    return problems


def _exists(root: Path, name: str) -> bool:
    path = PurePosixPath(name)
    if "\\" in name or ".." in path.parts or path.is_absolute() or PureWindowsPath(name).is_absolute():
        return False
    return (root / path).exists()


def used_by(root: Path, folder: str) -> list[str]:
    """The other crates of the module whose BUILD.bazel names the crate in `folder`, at any depth.

    A crate inside `folder` came with the port, so it is not another one.
    """
    label = folder.removeprefix(f"{PROGRAMS}/")
    named = re.compile(rf'"(@guizo_programs)?//{re.escape(label)}(:[^"]*)?"')
    found = []
    for build in sorted((root / PROGRAMS).rglob("BUILD.bazel")):
        crate = build.parent.relative_to(root).as_posix()
        rules = re.sub(r"(?m)^\s*#.*$", "", build.read_text(encoding="utf-8"))
        if not f"{crate}/".startswith(f"{folder}/") and named.search(rules):
            found.append(crate)
    return found


def _is_component(root: Path, folder: str) -> bool:
    """Whether a port can live in `folder`: a crate of the module, a library, or the command."""
    parent = PurePosixPath(folder).parent.as_posix()
    if parent == PROGRAMS:
        return (root / folder / "BUILD.bazel").is_file()
    if parent == LIBRARIES:
        return (root / folder / "src/lib.rs").is_file()
    return folder == COMMANDS


def _is_source(path: Path) -> bool:
    if not path.is_file():
        return False
    if path.suffix:
        return path.suffix in SOURCES
    with path.open("rb") as file:
        return file.read(2) == b"#!"


def uses_library(root: Path, crate: str, folder: str) -> bool:
    """Whether a source of the library in `crate` names the one in `folder`, as `name::` does.

    A library has no BUILD.bazel. A module can have the name of a library, so this can say that a declared
    user is one, and can't find a user that nobody declared.
    """
    name = PurePosixPath(folder).name.replace("-", "_")
    named = re.compile(rf"(?<![\w:]){re.escape(name)}::")
    sources = sorted((root / crate).rglob("*.rs"))
    return any(named.search(re.sub(r"(?m)//.*$", "", path.read_text(encoding="utf-8"))) for path in sources)


def _files(root: Path, port: Port, origins: dict[str, Upstream]) -> list[str]:
    """Where an entry and the files that it is about do not agree."""
    files = [port.licence_file, *port.evidence]
    problems = [f"{name!r} is not a path of this repository" for name in (*files, *port.paths) if not _exists(root, name)]
    problems = problems or [f"{name!r} is not a file" for name in files if not (root / name).is_file()]
    if problems:
        return problems
    users: set[str] = set()
    repo = origins[port.origin].repo
    for folder in port.paths:
        if not _is_component(root, folder):
            problems.append(f"{folder} is not a crate of {PROGRAMS}, a library of {LIBRARIES} or {COMMANDS}")
            continue
        sources = [path for path in sorted((root / folder).rglob("*")) if _is_source(path)]
        if not sources:
            problems.append(f"{folder} has no source file")
        for path in sources:
            text = path.read_text(encoding="utf-8")
            if repo not in text or port.commit not in text:
                problems.append(f"{path.relative_to(root).as_posix()} does not name {repo} and the commit {port.commit}")
        if PurePosixPath(folder).parent.as_posix() == PROGRAMS:
            users.update(used_by(root, folder))
        else:
            users.update(crate for crate in port.used_by if _exists(root, crate) and uses_library(root, crate, folder))
    notice = (root / NOTICE).read_text(encoding="utf-8") if (root / NOTICE).is_file() else ""
    problems += [f"{NOTICE} does not name {name}" for name in (repo, *port.paths) if name not in notice]
    problems += [f"used_by lacks {crate}, whose BUILD.bazel names it" for crate in sorted(users - set(port.used_by))]
    problems += [f"used_by has {crate}, which does not name it" for crate in sorted(set(port.used_by) - users)]
    return problems


def validate(document: object, upstreams: Iterable[Upstream], root: Path) -> tuple[list[Port], list[str]]:
    """Checks a parsed registry against the tree at `root`. Returns the good entries and every problem."""
    if not isinstance(document, dict):
        return [], ["the registry is not a TOML table"]
    errors = []
    if document.get("schema") != 1:
        errors.append("schema must be 1")
    unknown_top = sorted(set(document) - {"schema", "port"})
    if unknown_top:
        errors.append(f"unknown top level keys: {', '.join(unknown_top)}")
    raw = document.get("port", [])
    if not isinstance(raw, list) or not raw:
        return [], [*errors, "there is no [[port]] entry"]

    origins = {upstream.id: upstream for upstream in upstreams}
    ports: list[Port] = []
    seen: set[str] = set()
    for position, item in enumerate(raw, start=1):
        if not isinstance(item, dict):
            errors.append(f"entry {position}: not a table")
            continue
        problems = _shape(item)
        if not problems:
            port = Port(**item)
            problems = _fields(port, origins) or _files(root, port, origins)
            taken = sorted({port.name, *port.paths} & seen)
            problems += [f"{one} is in an entry before this one" for one in taken]
            seen.update({port.name, *port.paths})
        if problems:
            errors.extend(f"entry {position} ({item.get('name', '?')}): {problem}" for problem in problems)
        else:
            ports.append(port)
    return ports, errors


def load(path: Path, upstreams: Iterable[Upstream], root: Path) -> tuple[list[Port], list[str]]:
    """Reads a registry of ports and checks it against the tree at `root`."""
    try:
        document = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as problem:
        return [], [f"{path.name}: {problem}"]
    return validate(document, upstreams, root)
