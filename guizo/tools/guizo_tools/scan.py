# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Checks of the project's own text files: leaks and broken links.

The leak scan looks for things that must never reach a public repository: credentials, private
keys, paths of somebody's machine, private network addresses and personal e-mail addresses. It
uses generic patterns only. A line may opt out of one rule with the words `leakscan:allow RULE`.
It reads every file it is given, whatever its name, and what it cannot read is a finding too: a file
that nobody has read is not a file without leaks.

The link check makes sure that a relative Markdown link points at a file that exists.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Iterator

from . import fonts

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
# No address has a dot before its "@", and AnTT writes `f.@where.g` for the name `g` in the `where` of `f`.
_EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]*[A-Za-z0-9_%+-]@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)\b")
_ALLOW = re.compile(r"leakscan:allow\s+([a-z0-9-]+)")
_LINK = re.compile(r"(?<!\!)\[[^\]\n]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
NOT_TEXT = "not a text file, so the scan cannot read it"
MANY_BRANCHES = "a merge of more than two branches, so git does not show the lines that only the merge brings"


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


def scan_file(name: str, data: bytes, allowed_email_domains: Iterable[str]) -> list[str]:
    """Every leak found in one file, from its bytes. A file with a NUL byte is not text, whatever its name, and
    of those the scan reads only fonts."""
    if b"\0" in data:
        text = fonts.text_of(data)
        return [f"{name}: {NOT_TEXT}"] if text is None else scan_text(name, text, allowed_email_domains)
    return scan_text(name, data.decode("utf-8", "replace"), allowed_email_domains)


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


# How `git log` is asked for the changes that `added_lines` reads. Two of the options keep in what git would
# leave out without a word: `--full-history`, a merged branch that in the end changed nothing, such as one
# that added a secret and took it out again, and `--remerge-diff`, the lines that only a merge brings, such
# as those that settle a conflict. In git 2.54 the second alone does what the first does too, but git's
# manual does not say so. The others keep the reader's configuration out of what is printed.
LOG_OPTIONS = ("--format=%x00commit%x20%H", "-p", "-U0", "--full-history", "--remerge-diff", "--no-color",
               "--no-renames", "--no-ext-diff", "--no-textconv", "--src-prefix=a/", "--dst-prefix=b/")
# And for the messages that `scan_messages` reads.
MESSAGE_OPTIONS = ("--format=%x00commit%x20%H%n%B",)


def _changed_path(names: str) -> str:
    """The file of a line `diff --git a/NAME b/NAME`. Without renames both names are the same, so each is
    one half, and a name with spaces or one that git puts in quotes reads as well as any other."""
    return names[len(names) // 2 + 1:].strip('"').removeprefix("b/")


def added_lines(log: str) -> Iterator[tuple[str, str, int, str | None]]:
    """Each line that a commit adds, as (commit, file, line, text). Where git has no lines to show, the text
    is None: for a file that it takes for binary, and, with no file, for a merge of more than two branches.

    `log` is what `git log` prints with `LOG_OPTIONS`. A line that a commit adds and a later one removes is
    here too: that is the point of reading commit by commit, since a merge keeps every commit of a branch in
    the history.
    """
    commit = path = ""
    number = 0
    in_header = False
    for line in log.split("\n"):
        if line.startswith(COMMIT_MARK):
            commit, path, in_header = line[len(COMMIT_MARK):].strip(), "", False
        elif line.startswith("diff: warning: Skipping remerge-diff"):
            yield commit, "", 0, None
        elif line.startswith("diff --git "):
            path, in_header = _changed_path(line[len("diff --git "):]), True
        elif in_header:
            if line.startswith("Binary files ") and not line.endswith(" and /dev/null differ"):
                yield commit, path, 0, None
            elif line.startswith("@@"):
                in_header = False
                match = _HUNK.match(line)
                number = int(match.group(1)) if match else 0
        elif line.startswith("@@"):
            match = _HUNK.match(line)
            number = int(match.group(1)) if match else 0
        elif line.startswith("+") and commit:
            yield commit, path, number, line[1:]
            number += 1


def scan_commits(log: str, allowed_email_domains: Iterable[str], blob: Callable[[str, str], bytes] | None = None) -> list[str]:
    """Every leak in a line that a commit adds, as `commit:file:line: rule: excerpt`, and everything that
    the scan cannot read, as `commit:file: reason`. `blob` gives the bytes that a file has in a commit, for a
    file that git shows no lines of. Without it such a file is not read."""
    domains = {domain.lower() for domain in allowed_email_domains}
    findings: list[str] = []
    for commit, path, number, text in added_lines(log):
        if text is None and path:
            findings += [f"{commit[:12]}:{leak}" for leak in scan_file(path, blob(commit, path) if blob else b"\0", domains)]
        elif text is None:
            findings.append(f"{commit[:12]}: {MANY_BRANCHES}")
        else:
            findings += [f"{commit[:12]}:{path}:{number}: {leak}" for leak in _line_leaks(text, domains)]
    return findings


def scan_messages(log: str, allowed_email_domains: Iterable[str]) -> list[str]:
    """Every leak in the message of a commit, as `commit:message:line: rule: excerpt`. `log` is what `git log`
    prints with `MESSAGE_OPTIONS`."""
    domains = list(allowed_email_domains)
    findings: list[str] = []
    for record in log.split(COMMIT_MARK)[1:]:
        commit, _, message = record.partition("\n")
        findings += scan_text(f"{commit[:12]}:message", message, domains)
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
