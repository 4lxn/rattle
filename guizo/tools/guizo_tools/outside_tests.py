# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0
#
# `twin`, `ending` and the commands of `Builds` are adapted by the Guizo project from `src/twinrattle/kfb.py` and
# `src/twinrattle/build_c.py` of TwinRattle (https://github.com/SuarezPM/RATTLEd) at commit
# 216b618d90c4361f2b11750004f2d0d7ad098af1, by Pablo M. Suárez, under Apache-2.0. What changed: the compiler and its
# library are those that Guizo publishes, a program that hangs has an ending of its own, and nothing is written into the
# folder of an item.

"""What tests that other projects wrote say of Guizo.

guizo/ci/outside-tests.sh takes each project at a fixed commit and runs one of three cases:

faults   TwinRattle has a small program for each fault of the front end that the base documents. This builds the program
         with the published compiler and with rustc, and says whether the two still differ as the base says.
kernels  rattle-specgap changes proof terms at random and asks both kernels of AnTT about each. This reads what it left.
speed    rattle-bench has the same programs in several languages. This reads the lines that they print.
"""

from __future__ import annotations

import hashlib
import json
import re
import signal
import statistics
import subprocess
import tempfile
from collections import Counter
from collections.abc import Callable, Iterable
from pathlib import Path

SCHEMA = 1
RUN_JSON_FIELDS = "databaseId,url,headSha,headBranch,event,createdAt,conclusion,workflowName"
# The items of TwinRattle whose program tests the compiler. The others are about the reference front end, or about
# something that no program shows.
OF_THE_COMPILER = ("C≠X", "C-refuses", "X-refuses")
# How long a built program may run, and one build.
HANGS, BUILD_HANGS = 60, 600
# The two fixtures that antt-core refuses on purpose, though `antt check` accepts them: its input may not declare a name
# under `Prim`.
REFUSED_ON_PURPOSE = {
    "accept/core/OwnConstructorNamedPrimTwin.core.antt",
    "accept/core/UsersNameUnderPrimTwin.core.antt",
}
DECIDED = {"accept", "reject"}


# ---- faults

def twin(source: str) -> str:
    """The same program for rustc: `fn main() -> u8` becomes a function whose result is the exit status."""
    if "fn main() -> u8" not in source:
        raise ValueError("a program without a twin of its own needs `fn main() -> u8`")
    # Rust has no `Drop` that can be derived.
    source = re.sub(r"(?m)^\s*#\[derive\(Drop\)\]\n", "", source)

    def without_drop(found: re.Match) -> str:
        names = [it.strip() for it in found[1].split(",")]
        return f"#[derive({', '.join(it for it in names if it != 'Drop')})]"

    source = re.sub(r"#\[derive\(([^)]*)\)\]", without_drop, source)
    return (source.replace("fn main() -> u8", "fn rattle_main() -> u8", 1)
            + "\nfn main() {\n    std::process::exit(rattle_main() as i32);\n}\n")


def ending(status: int | None, output: bytes = b"") -> dict:
    """How a program ended. The status is as Python has it, or None for one that hangs. A panic ends a program of Rattle
    by the signal SIGILL, and one of rustc with the status 101, so both have the same ending."""
    if status is None:
        return {"ended": "hangs"}
    if status in (-signal_number("SIGILL"), 101):
        return {"ended": "panics"}
    ended = f"signal {-status}" if status < 0 else f"status {status}"
    return {"ended": ended, "output": hashlib.sha256(output).hexdigest()}


def signal_number(name: str) -> int:
    """SIGILL is 4 on Linux and on Windows, where the tests of this file run too."""
    return int(getattr(signal, name))


def differences_shown(compiler: dict, rustc: dict) -> str | None:
    """How the two differ, in the words of TwinRattle: C is the compiler and X is rustc."""
    if "refused" in compiler:
        return None if "refused" in rustc else "C-refuses"
    if "refused" in rustc:
        return "X-refuses"
    return "C≠X" if compiler != rustc else None


Run = Callable[..., "tuple[int | None, bytes, str]"]


