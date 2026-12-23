# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""The text inside a font, for the leak scan.

The scan refuses a file that is not text, because it cannot tell what is in it. A font in the format WOFF
1.0 is a list of tables, each packed with zlib or as it is, and that much can be read. It is read only when
no part of the file is left over: every byte belongs to the header, to the directory or to a table, each
table is of a kind that this module names, and there is neither a block of metadata nor a private one.
What is no such font stays a file that the scan cannot read.
"""

from __future__ import annotations

import re
import struct
import zlib

_HEADER = struct.Struct(">4sLLHHLHHLLLLL")
_ENTRY = struct.Struct(">4sLLLL")
# The tables of OpenType that hold outlines, metrics, names and layout.
TABLES = frozenset(
    "GDEF GPOS GSUB HVAR MVAR OS/2 STAT avar cmap cvt fpgm fvar gasp glyf gvar head hhea hmtx loca maxp name post prep".split()
)
# Letters in a row, each in one byte or, as the names of a font are written, in two.
_RUNS = re.compile(rb"[\x20-\x7e]{4,}|(?:\0[\x20-\x7e]){4,}")


def _unpacked(data: bytes, size: int) -> bytes | None:
    """The bytes of a table, or None when they are not `size` bytes and nothing else."""
    if len(data) < size:
        reader = zlib.decompressobj()
        try:
            unpacked = reader.decompress(data, size + 1)
        except zlib.error:
            return None
        data = unpacked if reader.eof and not reader.unused_data else b""
    return data if len(data) == size else None


def text_of(data: bytes) -> str | None:
    """The text in a font, with a line for each run of letters. None for what this module cannot read whole."""
    if len(data) < _HEADER.size or not data.startswith(b"wOFF"):
        return None
    # (the last five are the places and the sizes of the block of metadata and of the private one)
    _, _, length, count, reserved, _, _, _, *blocks = _HEADER.unpack_from(data)
    end = _HEADER.size + count * _ENTRY.size
    if length != len(data) or end > length or reserved or any(blocks):
        return None
    lines: list[str] = []
    for tag, offset, packed, size, _ in sorted(_ENTRY.iter_unpack(data[_HEADER.size : end]), key=lambda entry: entry[1]):
        if offset != end or tag.decode("latin-1").rstrip() not in TABLES:
            return None
        end = offset + packed + -packed % 4
        table = _unpacked(data[offset : offset + packed], size)
        if table is None or any(data[offset + packed : end]):
            return None
        lines += [run.replace(b"\0", b"").decode("ascii") for run in _RUNS.findall(table)]
    return "\n".join(lines) if end == length else None
