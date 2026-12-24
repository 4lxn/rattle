# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""What the site shows of the programs of the repository: the demonstrations of the first page, which demos.toml
names, the page of the programs, which programs.toml names, and the examples as text.

Code, mistakes, and what the compiler said of them are read from the tree and from the records of
guizo/measurements. A mistake that no longer applies, or that the last run did not refuse, is an error.
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from html import escape
from pathlib import Path

SITE = Path(__file__).resolve().parent
ROOT = SITE.parent.parent
sys.path[:0] = [str(SITE), str(ROOT / "guizo/tools")]

import woodcut  # noqa: E402
from changes import addressed  # noqa: E402
from guizo_tools import figures, records  # noqa: E402
from wording import FORGE, Unfit, day, file_link, load, painted, prose, run_link, typeset  # noqa: E402


# A mistake, and the function that it changes


@dataclass(frozen=True)
class Mistake:
    """A change that breaks a promise: what is wrong with it, the numbers of the lines that it takes away, those that
    it puts in before a line, and what the compiler said."""

    name: str
    file: str
    says: str
    gone: frozenset[int]
    put: dict[int, tuple[str, ...]]
    said: str


@dataclass(frozen=True)
class Demo:
    id: str
    file: str
    start: int  # the number of the first line
    lines: tuple[str, ...]
    notes: dict[int, str]
    mistakes: tuple[Mistake, ...]
    record: str
    run: int
    day: str


def changes(diff: str, lines: list[str], name: str) -> tuple[frozenset[int], dict[int, tuple[str, ...]]]:
    """What a diff of one file takes away and puts in, by the numbers of the lines. It has to apply to the file as it
    is, where the lines may have moved since the diff was written, as `patch` allows it."""
    gone, put = set(), {}
    _, *hunks = re.split(r"^@@ -(\d+)(?:,\d+)? \+\d+(?:,\d+)? @@.*\n", diff.rstrip("\n"), flags=re.M)
    for wanted, body in zip(hunks[::2], hunks[1::2]):
        them = body.rstrip("\n").split("\n")
        old = [it[1:] for it in them if not it.startswith("+")]
        places = [k for k in range(len(lines)) if lines[k : k + len(old)] == old]
        if not places:
            raise Unfit(f"{name} does not apply any more")
        at = min(places, key=lambda k: abs(k + 1 - int(wanted))) + 1
        for line in them:
            if line.startswith("+"):
                put.setdefault(at, []).append(line[1:])
                continue
            if line.startswith("-"):
                gone.add(at)
            at += 1
    if not gone and not put:
        raise Unfit(f"{name} changes nothing")
    return frozenset(gone), {number: tuple(them) for number, them in put.items()}


def refusal(root: Path, checked: str, file: str) -> str:
    """What the compiler said of a mistake in the last run of a kind."""
    name, record = records.newest(root, checked)
    if "mistakes" in record:
        found = [it for it in record["mistakes"] if it["file"] == file]
        if len(found) != 1:
            raise Unfit(f"{name} does not have {file} once")
        wanted = re.search(r"^Refused with: (.+)$", (root / file).read_text(encoding="utf-8"), re.M)
        if wanted is None or wanted[1] != found[0]["refused_with"]:
            raise Unfit(f"{file} does not ask for the words with which {name} says that it was refused")
        return found[0]["line_of_the_first_error"].removeprefix("error: ")
    said = record["first_error"]
    if f"-    {record['mistake']['line_before']}\n+    {record['mistake']['line_after']}\n" not in (root / file).read_text(encoding="utf-8"):
        raise Unfit(f"{file} is not the mistake of {name}")
    goal = next(line for line in said if line.lstrip().startswith("goal "))
    return f"{said[0].removeprefix('error: ')}\n{said[1]}\n{goal.strip()}"


