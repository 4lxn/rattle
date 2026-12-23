# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Whether a checkout holds the files that git recorded.

A system can change what it is given without a word: it leaves out a file whose name it refuses, it writes a
symbolic link as a small file of text, or it ends each line in its own way. `git status` does not show the
last two, because git knows that it did them. So each file is read here, and its bytes are compared.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

LINK, FOLDER_OF_ANOTHER_REPOSITORY = "120000", "160000"


def recorded(listing: bytes) -> list[tuple[str, str, str]]:
    """The mode, the id and the path of each entry that `git ls-files --stage -z` lists."""
    found = []
    for entry in filter(None, listing.split(b"\0")):
        about, path = entry.split(b"\t", 1)
        mode, blob, _stage = about.decode("ascii").split()
        found.append((mode, blob, path.decode("utf-8")))
    return found


def blob_id(data: bytes) -> str:
    """The id that git gives a file with these bytes."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest()


def difference(file: Path, mode: str, blob: str) -> str | None:
    """What is wrong with a file of the checkout, or None when it is the one that git recorded."""
    if not os.path.lexists(file):
        return "it is not there"
    if mode == LINK:
        if not file.is_symlink():
            return "it was recorded as a symbolic link, and is none"
        data = os.readlink(file).replace(os.sep, "/").encode()
    elif file.is_symlink() or not file.is_file():
        return "it was recorded as a file, and is none"
    else:
        data = file.read_bytes()
    if blob_id(data) == blob:
        return None
    if mode != LINK and blob_id(data.replace(b"\r\n", b"\n")) == blob:
        return "its lines end in another way"
    return "it has other bytes"


def problems(root: Path, listing: bytes) -> list[str]:
    """Each file of the checkout at `root` that is not as the listing has it."""
    entries = [it for it in recorded(listing) if it[0] != FOLDER_OF_ANOTHER_REPOSITORY]
    if not entries:
        return ["no file was listed, so nothing was checked"]
    said = ((path, difference(root / path, mode, blob)) for mode, blob, path in entries)
    return [f"{path}: {what}" for path, what in said if what]
