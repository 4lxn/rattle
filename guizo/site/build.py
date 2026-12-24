# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Builds the site into a folder.

Usage: python3 guizo/site/build.py OUTPUT --checkers FOLDER --answers FILE
           [--commit SHA] [--run NUMBER] [--date YYYY-MM-DD]

FOLDER has a folder `base` and a folder `guizo`, each as checker/build.sh wrote it, with the
comparison.json of checker/compare.mjs beside. FILE is what demo/ask.mjs wrote.

The pages say what the repository says. The faults are the corrections of guizo/registry/corrections.toml,
with what the last record of guizo/measurements says of their tests, behind those of faults.toml, which are
older than that registry. Together they have to have every file that guizo/registry/policy.toml declares, so
a new correction is on the site with the next build. What was measured stands in evidence.toml, where an
entry names its record in guizo/measurements or takes the last one of a kind. The numbers are those of
guizo/registry/figures.toml, which says where each one is read. The program on the first page
is read from guizo/examples, and the error under it from the record of the run that refused it. The build of
the compiler that can be installed is the one that guizo/toolchain/released.toml names. Where one of these
does not fit another, the site is not built.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
import tomllib
from datetime import date
from html import escape, unescape
from pathlib import Path

SITE = Path(__file__).resolve().parent
ROOT = SITE.parent.parent
sys.path[:0] = [str(SITE), str(ROOT / "guizo/tools")]

import woodcut  # noqa: E402
from guizo_tools import corrections, figures, provenance, records  # noqa: E402
from guizo_tools.figures import in_words  # noqa: E402

ADDRESS = "https://cfigueiroa.github.io/guizo/"
FORGE = "https://github.com/cfigueiroa/guizo"
BASE_COMMIT = "3237c1496bb7566637d2bacf51c67d8c984d4e56"
UPSTREAM = "https://github.com/anthropics/rattle"

MONTHS = "January February March April May June July August September October November December".split()


class Unfit(Exception):
    """Two sources of the site do not say the same."""


# Text


def typeset(text: str) -> str:
    """The text escaped, with the apostrophe that a printer uses."""
    return escape(re.sub(r"(?<=\w)'(?=\w)", "\u2019", text))


def prose(text: str) -> str:
    """The text as HTML: `x` is set as code and [x](address) as a link."""
    parts = []
    for piece in re.split(r"(`[^`]+`|\[[^\]]+\]\([^)\s]+\))", text):
        if len(piece) > 2 and piece[0] == piece[-1] == "`":
            parts.append(f"<code>{escape(piece[1:-1])}</code>")
        elif link := re.fullmatch(r"\[([^\]]+)\]\(([^)\s]+)\)", piece):
            parts.append(f'<a href="{escape(link[2])}">{typeset(link[1])}</a>')
        else:
            parts.append(typeset(piece))
    return "".join(parts)


def day(iso: str) -> str:
    when = date.fromisoformat(iso)
    return f"{when.day} {MONTHS[when.month - 1]} {when.year}"


KEYWORDS = {
    "rattle": "const else ensures fn for if in let mut pub requires return use where while".split(),
    "antt": "abbrev data from infixl mod mutual pub record unfolding use where".split(),
    "sh": [],
}


def painted(text: str, language: str) -> str:
    """The code as HTML, in one ink: the keywords are heavier and the comments are lighter."""
    comment = {"rattle": r"//.*", "antt": r"--.*", "sh": r"#.*"}[language]
    words = "|".join(KEYWORDS[language]) or r"(?!)"
    pattern = re.compile(rf"(?P<comment>{comment})|(?<![\w.«])(?P<word>{words})(?![\w»-])")
    html, at = [], 0
    for found in pattern.finditer(text):
        html.append(escape(text[at : found.start()], quote=False))
        html.append(f"<{'i' if found['comment'] else 'b'}>{escape(found[0], quote=False)}</{'i' if found['comment'] else 'b'}>")
        at = found.end()
    return "".join(html) + escape(text[at:], quote=False)


# What the pages say, and where it comes from


def load(path: Path) -> dict:
    return tomllib.loads(path.read_text(encoding="utf-8"))