def demos(root: Path = ROOT) -> list[Demo]:
    """The demonstrations of the first page."""
    listed = []
    for told in load(SITE / "demos.toml")["demo"]:
        whole = (root / told["file"]).read_text(encoding="utf-8").split("\n")
        begin = told["first"].split("\n")
        found = [k for k in range(len(whole)) if whole[k : k + len(begin)] == begin]
        if len(found) != 1:
            raise Unfit(f"{told['file']} has {len(found)} times, and not once: {told['first']}")
        first = found[0]
        last = whole.index("}", first)
        notes = {}
        for mark, words in told["notes"]:
            found = [k for k in range(first, last + 1) if mark in whole[k]]
            if not found:
                raise Unfit(f"{told['id']}: the function has no line with {mark!r}")
            notes[found[0] + 1] = words
        mistakes = []
        for it in told["mistake"]:
            text = (root / it["file"]).read_text(encoding="utf-8")
            says = re.match(r"A mistake: (.+)\n", text)
            if says is None:
                raise Unfit(f"{it['file']} does not begin to say what is wrong")
            gone, put = changes(text, whole, it["file"])
            if outside := [k for k in (*gone, *put) if not first < k <= last + 1]:
                raise Unfit(f"{it['file']} changes line {outside[0]}, which the page does not show")
            said = refusal(root, told["checked"], it["file"])
            mistakes.append(Mistake(it["name"], it["file"], says[1][0].upper() + says[1][1:], gone, put, said))
        name, record = records.newest(root, told["checked"])
        listed.append(
            Demo(told["id"], told["file"], first + 1, tuple(whole[first : last + 1]), notes, tuple(mistakes), name, record["run"]["databaseId"], records.day(record))
        )
    return listed


# A demonstration as HTML. Which version is shown follows from the tab alone, in site.css, so it needs no script.


def tabs(demo: Demo) -> str:
    """The versions of the program: as it is, and with each mistake."""
    names = ["As it is", *(it.name for it in demo.mistakes)]
    chosen = "".join(
        f'<label><input type="radio" name="{demo.id}" value="{k}"{" checked" if k == 0 else ""}> <span>{typeset(name)}</span></label>' for k, name in enumerate(names)
    )
    return f'<fieldset class="ways"><legend>The program</legend>{chosen}</fieldset>'


def row(text: str, kind: str = "") -> str:
    """A line of code. One that is too long for its column goes on below, a little further in than it began."""
    deep = min(len(text) - len(text.lstrip()), 16) // 4 * 4
    return f'<div class="in-{deep}"{kind}><code>{painted(text, "rattle") or " "}</code></div>'


def listing(demo: Demo) -> str:
    """The function as the repository has it, with what a line promises above it, and with the lines of each mistake."""
    rows = []
    for number, text in enumerate((*demo.lines, None), demo.start):
        for k, it in enumerate(demo.mistakes, 1):
            rows.extend(row(line, f' data-only="{k}"') for line in it.put.get(number, ()))
        if text is None:
            break
        if number in demo.notes:
            rows.append(f'<p class="note">{typeset(demo.notes[number])}</p>')
        without = " ".join(str(k) for k, it in enumerate(demo.mistakes, 1) if number in it.gone)
        rows.append(row(text, f' data-not="{without}"' if without else ""))
    where = file_link(demo.file, demo.file.removeprefix("guizo/"))
    return f'<div class="program" role="group" aria-label="The code" tabindex="0">{"".join(rows)}</div><p class="small">{where}, line {demo.start}</p>'


def rulings(demo: Demo) -> str:
    """What the compiler said of each version, in the run whose record is the last one."""
    run = f"{run_link(demo.run)} on {day(demo.day)}"
    record = file_link(f"guizo/measurements/{demo.record}", "record")
    parts = [
        f'<div class="ruled" data-only="0"><p class="verdict">Proved</p><p>The compiler built it, because the proof covers every one of its promises.</p><p class="small">In {run}. Data: {record}.</p></div>'
    ]
    for k, it in enumerate(demo.mistakes, 1):
        parts.append(
            f'<div class="ruled no" data-only="{k}"><p class="verdict">Refused</p><div class="still">{woodcut.bell()}</div><p>{typeset(it.says)} The compiler refused it, and said:</p>'
            f'<pre>{escape(it.said, quote=False)}</pre><p class="small">In {run}. Data: {record}, {file_link(it.file, "the mistake")}.</p></div>'
        )
    return "".join(parts)


def pieces(root: Path = ROOT) -> dict[str, str]:
    """The parts of the demonstrations, by the names that the first page has for them."""
    told = {}
    for demo in demos(root):
        told |= {f"{demo.id}:tabs": tabs(demo), f"{demo.id}:code": listing(demo), f"{demo.id}:ruled": rulings(demo)}
    return told


# The page of the programs


@dataclass(frozen=True)
class Group:
    kind: str
    paper: str
    rows: tuple[tuple[tuple[str, ...], str, str], ...]  # the names of the programs, what they do, and what they are compared with
    compared: int
    of: str
    refused: int


def table(root: Path = ROOT) -> dict[tuple[str, ...], tuple[str, str]]:
    """The programs of the table of guizo/programs/README.md: what they do, and what they are compared with."""
    text = (root / "guizo/programs/README.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| (\[`.+?) \| (.+?) \| (.+?) \|$", text, re.M)
    return {tuple(re.findall(r"\[`(\w+)`\]", names)): (does, with_) for names, does, with_ in rows}


