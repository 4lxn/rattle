# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Writes letters.json, the outlines of the letters that banner.py sets in the pictures of the repository page.

A picture shown by `<img>` cannot load a font, so its words have to be shapes. This runs by hand, when the
font of the titles changes, and needs fontTools, which nothing else in this repository needs. banner.py
reads letters.json with the standard library alone.

Usage: python letters.py fonts/guizo-cordel.woff letters.json

The outlines are those of Londrina Solid Black, by Marcelo Magalhães, under the SIL Open Font License 1.1:
see fonts/guizo-cordel-OFL.txt.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

# What a title in English may need. A letter that is not here has to be added here first.
WANTED = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 .,:;!?'-+=()/\u2019\u201c\u201d"


def kerning(font: TTFont, names: set[str]) -> dict[tuple[str, str], int]:
    """How much closer or further apart two glyphs stand, from the pair adjustments of the font."""
    pairs: dict[tuple[str, str], int] = {}
    if "GPOS" not in font:
        return pairs
    for lookup in font["GPOS"].table.LookupList.Lookup:
        for table in lookup.SubTable:
            table = getattr(table, "ExtSubTable", table)
            if table.LookupType != 2:
                continue
            firsts = [name for name in table.Coverage.glyphs if name in names]
            if table.Format == 1:
                for name in firsts:
                    for record in table.PairSet[table.Coverage.glyphs.index(name)].PairValueRecord:
                        if record.SecondGlyph in names and record.Value1:
                            pairs.setdefault((name, record.SecondGlyph), getattr(record.Value1, "XAdvance", 0) or 0)
            else:
                for name in firsts:
                    row = table.Class1Record[table.ClassDef1.classDefs.get(name, 0)].Class2Record
                    for other in names:
                        value = row[table.ClassDef2.classDefs.get(other, 0)].Value1
                        if value and getattr(value, "XAdvance", 0):
                            pairs.setdefault((name, other), value.XAdvance)
    return pairs


def main(source: Path, target: Path) -> None:
    font = TTFont(source)
    glyphs, names = font.getGlyphSet(), font.getBestCmap()
    letters = {}
    for letter in WANTED:
        pen = SVGPathPen(glyphs, ntos=lambda number: f"{number:.0f}")
        # (a font counts upwards, and a picture counts downwards)
        glyphs[names[ord(letter)]].draw(TransformPen(pen, (1, 0, 0, -1, 0, 0)))
        letters[letter] = {"advance": glyphs[names[ord(letter)]].width, "path": pen.getCommands()}
    called = {names[ord(letter)]: letter for letter in WANTED}
    kerns = {called[a] + called[b]: by for (a, b), by in sorted(kerning(font, set(called)).items()) if by}
    head = {
        "about": "Outlines of Londrina Solid Black, by Marcelo Magalhaes, SIL Open Font License 1.1. Written by letters.py.",
        "em": font["head"].unitsPerEm,
        "capital": getattr(font["OS/2"], "sCapHeight", 0),
        "small": getattr(font["OS/2"], "sxHeight", 0),
    }
    lines = [f' "{key}": {json.dumps(value)},' for key, value in head.items()]
    lines.append(' "kerning": ' + json.dumps(dict(sorted(kerns.items())), ensure_ascii=False, separators=(",", ":")) + ",")
    lines.append(' "letters": {')
    lines.append(",\n".join(f"  {json.dumps(letter, ensure_ascii=False)}: {json.dumps(it, separators=(',', ':'))}" for letter, it in sorted(letters.items())))
    target.write_text("{\n" + "\n".join(lines) + "\n }\n}\n", encoding="utf-8", newline="\n")
    print(target, target.stat().st_size, "bytes,", len(letters), "letters,", len(kerns), "pairs")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
