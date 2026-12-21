#!/usr/bin/env python3
# Copyright 2026 Open Rattle contributors
# SPDX-License-Identifier: Apache-2.0
"""Refuse build outputs and other huge files in the index.

#1069 committed build/rattle and build/libantt_facade.dylib, about 110 MB of
macOS binaries left by a local bootstrap, with `git add -A` (21 Dec 2026).
Every clone pays for them for good. The tree holds only what a person
writes or a script regenerates, so this refuses, in what is staged:

- an executable (ELF, Mach-O or PE) over EXECUTABLE bytes: a build output.
  The x86 model's examples are hand-assembled ELF files of a few hundred
  bytes, and stay allowed;
- any file over LARGEST bytes. The largest files we keep are mathlib name
  tables of about 4.4 MB.

    python3 -B .github/scripts/tracked_binaries.py
"""
import subprocess
import sys

EXECUTABLE = 64 * 1024
LARGEST = 8 * 1024 * 1024
MAGIC = {b"\x7fELF": "an ELF executable", b"\xcf\xfa\xed\xfe": "a Mach-O executable",
         b"\xfe\xed\xfa\xcf": "a Mach-O executable", b"\xca\xfe\xba\xbe": "a Mach-O universal binary",
         b"MZ": "a Windows executable"}


def kind(head):
    """What an executable header says the file is, or None."""
    for magic, name in MAGIC.items():
        if head.startswith(magic):
            return name
    return None


def why_refused(size, head):
    """The reason a file of SIZE bytes starting with HEAD may not be committed, or None."""
    if size > LARGEST:
        return f"{size} bytes, over the {LARGEST} a file may have"
    what = kind(head)
    if what and size > EXECUTABLE:
        return f"{what} of {size} bytes: a build output, not source"
    return None


def git(*args, data=None):
    return subprocess.run(["git", *args], input=data, capture_output=True, check=True).stdout


def staged():
    """[(path, blob id, size)] of every file in the index."""
    rows = []
    for line in git("ls-files", "-s", "-z").split(b"\0"):
        if line:
            meta, path = line.split(b"\t", 1)
            mode, blob = meta.split()[:2]
            if mode != b"160000":  # a submodule is a commit, not a blob
                rows.append((path.decode(), blob.decode()))
    sizes = git("cat-file", "--batch-check=%(objectsize)", data="".join(b + "\n" for _, b in rows).encode())
    return [(p, b, int(s)) for (p, b), s in zip(rows, sizes.split())]


def main():
    bad = []
    for path, blob, size in staged():
        if size <= EXECUTABLE:
            continue
        head = git("cat-file", "blob", blob)[:4] if size <= LARGEST else b""
        reason = why_refused(size, head)
        if reason:
            bad.append(f"{path}: {reason}")
    for line in bad:
        print(f"::error::{line}", file=sys.stderr)
    if bad:
        print("tracked-binaries: remove these with `git rm --cached` and keep build outputs out of the tree", file=sys.stderr)
        return 1
    print("tracked-binaries: no build output or huge file is tracked")
    return 0


if __name__ == "__main__":
    sys.exit(main())
