# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""What works in Guizo today, what works in part, and what is not there.

guizo/registry/features.toml has one [[feature]] table for each thing that somebody may look for. A row that says
`works` names a file of this repository, a text that is in that file, and a test that passed in the last record of a
run. A row that says `not yet` names an issue, a page that says that it is missing, or paths that do not exist. So a
row cannot outlive its test, and what was missing cannot come in without somebody changing its row.

The page guizo/docs/FEATURES.md and the table of the page of the repository are written from that list.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Iterable, NamedTuple

from . import records
from .ports import Port
from .trusted_base import followed

FILE = "guizo/registry/features.toml"
PAGE = "guizo/docs/FEATURES.md"
FORGE = "https://github.com/cfigueiroa/guizo"
STATES = ("works", "partly", "not yet")
# Where the files are that came with the fork, and where those of the fork are.
BASE = ("rattle/", "antt/", "x86-model/")
OWN = "guizo/"
# The runs that a row may name, and what each one is.
RUNS = {
    "original-tests": "Rattle's own tests, with the compiler that the site offers",
    "antt-suite": "The tests of AnTT, the checker",
    "programs": "The programs of `guizo/programs`, proved and compared with others",
    "toolchain": "The compiler, installed and used as its page says",
    "stack": "The libraries of `guizo/stack`, tested and not proved",
    "async": "The runtime of `guizo/stack/runtime`",
    "cargo": "The command of `guizo/cargo`",
}
# Those whose record has a plain list, `passed`, with the names of what passed. A row can name one once it has a record.
LISTED = ("stack", "async", "cargo")
AREA = ("id", "name", "there", "missing")
NEEDED = ("area", "name", "state")
TEXTS = ("origin", "run", "test", "file", "shows", "note")


@dataclass(frozen=True)
class Area:
    id: str
    name: str
    there: str
    missing: str


@dataclass(frozen=True)
class Feature:
    """One row whose fields are well formed."""

    area: str
    name: str
    state: str
    origin: str = ""
    run: str = ""
    test: str = ""
    file: str = ""
    shows: str = ""
    note: str = ""
    issue: int = 0
    absent: tuple[str, ...] = ()


class Run(NamedTuple):
    """The last record of a kind. `tests` has what passed in it, or nothing when the record only counts."""

    record: str
    url: str
    tests: frozenset[str] | None


def runs(root: Path) -> dict[str, Run]:
    """The last record of each kind that a row may name, with what passed in it."""

    def run(name: str, record: dict, tests: Iterable[str] | None) -> Run:
        return Run(name, record["run"]["url"], None if tests is None else frozenset(tests))

    name, record = records.newest(root, "original-tests", compiler="parts.facts.compiler_sha256")
    passed = (label for part in record["parts"] for label in part["tests"].get("PASSED", []))
    found = {"original-tests": run(name, record, passed)}
    name, record = records.newest(root, "antt-suite")
    if record["suites"]["fork"]["failed"] or record["suites"]["fork"]["exit_status"]:
        raise ValueError(f"{name}: a test of the checker failed")
    found["antt-suite"] = run(name, record, None)
    name, record = records.newest(root, "programs")
    found["programs"] = run(name, record, (it["step"] for it in record["steps"] if it["exit_status"] == 0))
    record = records.released(root)
    if record["run"]["conclusion"] != "success":
        raise ValueError("the run that packed the compiler did not succeed")
    asked = [{it["command"] for it in system["commands"]} for system in record["tried"]]
    found["toolchain"] = run(records.load(root / records.RELEASED)["record"], record, set.intersection(*asked))
    for kind in LISTED:
        for name, record in list(records.of_the_kind(root, kind))[:1]:
            found[kind] = run(name, record, record["passed"])
    return found


