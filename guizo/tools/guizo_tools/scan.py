# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Checks of the project's own text files: leaks and broken links.

The leak scan looks for things that must never reach a public repository: credentials, private
keys, paths of somebody's machine, private network addresses and personal e-mail addresses. It
uses generic patterns only. A line may opt out of one rule with the words `leakscan:allow RULE`.

The link check makes sure that a relative Markdown link points at a file that exists.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator
from pathlib import Path

RULES: dict[str, re.Pattern[str]] = {
    "private-key": re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----"),
    "github-token": re.compile(r"\b(gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})"),
    "aws-key": re.compile(r"\b(AKIA|ASIA)[0-9A-Z]{16}\b"),
    "slack-token": re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}"),
    "bearer-token": re.compile(r"(?i)\b(authorization|bearer)\s*[:=]\s*['\"]?[A-Za-z0-9._~+/-]{24,}"),
    "windows-user-path": re.compile(r"(?i)\b[a-z]:[\\/]+(users|documents and settings)[\\/]"),
    "msys-user-path": re.compile(r"(?i)(?<![\w.])/[a-z]/users/"),
    "unix-home-path": re.compile(r"(?<![\w.])/(home|Users)/[A-Za-z0-9_.-]+/"),
    "private-ipv4": re.compile(r"(?<![\d.])(10\.\d{1,3}|192\.168|172\.(1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}(?![\d.])"),
}
_EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)\b")
_ALLOW = re.compile(r"leakscan:allow\s+([a-z0-9-]+)")
_LINK = re.compile(r"(?<!\!)\[[^\]\n]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
_TEXT_SUFFIXES = frozenset(
    {".md", ".toml", ".py", ".sh", ".yml", ".yaml", ".json", ".txt", ".tsv", ".antt", ".rt", ".cfg", ".ini", ""}
)


def is_text_candidate(path: Path) -> bool:
    return path.suffix.lower() in _TEXT_SUFFIXES


def _line_leaks(line: str, domains: set[str]) -> list[str]:
    """Every leak found in one line, as `rule: excerpt`."""
    allowed = set(_ALLOW.findall(line))
    found = [f"{rule}: {line.strip()[:80]}" for rule, pattern in RULES.items() if rule not in allowed and pattern.search(line)]
    if "email" not in allowed:
        found += [f"email: {match.group(0)}" for match in _EMAIL.finditer(line) if match.group(1).lower() not in domains]
    return found


def scan_text(name: str, text: str, allowed_email_domains: Iterable[str]) -> list[str]:
    """Every leak found in one file, as `file:line: rule: excerpt`."""
    domains = {domain.lower() for domain in allowed_email_domains}
    findings: list[str] = []
    for number, line in enumerate(text.splitlines(), start=1):
        findings += [f"{name}:{number}: {leak}" for leak in _line_leaks(line, domains)]
    return findings


_HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")
COMMIT_MARK = "\x00commit "

# Leaks in commits that the published history of `main` already holds, which only a rewrite of that
# history could take out. Each is named by its commit, file, line and finding, so it hides nothing else.
# Never add one to let a change through: a new finding is fixed in the change that brings it.
KNOWN_COMMIT_LEAKS = frozenset(
    {
        # A reserved test domain that a later commit, f769c1ae6, replaced by an allowed one.
        "096939170947:guizo/ci/bootstrap-resumable-selftest.sh:84: email: test@example.invalid",  # leakscan:allow email
    }
)


def added_lines(log: str) -> Iterator[tuple[str, str, int, str]]:
    """Each line that a commit adds, as (commit, file, line, text).

    `log` is what `git log --format=%x00commit%x20%H -p -U0 --no-color --no-renames` prints. A line that a
    commit adds and a later one removes is here too: that is the point of reading commit by commit, since
    a merge keeps every commit of a branch in the history.
    """
    commit = path = ""
    number = 0
    in_header = False
    for line in log.split("\n"):
        if line.startswith(COMMIT_MARK):
            commit, path, in_header = line[len(COMMIT_MARK):].strip(), "", False
        elif line.startswith("diff --git "):
            path, in_header = "", True
        elif in_header:
            if line.startswith("+++ "):
                path = line[len("+++ b/"):] if line.startswith("+++ b/") else ""
            elif line.startswith("@@"):
                in_header = False
                match = _HUNK.match(line)
                number = int(match.group(1)) if match else 0
        elif line.startswith("@@"):
            match = _HUNK.match(line)
            number = int(match.group(1)) if match else 0
        elif line.startswith("+") and path and commit:
            yield commit, path, number, line[1:]
            number += 1


def scan_commits(log: str, allowed_email_domains: Iterable[str]) -> list[str]:
    """Every leak in a line that a commit adds to a text file, as `commit:file:line: rule: excerpt`."""
    domains = {domain.lower() for domain in allowed_email_domains}
    findings: list[str] = []
    for commit, path, number, text in added_lines(log):
        if is_text_candidate(Path(path)):
            findings += [f"{commit[:12]}:{path}:{number}: {leak}" for leak in _line_leaks(text, domains)]
    return findings


def broken_links(name: str, text: str, exists: object) -> list[str]:
    """Relative Markdown links of one file whose target is missing.

    `exists` is a function from a path relative to the repository root to a boolean.
    """
    folder = name.rsplit("/", 1)[0] if "/" in name else ""
    findings: list[str] = []
    fenced = False
    for number, line in enumerate(text.splitlines(), start=1):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        for match in _LINK.finditer(re.sub(r"`[^`]*`", "", line)):
            target = match.group(1)
            if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target) or target.startswith("#"):
                continue
            target = target.split("#", 1)[0].split("?", 1)[0]
            if not target:
                continue
            parts: list[str] = [] if target.startswith("/") else [part for part in folder.split("/") if part]
            for part in target.strip("/").split("/"):
                if part == "..":
                    if not parts:
                        parts = ["..outside"]
                        break
                    parts.pop()
                elif part not in (".", ""):
                    parts.append(part)
            resolved = "/".join(parts)
            if not exists(resolved):  # type: ignore[operator]
                findings.append(f"{name}:{number}: broken link to {match.group(1)}")
    return findings
