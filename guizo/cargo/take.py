#!/usr/bin/env python3
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Takes `cargo rattle` from Open Rattle, and later brings in what changed there.

    git fetch https://github.com/openrattleorg/rattle main
    python3 guizo/cargo/take.py FETCH_HEAD

Each file is written under the names of this project, with a note of where it came from. What Guizo
changed by hand stays: a file that is here already is merged, with the version of COMMIT as the common
base of both. Conflicts are left in the file, as `git merge` leaves them. When they are gone, put the new
commit into COMMIT and run this again with it, which then only renews the notes. Nothing that was taken
is run here.
"""

import re
import subprocess
import sys
import tempfile
from pathlib import Path

URL = "https://github.com/openrattleorg/rattle"
COMMIT = "a0582d826dd6f805ca2345c12ac156852eceab3c"
FOLDER = "stack/cargo-rattle"
HERE = Path(__file__).resolve().parent

# What stays behind, and why.
LEFT_OUT = {
    "README.md": "the README.md of this folder takes its place",
    "GUIDE.md": "it is about the package index of Open Rattle",
    "cargo-rattle.cmd": "there is no compiler of Guizo for Windows",
    "windows/launcher.rs": "there is no compiler of Guizo for Windows",
    "tests/test_index_round_trip.py": "it asks the validator of the index of Open Rattle, which is not here",
}
# Files that are data, and so have no room for a note. README.md names them.
DATA = (".json", ".txt", ".gitattributes", "LICENSE")
RENAMED = "`cargo rattle` is `cargo guizo` here"
# What was changed by hand, for the note of each file. The others were only renamed.
CHANGED = {}
# What `leak-scan` takes for an address or for somebody's folder: a package at a version, and made-up names.
# Those lines get the words that the scan asks for.
NOT_A_LEAK = (("email", re.compile(r"\b(tiny|http)@\d+\.\d+|\bsomeone@host\.1234|\buser@github\.com/a/b")),
              ("windows-user-path", re.compile(r"C:(/|\\\\)Users(/a%20b|\\\\a b)")))


def git(*words):
    return subprocess.run(["git", "-C", str(HERE), *words], check=True, stdout=subprocess.PIPE).stdout


def renamed(text):
    """The text with the name of the command changed. A path of Open Rattle keeps its name."""
    text = text.replace("cargo rattle", "cargo guizo").replace("cargo_rattle", "cargo_guizo")
    return re.sub(r"(?<!stack/)cargo-rattle", "cargo-guizo", text)


def marked(text):
    """The text with a mark at the end of each line that `leak-scan` would stop at for nothing."""
    lines = text.split("\n")
    for at, line in enumerate(lines):
        rules = [rule for rule, pattern in NOT_A_LEAK if pattern.search(line)]
        lines[at] += "".join("  # leakscan:allow %s" % rule for rule in rules)
    return "\n".join(lines)


def noted(name, text, commit):
    """The text with the note after its first line, if that says what runs the file, or before it."""
    lines = ["Taken from %s/%s of Open Rattle" % (FOLDER, name), "(%s)" % URL,
             "at commit %s, under Apache-2.0." % commit,
             "Modified by the Guizo project: %s." % "; ".join([RENAMED] + CHANGED.get(name, []))]
    if name.endswith(".md"):
        return "<!-- %s -->\n\n%s" % ("\n     ".join(lines), text)
    first, rest = text.split("\n", 1) if text.startswith("#!") else ("", text)
    return (first and first + "\n") + "".join("# %s\n" % line for line in lines) + rest


def files(commit):
    """{the name here: the bytes} of what is taken from a commit."""
    found = {}
    for path in git("ls-tree", "-r", "--full-tree", "--name-only", commit, FOLDER).decode().splitlines():
        name = path[len(FOLDER) + 1:]
        if name in LEFT_OUT:
            continue
        data = git("show", "%s:%s" % (commit, path))
        if name != "LICENSE":
            text = renamed(data.decode("utf-8"))
            data = (text if name.endswith(DATA) else marked(noted(name, text, commit))).encode("utf-8")
        found[renamed(name)] = data
    return found


def merged(ours, base, theirs):
    """(the bytes of a merge of three, how many conflicts it has)."""
    with tempfile.TemporaryDirectory() as folder:
        paths = []
        for label, data in (("ours", ours), ("base", base), ("theirs", theirs)):
            paths.append(Path(folder) / label)
            paths[-1].write_bytes(data)
        done = subprocess.run(["git", "merge-file", "-p", *map(str, paths)], stdout=subprocess.PIPE)
    if done.returncode < 0 or done.returncode > 127:
        sys.exit("git merge-file ended with %d" % done.returncode)
    return done.stdout, done.returncode


def main(argv):
    if len(argv) != 1 or argv[0].startswith("-"):
        sys.exit(__doc__)
    commit = git("rev-parse", "--verify", argv[0] + "^{commit}").decode().strip()
    new = files(commit)
    old = new if commit == COMMIT else files(COMMIT)
    conflicts = 0
    for name, data in sorted(new.items()):
        path = HERE / name
        if path.exists():
            data, found = merged(path.read_bytes(), old.get(name, b""), data)
            conflicts += found
            if found:
                print("%s: %d conflicts" % (name, found))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    for name in sorted(set(old) - set(new)):
        print("%s is gone there, and still here" % name)
    print("%d files of %s, %d conflicts" % (len(new), commit, conflicts))
    return 1 if conflicts else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
