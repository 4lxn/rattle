# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""The numbers that pages say, compared with the place that each one comes from.

guizo/registry/figures.toml has one figure for each number that several pages repeat or that grows with the
project. The number itself is not written there. It is read, from a record or by counting, so a record that
changes leaves every page that still says the old number to be found.
"""

from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path

FILE = "guizo/registry/figures.toml"
EVIDENCE = "guizo/site/evidence.toml"
MEASUREMENTS = "guizo/measurements"
SMALL = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
         "seventeen eighteen nineteen twenty").split()
DIGITS = r"[0-9]+(?:,[0-9]{3})*"
# What stands for the number in the words of a page: digits, or a word where there is one.
SHAPES = {
    "{n}": DIGITS,
    "{words}": "|".join([*SMALL, DIGITS]),
    "{Words}": "|".join([*(it.capitalize() for it in SMALL), DIGITS]),
}


def in_words(number: int) -> str:
    return SMALL[number] if number < len(SMALL) else f"{number:,}"


def written(number: int, shape: str) -> str:
    return {"{n}": f"{number:,}", "{words}": in_words(number), "{Words}": in_words(number).capitalize()}[shape]


def _load(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    return json.loads(text) if path.suffix == ".json" else tomllib.loads(text)


def load(root: Path) -> list[dict]:
    return _load(root / FILE)["figure"]


def value(root: Path, figure: dict) -> int:
    """The number of a figure: how many files there are, or what a file has at a place. A list there is counted,
    `where` says which of its entries count, and one with a list under the name that `each` gives counts for each
    item of that list. With `places`, it is the sum of what each of them has."""
    if "places" in figure:
        return sum(value(root, it) for it in figure["places"])
    if "files" in figure:
        return sum(1 for pattern in figure["files"] for _ in root.glob(pattern))
    if "evidence" in figure:
        entries = {it["id"]: it for it in _load(root / EVIDENCE)["evidence"]}
        found = _load(root / MEASUREMENTS / entries[figure["evidence"]]["records"][-1])
    else:
        found = _load(root / figure["file"])
    for key in figure["at"].split("."):
        found = found[key]
    if isinstance(found, list):
        counted = [it for it in found if all(it[key] in wanted for key, wanted in figure.get("where", {}).items())]
        return sum(len(it[figure["each"]]) if figure.get("each") in it else 1 for it in counted)
    if type(found) is not int:
        raise ValueError(f"{figure['at']} is {found!r}, which is no number")
    return found


def problems(root: Path, figures: list[dict]) -> list[str]:
    """Each page that doesn't say a figure, or says it with another number."""
    found = []
    for figure in figures:
        name = figure["name"]
        try:
            number = value(root, figure)
        except (KeyError, OSError, TypeError, ValueError) as error:
            found.append(f"{name}: its number cannot be read: {type(error).__name__}: {error}")
            continue
        for said in figure["said"]:
            page, words = said["page"], said["words"]
            shapes = [it for it in SHAPES if it in words]
            if len(shapes) != 1 or words.count(shapes[0]) != 1:
                found.append(f"{name}: “{words}” has to have one of {', '.join(SHAPES)}, once")
                continue
            before, after = (re.escape(it) for it in words.split(shapes[0]))
            try:
                text = (root / page).read_text(encoding="utf-8")
            except OSError as error:
                found.append(f"{name}: {page} cannot be read: {error}")
                continue
            right = written(number, shapes[0])
            # A whole word: there is no one in none, and no six in sixteen.
            numbers = re.findall(rf"{before}(?<![\w,])({SHAPES[shapes[0]]})(?!\w){after}", text)
            if not numbers:
                found.append(f"{name}: {page} does not say “{words.replace(shapes[0], right)}”")
            found += [f"{name}: {page} says {wrong} where it has to say {right}: “{words}”"
                      for wrong in sorted(set(numbers) - {right})]
    return found
