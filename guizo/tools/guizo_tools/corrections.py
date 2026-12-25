# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""The corrections of guizo/registry/corrections.toml, each shown to be one.

A correction of a fault of the base is one commit of the fork, with its tests. The registry names that
commit, the tests, and which of them must fail without the correction. `measure` runs the tests on a
copy of the sources twice: as they are, where all of them must pass, and with that correction alone
taken out, where exactly the named ones must fail. So a test that would pass without its correction is
noticed, and so is a correction that a later change has undone.

A correction is taken out as a merge would do it, file by file, so later changes elsewhere in the same
file stay. The files under a folder named `tests` stay as they are.

That is how the corrections are measured whose tests `cargo` runs. The tests of the others are targets
of Bazel, for a compiler that was built with the correction: see compiler_corrections.py.

The registry also has the words that the site says of each correction, and `shown` reads what the last
record of guizo/measurements says of its tests. So the site needs no list of its own.
"""

from __future__ import annotations

import json
import re
import shlex
import subprocess
import tempfile
import tomllib
from dataclasses import dataclass
from pathlib import Path

from .upstream_tests import read_log, unread_ends

SCHEMA = 1
REGISTRY = "guizo/registry/corrections.toml"
# The corrections of before that registry.
EARLIER = "guizo/site/faults.toml"
# Where upstream keeps the faults of its checker. It begins with the ways to a false statement that are open.
RECORD = "antt/docs/soundness-record.md"
MEASUREMENTS = "guizo/measurements"

# The fields of `gh run view --json` that a record keeps.
RUN_JSON_FIELDS = "databaseId,url,headSha,headBranch,event,createdAt,conclusion,workflowName"

_KEYS = {"id", "fault", "author", "from", "patch_ids", "commit", "tests", "fails"}
# What the site says of it.
_WORDS = {"title", "part", "base", "here", "credit"}
_OPTIONAL = {"changed", "asks", "anchor"}
# What is true, or is left out.
_MARKS = {"home", "unsound"}
# Who runs the tests of a correction.
CARGO, BAZEL = "cargo", "bazel"
_NAME = r"(?:[A-Z]?[0-9]+|[a-z0-9]+(?:-[a-z0-9]+)+)"
_ID = re.compile(_NAME)
_COMMIT = re.compile(r"[0-9a-f]{40}")
_LABEL = re.compile(r"//[^ :]+:[^ :]+")
# How the reason of a divergence names the corrections that changed the file.
_NAMED = re.compile(rf"[Cc]orrections? ({_NAME}(?:(?:, | and ){_NAME})*) of " + re.escape(REGISTRY))


class Unfit(ValueError):
    """The registry, or the sources, are not what a measurement needs."""


@dataclass(frozen=True)
class Correction:
    id: str
    fault: str
    author: str
    sources: tuple[str, ...]
    patch_ids: tuple[str, ...]
    changed: str
    commit: str
    tests: tuple[str, ...]
    fails: tuple[str, ...]
    asks: str = CARGO

    @property
    def words(self) -> dict[str, str]:
        """For the tests of Bazel: what each of those that must fail without the correction says then."""
        return dict(it.split(" ", 1) for it in self.fails)


def parse(document: object) -> tuple[list[Correction], list[str]]:
    """The corrections of the registry, and what is wrong with it."""
    if not isinstance(document, dict) or document.get("schema") != SCHEMA:
        return [], [f"schema must be {SCHEMA}"]
    found: list[Correction] = []
    errors: list[str] = []
    for position, item in enumerate(document.get("correction", []), start=1):
        where = f"correction {item.get('id', position)}" if isinstance(item, dict) else f"correction {position}"
        needs = _KEYS | _WORDS
        if not isinstance(item, dict) or not needs <= set(item) <= needs | _OPTIONAL | _MARKS:
            errors.append(f"{where}: needs the keys {', '.join(sorted(needs))}, and may have {', '.join(sorted(_OPTIONAL | _MARKS))}")
            continue
        texts = [item[key] for key in ("id", "fault", "author", "commit", "tests", *sorted(_WORDS))] + [item.get(key, "-") for key in sorted(_OPTIONAL)]
        lists = [item[key] for key in ("from", "patch_ids", "fails")]
        if not all(isinstance(it, str) and it.strip() for it in texts):
            errors.append(f"{where}: every key but from, patch_ids, fails, home and unsound has a text that is not empty")
            continue
        if any(item.get(key, True) is not True for key in _MARKS) or len(re.findall(r"\bThe correction\b", item["credit"])) != 1:
            errors.append(f"{where}: home and unsound are true or are left out, and credit says “The correction” once, which the site makes a link")
            continue
        if item.get("unsound") and " of upstream's record (" not in item["fault"]:
            errors.append(f"{where}: unsound is what upstream's record says of a fault that it has")
            continue
        if not all(isinstance(it, list) and all(isinstance(one, str) and one for one in it) for it in lists) or not item["fails"]:
            errors.append(f"{where}: from, patch_ids and fails are lists of texts that are not empty, and fails has one")
            continue
        if not _ID.fullmatch(item["id"]) or item["id"] in {it.id for it in found}:
            errors.append(f"{where}: an id is a letter and a number, a number, or words with hyphens, and no two are alike")
            continue
        if not all(_COMMIT.fullmatch(it) for it in [item["commit"], *item["patch_ids"]]):
            errors.append(f"{where}: commit and patch_ids are written whole, in 40 digits")
            continue
        if len(item["from"]) != len(item["patch_ids"]):
            errors.append(f"{where}: each commit that it was taken from has its patch id")
            continue
        asks, tests = item.get("asks", CARGO), tuple(shlex.split(item["tests"]))
        if asks not in (CARGO, BAZEL):
            errors.append(f"{where}: asks is {CARGO} or {BAZEL}")
            continue
        if asks == BAZEL:
            failing = [it.partition(" ") for it in item["fails"]]
            if not all(_LABEL.fullmatch(it) for it in tests) or len(set(tests)) != len(tests):
                errors.append(f"{where}: its tests are labels of Bazel such as //tests/errors:one_test, each of them once")
                continue
            if not all(words.strip() for _, _, words in failing) or not {label for label, _, _ in failing} <= set(tests):
                errors.append(f"{where}: each of fails is one of the tests, a space, and what it says without the correction")
                continue
            if len({label for label, _, _ in failing}) != len(failing):
                errors.append(f"{where}: fails names a test twice")
                continue
        found.append(Correction(
            item["id"], item["fault"], item["author"], tuple(item["from"]), tuple(item["patch_ids"]),
            item.get("changed", ""), item["commit"], tests, tuple(item["fails"]), asks,
        ))
    return found, errors


def load(root: Path) -> list[Correction]:
    found, errors = parse(tomllib.loads((root / REGISTRY).read_text(encoding="utf-8")))
    if errors:
        raise Unfit("; ".join(errors))
    return found


@dataclass(frozen=True)
class Shown:
    """What a measurement said of the tests of a correction, which all passed with it."""

    run: int
    failed: int
    tests: int

    @property
    def words(self) -> str:
        if self.tests == 1:
            return "Without the correction its test fails. With it the test passes."
        every = "both" if self.tests == 2 else f"all {self.tests}"
        if self.failed == self.tests:
            return f"Without the correction {every} of its tests fail. With it they pass."
        return f"Without the correction {self.failed} of its {self.tests} tests {'fails' if self.failed == 1 else 'fail'}. With it {every} pass."


def _records(root: Path, name: str) -> list[dict]:
    """The records of the runs of a workflow, the oldest first."""
    read = [json.loads(it.read_text(encoding="utf-8")) for it in (root / MEASUREMENTS).glob(f"{name}-run-*.json")]
    return sorted((it for it in read if it.get("run")), key=lambda it: it["run"]["databaseId"])


def shown(root: Path) -> dict[str, Shown]:
    """What the last record that has each correction says of its tests. A record of another commit is none of it."""
    commits = {it.id: it.commit for it in load(root)}
    found: dict[str, Shown] = {}

    def add(run: dict, it: dict, failed: int, passed: int, problems: list[str]) -> None:
        if commits.get(it["id"]) == it["commit"] and not problems:
            found[it["id"]] = Shown(run["databaseId"], failed, passed)

    for record_ in _records(root, "corrections"):
        for it in record_["corrections"]:
            add(record_["run"], it, it["without"]["failed"], it["with"]["passed"], it["problems"])
    for record_ in _records(root, "compiler-correction"):
        halves = {it["half"]: {one["id"]: one for one in it.get("corrections", [])} for it in record_["halves"]}
        for id_, it in halves.get("with", {}).items():
            # (in the half `without` the compiler of the base is asked)
            base = halves.get("without", {}).get(id_)
            if base is not None:
                failed = sum(end != "PASSED" for end in base["tests"].values())
                add(record_["run"], it, failed, len(it["tests"]), [*it["problems"], *base["problems"]])
    return found


def days(root: Path) -> dict[str, str]:
    """The day on which each correction came into the fork, which is that of its commit."""
    taken = load(root)
    if not taken:
        return {}
    told = _git(root, "show", "-s", "--format=%H %cs", *(it.commit for it in taken)).decode("ascii").split()
    of_commits = dict(zip(told[::2], told[1::2]))
    return {it.id: of_commits[it.commit] for it in taken}


def within(root: Path, commit: str) -> list[str]:
    """The corrections that the sources at a commit have."""
    below = set(_git(root, "rev-list", commit).decode("ascii").split())
    return [it.id for it in load(root) if it.commit in below]


def open_ways(root: Path) -> list[str]:
    """The ways to a false statement that upstream's record lists as open, but for those that a correction shut whole."""
    listed = re.findall(r"^- ([A-Z]\d+), ", (root / RECORD).read_text(encoding="utf-8"), re.M)
    taken, earlier = (tomllib.loads((root / it).read_text(encoding="utf-8")) for it in (REGISTRY, EARLIER))
    told = [*(it["fault"] for it in taken["correction"]), *(it["source"] for it in earlier["fault"])]
    shut = {it[1] for line in told if (it := re.match(r"Fault ([A-Z]\d+) of upstream's record", line))}
    return [it for it in listed if it not in shut]


