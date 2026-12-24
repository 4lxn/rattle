# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""How the site sets text and code, for build.py and for programs.py and changes.py, which it reads."""

from __future__ import annotations

import re
import tomllib
from datetime import date
from html import escape
from pathlib import Path

FORGE = "https://github.com/cfigueiroa/guizo"

MONTHS = "January February March April May June July August September October November December".split()


class Unfit(Exception):
    """Two sources of the site do not say the same."""


def load(path: Path) -> dict:
    return tomllib.loads(path.read_text(encoding="utf-8"))


def typeset(text: str) -> str:
    """The text escaped, with the apostrophe that a printer uses."""
    return escape(re.sub(r"(?<=\w)'(?=\w)", "\u2019", text))


def prose(text: str) -> str:
    """The text as HTML: `x` is set as code, and [x](address) as a link, which may have code in it."""
    parts = []
    for piece in re.split(r"(`[^`]+`|\[[^\]]+\]\([^)\s]+\))", text):
        if len(piece) > 2 and piece[0] == piece[-1] == "`":
            parts.append(f"<code>{escape(piece[1:-1])}</code>")
        elif link := re.fullmatch(r"\[([^\]]+)\]\(([^)\s]+)\)", piece):
            parts.append(f'<a href="{escape(link[2])}">{prose(link[1])}</a>')
        else:
            parts.append(typeset(piece))
    return "".join(parts)


def day(iso: str) -> str:
    when = date.fromisoformat(iso)
    return f"{when.day} {MONTHS[when.month - 1]} {when.year}"


KEYWORDS = {
    "rattle": "const else ensures fn for if in let mut pub requires return use where while".split(),
    "antt": "abbrev data from infixl mod mutual pub record unfolding use where".split(),
    "sh": [],
}


def painted(text: str, language: str) -> str:
    """The code as HTML, in one ink: the keywords are heavier and the comments are lighter."""
    comment = {"rattle": r"//.*", "antt": r"--.*", "sh": r"#.*"}[language]
    words = "|".join(KEYWORDS[language]) or r"(?!)"
    pattern = re.compile(rf"(?P<comment>{comment})|(?<![\w.«])(?P<word>{words})(?![\w»-])")
    html, at = [], 0
    for found in pattern.finditer(text):
        html.append(escape(text[at : found.start()], quote=False))
        html.append(f"<{'i' if found['comment'] else 'b'}>{escape(found[0], quote=False)}</{'i' if found['comment'] else 'b'}>")
        at = found.end()
    return "".join(html) + escape(text[at:], quote=False)


def run_link(run: int) -> str:
    return f'<a href="{FORGE}/actions/runs/{run}">run {run}</a>'


def file_link(path: str, text: str) -> str:
    return f'<a href="{FORGE}/blob/main/{escape(path)}">{escape(text)}</a>'
