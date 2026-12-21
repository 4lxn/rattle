# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Identities of the commits the fork adds on top of the upstream base.

The author and committer addresses of a pushed commit are public for good: taking one back means
rewriting history. This guard fails when a commit of the fork carries an address outside the
allowed domains, so that a private address is caught before the commit is merged and, at the
latest, on the push that brought it.

A finding names the commit and never the address, because the output of the guard is public too.
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

# The separators of the `git log` format below: one between fields, one after each commit.
FIELD = "\x1f"
RECORD = "\x1e"
LOG_FORMAT = f"%H{FIELD}%ae{FIELD}%ce{RECORD}"


@dataclass(frozen=True)
class Commit:
    sha: str
    author: str
    committer: str


def allowed(address: str, domains: tuple[str, ...], addresses: tuple[str, ...]) -> bool:
    """True when the whole address is listed, or it has a local part and one of the domains."""
    address = address.strip().lower()
    if address in addresses:
        return True
    local, at, domain = address.rpartition("@")
    return bool(local) and bool(at) and domain in domains


def check(commits: list[Commit], domains: tuple[str, ...], addresses: tuple[str, ...]) -> list[str]:
    """One finding per author or committer address that is not allowed.

    `domains` and `addresses` must be lower case. `addresses` holds whole addresses that are not
    private although their domain is not listed, such as the one the forge signs with when it
    creates a merge commit itself.
    """
    problems: list[str] = []
    for commit in commits:
        for role, address in (("author", commit.author), ("committer", commit.committer)):
            if not allowed(address, domains, addresses):
                problems.append(f"{commit.sha[:12]}: the {role} address is outside the allowed domains")
    return problems


def parse_log(text: str) -> list[Commit]:
    """Reads the output of `git log` with LOG_FORMAT."""
    commits: list[Commit] = []
    for record in text.split(RECORD):
        record = record.strip("\n")
        if not record:
            continue
        sha, author, committer = record.split(FIELD)
        commits.append(Commit(sha, author, committer))
    return commits


def git_commits(root: Path, base: str, head: str) -> list[Commit]:
    """The commits reachable from `head` and not from `base`. With no base, all of them."""
    revision = f"{base}..{head}" if base else head
    done = subprocess.run(
        ["git", "-C", str(root), "log", f"--format={LOG_FORMAT}", revision, "--"],
        capture_output=True,
        check=True,
    )
    return parse_log(done.stdout.decode("utf-8", "replace"))
