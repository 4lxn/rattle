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
from collections.abc import Iterable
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
    {".md", ".toml", ".py", ".sh", ".yml", ".yaml", ".json", ".txt", ".antt", ".rt", ".cfg", ".ini", ""}
)


def is_text_candidate(path: Path) -> bool:
    return path.suffix.lower() in _TEXT_SUFFIXES


def scan_text(name: str, text: str, allowed_email_domains: Iterable[str]) -> list[str]:
    """Every leak found in one file, as `file:line: rule: excerpt`."""
    domains = {domain.lower() for domain in allowed_email_domains}
    findings: list[str] = []
    for number, line in enumerate(text.splitlines(), start=1):
        allowed = set(_ALLOW.findall(line))
        for rule, pattern in RULES.items():
            if rule not in allowed and pattern.search(line):
                findings.append(f"{name}:{number}: {rule}: {line.strip()[:80]}")
        if "email" not in allowed:
            for match in _EMAIL.finditer(line):
                if match.group(1).lower() not in domains:
                    findings.append(f"{name}:{number}: email: {match.group(0)}")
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
