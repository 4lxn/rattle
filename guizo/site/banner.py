# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Prints the pictures of the page of the repository, `.github/README.md`, in the manner of the site.

Each comes for the light page and for the dark one:

- `banner.svg`: the cover, with the cascavel. Its rattle shakes for a second now and then.
- `verdicts.svg`: one false statement, and what the two checkers say of it.
- `tail.svg`: how many faults were corrected, and the rattle that counts them.
- `try.svg` and `install.svg`: two links, cut as blocks.

The animal comes from woodcut.py, with one segment on its rattle for every five faults that are corrected. So
the pictures are printed again when a correction comes in. The page says the number in words too, and this stops
when a README.md in the output folder says another.

A picture that a page shows with `<img>` loads no font and takes no colour from the page. So the words are
outlines, from letters.json, and the colours are set here. In the dark the page shows the block and not the
print, as the site does: the wood is dark and the cuts are light.

Usage: python3 guizo/site/banner.py OUTPUT_FOLDER

It needs the standard library alone, and two runs give the same bytes.
"""

from __future__ import annotations

import json
import os
import random
import re
import sys
import tomllib
from html import escape
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
# (the folder with woodcut.py and faults.toml, when this file is not in it)
SITE = Path(os.environ.get("GUIZO_SITE", HERE))
sys.path.insert(0, str(SITE))
import woodcut  # noqa: E402

LETTERS = json.loads((HERE / "letters.json").read_text(encoding="utf-8"))


class Colours(NamedTuple):
    """The two colours of a print, and the leaf that the page itself is."""

    ink: str
    paper: str
    leaf: str


THEMES = {"": Colours("#17140c", "#f3c21f", "#ffffff"), "-dark": Colours("#f3c21f", "#17140c", "#0d1117")}

# The rattle shakes for a second, a little after the page opens and then at every turn of the clock.
PERIOD, BEGIN, SHAKES, ONE = 11.0, 1.4, 22, 0.046


def shaking() -> str:
    """The rules of the shake. Whoever asks the system for less motion sees a rattle that stands still."""

    def at(seconds: float) -> str:
        return f"{100 * seconds / PERIOD:.2f}%"

    end = BEGIN + SHAKES * ONE
    turns = "".join(f"{at(BEGIN + k * ONE)}{{transform:rotate({'-' if k % 2 else ''}2.6deg)}}" for k in range(1, SHAKES))
    return (
        ".noise{opacity:0}"
        f"@keyframes shake{{0%,{at(BEGIN)}{{transform:rotate(0)}}{turns}{at(end)},100%{{transform:rotate(0)}}}}"
        f"@keyframes noise{{0%,{at(BEGIN)}{{opacity:0}}{at(BEGIN + 0.12)},{at(end - 0.2)}{{opacity:1}}{at(end)},100%{{opacity:0}}}}"
        f"@media (prefers-reduced-motion:no-preference){{.shaker{{animation:shake {PERIOD:g}s linear infinite}}.noise{{animation:noise {PERIOD:g}s linear infinite}}}}"
    )


def width(text: str, size: float) -> float:
    """How wide a line of letters is at this size."""
    pairs = sum(LETTERS["kerning"].get(a + b, 0) for a, b in zip(text, text[1:]))
    return (sum(LETTERS["letters"][letter]["advance"] for letter in text) + pairs) * size / LETTERS["em"]


def words(text: str, x: float, y: float, size: float, colour: str) -> str:
    """A line of letters that stands on `y` and starts at `x`."""
    shapes, far = [], 0
    for k, letter in enumerate(text):
        if k:
            far += LETTERS["kerning"].get(text[k - 1] + letter, 0)
        drawn = LETTERS["letters"][letter]
        if drawn["path"]:
            shapes.append(f'<path transform="translate({far})" d="{drawn["path"]}"/>')
        far += drawn["advance"]
    return f'<g fill="{colour}" transform="translate({x:.1f} {y:.1f}) scale({size / LETTERS["em"]:.4f})">{"".join(shapes)}</g>'


def leaf(x: float, y: float, wide: float, high: float, colour: str, name: str, depth: float = 6.0) -> str:
    """A sheet as a knife leaves it: four sides that are nearly straight."""
    chance = random.Random(f"leaf {name}")
    points = []
    corners = [(x, y), (x + wide, y), (x + wide, y + high), (x, y + high)]
    for (x0, y0), (x1, y1) in zip(corners, [*corners[1:], corners[0]]):
        length = abs(x1 - x0) + abs(y1 - y0)
        inward = ((y0 - y1) / length, (x1 - x0) / length)
        s = chance.uniform(0, 8)
        while s < length - 8:
            off = chance.uniform(0, depth)
            points.append((x0 + (x1 - x0) * s / length + inward[0] * off, y0 + (y1 - y0) * s / length + inward[1] * off))
            s += chance.uniform(30, 110)
    return f'<path fill="{colour}" d="M' + "L".join(f"{a:.1f} {b:.1f}" for a, b in points) + 'Z"/>'


def placed(drawing: str, x: float, y: float, wide: float, high: float, colours: Colours) -> str:
    """A picture of woodcut.py inside another, in a box of its own and in two plain colours."""
    box = re.search(r'viewBox="([^"]*)"', drawing).group(1)
    inside = drawing[drawing.index(">") + 1 : drawing.rindex("</svg>")]
    inside = inside.replace("currentColor", colours.ink).replace("var(--paper)", colours.paper)
    return f'<svg x="{x:g}" y="{y:g}" width="{wide:g}" height="{high:g}" viewBox="{box}">{inside}</svg>'


def picture(wide: int, high: int, title: str, parts: list[str], style: str = "") -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {wide} {high}" width="{wide}" height="{high}" role="img" aria-labelledby="title">'
        f'<title id="title">{escape(title)}</title>{f"<style>{style}</style>" if style else ""}{"".join(parts)}</svg>\n'
    )


def framed(x: float, y: float, wide: float, high: float, colour: str, inside: str, name: str) -> str:
    """A sheet with a line of ink around it."""
    return leaf(x, y, wide, high, colour, name) + leaf(x + 9, y + 9, wide - 18, high - 18, inside, f"{name} inside", 3)


def segments(count: int) -> list[tuple[str, str]]:
    """The segments of a rattle for so many corrections. In a picture they lead nowhere and have no name."""
    return [("", "")] * len(woodcut.segments(range(count)))


def banner(count: int, colours: Colours) -> str:
    """The cover: the name, what the animal does, and the animal."""
    snake = woodcut.cascavel(segments(count), "")
    return picture(
        1200,
        450,
        "Guizo. It rattles before the bug bites.",
        [
            leaf(0, 0, 1200, 450, colours.paper, "banner"),
            words("guizo", 50, 212, 246, colours.ink),
            words("It rattles before", 54, 336, 74, colours.ink),
            words("the bug bites.", 54, 406, 74, colours.ink),
            placed(snake, 650, 5, 514, 439.5, colours),
        ],
        shaking(),
    )


def verdicts(count: int, theme: str) -> str:
    """One statement and two answers. The rattle makes its noise beside the second one."""
    colours = THEMES[theme]
    ink, slip, text = ("#17140c", "#f3c21f", "#17140c") if not theme else ("#17140c", "#ece5d3", "#ece5d3")
    ours = Colours(colours.paper, colours.ink, colours.leaf)
    rattle = woodcut.rattle(segments(count), "").replace('class="noise"', "")
    return picture(
        1200,
        268,
        "The statement: 5 equals 4. Rattle, as published: accepted. Guizo: rejected.",
        [
            f'<g transform="rotate(-3 150 134)">{leaf(14, 40, 270, 188, slip, "slip")}{words("5 = 4", 38, 176, 120, ink)}</g>',
            framed(308, 8, 392, 252, text, colours.leaf, "base"),
            words("Rattle, as published", 340, 86, 44, text),
            words("Accepted", 338, 204, 94, text),
            leaf(716, 8, 476, 252, colours.ink, "guizo"),
            words("Guizo", 750, 86, 44, colours.paper),
            words("Rejected", 748, 204, 99, colours.paper),
            placed(rattle, 1086, 14, 96, 240, ours),
        ],
    )


def tail(count: int, colours: Colours) -> str:
    """The end of the page: how many faults were corrected, and the rattle that counts them, lying down."""
    rattle = woodcut.rattle(segments(count), "")
    wide, high = (float(it) for it in re.search(r'viewBox="[-\d.]+ [-\d.]+ ([\d.]+) ([\d.]+)"', rattle).groups())
    # That picture ends in loose scales. Here they are beyond the edge, where the rest of the animal is.
    long = 536 * high / (high - 85)
    sheet = leaf(0, 0, 1200, 230, colours.paper, "tail")
    return picture(
        1200,
        230,
        f"{count} faults corrected. Bring the next one.",
        [
            sheet,
            f'<clipPath id="sheet">{sheet}</clipPath>',
            words(f"{count} faults corrected.", 52, 104, 74, colours.ink),
            words("Bring the next one.", 52, 184, 74, colours.ink),
            # (it lies with its tip to the left)
            f'<g clip-path="url(#sheet)"><g transform="translate(664 {115 + long * wide / high / 2:.1f}) rotate(-90)">'
            f"{placed(rattle, 0, 0, long * wide / high, long, colours)}</g></g>",
        ],
        ".noise{opacity:0}",
    )


def button(label: str, colours: Colours) -> str:
    """A block of ink with a word cut in it, as the site has them. It goes where the page puts a link."""
    size, room, high = 40, 34, 76
    wide = round(width(label, size) + 2 * room)
    return picture(wide, high, label, [leaf(0, 0, wide, high, colours.ink, label, 4), words(label, room, 52, size, colours.paper)])


def corrected() -> int:
    """How many faults the site says are corrected: those of faults.toml, and those of the registry of corrections."""
    lists = {SITE / "faults.toml": "fault", SITE.parent / "registry/corrections.toml": "correction"}
    return sum(len(tomllib.loads(file.read_text(encoding="utf-8"))[name]) for file, name in lists.items())


def main(output: Path) -> None:
    count = corrected()
    for theme, colours in THEMES.items():
        pictures = {
            "banner": banner(count, colours),
            "verdicts": verdicts(count, theme),
            "tail": tail(count, colours),
            "try": button("Try it in your browser", colours),
            "install": button("Install it", colours),
        }
        for name, drawn in pictures.items():
            file = output / f"{name}{theme}.svg"
            file.write_text(drawn, encoding="utf-8", newline="\n")
            print(file.name, file.stat().st_size, "bytes")
    page = output / "README.md"
    said = re.findall(r"(\d+) faults corrected", page.read_text(encoding="utf-8")) if page.exists() else []
    if any(int(it) != count for it in said):
        sys.exit(f"{page} says {', '.join(said)} faults corrected, and the repository has {count}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
