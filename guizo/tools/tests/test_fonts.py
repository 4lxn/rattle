# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Tests of the reader of fonts: what the leak scan sees in one, and what it must not take for one."""

from __future__ import annotations

import struct
import sys
import unittest
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from guizo_tools import fonts, scan  # noqa: E402

ADDRESS = "someone" + "@example.com"
NAMES = "Written by nobody".encode("utf-16-be")


def font(*tables: tuple[bytes, bytes], before: bytes = b"", after: bytes = b"", **changed: int) -> bytes:
    """A font with the given tables. `changed` replaces fields of the header. `before` stands in front of each
    table, where no table has it, and `after` follows the last one."""
    start = 44 + 20 * len(tables)
    directory, body = b"", b""
    for tag, content in tables:
        packed = min(zlib.compress(content), content, key=len)
        body += before
        directory += struct.pack(">4sLLLL", tag, start + len(body), len(packed), len(content), 0)
        body += packed + bytes(-len(packed) % 4)
    fields = {"flavor": 0x10000, "length": start + len(body) + len(after), "tables": len(tables), "reserved": 0, "size": 0, "major": 1, "minor": 0}
    fields |= dict.fromkeys(("meta_at", "meta_length", "meta_size", "private_at", "private_length"), 0) | changed
    return struct.pack(">4sLLHHLHHLLLLL", b"wOFF", *fields.values()) + directory + body + after


class Read(unittest.TestCase):
    def test_text_in_one_byte_and_in_two_whether_or_not_it_is_packed(self) -> None:
        packed = b"many letters " * 20
        self.assertLess(len(zlib.compress(packed)), len(packed))
        self.assertEqual(fonts.text_of(font((b"glyf", packed), (b"name", b"\0\1" + NAMES))), f"{packed.decode()}\nWritten by nobody")

    def test_a_leak_in_a_font_is_found(self) -> None:
        for content in (f"by {ADDRESS}".encode("utf-16-be"), f"by {ADDRESS}".encode(), b"\0\1\2" * 40 + ADDRESS.encode()):
            with self.subTest(content=content[:12]):
                found = scan.scan_file("a.woff", font((b"glyf", b"\0\1\2\3"), (b"name", content)), [])
                self.assertEqual(found, [f"a.woff:1: email: {ADDRESS}"])

    def test_a_font_without_a_leak_passes(self) -> None:
        self.assertEqual(scan.scan_file("a.woff", font((b"cvt ", b"\0\1"), (b"name", NAMES)), []), [])

    def test_the_fonts_of_the_site_are_read(self) -> None:
        listed = sorted((Path(__file__).resolve().parents[2] / "site/fonts").glob("*.woff"))
        self.assertEqual(len(listed), 3)
        for file in listed:
            with self.subTest(font=file.name):
                self.assertIn("Copyright", fonts.text_of(file.read_bytes()) or "")


class Refused(unittest.TestCase):
    """Each of these has a part that would escape the scan, or is no font."""

    def test_what_has_a_part_that_is_not_accounted_for(self) -> None:
        good = font((b"glyf", b"outlines " * 9), (b"name", NAMES))
        self.assertIsNotNone(fonts.text_of(good))
        first = struct.unpack_from(">L", good, 48)[0]
        broken = {
            "bytes after the last table": font((b"name", NAMES), after=b"more"),
            "a length that is not that of the file": font((b"name", NAMES), after=b"more", length=len(font((b"name", NAMES)))),
            "a block of metadata": font((b"name", NAMES), meta_at=64, meta_length=4, meta_size=4),
            "a private block": font((b"name", NAMES), private_at=64, private_length=4),
            "a field that has to be zero": font((b"name", NAMES), reserved=7),
            "a table of an unknown kind": font((b"name", NAMES), (b"note", b"anything")),
            "bytes in front of a table": font((b"glyf", b"outlines"), (b"name", NAMES), before=b"hide"),
            "more tables than there is room for": font((b"name", NAMES), tables=900),
            "a table that does not unpack": good[:first] + b"\0\0\0\0" + good[first + 4 :],
            "a table of another size": good[:56] + struct.pack(">L", 80) + good[60:],
            "a file that ends too soon": good[:-4],
            "another font format": b"wOF2" + good[4:],
            "a picture": b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR",
            "nothing": b"",
        }
        for what, data in broken.items():
            with self.subTest(what=what):
                self.assertIsNone(fonts.text_of(data))
                if b"\0" in data:
                    self.assertEqual(scan.scan_file("a.woff", data, []), [f"a.woff: {scan.NOT_TEXT}"])

    def test_padding_that_is_not_empty(self) -> None:
        good = font((b"name", b"\0\1\2\3\4"))
        self.assertIsNotNone(fonts.text_of(good))
        self.assertIsNone(fonts.text_of(good[:-1] + b"x"))

    def test_bytes_after_the_end_of_a_packed_table(self) -> None:
        content = b"outlines " * 9
        packed = zlib.compress(content) + b"hidden"
        start = 44 + 20
        data = struct.pack(">4sLLLL", b"glyf", start, len(packed), len(content), 0) + packed + bytes(-len(packed) % 4)
        header = struct.pack(">4sLLHHLHHLLLLL", b"wOFF", 0x10000, 44 + len(data), 1, 0, 0, 1, 0, 0, 0, 0, 0, 0)
        self.assertIsNone(fonts.text_of(header + data))


if __name__ == "__main__":
    unittest.main()