def tests_alone() -> list[dict]:
    """The files that differ from the base and correct nothing, in groups with a text each."""
    return load(SITE / "faults.toml").get("tests", [])


def written_down(fault: str) -> tuple[str, str]:
    """Where a fault of the registry is written down: the words of a link, and where it goes."""
    file = f"{UPSTREAM}/blob/{BASE_COMMIT}"
    if it := re.match(r"((?:Fault|A part of fault) \w+ of upstream's record) \(([\w./-]+):(\d+)\)", fault):
        return it[1], f"{file}/{it[2]}?plain=1#L{it[3]}"
    if it := re.match(r"In the base's own list of known faults: ([\w./-]+), lines? (\d+)", fault):
        return "On the base's own list of known faults", f"{file}/{it[1]}?plain=1#L{it[2]}"
    if it := re.match(r"Upstream (issue|pull request) (\d+)", fault):
        return it[0], f"{UPSTREAM}/{'issues' if it[1] == 'issue' else 'pull'}/{it[2]}"
    if it := re.match(r"Issue (\d+) of this repository", fault):
        return f"Issue {it[1]} of Guizo", f"{FORGE}/issues/{it[1]}"
    raise Unfit(f"a correction does not begin to say where its fault is written down in a form that the site knows: {fault}")


def registered(root: Path) -> list[dict]:
    """The corrections of the registry in the form of the entries of faults.toml. Only the words are written there: the
    rest is read from the history and from what was measured."""
    measured, days = corrections.shown(root), corrections.days(root)
    told = []
    for it in load(root / corrections.REGISTRY)["correction"]:
        if it["id"] not in measured:
            raise Unfit(f"no record in {corrections.MEASUREMENTS} shows the correction {it['id']}, as the commit {it['commit']} has it")
        source, address = written_down(it["fault"])
        origin = it["from"][0] if it["from"] else f"{FORGE}/commit/{it['commit']}"
        told.append({
            "id": it.get("anchor", it["id"]),
            "name": it["title"],
            "where": it["part"],
            "source": source,
            "address": address,
            "date": days[it["id"]],
            "base": it["base"],
            "guizo": it["here"],
            "credit": re.sub(r"\bThe correction\b", lambda _: f"[The correction]({origin})", it["credit"]),
            "test": measured[it["id"]].words,
            "run": measured[it["id"]].run,
            "home": it.get("home", False),
        })
    return told


def faults(root: Path = ROOT) -> list[dict]:
    """The corrected faults, oldest first. They tell every correction of the registry and every file that the fork changed."""
    listed = [*load(SITE / "faults.toml")["fault"], *registered(root)]
    if twice := {it["id"] for it in listed if [one["id"] for one in listed].count(it["id"]) > 1}:
        raise Unfit(f"two faults have the same address on the page: {sorted(twice)}")
    declared = provenance.reasons_of(load(root / "guizo/registry/policy.toml"))
    del declared["AGENTS.md"]
    named = [file for told in (*listed, *tests_alone()) for file in told.get("files", [])]
    if twice := {it for it in named if named.count(it) > 1}:
        raise Unfit(f"faults.toml names a file twice: {sorted(twice)}")
    of_the_registry = {path for path, reason in declared.items() if corrections.named_in(reason)}
    if untold := set(declared) ^ (set(named) | of_the_registry):
        raise Unfit(f"faults.toml and policy.toml do not name the same files: {sorted(untold)}")
    for fault in listed:
        if "script" in fault and not (root / fault["script"]).is_file():
            raise Unfit(f"{fault['id']}: there is no {fault['script']}")
        if "run" in fault and not list((root / "guizo/measurements").glob(f"*{fault['run']}*.json")):
            raise Unfit(f"{fault['id']}: no record of the run {fault['run']}")
    return listed


def evidence(root: Path = ROOT) -> list[dict]:
    """What has been proved or measured. An entry names its records, or takes the last one of a kind. Where it doesn't
    write down its runs and its day, they are those of its records. A run that it writes down is named in one of them."""
    numbers, listed = plain(root), []
    for told_ in load(SITE / "evidence.toml")["evidence"]:
        try:
            found = [records.chosen(root, it) for it in told_["records"]]
            runs = told_.get("runs") or [it["run"]["databaseId"] for _, it in found]
            when = told_.get("date") or records.day(found[-1][1])
        except (LookupError, OSError, TypeError, ValueError) as why:
            raise Unfit(f"{told_['id']}: {why}") from why
        text = json.dumps([it for _, it in found])
        for run in runs:
            if str(run) not in text:
                raise Unfit(f"{told_['id']}: no record of it names the run {run}")
        listed.append(told_ | {"records": [name for name, _ in found], "runs": runs, "date": when, "text": fill(told_["text"], numbers, told_["id"])})
    return listed