def run_command(command: list[str], limit: int, folder: Path) -> tuple[int | None, bytes, str]:
    """The status, the output and the first line of the errors. The status is None when the time ran out."""
    try:
        done = subprocess.run(command, cwd=folder, stdin=subprocess.DEVNULL, capture_output=True, timeout=limit)
    except subprocess.TimeoutExpired:
        return None, b"", "the time ran out"
    errors = done.stderr.decode("utf-8", "replace").strip().splitlines()
    return done.returncode, done.stdout, next((it for it in errors if "error" in it), errors[0] if errors else "")


class Builds:
    """Builds one program with each of the two compilers, and runs what they made."""

    def __init__(self, home: Path, run: Run = run_command):
        layout = dict(line.split("=", 1) for line in (home / "toolchain/steps/layout").read_text(encoding="utf-8").split("\n") if "=" in line)
        folder = home / "toolchain/root" / layout["BIN"] / "library"
        self.compiler = home / "bin/rattle"
        self.names = layout["LIBRARY"]
        self.below = layout["DEPS"]
        self.library = [f"{it}={folder / it / it}.rti" for it in self.names.split(",")]
        self.run = run

    def end(self, program: Path, folder: Path) -> dict:
        status, output, _ = self.run([str(program)], HANGS, folder)
        return ending(status, output)

    def with_guizo(self, source: Path, beside: Path | None, edition: str | None, folder: Path) -> dict:
        command = [str(self.compiler), "build", "--unproved", "--crate-name", "kfb", "--output", str(folder / "ours"),
                   "--library-crates", self.names, *(["--edition", f"kfb/{edition}"] if edition else []), *self.library]
        if beside:
            command += [f"dep={beside},{self.below}"]
        command += [f"kfb={source},{'dep,' if beside else ''}{self.below}"]
        status, _, errors = self.run(command, BUILD_HANGS, folder)
        return self.end(folder / "ours", folder) if status == 0 else {"refused": errors[:300]}

    def with_rustc(self, source: Path, beside: Path | None, edition: str | None, folder: Path) -> dict:
        named = []
        if beside:
            library = folder / "libdep.rlib"
            status, _, errors = self.run(["rustc", "-O", "--edition", "2024", "--crate-type", "lib", "--crate-name", "dep", "-o", str(library), str(beside)],
                                         BUILD_HANGS, folder)
            if status != 0:
                raise RuntimeError(f"rustc refused {beside}: {errors}")
            named = ["--extern", f"dep={library}"]
        status, _, errors = self.run(["rustc", *named, "-O", "-C", "overflow-checks=on", "--edition", edition or "2024", "--crate-name", "twin",
                                      "-o", str(folder / "theirs"), str(source)], BUILD_HANGS, folder)
        return self.end(folder / "theirs", folder) if status == 0 else {"refused": errors[:300]}


