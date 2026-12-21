# Copyright 2026 Open Rattle contributors
# SPDX-License-Identifier: Apache-2.0

"""check_lists.py: compares the lists that have to agree. It ends with 0 if they do.

- The functions of the model are those that a program can reach: `KNOWN_IMPORTS`, which the compiler lets a program declare, and
  the two lists of the runtime. Each has the DLL that they say.
- The table in Lean and the one in AnTT have the same rows and the same short names for parameters.
"""

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
BACKEND = HERE.parent.parent / "rattle/compiler/backend/windows/src"
DLLS = {
    "kernel32.dll": "kernel32", "api-ms-win-core-synch-l1-2-0.dll": "synch", "ws2_32.dll": "ws2_32",
    "iphlpapi.dll": "iphlpapi", "bcryptprimitives.dll": "bcryptprimitives",
}  # fmt: skip


def read(path):
    return path.read_text(encoding="utf-8")


def quoted(text, start):
    """The names between `= [` and `];` in the constant that starts here."""
    body = text[text.index(start) :]
    body = body[body.index("= [") : body.index("];")]
    return re.findall(r'"([^"]+)"', body)


def reachable():
    known = quoted(read(BACKEND / "known_imports.rt"), "pub const KNOWN_IMPORTS")
    found = {name: DLLS[dll] for dll, name in zip(known[::2], known[1::2])}
    routines = read(BACKEND / "routines.rt")
    for start, dll in (("pub const IMPORTS", "kernel32"), ("pub const SYNCH_IMPORTS", "synch")):
        for name in quoted(routines, start):
            if found.setdefault(name, dll) != dll:
                raise ValueError(f"{name} is in {found[name]} and in {dll}")
    return found


def words(text):
    """The names, numbers and brackets of an expression, without the types that AnTT writes before a name."""
    text = re.sub(r"--[^\n]*|/-.*?-/", " ", text, flags=re.S)
    found = re.findall(r"0x[0-9A-Fa-f]+|\d+|[A-Za-z_][\w.]*|\.\w+|[\[\]()]", text)
    return [str(int(w, 0)) if w[0].isdigit() else w.split(".")[-1] for w in found]


FIELDS = ("dll", "params", "returns", "effect", "behind")
DEFAULTS = {"effect": ["none"], "behind": ["nothing"]}


def fields(text, sign):
    parts = re.split(r"\b(" + "|".join(FIELDS) + r") " + sign + r"\s", text)
    return DEFAULTS | {name: words(body) for name, body in zip(parts[1::2], parts[2::2])}


def lean_tables():
    text = read(HERE / "lean/WinUser/Rows.lean")
    short, table = text.split("def row : Api → Row")
    table = table[: table.index("end WinUser")]
    table = re.sub(r"--[^\n]*|/-.*?-/", " ", table, flags=re.S)
    rows = {name: fields(body, ":=") for name, body in re.findall(r"\n  \| \.(\w+) =>(.*?)(?=\n  \| |\Z)", table, re.S)}
    short = re.sub(r"/-.*?-/", " ", short, flags=re.S)
    names = re.findall(r"^def (\w+)[^\n]*? :=(.*?)(?=^def |^end )", short, re.M | re.S)
    return rows, {name: words(body) for name, body in names}


def antt_tables():
    text = read(HERE / "antt/WinUser/Rows.antt")
    short, table = text.split("unfoldable pub row : Api → Row")
    rows = {name: fields(body, "=") for name, body in re.findall(r"^row Api\.(\w+) =(.*?)(?=^row |\Z)", table, re.M | re.S)}
    short = re.sub(r"--[^\n]*", " ", short)
    names = re.findall(r"^abbrev pub (\w+) :[^\n]*\n\1[^=\n]* =(.*?)(?=^abbrev |\Z)", short, re.M | re.S)
    return rows, {name: words(body) for name, body in names}


def differences(what, one, two, first, second):
    for name in sorted(one.keys() | two.keys()):
        if one.get(name) != two.get(name):
            yield f"{what} {name}: {first} has {one.get(name)}, {second} has {two.get(name)}"


def main():
    lean, lean_short = lean_tables()
    antt, antt_short = antt_tables()
    dlls = {name: row["dll"][0] for name, row in lean.items()}
    problems = [
        *differences("function", reachable(), dlls, "the backend", "the model"),
        *differences("row", lean, antt, "Lean", "AnTT"),
        *differences("short name", lean_short, antt_short, "Lean", "AnTT"),
    ]
    if not lean or not lean_short:
        problems.append("the tables were not found")
    for problem in problems:
        print(problem)
    if not problems:
        print(f"{len(lean)} functions and {len(lean_short)} short names agree")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