def named_in(reason: str) -> list[str]:
    """The corrections that the reason of a divergence names."""
    return [one for found in _NAMED.findall(reason) for one in re.split(", | and ", found)]


def _git(root: Path, *arguments: str) -> bytes:
    done = subprocess.run(["git", "-C", str(root), *arguments], capture_output=True)
    if done.returncode != 0:
        raise Unfit(f"git {' '.join(arguments[:2])}: {done.stderr.decode('utf-8', 'replace').strip()}")
    return done.stdout


def files_of(root: Path, commit: str) -> list[str]:
    """The files that a commit changed."""
    listed = _git(root, "diff", "--name-only", "--no-renames", "-z", f"{commit}~1", commit)
    return [name for name in listed.decode("utf-8").split("\0") if name]


def is_a_test(path: str) -> bool:
    """Whether a file only holds tests, or what tests read: it stays when its correction is taken out."""
    parts = path.split("/")
    return "tests" in parts[:-1] or parts[-1] == "tests.rs"


def check(root: Path, corrections: list[Correction], reasons: dict[str, str], base: str) -> list[str]:
    """What is wrong between the registry, the history and `reasons`, which says why each file differs from `base`.

    A file that a correction made the same as in the base again has no reason, and needs none.
    """
    errors: list[str] = []
    known = {it.id for it in corrections}
    for path, reason in reasons.items():
        errors += [f"{path}: the registry has no correction {it}" for it in named_in(reason) if it not in known]
    for it in corrections:
        inside = subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", it.commit, "HEAD"], capture_output=True)
        if inside.returncode != 0:
            errors.append(f"{it.id}: the commit {it.commit} is not in the history")
            continue
        files = files_of(root, it.commit)
        if not [path for path in files if not is_a_test(path)]:
            errors.append(f"{it.id}: the commit {it.commit} changes nothing but tests")
        for path in files:
            if path not in reasons and _blob(root, base, path) == _blob(root, "HEAD", path):
                continue
            if it.id not in named_in(reasons.get(path, "")):
                errors.append(f"{it.id}: the reason that policy.toml gives for {path} does not name it")
    return errors


