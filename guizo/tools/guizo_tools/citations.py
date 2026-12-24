# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""A mechanical check of the citations of the project's Markdown files.

A citation is a path and lines in backticks, such as `rattle/bootstrap.sh:7` or `antt/README.md:3-9,12`.
For each one the check asks two things that need no judgement: does the path name a file of the tree,
and are the lines inside that file. For each text in double quotes of 12 characters or more it asks
whether the text stands in the lines that its line cites.

A page often names a file in full once and then shortly. A citation's path is read by these rules,
the first that gives a file:

1. `:12` with no path is the file of the citation before it on the same line.
2. A name that the page declares is what the page says. Three sentences declare one: "`a.rt` is
   `full/path/a.rt`", "`a.rt` and `b.rt` are in `full/path/`", and "`X/` stands for `full/path/`". A
   sentence counts only when what it gives is in the tree.
3. A path that is the end of a file named in full on the same line is that file (`error.rt:5` beside
   `rattle/compiler/resolve/src/error.rt:9`). When the line names several such files, the citation is
   read as each of them: a row about copies of one text cites them all.
4. A path of the tree is itself.
5. A path that names a file in a folder named on the same line, or in the folder of a file named
   there, is that file (`launch.rt:4` beside `rattle/compiler/backend/runtime/src/thread.rt:48`).
6. A path that is the end of a file named in full earlier on the page is the nearest such file above.
   With none above, it is the one such file of the page.
7. Rule 5 again, over the folders of the whole page.

Rule 3 comes before rule 4 so that `LICENSE:9` in a row about `third_party/x/LICENSE` is not read as
the licence at the root. A path that no rule reads, or that rules 5 to 7 read as more than one file,
is a finding, and so are lines outside the file: the page has to name the file in full. A quoted
text that is not found is only a candidate, because quotes mark other things too.

