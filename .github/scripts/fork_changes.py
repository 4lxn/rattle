#!/usr/bin/env python3
"""Check FORK-CHANGES.md against the real diff from upstream.

Every upstream file this fork edits, renames or deletes must have a row in
FORK-CHANGES.md, and every row must name such a file. Files the fork adds
need no row. Usage: fork_changes.py UPSTREAM_REV (for example FETCH_HEAD
after `git fetch https://github.com/anthropics/rattle.git main`).
"""
import re
import subprocess
import sys


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    upstream = sys.argv[1]
    out = subprocess.run(
        ["git", "diff", "--name-status", "-z", "--diff-filter=MRD", f"{upstream}...HEAD"],
        check=True, capture_output=True).stdout.decode()
    fields = [f for f in out.split("\0") if f]
    changed: set[str] = set()
    i = 0
    while i < len(fields):
        # A rename is listed under its upstream name: "R100", old, new.
        changed.add(fields[i + 1])
        i += 3 if fields[i].startswith("R") else 2
    with open("FORK-CHANGES.md", encoding="utf-8") as f:
        listed = set(re.findall(r"^\| `([^`]+)` \|", f.read(), re.M))
    status = 0
    for p in sorted(changed - listed):
        print(f"::error file=FORK-CHANGES.md::{p} differs from upstream but has no row in FORK-CHANGES.md")
        status = 1
    for p in sorted(listed - changed):
        print(f"::error file=FORK-CHANGES.md::{p} has a row but no longer differs from upstream: remove the row")
        status = 1
    print(f"fork-changes: {len(changed)} upstream files changed, {len(listed)} rows")
    return status


if __name__ == "__main__":
    sys.exit(main())