def _shape(item: dict) -> list[str]:
    """What is wrong with the keys of a row and with the kind of value that each one has."""
    problems = [f"missing key {key}" for key in NEEDED if key not in item]
    problems += [f"unknown key {key}" for key in sorted(set(item) - {*NEEDED, *TEXTS, "issue", "absent"})]
    problems += [f"{key} must be a text that is not empty" for key in (*NEEDED, *TEXTS)
                 if key in item and not (isinstance(item[key], str) and item[key].strip())]
    if "issue" in item and (type(item["issue"]) is not int or item["issue"] < 1):
        problems.append("issue must be the number of an issue")
    absent = item.get("absent", ["-"])
    if not isinstance(absent, list) or not absent or not all(isinstance(it, str) and it for it in absent):
        problems.append("absent must be a list of paths")
    return problems


def _inside(name: str) -> bool:
    path = PurePosixPath(name)
    return not ("\\" in name or ".." in path.parts or path.is_absolute() or PureWindowsPath(name).is_absolute())


def _came_from(it: Feature, ports: dict[str, Port]) -> list[str]:
    """A row may not say of a file that somebody else wrote it."""
    ported = {f"{path}/": port.name for port in ports.values() for path in port.paths}
    if it.origin not in ("rattle", "guizo", *ports):
        return [f"origin {it.origin!r} is not rattle, guizo or a port"]
    owner = next((name for path, name in ported.items() if it.file.startswith(path)), None)
    owner = owner or ("rattle" if it.file.startswith(BASE) else "guizo" if it.file.startswith(OWN) else "nobody")
    return [f"{it.file} came from {owner}, and not from {it.origin}"] if owner != it.origin else []


def _fields(it: Feature, areas: set[str], ports: dict[str, Port]) -> list[str]:
    """What is wrong with the values of a row, before any file is read."""
    problems = []
    if it.area not in areas:
        problems.append(f"area {it.area!r} is not in the list")
    if it.state not in STATES:
        return [*problems, f"state {it.state!r} is not one of {', '.join(STATES)}"]
    if bool(it.file) != bool(it.shows):
        problems.append("file and shows go together")
    if bool(it.run) != bool(it.test):
        problems.append("run and test go together")
    if it.run and not it.file:
        problems.append("a test needs its file")
    if it.run and it.run not in RUNS:
        problems.append(f"run {it.run!r} is not one of {', '.join(RUNS)}")
    if it.state == "not yet":
        if not (it.issue or it.file or it.absent):
            problems.append("what is not there needs an issue, a page that says so, or paths that do not exist")
        if it.origin or it.run:
            problems.append("what is not there comes from nobody and passed no test")
        return problems
    if it.state == "works":
        if not it.run:
            problems.append("what works needs a test that passed")
        if it.issue or it.absent:
            problems.append("what works has no issue and nothing absent")
    elif not (it.file and it.note):
        problems.append("what works in part needs a file, and a note that says which part")
    return problems + (_came_from(it, ports) if it.file else [])


def _proof(root: Path, it: Feature, ran: dict[str, Run]) -> list[str]:
    """Where a row does not agree with the files and with the records."""
    if it.run and it.run not in ran:
        return [f"run {it.run!r} has no record in {records.FOLDER}"]
    problems = [f"{pattern!r} is not a path of this repository" for pattern in it.absent if not _inside(pattern)]
    problems += [f"{found.relative_to(root).as_posix()} exists now, so the row is out of date"
                 for pattern in it.absent if _inside(pattern) for found in sorted(root.glob(pattern))[:1]]
    if not it.file:
        return problems
    if not _inside(it.file) or not (root / it.file).is_file():
        return [*problems, f"{it.file!r} is not a file of this repository"]
    text = followed(root / it.file).read_text(encoding="utf-8")
    if it.shows not in text:
        problems.append(f"{it.file} does not have the text {it.shows!r}")
    if not it.run:
        return problems
    passed = ran[it.run].tests
    if passed is not None and it.test not in passed:
        problems.append(f"{it.test} is not among what passed in {ran[it.run].record}")
    if it.run == "original-tests" and not it.file.startswith(f"rattle/{it.test.partition(':')[0].removeprefix('//')}/"):
        problems.append(f"{it.file} is not in the folder of {it.test}")
    if it.run == "antt-suite" and f"fn {it.test}(" not in text:
        problems.append(f"{it.file} has no test {it.test}")
    return problems