def _blob(root: Path, commit: str, path: str) -> bytes | None:
    """The file as the commit has it, or None where it has none."""
    listed = _git(root, "ls-tree", "-z", commit, "--", path)
    return _git(root, "cat-file", "blob", f"{commit}:{path}") if listed else None


def without(root: Path, correction: Correction) -> dict[str, bytes | None]:
    """The files of the commit that is checked out, with this correction alone taken out. None: the file goes."""
    undone: dict[str, bytes | None] = {}
    for path in files_of(root, correction.commit):
        if is_a_test(path):
            continue
        before, after, now = (_blob(root, at, path) for at in (f"{correction.commit}~1", correction.commit, "HEAD"))
        if now == after or (before is None and now is not None):
            # A file that the correction brought goes, with what a later change made of it.
            undone[path] = before
            continue
        if before is None or after is None or now is None:
            raise Unfit(f"{correction.id}: {path} came or went, and a later change touched it too")
        with tempfile.TemporaryDirectory() as kept:
            names = [Path(kept) / name for name in ("now", "with", "without")]
            for name, text in zip(names, (now, after, before)):
                name.write_bytes(text)
            merged = subprocess.run(["git", "merge-file", "-p", *map(str, names)], capture_output=True)
        if merged.returncode != 0:
            raise Unfit(f"{correction.id}: a later change touches the same lines of {path}")
        if merged.stdout != now:
            undone[path] = merged.stdout
    if not undone:
        raise Unfit(f"{correction.id}: taking it out changes nothing, so the sources do not have it")
    return undone