def split_program(root: Path = ROOT) -> str:
    """The function of the example that the first page shows, as the example has it."""
    text = (root / "guizo/examples/installments/src/main.rt").read_text(encoding="utf-8")
    found = re.search(r"^#\[total\]\nfn split\(.*?^\}\n", text, re.M | re.S)
    if not found:
        raise Unfit("the example installments has no function split")
    return found[0]


def split_refusal(root: Path = ROOT) -> tuple[str, str, list[str]]:
    """The line of the example that is changed, what it becomes, and the lines of the error that the page shows."""
    record = json.loads((root / "guizo/measurements/installments-run-51109164552.json").read_text(encoding="utf-8"))
    said = record["first_error"]
    goal = next(line for line in said if line.lstrip().startswith("goal "))
    return record["mistake"]["line_before"], record["mistake"]["line_after"], [said[0], said[1], goal.strip()]


def told(heading: str, root: Path = ROOT) -> str:
    """The commands that the page of the toolchain has under a heading. guizo/toolchain/try.sh takes them from there too, and runs them."""
    text = (root / "guizo/toolchain/README.md").read_text(encoding="utf-8")
    sections = dict(re.findall(r"^## (.+?)\n(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL))
    block = re.search(r"^```sh\n(.+?)\n```$", sections.get(heading, ""), re.MULTILINE | re.DOTALL)
    if block is None:
        raise Unfit(f"guizo/toolchain/README.md has no commands under {heading}")
    return block[1]


def released(root: Path = ROOT) -> tuple[str, dict[str, str]]:
    """The script that installs the compiler, and what the pages say of the build that it installs, from the record of the run that packed it."""
    offered = load(root / "guizo/toolchain/released.toml")
    name = offered["record"]
    record, again = (json.loads((root / "guizo/measurements" / offered[it]).read_text(encoding="utf-8")) for it in ("record", "built_again"))
    about, files, run = record["build_info"], {it["file"]: it for it in record["files"]}, record["run"]
    small, large = (files.get(f"guizo-x86_64-linux.tar.{it}") for it in ("zst", "gz"))
    if not small or not large:
        raise Unfit(f"{name} does not have both archives")
    first, second = int(about["compiler_built_by"].rpartition("/")[2]), again["run"]["databaseId"]
    if first == second or about["compiler_sha256"] not in [it["compiler"]["sha256"] for it in again["halves"]]:
        raise Unfit(f"{offered['built_again']} is not of a second build of the compiler of {name}")
    script = (root / "guizo/toolchain/install.sh").read_text(encoding="utf-8")
    for mark, value in (("@VERSION@", about["version"]), ("@SHA256_ZST@", small["sha256"]), ("@SHA256_GZ@", large["sha256"])):
        if script.count(mark) != 1:
            raise Unfit(f"the script that installs the compiler has {mark} {script.count(mark)} times, and not once")
        script = script.replace(mark, value)
    install = told("Install", root)
    if f"{ADDRESS}install.sh" not in install:
        raise Unfit(f"guizo/toolchain/README.md does not install from {ADDRESS}")

    def took(*commands: str) -> str:
        """The seconds that the commands took on the systems where they were tried: the least and the greatest."""
        seconds = sorted(it["seconds"] for system in record["tried"] for it in system["commands"] if it["command"] in commands)
        return str(seconds[0]) if seconds[0] == seconds[-1] else f"{seconds[0]} to {seconds[-1]}"

    refused = record["refused"]
    *others, last = sorted(re.sub(r" \(.*\)$", "", it["system"]) for it in record["tried"])
    return script, {
        "version": escape(about["version"]),
        "archive": small["file"],
        "archive_mb": f"{round(small['bytes'] / 1e6):,}",
        "installed_gb": f"{record['installed_kib'] * 1024 / 1e9:.1f}",
        "install_command": escape(install, quote=False),
        "use_commands": escape(told("Use", root), quote=False),
        "break_commands": escape(told("See a proof fail", root), quote=False),
        "write_commands": escape(told("Write your own", root), quote=False),
        "refused": escape(f"{refused['error']}\n  --> {refused['place']}\n{refused['goal']}", quote=False),
        "script_lines": str(script.count("\n")),
        "prove_seconds": took("page-use"),
        "check_seconds": took("check", "check-mistake", "own-careless", "own-short"),
        "checkout_seconds": str(next(it["seconds"] for it in record["steps"] if it["step"] == "checkout")),
        "systems": escape(f"{', '.join(others)} and {last}"),
        "systems_count": in_words(len(record["tried"])),
        "built_twice": f"{run_link(first)} and {run_link(second)}",
        "release_day": day(run["createdAt"][:10]),
        "release_run": run_link(run["databaseId"]),
        "release_record": file_link(f"guizo/measurements/{name}", "record"),
    }


def corrections_in_it(root: Path = ROOT) -> str:
    """How many of the corrections the build that the site offers has. Those of before the registry are in every build
    that was ever offered."""
    earlier, listed = len(load(SITE / "faults.toml")["fault"]), len(corrections.load(root))
    held = len(corrections.within(root, records.released(root)["build_info"]["commit"]))
    return f"all {earlier + listed} corrections" if held == listed else f"{earlier + held} of the {earlier + listed} corrections"


def plain(root: Path = ROOT) -> dict[str, str]:
    """What the marks stand for in a text that is no HTML."""
    return {name: unescape(text) for name, text in released(root)[1].items()} | figures.values(root) | {
        "corrections_in_it": corrections_in_it(root),
        "each_segment": in_words(woodcut.FOR_EACH_SEGMENT),
    }


# Pieces of a page


def run_link(run: int) -> str:
    return f'<a href="{FORGE}/actions/runs/{run}">run {run}</a>'


def file_link(path: str, text: str) -> str:
    return f'<a href="{FORGE}/blob/main/{escape(path)}">{escape(text)}</a>'


def receipt(entry: dict) -> str:
    """What stands in the margin beside a claim: the label, the day, the runs and the records."""
    runs = ", ".join(run_link(it) for it in entry["runs"][:3])
    if (more := len(entry["runs"]) - 3) > 0:
        runs += f" and {in_words(more)} more"
    records = ", ".join(file_link(f"guizo/measurements/{name}", "record" if len(entry["records"]) == 1 else f"record {k + 1}") for k, name in enumerate(entry["records"][:3]))
    label = entry["label"][0] + entry["label"][1:].lower()
    return f'<aside class="receipt"><strong>{escape(label)}</strong> on {day(entry["date"])}: {runs}. Data: {records}.</aside>'


def claims(entries: list[dict], level: int) -> str:
    return "\n".join(
        f'<div class="claim" id="{entry["id"]}"><h{level}>{typeset(entry["name"])}</h{level}><p>{prose(entry["text"])}</p></div>{receipt(entry)}' for entry in entries
    )


def printed(text: str) -> str:
    """What a checker printed. The line that says what the two sides come to is marked."""
    return re.sub(r"(computed as far as they go, the two types are .*)", r"<b>\1</b>", escape(text, quote=False))


def fault_rows(listed: list[dict]) -> str:
    """The faults that the first page names, each with its number among all of them."""
    return "\n".join(
        f'<li value="{number}"><a href="faults/#{it["id"]}">{typeset(it["name"])}</a> <span>{typeset(it["where"])}</span></li>'
        for number, it in enumerate(listed, 1)
        if it.get("home")
    )


def fault_entries(listed: list[dict]) -> str:
    leads = {it["id"]: group[0]["id"] for group in woodcut.segments(listed) for it in group}
    parts = []
    for it in listed:
        proof = run_link(it["run"]) if "run" in it else file_link(it["script"], it["script"].rsplit("/", 1)[1])
        demo = '<p><a class="act" href="../check/#two-plus-signs">Ask both checkers</a></p>' if it.get("demo") else ""
        parts.append(
            f'<article id="{it["id"]}" data-segment="{leads[it["id"]]}">'
            f"<h2>{typeset(it['name'])}</h2>"
            f'<p class="where">{typeset(it["where"])}. <a href="{escape(it["address"])}">{typeset(it["source"])}</a>.</p>'
            f"<dl><dt>The base</dt><dd>{prose(it['base'])}</dd><dt>Guizo</dt><dd>{prose(it['guizo'])}</dd></dl>{demo}"
            f'<p class="credit">{prose(it["credit"])}</p>'
            f'<aside class="receipt">Corrected on {day(it["date"])}. {prose(it["test"])} See {proof}.</aside>'
            "</article>"
        )
    return "\n".join(parts)


NOTES = {
    "#[total]": "It ends, and it does not panic.",
    "requires": "Nobody may ask for zero parts.",
    "nothing_is_lost": "The parts add up to the price.",
    "as_many_as_asked": "There are as many as were asked for.",
    "fair": "None is more than a cent above another.",
}


def annotated(program: str, before: str) -> str:
    """The program line by line, with what each promise says beside it."""
    left, rows = dict(NOTES), []
    for line in program.rstrip("\n").split("\n"):
        key = next((key for key in left if key in line), None)
        note = f'<span class="note">{escape(left.pop(key))}</span>' if key else ""
        mark = ' class="change"' if before in line else ""
        rows.append(f'<div{mark}><code>{painted(line, "rattle") or " "}</code>{note}</div>')
    if left:
        raise Unfit(f"the example has no line with {sorted(left)}")
    return "".join(rows)


# The checkers


class Checkers:
    """The two checkers for the browser, and what was measured of them."""

    def __init__(self, folder: Path):
        self.folder = folder
        self.facts = {name: json.loads((folder / name / "facts.json").read_text(encoding="utf-8")) for name in ("base", "guizo")}
        self.compared = {name: json.loads((folder / name / "comparison.json").read_text(encoding="utf-8")) for name in ("base", "guizo")}
        for name, compared in self.compared.items():
            if compared["facts"]["module_sha256"] != self.facts[name]["module_sha256"]:
                raise Unfit(f"{name}: the comparison is of another module")
            if compared["all"]["different_answer"] or compared["all"]["accepted_though_it_must_be_rejected"]:
                raise Unfit(f"{name}: the module does not answer as the native checker does")
        if self.facts["base"]["commit"] != BASE_COMMIT:
            raise Unfit("the module called base is not of the base's commit")

    def write(self, output: Path) -> dict:
        """Copies what the pages fetch, each file under a name with its checksum, and gives the names."""
        output.mkdir(parents=True)
        index = {}
        for name in ("base", "guizo"):
            module = (self.folder / name / "antt.wasm.gz").read_bytes()
            sources = json.dumps(self.sources(name), ensure_ascii=False, separators=(",", ":")).encode()
            files = {"module": (f"{name}-{hashlib.sha256(module).hexdigest()[:12]}.wasm.gz", module), "sources": (f"sources-{hashlib.sha256(sources).hexdigest()[:12]}.json", sources)}
            for file, data in files.values():
                (output / file).write_bytes(data)
            index[name] = {key: file for key, (file, _) in files.items()} | {
                "bytes": len(module),
                "commit": self.facts[name]["commit"],
                "module_sha256": self.facts[name]["module_sha256"],
            }
        (output / "index.json").write_text(json.dumps(index, indent=1) + "\n", encoding="utf-8")
        shutil.copytree(self.folder / "guizo" / "licenses", output / "licenses")
        return index

    def sources(self, name: str) -> dict[str, str]:
        """The library and the primer, which a proof may read."""
        root = self.folder / name / "sources"
        files = sorted(it for part in ("lib", "docs") for it in (root / part).rglob("*") if it.is_file())
        return {it.relative_to(root).as_posix(): it.read_text(encoding="utf-8") for it in files}

    def licenses(self) -> str:
        listed = json.loads((self.folder / "guizo" / "licenses" / "index.json").read_text(encoding="utf-8"))["listed"]
        return "\n".join(f'<li><a href="../checker/licenses/{escape(it["path"])}">{escape(it["label"])}</a></li>' for it in listed)


# The pages


def fill(template: str, values: dict[str, str], where: str) -> str:
    """The template with each {{name}} replaced, and {{name:words}} and {{name:Words}} for a number. A name without a
    value is an error."""

    def put(found: re.Match) -> str:
        if found[1] not in values:
            raise Unfit(f"{where} asks for {found[1]}, which has no value")
        return values[found[1]]

    return re.sub(r"\{\{(\w+(?::\w+)?)\}\}", put, template)


# (the file in pages/, where it goes, and its name in the menu)
PAGES = [
    ("home.html", "index.html", None),
    ("install.html", "install/index.html", "Install"),
    ("check.html", "check/index.html", "Checker"),
    ("faults.html", "faults/index.html", "Faults"),
    ("evidence.html", "evidence/index.html", "Evidence"),
    ("licenses.html", "licenses/index.html", None),
    ("lost.html", "404.html", None),
    ("card.html", "card.html", None),
]


def build(output: Path, checkers: Checkers, answers: dict, commit: str, run: str, day_built: str) -> None:
    corrected, proved = faults(), evidence()
    # A segment leads to the oldest of its faults, which is the first of them on the page.
    segments = [(group[0]["id"], "; ".join(it["name"] for it in group)) for group in woodcut.segments(corrected)]
    before, after, refusal = split_refusal()
    program = split_program()
    script, of_the_build = released()
    if before not in program:
        raise Unfit("the example has no longer the line that the recorded mistake changes")
    if answers["base"]["code"] != 0 or answers["guizo"]["code"] != 1:
        raise Unfit("the two checkers do not disagree about the statement of the first page")
    index = checkers.write(output / "checker")
    compared = checkers.compared["guizo"]["all"]
    megabytes = {name: round(it["bytes"] / 1e6) for name, it in index.items()}

    values = figures.values(ROOT) | {
        "count": in_words(len(corrected)),
        "Count": in_words(len(corrected)).capitalize(),
        "count_home": in_words(sum(bool(it.get("home")) for it in corrected)),
        "each_segment": in_words(woodcut.FOR_EACH_SEGMENT),
        "corrections_in_it": corrections_in_it(),
        "claim": painted((SITE / "demo/Main.antt").read_text(encoding="utf-8").rstrip("\n"), "antt"),
        "claim_text": escape((SITE / "demo/Main.antt").read_text(encoding="utf-8")),
        "base_said": printed(answers["base"]["printed"]),
        "guizo_said": printed(answers["guizo"]["printed"]),
        "answers_run": run_link(answers["run"]) if answers.get("run") else "a run without a number",
        "answers_day": day(answers["date"]),
        "rattle_still": woodcut.rattle([("", "")] * len(segments), "The rattle"),
        "fault_rows": fault_rows(corrected),
        "fault_entries": fault_entries(corrected),
        "tests_alone": "\n".join(f"<p>{prose(it['text'])}</p>" for it in tests_alone()),
        "claims_home": claims([it for it in proved if it.get("home")], 3),
        "claims_all": claims(proved, 2),
        "program": annotated(program, before),
        "mistake_before": escape(before),
        "mistake_after": escape(after),
        "refusal": escape("\n".join(refusal), quote=False),
        "files": f"{compared['files']:,}",
        "same": f"{compared['same']:,}",
        "no_answer": in_words(compared["no_answer"]),
        "must_be_rejected": f"{compared['must_be_rejected']:,}",
        "base_mb": str(megabytes["base"]),
        "guizo_mb": str(megabytes["guizo"]),
        "both_mb": str(megabytes["base"] + megabytes["guizo"]),
        "guizo_commit": index["guizo"]["commit"],
        "guizo_commit_short": index["guizo"]["commit"][:10],
        "module_sha256": index["guizo"]["module_sha256"],
        "base_commit": BASE_COMMIT,
        "base_commit_short": BASE_COMMIT[:10],
        "license_rows": checkers.licenses(),
        **of_the_build,
        "forge": FORGE,
        "bell": woodcut.bell(),
        "commit": escape(commit),
        "commit_short": escape(commit[:10]),
        "built": f'<a href="{FORGE}/actions/runs/{escape(run)}">on {day(day_built)}</a>' if run else f"on {day(day_built)}",
        "address": ADDRESS,
    }
    layout = (SITE / "pages/layout.html").read_text(encoding="utf-8")
    for source, place, _ in PAGES:
        text = (SITE / "pages" / source).read_text(encoding="utf-8")
        head, body = re.fullmatch(r"<!--\n(.*?)\n-->\n(.*)", text, re.S).groups()
        about = dict(line.split(": ", 1) for line in head.split("\n") if not line.startswith("#"))
        # A page that the forge serves at any address names everything by its whole address.
        up = ADDRESS if place == "404.html" else "../" * place.count("/")
        own = values | {
            "up": up,
            "home": up or "./",
            "snake": woodcut.cascavel([(f"{up}faults/#{id_}", name) for id_, name in segments], "A cascavel, coiled, with its rattle up"),
            "rattle": woodcut.rattle([(f"#{id_}", name) for id_, name in segments], f"The rattle, one segment for every {in_words(woodcut.FOR_EACH_SEGMENT)} faults corrected"),
        }
        own["edge"] = woodcut.edge(source)
        menu = "".join(
            f'<a href="{up}{it.removesuffix("index.html")}"{" aria-current=page" if it == place else ""}>{name}</a>' for _, it, name in PAGES if name
        )
        page = fill(
            layout,
            own
            | {
                "title": escape(fill(about["title"], own, source)),
                "description": escape(fill(about["description"], own, source)),
                "paper": about["paper"],
                "menu": menu,
                "canonical": ADDRESS + place.removesuffix("index.html"),
                "robots": '<meta name="robots" content="noindex">' if about.get("index") == "no" else "",
                "script": "".join(f'<script type="module" src="{up}js/{it}"></script>' for it in about.get("script", "").split()),
                "body": fill(body, own, source),
            },
            "layout.html",
        )
        (output / place).parent.mkdir(parents=True, exist_ok=True)
        (output / place).write_text(page, encoding="utf-8", newline="\n")

    shutil.copy(SITE / "site.css", output / "site.css")
    shutil.copytree(SITE / "js", output / "js")
    for name in ("wasi.js", "worker.js"):
        shutil.copy(SITE / "checker" / name, output / "js" / name)
    (output / "fonts").mkdir()
    for font in sorted((SITE / "fonts").iterdir()):
        if font.suffix in (".woff", ".txt"):
            shutil.copy(font, output / "fonts" / font.name)
    icon = woodcut.bell().replace('fill="currentColor"', 'fill="#17140c"').replace('fill="var(--paper)"', 'fill="#f3c21f"').replace(' class="bell"', "").replace(' aria-hidden="true"', "")
    (output / "icon.svg").write_text(icon + "\n", encoding="utf-8", newline="\n")
    pages = [ADDRESS + place.removesuffix("index.html") for _, place, _ in PAGES if place.endswith("index.html")]
    write = lambda name, text: (output / name).write_text(text, encoding="utf-8", newline="\n")  # noqa: E731
    write("install.sh", script)
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {ADDRESS}sitemap.xml\n")
    urls = "".join(f"<url><loc>{it}</loc><lastmod>{day_built}</lastmod></url>" for it in pages)
    write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n')
    write("llms.txt", fill((SITE / "pages/llms.txt").read_text(encoding="utf-8"), values | {"fault_lines": "\n".join(f"- {it['name']}: {it['source']}" for it in corrected)}, "llms.txt"))


def main(arguments: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("output", type=Path)
    parser.add_argument("--checkers", type=Path, required=True)
    parser.add_argument("--answers", type=Path, required=True)
    parser.add_argument("--commit", default="main")
    parser.add_argument("--run", default="")
    parser.add_argument("--date", default=date.today().isoformat())
    given = parser.parse_args(arguments)
    if given.output.exists():
        parser.error(f"{given.output} is there already")
    try:
        build(given.output, Checkers(given.checkers), json.loads(given.answers.read_text(encoding="utf-8")), given.commit, given.run, given.date)
    except Unfit as why:
        print(f"site: not built: {why}", file=sys.stderr)
        return 1
    print(f"site: {sum(1 for it in given.output.rglob('*') if it.is_file())} files in {given.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
