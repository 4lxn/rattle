# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Provenance guard: keeps the fork honest about what it changed in upstream files.

The fork keeps its own material under a few owned paths. Everything else came from the upstream
base commit. This guard fails when:

- a file outside the owned paths differs from the base and the policy file does not declare it;
- the policy declares a divergence that does not exist (a stale entry);
- an owned path already existed upstream (an upstream file may not be relabelled as ours);
- a modified upstream file lost a copyright or licence line that the base had;
- a modified upstream file lacks the notice that says the fork changed it (Apache-2.0, section 4b);
- a licence or notice file was deleted, or lost any of its original lines.

It is an engineering check, not legal advice.
"""

from __future__ import annotations

import posixpath
import re
import subprocess
import tomllib
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

KINDS = frozenset({"added", "modified", "deleted"})
_STATUS = {"A": "added", "M": "modified", "D": "deleted", "T": "modified"}
_NOTICE_LINE = re.compile(r"copyright|spdx-license-identifier|\(c\)|©", re.IGNORECASE)
_PROTECTED_NAME = re.compile(r"^(licen[cs]e|notice|copying|copyright|patents)([.-].*)?$", re.IGNORECASE)


@dataclass(frozen=True)
class Divergence:
    path: str
    kind: str
    reason: str


@dataclass(frozen=True)
class Policy:
    base_tag: str
    base_commit: str
    owned: tuple[str, ...]
    marker: str
    divergences: tuple[Divergence, ...]


def paths_of(item: dict) -> list[str]:
    """The files of one [[divergence]]: `path` names one, and `paths` several that differ for one reason."""
    return item["paths"] if "paths" in item else [item["path"]]


def reasons_of(document: dict) -> dict[str, str]:
    """Why each file differs from the base, as the policy says it."""
    return {path: item["reason"] for item in document.get("divergence", []) for path in paths_of(item)}


def parse_policy(document: object) -> tuple[Policy | None, list[str]]:
    """Checks the policy file's shape."""
    errors: list[str] = []
    if not isinstance(document, dict):
        return None, ["the policy is not a TOML table"]
    if document.get("schema") != 1:
        errors.append("schema must be 1")
    text = {}
    for key in ("base_tag", "base_commit", "modification_marker"):
        value = document.get(key)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"{key} must be a non-empty string")
        text[key] = value if isinstance(value, str) else ""
    if text["base_commit"] and not re.fullmatch(r"[0-9a-f]{40}", text["base_commit"]):
        errors.append("base_commit must be a full commit id")
    owned = document.get("owned")
    if not isinstance(owned, list) or not owned or not all(isinstance(item, str) and item for item in owned):
        errors.append("owned must be a non-empty list of paths")
        owned = []
    for item in owned:
        if item.startswith("/") or ".." in item.split("/"):
            errors.append(f"owned path {item!r} must be relative and may not climb")
    divergences: list[Divergence] = []
    seen: set[str] = set()
    for position, item in enumerate(document.get("divergence", []), start=1):
        if not isinstance(item, dict) or set(item) not in ({"path", "kind", "reason"}, {"paths", "kind", "reason"}):
            errors.append(f"divergence {position}: needs exactly the keys kind, reason, and either path or paths")
            continue
        if not isinstance(item.get("paths", [""]), list) or not paths_of(item):
            errors.append(f"divergence {position}: paths must be a list, and not an empty one")
            continue
        if not all(isinstance(text, str) and text.strip() for text in (*paths_of(item), item["kind"], item["reason"])):
            errors.append(f"divergence {position}: each path, kind and reason must be non-empty strings")
            continue
        if item["kind"] not in KINDS:
            errors.append(f"divergence {position}: kind {item['kind']!r} is not one of {sorted(KINDS)}")
        for path in paths_of(item):
            if path in seen:
                errors.append(f"divergence {position}: {path} is declared twice")
            seen.add(path)
            divergences.append(Divergence(path, item["kind"], item["reason"]))
    if errors:
        return None, errors
    return Policy(text["base_tag"], text["base_commit"], tuple(owned), text["modification_marker"], tuple(divergences)), []


def load_policy(path: Path) -> tuple[Policy | None, list[str]]:
    try:
        document = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as problem:
        return None, [f"{path.name}: {problem}"]
    return parse_policy(document)


def is_owned(path: str, owned: tuple[str, ...]) -> bool:
    """An owned entry that ends in a slash is a folder; any other is one file."""
    return any(path.startswith(entry) if entry.endswith("/") else path == entry for entry in owned)


def notice_of(path: str, text: Callable[[str], str], existed_at_base: Callable[[str], bool]) -> str:
    """The text that has the notice of a modified file. What the compiler has to print for a program that it refuses, and
    what a program has to print, are compared byte for byte, so such a file has no room for one. Its notice stands in the
    program beside it. That one may be a symbolic link, which git keeps as the path that it leads to."""
    stem, end = posixpath.splitext(path)
    program = stem + ".rt"
    if end not in (".stderr", ".stdout") and not (end == ".txt" and existed_at_base(program)):
        return text(path)
    said = text(program)
    if said.startswith("../") and "\n" not in said:
        said = text(posixpath.normpath(posixpath.join(posixpath.dirname(program), said)))
    return said