def asked_of(corrections: list[Correction], asks: str) -> list[Correction]:
    """The corrections whose tests are run by `asks`."""
    return [it for it in corrections if it.asks == asks]


def part_of(corrections: list[Correction], part: str) -> list[Correction]:
    """The corrections of one part, such as `2/4`. The parts together have each of them once."""
    given = re.fullmatch(r"([0-9]+)/([0-9]+)", part)
    if not given or not 1 <= int(given[1]) <= int(given[2]):
        raise Unfit(f"{part!r} is not a part such as 2/4")
    return corrections[int(given[1]) - 1 :: int(given[2])]


def _run(command: list[str], folder: Path, log: Path, limit: int) -> dict:
    """What `cargo test` did in the folder. What it printed is kept in `log`, its errors first.

    The two streams are kept apart until it is done. A program under test may write an error while the
    line of a test is being written, and in one stream the two become one line that is no test's.
    """
    with tempfile.TemporaryFile() as printed:
        with log.open("wb") as kept:
            try:
                status = subprocess.run(command, cwd=folder, stdout=printed, stderr=kept, timeout=limit).returncode
            except subprocess.TimeoutExpired as error:
                raise Unfit(f"{' '.join(command)}: not done after {limit} seconds") from error
            finally:
                printed.seek(0)
                kept.write(printed.read())
    text = log.read_text(encoding="utf-8", errors="replace")
    done = {"exit_status": status, **read_log(text)}
    unread = unread_ends(text, done)
    if unread:
        done["unread"] = unread
    return done


def judge(correction: Correction, whole: dict, taken_out: dict) -> list[str]:
    """Why the two runs do not show that the correction is one, if they do not."""
    problems: list[str] = []
    for half, run in (("with", whole), ("without", taken_out)):
        if run.get("unread"):
            problems.append(f"{half} it, {run['unread']} of the tests that ran have no line that says how they ended")
    if whole["exit_status"] != 0 or not whole["compiled"]:
        problems.append(f"with it, the tests end with {whole['exit_status']}")
    problems += [f"with it, {name} does not pass" for name in correction.fails if whole["tests"].get(name) != "ok"]
    if not taken_out["compiled"]:
        return [*problems, "without it, the tests do not compile, so none of them shows the fault"]
    failed = {name for name, end in taken_out["tests"].items() if end == "FAILED"}
    problems += [f"without it, {name} does not fail" for name in correction.fails if name not in failed]
    problems += [f"without it, {name} fails too, and the registry does not say so" for name in sorted(failed - set(correction.fails))]
    return problems


