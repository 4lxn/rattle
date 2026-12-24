# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""The page of the changes, from CHANGELOG.md. A line there that this does not know is an error, and not left out."""

from __future__ import annotations

import posixpath
import re
from html import escape
from pathlib import Path

from wording import FORGE, Unfit, day, prose

ROOT = Path(__file__).resolve().parent.parent.parent


def addressed(text: str, folder: str = "") -> str:
    """The text of a page of the repository, with each link to a file of the tree as one to the forge."""

    def put(found: re.Match) -> str:
        words, place = found[1], found[2]
        if re.match(r"https?://|#", place):
            return found[0]
        path, _, mark = place.partition("#")
        kind = "blob" if "." in path.rsplit("/", 1)[-1] else "tree"
        return f"[{words}]({FORGE}/{kind}/main/{posixpath.normpath(posixpath.join(folder, path))}{'#' + mark if mark else ''})"

    text = re.sub(r"<(https?://[^>\s]+)>", r"[\1](\1)", text)
    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", put, text)


def versions(root: Path = ROOT) -> list[tuple[str, str]]:
    """The versions, the newest first: where each one is on the page, and its name."""
    names = re.findall(r"^## (.+)$", (root / "CHANGELOG.md").read_text(encoding="utf-8"), re.M)
    return [(re.sub(r"[^a-z0-9]+", "-", re.split(r", of ", name)[0].lower()).strip("-"), name) for name in names]


def page(root: Path = ROOT) -> str:
    """The changes as HTML, a part for each version."""
    listed = dict((name, place) for place, name in versions(root))
    if not listed:
        raise Unfit("CHANGELOG.md has no version")
    parts, depth = [], 0

    def deep(wanted: int) -> None:
        nonlocal depth
        while depth > wanted:
            parts.append("</li></ul>")
            depth -= 1

    text = (root / "CHANGELOG.md").read_text(encoding="utf-8")
    for number, line in enumerate(text[text.index("\n## ") + 1 :].rstrip("\n").split("\n"), 1):
        if item := re.match(r"( *)- (.+)$", line):
            wanted = len(item[1]) // 2 + 1
            if wanted > depth + 1:
                raise Unfit(f"CHANGELOG.md: a point is too far in: {line.strip()[:60]!r}")
            if wanted > depth:
                parts.append("<ul>")
                depth = wanted
            else:
                deep(wanted)
                parts.append("</li>")
            parts.append(f"<li>{prose(addressed(item[2]))}")
            continue
        deep(0)
        if line.startswith("## "):
            name, _, when = line[3:].partition(", of ")
            parts.append("</article>" if number > 1 else "")
            parts.append(f'<article class="version" id="{listed[line[3:]]}"><h2>{escape(name)}</h2>' + (f'<p class="where">{day(when)}</p>' if when else ""))
        elif line.startswith("### "):
            parts.append(f"<h3>{escape(line[4:])}</h3>")
        elif line.startswith(("#", "```", "|", ">", "*")):
            raise Unfit(f"CHANGELOG.md has a line of a kind that the site does not know: {line[:60]!r}")
        elif line:
            parts.append(f"<p>{prose(addressed(line))}</p>")
    deep(0)
    return "\n".join(it for it in (*parts, "</article>") if it)


def contents(root: Path = ROOT) -> str:
    """The versions as links into the page."""
    return "".join(f'<li><a href="#{place}">{escape(name.partition(", of ")[0])}</a></li>' for place, name in versions(root))
