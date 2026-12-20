#!/usr/bin/env python3
# Copyright 2026 Open Rattle contributors
# SPDX-License-Identifier: Apache-2.0
"""Enforce NAMING.md: names follow Rust or plain English, never an invented name.

1. Each folder in stack/ and each rattle/bazel/*.bzl file is named only with
   words from NAMING.md's Words table (split on - and _, trailing digits
   ignored, so http2 is http).
2. A name from the Retired names table appears in no tracked file but
   NAMING.md and the files its row lists.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def table(text, heading):
    """The rows (lists of cells) of the first table under `## heading`."""
    rows, inside = [], False
    for line in text.splitlines():
        if line.startswith("## "):
            if inside and rows:
                break
            inside = line[3:].strip() == heading
            continue
        if inside and line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            rows.append(cells)
    if len(rows) < 2:
        raise ValueError(f"NAMING.md has no table under ## {heading}")
    return rows[2:]  # skip the header and the --- line


def tracked(root):
    out = subprocess.run(["git", "-C", str(root), "ls-files", "-z"], check=True, capture_output=True).stdout
    return [p for p in out.decode().split("\0") if p]


def names_to_check(files):
    """(what, name) for each stack/ folder and each rattle/bazel/*.bzl file."""
    seen = set()
    for path in files:
        parts = path.split("/")
        if parts[0] == "stack" and len(parts) > 2 and parts[1] not in seen:
            seen.add(parts[1])
            yield f"stack/{parts[1]}/", parts[1]
        if len(parts) == 3 and parts[:2] == ["rattle", "bazel"] and parts[2].endswith(".bzl"):
            yield path, parts[2][:-4]


def check(root, files):
    text = (root / "NAMING.md").read_text(encoding="utf-8")
    words = {row[0] for row in table(text, "Words")}
    errors = []
    for what, name in names_to_check(files):
        for word in re.split(r"[-_]", name):
            if re.sub(r"\d+$", "", word) not in words:
                errors.append(f"{what}: the word {word!r} is not in NAMING.md's Words table. Use Rust's word or a plain "
                              f"English one, never an invented name; if it is one, add a row for it there")
    for row in table(text, "Retired names"):
        name, instead, kept = row[0], row[1], {p.strip() for p in row[2].split(",") if p.strip()}
        pattern = re.compile(re.escape(name), re.IGNORECASE)
        for path in files:
            if path == "NAMING.md" or path in kept:
                continue
            try:
                body = (root / path).read_text(encoding="utf-8")
            except (UnicodeDecodeError, FileNotFoundError, IsADirectoryError):
                body = ""
            if pattern.search(path) or pattern.search(body):
                errors.append(f"{path}: uses the retired name {name!r}; use {instead} (NAMING.md)")
    return errors


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="exit 1 if a name breaks NAMING.md")
    ap.parse_args(argv)
    errors = check(ROOT, tracked(ROOT))
    for e in errors:
        print(e, file=sys.stderr)
    if errors:
        return 1
    print("naming: every name follows NAMING.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