def _areas(raw: object) -> tuple[list[Area], list[str]]:
    if not isinstance(raw, list) or not raw:
        return [], ["there is no [[area]] entry"]
    good: list[Area] = []
    errors = []
    for position, item in enumerate(raw, start=1):
        if not isinstance(item, dict) or set(item) != set(AREA) or not all(isinstance(value, str) for value in item.values()):
            errors.append(f"area {position}: it must have the texts {', '.join(AREA)}, and nothing else")
        elif item["id"] in {it.id for it in good}:
            errors.append(f"area {position}: {item['id']} is in the list before this one")
        else:
            good.append(Area(**item))
    return good, errors


def _words(area: Area, rows: list[Feature]) -> list[str]:
    """Where the two sentences of an area do not go with its rows."""
    states = {it.state for it in rows if it.area == area.id}
    if not states:
        return [f"area {area.id}: it has no row"]
    problems = []
    if bool(area.there) != bool(states - {"not yet"}):
        problems.append(f"area {area.id}: `there` is for an area that has something, and for no other")
    if bool(area.missing) != bool(states - {"works"}):
        problems.append(f"area {area.id}: `missing` is for an area that lacks something, and for no other")
    return problems


def validate(document: object, ran: dict[str, Run], ports: Iterable[Port], root: Path) -> tuple[list[Area], list[Feature], list[str]]:
    """Checks a parsed list against the tree at `root` and the records. Returns the areas, the good rows and every problem."""
    if not isinstance(document, dict):
        return [], [], ["the list is not a TOML table"]
    errors = [] if document.get("schema") == 1 else ["schema must be 1"]
    unknown = sorted(set(document) - {"schema", "area", "feature"})
    if unknown:
        errors.append(f"unknown top level keys: {', '.join(unknown)}")
    areas, problems = _areas(document.get("area"))
    errors += problems
    raw = document.get("feature", [])
    if not isinstance(raw, list) or not raw:
        return areas, [], [*errors, "there is no [[feature]] entry"]

    ids, by_name = {it.id for it in areas}, {port.name: port for port in ports}
    good: list[Feature] = []
    seen: set[str] = set()
    for position, item in enumerate(raw, start=1):
        if not isinstance(item, dict):
            errors.append(f"row {position}: not a table")
            continue
        problems = _shape(item)
        if not problems:
            it = Feature(**item | {"absent": tuple(item.get("absent", ()))})
            problems = _fields(it, ids, by_name) or _proof(root, it, ran)
            if it.name in seen:
                problems.append("the name is in a row before this one")
            seen.add(it.name)
        if problems:
            errors += [f"row {position} ({item.get('name', '?')}): {problem}" for problem in problems]
        else:
            good.append(it)
    # A row that is left out would make these say something else.
    if not errors:
        errors = [problem for area in areas for problem in _words(area, good)]
    return areas, good, errors


def load(root: Path, ports: Iterable[Port]) -> tuple[list[Area], list[Feature], list[str]]:
    """Reads the list and checks it against the tree at `root`."""
    try:
        document, ran = tomllib.loads((root / FILE).read_text(encoding="utf-8")), runs(root)
    except (OSError, ValueError, LookupError) as problem:
        return [], [], [str(problem)]
    return validate(document, ran, ports, root)


def count(rows: Iterable[Feature], state: str, area: str | None = None) -> int:
    return sum(it.state == state and area in (None, it.area) for it in rows)


def anchor(heading: str) -> str:
    """The name that the forge gives to a heading."""
    return "".join(it for it in heading.lower().replace(" ", "-") if it.isalnum() or it in "-_")