def measure(
    root: Path, corrections: list[Correction], out: Path, *, cargo: tuple[str, ...] = ("cargo",), limit: int = 1800
) -> list[dict]:
    """Runs the tests of each correction with it and without it, and keeps what they printed under `out`."""
    out.mkdir(parents=True, exist_ok=True)
    results: list[dict] = []
    with tempfile.TemporaryDirectory() as kept:
        copy = Path(kept)
        packed = copy / "sources.tar"
        _git(root, "archive", "--output", str(packed), "HEAD", "antt")
        subprocess.run(["tar", "-x", "-f", packed.name], cwd=copy, check=True)
        commands = {it.id: [*cargo, "test", "--no-fail-fast", *it.tests] for it in corrections}
        # First each run with every correction, so that the copy is built once for them all.
        whole = {it.id: _run(commands[it.id], copy / "antt", out / f"{it.id}.with.log", limit) for it in corrections}
        for it in corrections:
            undone = without(root, it)
            as_they_were = {path: (copy / path).read_bytes() if (copy / path).is_file() else None for path in undone}
            _write(copy, undone)
            taken_out = _run(commands[it.id], copy / "antt", out / f"{it.id}.without.log", limit)
            _write(copy, as_they_were)
            results.append({
                "id": it.id,
                "commit": it.commit,
                "command": " ".join(["cargo", *commands[it.id][len(cargo) :]]),
                "taken_out_of": sorted(undone),
                "with": whole[it.id],
                "without": taken_out,
                "problems": judge(it, whole[it.id], taken_out),
            })
    return results


def _write(copy: Path, files: dict[str, bytes | None]) -> None:
    for path, text in files.items():
        if text is None:
            (copy / path).unlink(missing_ok=True)
        else:
            (copy / path).parent.mkdir(parents=True, exist_ok=True)
            (copy / path).write_bytes(text)


def record(parts: list[dict], corrections: list[Correction], run: dict | None = None) -> dict:
    """One record of the parts of a run, which together must have each correction of the registry once."""
    results = [it for part in parts for it in part["corrections"]]
    names = [it["id"] for it in results]
    if sorted(names) != sorted(it.id for it in corrections):
        raise Unfit(f"the parts have the corrections {', '.join(sorted(names))}, and the registry has others")
    order = {it.id: place for place, it in enumerate(corrections)}
    made: dict = {
        "schema": SCHEMA,
        "what": "the tests of each correction, with it and with it alone taken out, on a copy of the sources",
        "label": "MEASURED",
    }
    if run is not None:
        made["run"] = {name: run.get(name) for name in RUN_JSON_FIELDS.split(",")}
    for name in ("commit", "antt_tree", "toolchain"):
        said = {part[name] for part in parts}
        if len(said) != 1:
            raise Unfit(f"the parts do not have the same {name}: {', '.join(sorted(said))}")
        made[name] = said.pop()
    made["corrections"] = sorted(results, key=lambda it: order[it["id"]])
    return made


def markdown(results: list[dict]) -> str:
    """The results as a table for a reader."""
    rows = ["| Correction | With it | Without it | Verdict |", "|---|---|---|---|"]
    for it in results:
        failed = [f"`{name}`" for name, end in it["without"]["tests"].items() if end == "FAILED"]
        said = f"{it['without']['passed']} pass, {it['without']['failed']} fail: {', '.join(failed)}" if failed else "none fails"
        rows.append(f"| {it['id']} | {it['with']['passed']} pass, {it['with']['failed']} fail | {said} | {'; '.join(it['problems']) or 'shown'} |")
    return "\n".join(rows) + "\n"