def fault(item: Path, builds: Builds) -> dict | None:
    """What one item shows today, or None for an item that does not ask about the compiler."""
    about = json.loads((item / "meta.json").read_text(encoding="utf-8"))
    source = next((it for it in (item / "case.rt", item / "case.rs") if it.is_file()), None)
    if about.get("expected_detection") not in OF_THE_COMPILER or source is None:
        return None
    beside = item / "dep.rs" if (item / "dep.rs").is_file() else None
    with tempfile.TemporaryDirectory(prefix="fault-") as name:
        folder = Path(name)
        rust = item / "case.twin.rs"
        if not rust.is_file():
            rust = folder / "twin.rs"
            rust.write_text(twin(source.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
        compiler = builds.with_guizo(source, beside, about.get("edition"), folder)
        rustc = builds.with_rustc(rust, beside, about.get("edition"), folder)
    shown = differences_shown(compiler, rustc)
    return {
        "id": about["kfb_id"],
        "says": about["quote"],
        "line": about["line"],
        "expected": about["expected_detection"],
        "found": shown,
        "shows": shown == about["expected_detection"],
        "showed_in_the_base": about["status"] == "reproduced",
        "compiler": compiler,
        "rustc": rustc,
    }


def faults(items: Path, builds: Builds) -> dict:
    read = [fault(item, builds) for item in sorted(items.iterdir()) if (item / "meta.json").is_file()]
    listed = [it for it in read if it]
    if not listed:
        raise ValueError(f"{items} has no item about the compiler")
    return {
        "items": len(read),
        "asked": len(listed),
        "showed_in_the_base": sum(it["showed_in_the_base"] for it in listed),
        "shows_here": sum(it["shows"] for it in listed),
        "gone": [it["id"] for it in listed if it["showed_in_the_base"] and not it["shows"]],
        "new": [it["id"] for it in listed if it["shows"] and not it["showed_in_the_base"]],
        "each": listed,
    }


# ---- kernels

def rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def split(verdicts: Iterable[str]) -> str:
    """`same`, or `apart` where one kernel accepts what the other rejects, or `undecided` where one gave no verdict."""
    seen = set(verdicts)
    if not seen <= DECIDED:
        return "undecided"
    return "apart" if len(seen) > 1 else "same"


def kernels(baseline: Path, mutants: Path) -> dict:
    by_file: dict[str, dict[str, dict]] = {}
    for row in rows(baseline):
        by_file.setdefault(row["file"], {})[row["kernel"]] = row
    if not by_file or any(set(it) != {"new", "proved"} for it in by_file.values()):
        raise ValueError("the baseline has to have each fixture under both kernels")
    changed = rows(mutants)
    if not changed or any(set(it["res"]) != {"new", "proved"} for it in changed):
        raise ValueError("the campaign has to have each mutant under both kernels")
    ends = {file: split(it["verdict"] for it in both.values()) for file, both in by_file.items()}
    ends_of_mutants = {it["id"]: split(them["verdict"] for them in it["res"].values()) for it in changed}
    return {
        "fixtures": len(by_file),
        "fixtures_apart": sorted(file for file, end in ends.items() if end == "apart"),
        "fixtures_undecided": sorted(file for file, end in ends.items() if end == "undecided"),
        "not_as_the_fixture_says": sorted(file for file, both in by_file.items() if any(it["verdict"] != it["expect"] for it in both.values())),
        "mutants": len(changed),
        "mutants_accepted": sum(all(them["verdict"] == "accept" for them in it["res"].values()) for it in changed),
        "mutants_rejected": sum(all(them["verdict"] == "reject" for them in it["res"].values()) for it in changed),
        "mutants_apart": sorted(it for it, end in ends_of_mutants.items() if end == "apart"),
        "mutants_undecided": sorted(it for it, end in ends_of_mutants.items() if end == "undecided"),
        "areas": dict(sorted(Counter(it["area"] for it in changed).items())),
    }


# ---- speed

def speed(printed: Path) -> dict:
    """The lines `RESULT name=value ...`, one for each process. A time is that of the fastest repetition in a process, and
    what stands here is the least, the median and the greatest of the processes."""
    groups: dict[tuple, list[float]] = {}
    sums: dict[tuple, set[str]] = {}
    for line in printed.read_text(encoding="utf-8").splitlines():
        words = line.split()
        if len(words) < 3 or words[1] != "RESULT":
            raise ValueError(f"the line {line!r} is not `KERNEL RESULT name=value ...`")
        said = dict(word.split("=", 1) for word in words[2:])
        about = (words[0], int(said["n"]))
        groups.setdefault((*about, said["variant"], int(said["threads"]), said["label"]), []).append(float(said["min_ms"]))
        sums.setdefault(about, set()).add(said["checksum"])
    if not groups:
        raise ValueError("no program printed a time")
    return {
        "checksums": [{"kernel": kernel, "n": n, "found": sorted(found)} for (kernel, n), found in sorted(sums.items())],
        "times": [{"kernel": kernel, "n": n, "variant": variant, "threads": threads, "with": label, "processes": len(took),
                   "least_ms": min(took), "median_ms": statistics.median(took), "most_ms": max(took)}
                  for (kernel, n, variant, threads, label), took in sorted(groups.items())],
    }


# ---- the record

def facts(folder: Path) -> dict[str, str]:
    found = {}
    for line in (folder / "facts.tsv").read_text(encoding="utf-8").splitlines():
        name, tab, value = line.partition("\t")
        if not tab:
            raise ValueError(f"{folder}/facts.tsv: the line {line!r} is not NAME<tab>VALUE")
        found[name] = value
    return found


def read_case(folder: Path) -> dict:
    about = facts(folder)
    match name := about.pop("case", None):
        case "faults":
            found = json.loads((folder / "faults.json").read_text(encoding="utf-8"))
        case "kernels":
            found = kernels(folder / "baseline.jsonl", folder / "campaign/runs.jsonl")
        case "speed":
            found = speed(folder / "times.txt")
        case _:
            raise ValueError(f"{folder}/facts.tsv names no case that is known: {name}")
    return {"facts": about, "found": found}


def record(folders: list[Path], run: dict | None = None) -> dict:
    cases = {}
    for folder in folders:
        name = facts(folder).get("case", "")
        if name in cases:
            raise ValueError(f"the case {name} was given more than once")
        cases[name] = read_case(folder)
    made: dict = {"schema": SCHEMA, "what": "tests that other projects wrote, run on Guizo", "label": "MEASURED"}
    if run is not None:
        made["run"] = {name: run.get(name) for name in RUN_JSON_FIELDS.split(",")}
    return made | {"cases": dict(sorted(cases.items()))}


def problems(made: dict) -> list[str]:
    """What must not be in any run, whatever an earlier one found."""
    found = []
    for name, case in made["cases"].items():
        it = case["found"]
        if name == "faults":
            found += [f"{fault} shows here, and did not in the base" for fault in it["new"]]
        elif name == "kernels":
            found += [f"the kernels do not agree on the fixture {file}" for file in it["fixtures_apart"]]
            found += [f"the kernels do not agree on the mutant {mutant}" for mutant in it["mutants_apart"]]
            found += [f"antt-core does not say of {file} what the fixture says" for file in it["not_as_the_fixture_says"] if file not in REFUSED_ON_PURPOSE]
        else:
            found += [f"{entry['kernel']} with n = {entry['n']} gave {len(entry['found'])} results" for entry in it["checksums"] if len(entry["found"]) != 1]
    return found


def back_again(new: dict, old: dict) -> list[str]:
    """The faults that the record says are gone, and that show now."""
    if "faults" not in new["cases"] or "faults" not in old["cases"]:
        return []
    shows = {it["id"] for it in new["cases"]["faults"]["found"]["each"] if it["shows"]}
    then = {it["id"] for it in old["cases"]["faults"]["found"]["each"] if it["shows"]}
    return [f"{it} shows, and the record says that it did not" for it in sorted(shows - then)]


def markdown(made: dict) -> str:
    out = []
    for name, case in made["cases"].items():
        it = case["found"]
        out += [f"### Tests of other projects: {name}", "", "| Fact | Value |", "|---|---|"]
        out += [f"| {key} | `{value}` |" for key, value in case["facts"].items()] + [""]
        if name == "faults":
            out += [f"Of {it['asked']} programs, each for a fault that the base documents, {it['showed_in_the_base']} showed it with the compiler of the base, "
                    f"and {it['shows_here']} show it here.", "", "| Item | In the base | Here | What the base says |", "|---|---|---|---|"]
            out += [f"| {one['id']} | {'shows' if one['showed_in_the_base'] else 'no'} | {'shows' if one['shows'] else 'no'} | {cell(one['says'])} |" for one in it["each"]]
        elif name == "kernels":
            out += [f"{it['fixtures']} fixtures: the kernels are apart on {len(it['fixtures_apart'])}. {it['mutants']} mutants, of which both accept {it['mutants_accepted']} "
                    f"and both reject {it['mutants_rejected']}: they are apart on {len(it['mutants_apart'])}, and one of them gave no verdict on {len(it['mutants_undecided'])}."]
        else:
            out += ["| Program | n | Variant | Threads | With | Processes | Least | Median | Most |", "|---|--:|---|--:|---|--:|--:|--:|--:|"]
            out += [f"| {row['kernel']} | {row['n']} | {row['variant']} | {row['threads']} | {row['with']} | {row['processes']} | {row['least_ms']:.2f} ms | "
                    f"{row['median_ms']:.2f} ms | {row['most_ms']:.2f} ms |" for row in it["times"]]
        out.append("")
    return "\n".join(out)


def cell(text: str) -> str:
    """The beginning of a text, as a cell of a table has it."""
    text = " ".join(text.split()).replace("|", "\\|")
    return text if len(text) <= 160 else text[:157] + "..."
