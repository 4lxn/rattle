# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""The numbers that pages say, and the place that each one comes from.

guizo/registry/figures.toml has one figure for each number that a page says and that grows with the project. The
number itself is not written there. It is read, from the last record of a kind, from another file or by counting.
`refresh` writes it into the pages that are written by hand, and `docs-check` finds one that says another number. The
pages of the site and the page of the repository take a figure by its `id`.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import NamedTuple

from . import corrections, records

FILE = "guizo/registry/figures.toml"
SMALL = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
         "seventeen eighteen nineteen twenty").split()
DIGITS = r"[0-9]+(?:,[0-9]{3})*"
# What stands for the number in the words of a page: digits, a word where there is one, the number of a run as it stands
# in its address, or a day.
SHAPES = {
    "{n}": DIGITS,
    "{words}": "|".join([*SMALL, DIGITS]),
    "{Words}": "|".join([*(it.capitalize() for it in SMALL), DIGITS]),
    "{run}": r"[0-9]{6,}",
    "{day}": r"[0-9]{4}-[0-9]{2}-[0-9]{2}",
}
# What only a program can count or find, by the name that `counts` gives.
COUNTS = {"open ways": lambda root: len(corrections.open_ways(root)), "last day": records.last_day}


class Said(NamedTuple):
    """What a page has to say of a figure."""

    figure: str
    page: str
    words: str
    number: str
    right: str
    pattern: re.Pattern


def in_words(number: int) -> str:
    return SMALL[number] if number < len(SMALL) else f"{number:,}"


def written(number: int | str, shape: str) -> str:
    """The number as it stands in a page. A day is a text, and only a day can stand where a page has one."""
    if isinstance(number, str) != (shape == "{day}"):
        raise ValueError(f"{number} cannot stand for {shape}")
    if isinstance(number, str):
        return number
    return {"{n}": f"{number:,}", "{run}": str(number), "{words}": in_words(number), "{Words}": in_words(number).capitalize()}[shape]


def load(root: Path) -> list[dict]:
    return records.load(root / FILE)["figure"]


def _counted(found: list, figure: dict) -> int:
    if "adds" in figure:
        matches = [it for line in found if (it := re.search(figure["adds"], line))]
        if not matches:
            raise ValueError(f"no line has “{figure['adds']}”")
        return sum(int(it[1].replace(",", "")) if it.re.groups else 1 for it in matches)
    where = figure.get("where", {})
    if unknown := [key for key in where if not any(key in it for it in found)]:
        raise KeyError(unknown[0])
    counted = [it for it in found if all(it.get(key) in wanted for key, wanted in where.items())]
    return sum(len(it[figure["each"]]) if figure.get("each") in it else 1 for it in counted)


def value(root: Path, figure: dict) -> int | str:
    """The number of a figure, or a day. A list at the place is counted: `where` says which of its entries count, and one
    with a list under the name that `each` gives counts for each item of that list. Of a list of lines, those are counted
    in which `adds` is found, or the numbers are added that it finds there. A table is counted by its keys. With `places`,
    it is the sum of what each of them has."""
    if "places" in figure:
        return sum(int(value(root, it)) for it in figure["places"])
    if "counts" in figure:
        return COUNTS[figure["counts"]](root)
    if "files" in figure:
        return sum(1 for pattern in figure["files"] for _ in root.glob(pattern))
    if "newest" in figure:
        _, source = records.newest(root, figure["newest"], figure.get("has"), figure.get("compiler"))
    else:
        source = records.load(root / figure["file"])
    found = records.at(source, figure["at"])
    if isinstance(found, dict):
        return len(found)
    if isinstance(found, list):
        return _counted(found, figure)
    if isinstance(found, str) and re.match(r"\d{4}-\d{2}-\d{2}T", found):
        return found[:10]
    if type(found) is not int:
        raise ValueError(f"{figure['at']} is {found!r}, which is no number")
    return found


def values(root: Path) -> dict[str, str]:
    """What the marks of a page stand for: {{id}} for the number in digits, and {{id:words}} and {{id:Words}} for the word."""
    found = {}
    for figure in load(root):
        if "id" in figure:
            number = value(root, figure)
            if isinstance(number, str):
                found[figure["id"]] = number
            else:
                word = in_words(number)
                found |= {figure["id"]: f"{number:,}", f"{figure['id']}:words": word, f"{figure['id']}:Words": word.capitalize()}
    return found


def _said(root: Path, figures: list[dict]) -> tuple[list[Said], list[str]]:
    """What the pages have to say, and what is wrong with the figures themselves."""
    said, wrong = [], []
    for figure in figures:
        name = figure["name"]
        try:
            number = value(root, figure)
        except (LookupError, OSError, TypeError, ValueError) as error:
            wrong.append(f"{name}: its number cannot be read: {type(error).__name__}: {error}")
            continue
        if "must" in figure and number != figure["must"]:
            wrong.append(f"{name}: it is {number}, and it has to be {figure['must']}")
        for it in figure.get("said", []):
            shapes = [shape for shape in SHAPES if shape in it["words"]]
            if len(shapes) != 1 or it["words"].count(shapes[0]) != 1:
                wrong.append(f"{name}: “{it['words']}” has to have one of {', '.join(SHAPES)}, once")
                continue
            try:
                right = written(number, shapes[0])
            except ValueError as error:
                wrong.append(f"{name}: {error}")
                continue
            before, after = (re.escape(part) for part in it["words"].split(shapes[0]))
            # A whole word: there is no one in none, and no six in sixteen.
            pattern = re.compile(rf"{before}(?<![\w,])({SHAPES[shapes[0]]})(?!\w){after}")
            said.append(Said(name, it["page"], it["words"], right, it["words"].replace(shapes[0], right), pattern))
    return said, wrong


def problems(root: Path, figures: list[dict]) -> list[str]:
    """Each page that doesn't say a figure, or says it with another number, and each figure that is not what it has to be."""
    said, found = _said(root, figures)
    for it in said:
        try:
            numbers = it.pattern.findall((root / it.page).read_text(encoding="utf-8"))
        except OSError as error:
            found.append(f"{it.figure}: {it.page} cannot be read: {error}")
            continue
        if not numbers:
            found.append(f"{it.figure}: {it.page} does not say “{it.right}”")
        found += [f"{it.figure}: {it.page} says {wrong} where it has to say {it.number}: “{it.words}”"
                  for wrong in sorted(set(numbers) - {it.number})]
    return found


def refreshed(root: Path, figures: list[dict]) -> dict[str, str]:
    """The pages that say another number, each with the right ones in it. What this cannot mend, `problems` still finds."""
    pages: dict[str, str] = {}
    for it in _said(root, figures)[0]:
        if (root / it.page).is_file():
            text = pages.get(it.page) or (root / it.page).read_text(encoding="utf-8")
            pages[it.page] = it.pattern.sub(lambda _: it.right, text)
    return {page: text for page, text in pages.items() if text != (root / page).read_text(encoding="utf-8")}