def is_protected(path: str) -> bool:
    """Licence and notice files, which may only grow."""
    return bool(_PROTECTED_NAME.match(path.rsplit("/", 1)[-1]))


def _is_subsequence(needle: list[str], haystack: list[str]) -> bool:
    remaining = iter(haystack)
    return all(line in remaining for line in needle)


def lost_notice_lines(base_text: str, head_text: str) -> list[str]:
    """The copyright and licence lines of the base that the new text no longer has."""
    kept = {line.strip() for line in head_text.splitlines()}
    lost = []
    for line in base_text.splitlines():
        if _NOTICE_LINE.search(line) and line.strip() not in kept:
            lost.append(line.strip())
    return lost


def check(
    policy: Policy,
    changes: dict[str, str],
    base_text: Callable[[str], str],
    head_text: Callable[[str], str],
    existed_at_base: Callable[[str], bool],
) -> list[str]:
    """The pure part of the guard.

    `changes` maps each path that differs from the base to added, modified or deleted.
    The three functions read file contents and the base tree, so tests can pass plain dictionaries.
    """
    problems: list[str] = []
    declared = {item.path: item for item in policy.divergences}

    for path in sorted(changes):
        kind = changes[path]
        if is_owned(path, policy.owned):
            if kind != "added" or existed_at_base(path):
                problems.append(f"{path}: an owned path may not exist upstream, but it does (it is {kind})")
            continue
        entry = declared.get(path)
        if entry is None:
            problems.append(f"{path}: {kind} upstream file that the policy does not declare")
            continue
        if entry.kind != kind:
            problems.append(f"{path}: declared as {entry.kind}, but it is {kind}")
            continue
        if kind == "deleted":
            if is_protected(path):
                problems.append(f"{path}: a licence or notice file may not be deleted")
            continue
        if kind == "added":
            continue
        before, after = base_text(path), head_text(path)
        for line in lost_notice_lines(before, after):
            problems.append(f"{path}: lost the notice line {line!r}")
        if policy.marker not in notice_of(path, head_text, existed_at_base):
            problems.append(f"{path}: modified without the notice {policy.marker!r}")
        if is_protected(path) and not _is_subsequence(before.splitlines(), after.splitlines()):
            problems.append(f"{path}: a licence or notice file may only gain lines")

    for path, entry in sorted(declared.items()):
        if is_owned(path, policy.owned):
            problems.append(f"{path}: declared as a divergence, but it is under an owned path")
        elif path not in changes:
            problems.append(f"{path}: declared as {entry.kind}, but it does not differ from the base")
    return problems


def _git(root: Path, *arguments: str) -> str:
    done = subprocess.run(["git", "-C", str(root), *arguments], capture_output=True, check=False)
    if done.returncode != 0:
        raise RuntimeError(f"git {' '.join(arguments)}: {done.stderr.decode('utf-8', 'replace').strip()[:300]}")
    return done.stdout.decode("utf-8", "replace")


def git_changes(root: Path, base: str, head: str | None) -> dict[str, str]:
    """The paths that differ from the base. With no head, the working tree and untracked files count."""
    arguments = ["diff", "--name-status", "--no-renames", "-z", base]
    if head:
        arguments.append(head)
    fields = _git(root, *arguments).split("\0")
    changes: dict[str, str] = {}
    for index in range(0, len(fields) - 1, 2):
        status, path = fields[index], fields[index + 1]
        changes[path] = _STATUS.get(status[:1], "modified")
    if not head:
        for path in _git(root, "ls-files", "--others", "--exclude-standard", "-z").split("\0"):
            if path:
                changes.setdefault(path, "added")
    return changes


def run(root: Path, policy: Policy, head: str | None) -> list[str]:
    """Runs the guard against a repository."""
    resolved = _git(root, "rev-parse", "--verify", f"{policy.base_tag}^{{commit}}").strip()
    if resolved != policy.base_commit:
        return [f"the tag {policy.base_tag} points at {resolved}, the policy says {policy.base_commit}"]

    def base_text(path: str) -> str:
        return _git(root, "show", f"{policy.base_commit}:{path}")

    def head_text(path: str) -> str:
        if head:
            return _git(root, "show", f"{head}:{path}")
        return (root / path).read_text(encoding="utf-8", errors="replace")

    def existed_at_base(path: str) -> bool:
        done = subprocess.run(
            ["git", "-C", str(root), "cat-file", "-e", f"{policy.base_commit}:{path}"], capture_output=True, check=False
        )
        return done.returncode == 0

    return check(policy, git_changes(root, policy.base_commit, head), base_text, head_text, existed_at_base)