A page that was read at one commit says so in a line "- Baseline commit: `<commit>`". Its citations
are read in the files of that commit, since a later change of a file moves its lines. A file that
the commit does not have, such as one of the project's own, is read as in any other page.
"""

from __future__ import annotations

import re
import subprocess
from collections.abc import Callable, Container, Iterable
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

CITATION = re.compile(r"`([A-Za-z0-9_.+/-]*?):(\d+(?:-\d+)?(?:,\s?\d+(?:-\d+)?)*)`")
NAMED = re.compile(r"`([A-Za-z0-9_.+/-]+)`")
QUOTE = re.compile(r"\"([^\"]{12,})\"")
BASELINE = re.compile(r"^- Baseline commit: `([0-9a-f]{40})`", re.MULTILINE)
DECLARED = re.compile(
    r"(?:^|;)[^`;]*?((?:`[^`]+`(?:,\s+and\s+|,\s+|\s+and\s+)?)+)\s+(is in|are in|is|stands for)\s+`([^`]+)`")

# How a citation's path was read: the names of the rules above, in their order.
BEFORE, DECLARATION, LINE_NAME, EXACT, LINE_FOLDER, PAGE_NAME, PAGE_FOLDER = (
    "the citation before", "declared by the page", "same line, same name", "exact",
    "same line, same folder", "same page, same name", "same page, same folder")

# The kinds of finding that are defects of the page. The other kinds are candidates for a reader.
DEFECTS = ("path-not-found", "path-ambiguous", "no-citation-before", "lines-outside")
CANDIDATES = ("quote-elsewhere-in-file", "quote-not-in-cited-files")


class Tree:
    """The files of the tree by name, with their lines read when they are first asked for."""

    def __init__(self, names: Iterable[str], read: Callable[[str], list[str] | None]):
        self.names = frozenset(names)
        self._read = read
        self._lines: dict[str, list[str] | None] = {}
        folders: set[str] = set()
        for name in self.names:
            parts = name.split("/")[:-1]
            folders.update("/".join(parts[:count]) for count in range(1, len(parts) + 1))
        self.folders = frozenset(folders)

    def lines(self, name: str) -> list[str] | None:
        if name not in self._lines:
            self._lines[name] = self._read(name) if name in self.names else None
        return self._lines[name]


@dataclass
class Finding:
    file: str
    line: int
    kind: str
    cited: str
    detail: dict = field(default_factory=dict)

    def as_dict(self) -> dict:
        return {"file": self.file, "line": self.line, "kind": self.kind, "cited": self.cited, **self.detail}

    def __str__(self) -> str:
        detail = "".join(f", {name.replace('_', ' ')} {value}" for name, value in self.detail.items())
        return f"{self.file}:{self.line}: {self.kind}: {self.cited}{detail}"


@dataclass
class Report:
    findings: list[Finding] = field(default_factory=list)
    pages: int = 0
    citations: int = 0
    quotes: int = 0
    quotes_found: int = 0
    quotes_without_citation: int = 0
    read_by: dict[str, int] = field(default_factory=dict)

    def defects(self) -> list[Finding]:
        return [finding for finding in self.findings if finding.kind in DEFECTS]

    def candidates(self) -> list[Finding]:
        return [finding for finding in self.findings if finding.kind in CANDIDATES]


def _ranges(spec: str) -> list[tuple[int, int]]:
    ranges = []
    for piece in re.split(r",\s?", spec):
        first, _, last = piece.partition("-")
        ranges.append((int(first), int(last or first)))
    return ranges


def _squash(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _folder(path: str) -> str:
    return path.rpartition("/")[0]


def _named(text: str, tree: Tree) -> tuple[set[str], set[str]]:
    """The files of the tree that a text names in full, in backticks, and the folders that it names or that hold them."""
    files: set[str] = set()
    folders: set[str] = set()
    for path in [*(path for path, _ in CITATION.findall(text)), *NAMED.findall(text)]:
        path = path.rstrip("/")
        if path in tree.names:
            files.add(path)
            if _folder(path):
                folders.add(_folder(path))
        elif path in tree.folders:
            folders.add(path)
    return files, folders


def _in_folders(short: str, folders: Iterable[str], tree: Tree) -> set[str]:
    return {f"{folder}/{short}" for folder in folders if f"{folder}/{short}" in tree.names}


class _Page:
    """What a page names in full, line by line, and the short names that it declares."""

    def __init__(self, lines: list[str], tree: Tree):
        self.tree = tree
        self.files: list[set[str]] = []
        self.folders: list[set[str]] = []
        self.names: dict[str, str] = {}
        self.prefixes: dict[str, str] = {}
        for line in lines:
            files, folders = _named(line, tree)
            self.files.append(files)
            self.folders.append(folders)
            for names, verb, target in DECLARED.findall(line):
                self._declare(re.findall(r"`([^`]+)`", names), verb, target)

    def _declare(self, names: list[str], verb: str, target: str) -> None:
        folder = target.rstrip("/")
        for name in names:
            if verb in ("is in", "are in"):
                if f"{folder}/{name}" in self.tree.names:
                    self.names[name] = f"{folder}/{name}"
            elif name.endswith("/") and target.endswith("/"):
                if folder in self.tree.folders:
                    self.prefixes[name] = folder + "/"
            elif target in self.tree.names:
                self.names[name] = target

    def _declared(self, short: str) -> str | None:
        if short in self.names:
            return self.names[short]
        for prefix in sorted(self.prefixes, key=len, reverse=True):
            if short.startswith(prefix) and self.prefixes[prefix] + short[len(prefix):] in self.tree.names:
                return self.prefixes[prefix] + short[len(prefix):]
        return None

    def read(self, short: str, at: int) -> tuple[list[str], str, list[str]]:
        """The files that a path names on line `at`, counted from 0; how it was read; what it could be when unread."""
        tree = self.tree
        declared = self._declared(short)
        if declared is not None:
            return [declared], DECLARATION, []
        same_name = sorted(path for path in self.files[at] if path.endswith("/" + short))
        if same_name:
            return same_name, LINE_NAME, []
        if short in tree.names:
            return [short], EXACT, []

        could_be = _in_folders(short, self.folders[at], tree)
        if len(could_be) == 1:
            return sorted(could_be), LINE_FOLDER, []
        if could_be:
            return [], "", sorted(could_be)

        above = [files for files in reversed(self.files[:at]) if any(path.endswith("/" + short) for path in files)]
        found = {path for path in above[0] if path.endswith("/" + short)} if above else {
            path for files in self.files for path in files if path.endswith("/" + short)}
        if len(found) == 1:
            return sorted(found), PAGE_NAME, []
        if found:
            return [], "", sorted(found)

        found = _in_folders(short, set().union(*self.folders), tree)
        if len(found) == 1:
            return sorted(found), PAGE_FOLDER, []
        return [], "", sorted(found)


def check_page(name: str, text: str, tree: Tree, report: Report | None = None) -> Report:
    """Checks every citation and every quoted text of one page."""
    report = report if report is not None else Report()
    report.pages += 1
    lines = text.split("\n")
    page = _Page(lines, tree)

    for at, line in enumerate(lines):
        number = at + 1
        cited: list[tuple[str, int, int, list[str]]] = []
        before: list[str] = []
        for short, spec in CITATION.findall(line):
            report.citations += 1
            written = f"{short}:{spec}"
            if not short:
                if not before:
                    report.findings.append(Finding(name, number, "no-citation-before", written))
                    continue
                paths, how = before, BEFORE
            else:
                paths, how, could_be = page.read(short, at)
                if not paths:
                    kind = "path-ambiguous" if could_be else "path-not-found"
                    report.findings.append(Finding(name, number, kind, written, {"could_be": could_be} if could_be else {}))
                    before = []
                    continue
            before = paths
            report.read_by[how] = report.read_by.get(how, 0) + 1
            for path in paths:
                content = tree.lines(path)
                if content is None:
                    report.findings.append(Finding(name, number, "path-not-found", written, {"read_as": path}))
                    continue
                for first, last in _ranges(spec):
                    if first < 1 or last > len(content) or last < first:
                        detail: dict[str, object] = {"file_has": len(content)}
                        if path != short:
                            detail["read_as"] = path
                        report.findings.append(Finding(name, number, "lines-outside", written, detail))
                    else:
                        cited.append((path, first, last, content))

        for quote in QUOTE.findall(line):
            report.quotes += 1
            if not cited:
                report.quotes_without_citation += 1
                continue
            pieces = [_squash(piece) for piece in re.split(r"\.\.\.|…", quote) if len(_squash(piece)) >= 8]
            if not pieces:
                continue
            if any(all(piece in _squash(" ".join(content[first - 1:last])) for piece in pieces)
                   for _, first, last, content in cited):
                report.quotes_found += 1
                continue
            elsewhere = sorted({path for path, _, _, content in cited
                                if all(piece in _squash(" ".join(content)) for piece in pieces)})
            kind = "quote-elsewhere-in-file" if elsewhere else "quote-not-in-cited-files"
            report.findings.append(Finding(name, number, kind, quote[:120], {"in": elsewhere} if elsewhere else {}))
    return report


def baseline_of(text: str) -> str | None:
    """The commit that a page says it was read at, if it says one."""
    found = BASELINE.search(text)
    return found[1] if found else None


def _modes(entries: str) -> dict[str, tuple[str, str]]:
    """The mode and the copy that git keeps of each file, from what `git ls-files -s -z` prints."""
    modes: dict[str, tuple[str, str]] = {}
    for entry in entries.split("\0"):
        if entry:
            meta, name = entry.split("\t", 1)
            mode, blob, _stage = meta.split()
            modes[name] = (mode, blob)
    return modes


def tree_of(root: Path, entries: str) -> Tree:
    """The tree of a checkout, from what `git ls-files -s -z` prints in it."""
    modes = _modes(entries)
    return _tree(root, modes, modes)


def tree_at(root: Path, commit: str, entries: str) -> Tree:
    """The files of a commit, and those of the checkout that the commit does not have."""
    form = "--format=%(objectmode) %(objectname) 0%x09%(path)"
    done = subprocess.run(["git", "-C", str(root), "ls-tree", "-r", "-z", form, commit], capture_output=True, check=True)
    now, then = _modes(entries), _modes(done.stdout.decode("utf-8", "replace"))
    both = {**now, **then}
    return _tree(root, both, {name for name in both if now.get(name) == both[name]})


def _tree(root: Path, modes: dict[str, tuple[str, str]], in_checkout: Container[str]) -> Tree:
    """The tree of these files.

    The lines of a file that is in the checkout come from there, and from the copy that git keeps when
    the checkout does not hold the file. A symbolic link is followed through the path that git keeps for
    it, whether the checkout made a link of it or a small file, as some systems do.
    """

    def kept(name: str) -> str:
        done = subprocess.run(["git", "-C", str(root), "cat-file", "blob", modes[name][1]],
                              capture_output=True, check=True)
        return done.stdout.decode("utf-8", "replace")

    def read(name: str, depth: int = 0) -> list[str] | None:
        if name not in modes or depth > 8:
            return None
        mode = modes[name][0]
        if mode == "120000":
            parts: list[str] = []
            for piece in (PurePosixPath(name).parent / kept(name).strip()).as_posix().split("/"):
                if piece == "..":
                    if parts:
                        parts.pop()
                elif piece not in ("", "."):
                    parts.append(piece)
            return read("/".join(parts), depth + 1)
        if mode not in ("100644", "100755"):
            return None
        on_disk = root / name
        held = name in in_checkout and on_disk.is_file()
        text = on_disk.read_bytes().decode("utf-8", "replace") if held else kept(name)
        return text.splitlines()

    return Tree(modes, read)
