# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Loads and validates an upstream registry (a TOML file with [[upstream]] tables).

The registry is the machine readable half of UPSTREAMS.md: one entry per project, protocol,
standard, paper or audit that the project tracks. Validation is strict on purpose, so that a
typo in an enumeration or a missing field fails the build instead of rotting silently.
"""

from __future__ import annotations

import datetime
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

KINDS = frozenset({"project", "protocol", "standard", "paper", "audit", "dataset"})
RELATIONS = frozenset(
    {
        "base",
        "reference",
        "port-candidate",
        "specification",
        "verification-tool",
        "attack-literature",
        "competitor",
        "policy",
    }
)
CADENCES = frozenset({"daily", "weekly", "monthly", "quarterly"})
PRIORITIES = frozenset({"P0", "P1", "P2"})
# The fact labels of the project charter. A registry entry says how its own facts were established.
LABELS = frozenset(
    {
        "VERIFIED",
        "MEASURED",
        "FORMALLY PROVEN",
        "DOCUMENTED UPSTREAM",
        "ASSUMPTION",
        "HYPOTHESIS",
        "EXPERIMENTAL",
        "UNKNOWN",
        "REJECTED",
        "DEPRECATED",
    }
)
REQUIRED = (
    "id",
    "name",
    "kind",
    "url",
    "repo",
    "license",
    "relation",
    "area",
    "priority",
    "cadence",
    "classification",
    "last_checked",
    "notes",
)
OPTIONAL = ("base_commit", "gone")

_ID = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
_REPO = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
_SPDX_ID = re.compile(r"^[A-Za-z0-9.+-]+$")
_COMMIT = re.compile(r"^[0-9a-f]{40}$")
_SPDX_OPERATORS = frozenset({"OR", "AND", "WITH"})


@dataclass(frozen=True)
class Upstream:
    """One validated registry entry."""

    id: str
    name: str
    kind: str
    url: str
    repo: str
    license: str
    relation: str
    area: str
    priority: str
    cadence: str
    classification: str
    last_checked: str
    notes: str
    base_commit: str = ""
    gone: str = ""


def license_ids(expression: str) -> list[str]:
    """The licence identifiers named by a simple SPDX expression, without operators."""
    words = expression.replace("(", " ").replace(")", " ").split()
    return [word for word in words if word not in _SPDX_OPERATORS]


def license_ok(expression: str) -> bool:
    if expression in ("n/a", "UNKNOWN"):
        return True
    words = expression.replace("(", " ").replace(")", " ").split()
    if not words or len(words) % 2 == 0:
        return False
    for index, word in enumerate(words):
        if index % 2 == 0:
            if word in _SPDX_OPERATORS or not _SPDX_ID.match(word):
                return False
        elif word not in _SPDX_OPERATORS:
            return False
    return True


def date_ok(text: str) -> bool:
    try:
        return datetime.date.fromisoformat(text).isoformat() == text
    except ValueError:
        return False


def validate(document: object, *, require_base: bool) -> tuple[list[Upstream], list[str]]:
    """Checks a parsed registry. Returns the valid entries and every problem found."""
    errors: list[str] = []
    if not isinstance(document, dict):
        return [], ["the registry is not a TOML table"]
    if document.get("schema") != 1:
        errors.append("schema must be 1")
    unknown_top = sorted(set(document) - {"schema", "upstream"})
    if unknown_top:
        errors.append(f"unknown top level keys: {', '.join(unknown_top)}")
    raw = document.get("upstream", [])
    if not isinstance(raw, list) or not raw:
        errors.append("there is no [[upstream]] entry")
        return [], errors

    entries: list[Upstream] = []
    seen: set[str] = set()
    for position, item in enumerate(raw, start=1):
        if not isinstance(item, dict):
            errors.append(f"entry {position}: not a table")
            continue
        where = f"entry {position} ({item.get('id', '?')})"
        problems: list[str] = []
        for key in REQUIRED:
            if key not in item:
                problems.append(f"missing key {key}")
            elif not isinstance(item[key], str):
                problems.append(f"{key} must be a string")
        for key in sorted(set(item) - set(REQUIRED) - set(OPTIONAL)):
            problems.append(f"unknown key {key}")
        for key in OPTIONAL:
            if key in item and not isinstance(item[key], str):
                problems.append(f"{key} must be a string")
        if problems:
            errors.extend(f"{where}: {problem}" for problem in problems)
            continue

        entry = Upstream(**{key: item[key] for key in REQUIRED}, **{key: item[key] for key in OPTIONAL if key in item})
        if not _ID.match(entry.id):
            problems.append("id must be lower case words joined by dashes")
        if entry.id in seen:
            problems.append("duplicate id")
        seen.add(entry.id)
        if not entry.name.strip():
            problems.append("name is empty")
        if entry.kind not in KINDS:
            problems.append(f"kind {entry.kind!r} is not one of {sorted(KINDS)}")
        if entry.relation not in RELATIONS:
            problems.append(f"relation {entry.relation!r} is not one of {sorted(RELATIONS)}")
        if entry.cadence not in CADENCES:
            problems.append(f"cadence {entry.cadence!r} is not one of {sorted(CADENCES)}")
        if entry.priority not in PRIORITIES:
            problems.append(f"priority {entry.priority!r} is not one of {sorted(PRIORITIES)}")
        if entry.classification not in LABELS:
            problems.append(f"classification {entry.classification!r} is not a fact label")
        if not entry.url.startswith("https://"):
            problems.append("url must start with https://")
        if entry.repo and not _REPO.match(entry.repo):
            problems.append("repo must be owner/name or empty")
        if not license_ok(entry.license):
            problems.append(f"license {entry.license!r} is not an SPDX expression, n/a or UNKNOWN")
        if not date_ok(entry.last_checked):
            problems.append("last_checked must be a date written YYYY-MM-DD")
        if "gone" in item and not date_ok(entry.gone):
            problems.append("gone must be a date written YYYY-MM-DD")
        if entry.gone and (entry.relation == "base" or not entry.repo):
            problems.append("gone is only for a repository other than the base")
        if not entry.area.strip():
            problems.append("area is empty")
        if not entry.notes.strip():
            problems.append("notes is empty")
        if entry.relation == "base":
            if not entry.repo:
                problems.append("the base upstream needs a repo")
            if not _COMMIT.match(entry.base_commit):
                problems.append("the base upstream needs base_commit, a full commit id")
        elif entry.base_commit:
            problems.append("base_commit is only for the base upstream")
        if problems:
            errors.extend(f"{where}: {problem}" for problem in problems)
        else:
            entries.append(entry)

    bases = [entry.id for entry in entries if entry.relation == "base"]
    if require_base and len(bases) != 1:
        errors.append(f"exactly one upstream must have relation base, found {len(bases)}")
    if not require_base and bases:
        errors.append(f"this registry may not have a base upstream, found {', '.join(bases)}")
    return entries, errors


def load(path: Path, *, require_base: bool) -> tuple[list[Upstream], list[str]]:
    """Reads and validates a registry file."""
    try:
        document = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as problem:
        return [], [f"{path.name}: {problem}"]
    return validate(document, require_base=require_base)
