# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Makes the font files of this folder from the ones that their authors publish.

It runs by hand, when a font changes: the site is built from the files that it left here. It needs
fontTools, which nothing else in this repository needs. The format is WOFF and not WOFF 2, which would
be a quarter smaller, because the leak scan reads what is in a WOFF font (guizo/tools/guizo_tools/fonts.py).

Usage: python subset.py FOLDER_WITH_THE_ORIGINALS ROOT_OF_THE_REPOSITORY

The licence of the fonts (OFL-1.1) lets anyone change them. Two of them reserve their names for the
files of their authors, so what is cut from those two has a name of its own here.
"""

from __future__ import annotations

import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

HERE = Path(__file__).resolve().parent
LATIN = set(range(0x20, 0x7F)) | set(range(0xA0, 0x180)) | {0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2022, 0x2026, 0x2192, 0x2212, 0x20AC, 0x2191, 0x2197}
# Signs that proofs use, whether or not a file of the library has them today.
MATHS = set(range(0x370, 0x400)) | set(range(0x2070, 0x20A0)) | set(range(0x2100, 0x2150)) | set(range(0x2190, 0x2300)) | {0x1D540, 0x1D53D, 0x1D539, 0x27E8, 0x27E9, 0x2985, 0x2986, 0x2983, 0x2984, 0x25CC, 0x21A6}


def used_by_the_library(root: Path) -> set[int]:
    """Every character in the proofs that the page can open."""
    found: set[int] = set()
    for folder in ("antt/lib", "antt/docs/primer", "guizo/site"):
        for file in (root / folder).rglob("*.antt"):
            if file.is_file():
                found |= {ord(letter) for letter in file.read_text(encoding="utf-8")}
    return found


def rename(font: TTFont, name: str) -> None:
    for record in font["name"].names:
        if record.nameID in (1, 4, 16):
            record.string = name
        elif record.nameID == 6:
            record.string = name.replace(" ", "")
        elif record.nameID == 3:
            record.string = f"{name}; cut from the original for the site of Guizo"


def cut(font: TTFont, letters: set[int], out: str, features: list[str]) -> None:
    options = subset.Options()
    options.flavor = "woff"
    options.layout_features = features
    options.name_IDs = [0, 1, 2, 3, 4, 5, 6, 13, 14]
    options.notdef_outline = True
    options.hinting = False
    cutter = subset.Subsetter(options)
    cutter.populate(unicodes=letters)
    cutter.subset(font)
    font.flavor = "woff"
    font.save(HERE / out)
    print(out, (HERE / out).stat().st_size, "bytes", len(font.getBestCmap()), "characters")


def main(originals: Path, root: Path) -> None:
    display = TTFont(originals / "LondrinaBlack.ttf")
    rename(display, "Guizo Cordel")
    cut(display, LATIN, "guizo-cordel.woff", ["kern", "liga"])

    text = instancer.instantiateVariableFont(TTFont(originals / "Archivo.ttf"), {"wdth": 100, "wght": (400, 700)})
    cut(text, LATIN, "archivo.woff", ["kern", "liga", "tnum"])

    code = TTFont(originals / "JuliaMono-Regular.ttf")
    letters = LATIN | MATHS | used_by_the_library(root)
    rename(code, "Guizo Mono")
    cut(code, letters, "guizo-mono.woff", ["kern", "mark", "mkmk", "ccmp"])


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