def groups(root: Path = ROOT) -> list[Group]:
    """The programs in their groups. They have every program of the tree, and every mistake of the last run."""
    rows, numbers, listed = table(root), figures.values(root), []
    count = lambda name: int(numbers[name].replace(",", ""))  # noqa: E731
    told = load(SITE / "programs.toml")["group"]
    named = [it for group in told for it in group["programs"]]
    if untold := {it.parent.parent.name for it in (root / "guizo/programs").glob("*/src/main.rt")} ^ set(named):
        raise Unfit(f"programs.toml and guizo/programs do not have the same programs: {sorted(untold)}")
    if untold := set(named) ^ {it for names in rows for it in names}:
        raise Unfit(f"programs.toml and the table of guizo/programs/README.md do not have the same programs: {sorted(untold)}")
    for group in told:
        own = tuple((names, *said) for names, said in rows.items() if set(names) <= set(group["programs"]))
        listed.append(Group(group["kind"], group["paper"], own, sum(map(count, group["compared"])), group["of"], count(group["refused"])))
    name, record = records.newest(root, "programs")
    if (refused := sum(it.refused for it in listed)) != len(record["mistakes"]):
        raise Unfit(f"the programs of the site have {refused} mistakes, and {name} has {len(record['mistakes'])}")
    return listed


def booklets(root: Path = ROOT) -> str:
    """The programs as booklets on a cord, each with its kind, its name and what it does."""
    parts = []
    for group in groups(root):
        for names, does, _ in group.rows:
            code = " ".join(f"<code>{escape(it)}</code>" for it in names)
            links = ", ".join(file_link(f"guizo/programs/{it}/src/main.rt", it if len(names) > 1 else "Its contract and its code") for it in names)
            parts.append(
                f'<li data-paper="{group.paper}"><article><p class="kind">{escape(group.kind)}</p><h2>{code}</h2><p>{prose(addressed(does, "guizo/programs"))}.</p><p class="small">{links}</p></article></li>'
            )
    return "".join(parts)


def bars(root: Path = ROOT) -> str:
    """What was compared and refused in the last run, as bars, with the numbers and where they come from."""
    listed = groups(root)
    name, record = records.newest(root, "programs")
    source = f"{run_link(record['run']['databaseId'])} on {day(records.day(record))}. Data: {file_link(f'guizo/measurements/{name}', 'record')}"

    def chart(number: int, what: str, told: list[tuple[Group, int, str]]) -> str:
        most = max(size for _, size, _ in told)
        rows = "".join(
            f'<tr><th scope="row">{escape(it.kind)}</th><td class="many">{size:,}</td><td><svg viewBox="0 0 1000 24" preserveAspectRatio="none" aria-hidden="true"><path d="M0 2 {max(4, round(1000 * size / most))} 0V22L0 24Z" fill="currentColor"/></svg><span>{text}</span></td></tr>'
            for it, size, text in told
        )
        return f'<table data-bars="{number}"><caption>{what}</caption>{rows}</table>'

    compared = [(it, it.compared, f"{escape(it.of)}. The other one: {prose(addressed(it.rows[0][2], 'guizo/programs'))}") for it in listed]
    refused = [(it, it.refused, "mistakes, each with the words of the compiler") for it in listed]
    ways = '<fieldset class="ways"><legend>What is counted</legend><label><input type="radio" name="bars" value="1" checked> <span>Compared</span></label><label><input type="radio" name="bars" value="2"> <span>Refused</span></label></fieldset>'
    return (
        f'<div class="bars">{ways}{chart(1, "Inputs on which the two agreed, apart from the differences that the page of the program names", compared)}'
        f'{chart(2, "Mistakes that were put into the program, and that the compiler refused", refused)}<p class="small">In {source}.</p></div>'
    )


# The examples as text, for whoever reads without a browser


def texts(root: Path = ROOT) -> dict[str, str]:
    """The demonstrations as files of text: the function as it is, and each mistake with what the compiler said."""
    told = {}
    for demo in demos(root):
        parts = [f"{demo.file}, from line {demo.start}. The compiler built it in {FORGE}/actions/runs/{demo.run}\n", "\n".join(demo.lines), ""]
        for it in demo.mistakes:
            diff = (root / it.file).read_text(encoding="utf-8")
            parts += [f"\nMistake, in {it.file}: {it.says}\nThe compiler refused it: {it.said}\n", diff[diff.index("--- ") :].rstrip("\n")]
        told[f"{demo.id}.txt"] = "\n".join(parts) + "\n"
    return told