def summary(areas: list[Area], rows: list[Feature]) -> str:
    """The table of the page of the repository, with a row for each area. Its links start at .github/."""
    lines = ["| | Works today | Not there | Rows that work |", "|---|---|---|---|"]
    for area in areas:
        size = sum(it.area == area.id for it in rows)
        name = f"[**{area.name}**](../{PAGE}#{anchor(area.name)})"
        lines.append(f"| {name} | {area.there or 'Nothing yet'} | {area.missing or 'Nothing on the list'} | "
                     f"{count(rows, 'works', area.id)} of {size} |")
    return "\n".join(lines)


def _shown_by(it: Feature) -> str:
    """The file of a row and the test in it, or where it says that a thing is missing."""
    parts = []
    if it.file:
        words = f"`{it.test}`" if it.test else "what says so" if it.state == "not yet" else PurePosixPath(it.file).name
        parts.append(f"[{words}](../../{it.file})")
    if it.issue:
        parts.append(f"[issue {it.issue}]({FORGE}/issues/{it.issue})")
    return ", ".join(parts) or "Nothing of it is in the tree"


def _row(it: Feature, origins: dict[str, str]) -> str:
    cells = (it.name, it.state, _shown_by(it), origins[it.origin], it.note)
    return "|" + "".join(f" {bars} |" if (bars := cell.replace("|", "\\|")) else " |" for cell in cells)


def page(areas: list[Area], rows: list[Feature], ran: dict[str, Run], ports: Iterable[Port], repos: dict[str, str]) -> str:
    """The page of the features. `repos` has the address of each project that something came from."""
    origins = {"": "", "guizo": "Guizo", "rattle": f"[Rattle]({repos['rattle']})"}
    origins |= {port.name: f"[{port.origin}]({repos[port.origin]})" for port in ports}
    works = [it for it in rows if it.state == "works"]
    rattle, own = (sum(it.origin == origin for it in works) for origin in ("rattle", "guizo"))
    lines = [
        f"<!-- Written by `python3 guizo/tools/run.py refresh` from {FILE}. A change by hand goes there. -->",
        "",
        "# What works today",
        "",
        f"This page has {len(rows)} things that you may look for in a language. {len(works)} work, "
        f"{count(rows, 'partly')} work in part, and {count(rows, 'not yet')} are not there yet.",
        "",
        "| State | What it takes |",
        "|---|---|",
        "| works | A test in this repository uses it, and that test passed in a public run. |",
        "| partly | A part of it is there. The note says which. |",
        "| not yet | It is not there. The row names an issue, or the page that says so, or nothing when nobody wrote about it. |",
        "",
        "A test shows what it tried, and no more. The rarer methods and the corners of a thing may still be missing, and what "
        "is not on this page is not promised. [Known limitations](KNOWN_LIMITATIONS.md) has the faults that are open, and "
        "[What is guaranteed](GUARANTEES.md) says what is proved and what is only tested.",
        "",
        f"Most of this is not our work. Of the {len(works)} that work, {rattle} came with Rattle, which Anthropic wrote, "
        f"{own} were made here, and {len(works) - rattle - own} came from other projects. The column **From** says it for "
        "each row.",
        "",
        "`registry-check` compares this list with the tree on every change. It fails when a file that a row names is gone or "
        "no longer has the text that shows the thing, when the test is not among those that passed in the last record, and "
        "when something that is said to be missing has come in. The tests ran here:",
        "",
        "| Run | What it is |",
        "|---|---|",
        *(f"| [{kind}]({ran[kind].url}) | {what}. [Record](../measurements/{ran[kind].record}) |" for kind, what in RUNS.items() if any(it.run == kind for it in rows)),
    ]
    for area in areas:
        lines += ["", f"## {area.name}", "", "| What | State | Shown by | From | Note |", "|---|---|---|---|---|"]
        lines += [_row(it, origins) for it in sorted(rows, key=lambda it: STATES.index(it.state)) if it.area == area.id]
    return "\n".join(lines) + "\n"
