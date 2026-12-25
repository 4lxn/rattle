# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""How many lines have to be right for a verdict to be true.

guizo/registry/trusted-base.toml names the parts and their files. A line counts if something is left of it without its
comments, as in antt/tools/front-page/counts.py, which counts AnTT for its own page. That tool also leaves out what
stands between the lines of a file for its tests alone. This one does not, so it finds a little more. The folders of
tests, of proofs and of lemmas are left out.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import NamedTuple

from . import records

FILE = "guizo/registry/trusted-base.toml"
# A mistake in these can make no false claim pass.
LEFT_OUT = {"tests", "examples", "Proofs", "Lemmas", "proofs", "lemmas", "tests.rs", "Proofs.antt", "Lemmas.antt"}
# In Rust and in the dialect, a text or a character may hold the signs of a comment. The pattern is that of counts.py.
RUST = re.compile(r"""//[^\n]*|/\*.*?\*/|(?<![A-Za-z0-9_])[bc]?r(#*)".*?"\1|"(?:\\.|[^"\\])*"|'\\.[^']*'|'[^'\n]'""", re.S)
LINE = {".antt": "--", ".bzl": "#", ".sh": "#"}


class Counted(NamedTuple):
    name: str
    trusted: bool
    files: int
    lines: int


def code_lines(text: str, suffix: str) -> int:
    if suffix in LINE:
        return sum(1 for line in text.split("\n") if (it := line.strip()) and not it.startswith(LINE[suffix]))
    bare = RUST.sub(lambda it: "\n" * it[0].count("\n") if it[0].startswith(("//", "/*")) else it[0], text)
    return sum(1 for line in bare.split("\n") if line.strip())


def followed(path: Path) -> Path:
    """The file that a link leads to. Where git makes no links, the text of the file is the address of the target."""
    if path.is_symlink() or path.stat().st_size > 300:
        return path.resolve()
    text = path.read_text(encoding="utf-8")
    return (path.parent / text).resolve() if text.startswith("../") and "\n" not in text else path.resolve()


def count(root: Path, part: dict) -> Counted:
    left_out = LEFT_OUT | set(part.get("but", []))
    found = {followed(path) for pattern in part["files"] for path in root.glob(pattern)
             if not left_out & set(path.relative_to(root).parts)}
    if not found:
        raise ValueError(f"{FILE}: “{part['name']}” has no file")
    return Counted(part["name"], part["trusted"], len(found), sum(code_lines(it.read_text(encoding="utf-8"), it.suffix) for it in found))


def table(root: Path) -> str:
    """The parts with their sizes, as a table of Markdown."""
    parts = [count(root, part) for part in records.load(root / FILE)["part"]]
    rows = ["| Part | Trusted | Files | Lines of code |", "|---|---|---|---|"]
    rows += [f"| {it.name} | {'Yes' if it.trusted else 'No'} | {it.files:,} | {it.lines:,} |" for it in parts]
    trusted = [it for it in parts if it.trusted]
    rows.append(f"| All that is trusted here | | {sum(it.files for it in trusted):,} | {sum(it.lines for it in trusted):,} |")
    return "\n".join(rows) + "\n"
