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
"""

from __future__ import annotations

import re
import shlex
import subprocess
import tempfile
import tomllib
from dataclasses import dataclass
from pathlib import Path

from .upstream_tests import read_log

SCHEMA = 1
REGISTRY = "guizo/registry/corrections.toml"

# The fields of `gh run view --json` that a record keeps.
RUN_JSON_FIELDS = "databaseId,url,headSha,headBranch,event,createdAt,conclusion,workflowName"

_KEYS = {"id", "fault", "author", "from", "patch_ids", "commit", "tests", "fails"}
_OPTIONAL = {"changed"}
_ID = re.compile(r"[A-Z]?[0-9]+")
_COMMIT = re.compile(r"[0-9a-f]{40}")
# How the reason of a divergence names the corrections that changed the file.
_NAMED = re.compile(r"[Cc]orrections? ([A-Z0-9]+(?:(?:, | and )[A-Z0-9]+)*) of " + re.escape(REGISTRY))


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


def parse(document: object) -> tuple[list[Correction], list[str]]:
    """The corrections of the registry, and what is wrong with it."""
    if not isinstance(document, dict) or document.get("schema") != SCHEMA:
        return [], [f"schema must be {SCHEMA}"]
    found: list[Correction] = []
    errors: list[str] = []
    for position, item in enumerate(document.get("correction", []), start=1):
        where = f"correction {item.get('id', position)}" if isinstance(item, dict) else f"correction {position}"
        if not isinstance(item, dict) or not _KEYS <= set(item) <= _KEYS | _OPTIONAL:
            errors.append(f"{where}: needs the keys {', '.join(sorted(_KEYS))}, and may have {', '.join(sorted(_OPTIONAL))}")
            continue
        texts = [item[key] for key in ("id", "fault", "author", "commit", "tests")] + [item.get("changed", "-")]
        lists = [item[key] for key in ("from", "patch_ids", "fails")]
        if not all(isinstance(it, str) and it.strip() for it in texts):
            errors.append(f"{where}: id, fault, author, commit, tests and changed are texts that are not empty")
            continue
        if not all(isinstance(it, list) and all(isinstance(one, str) and one for one in it) for it in lists) or not item["fails"]:
            errors.append(f"{where}: from, patch_ids and fails are lists of texts that are not empty, and fails has one")
            continue
        if not _ID.fullmatch(item["id"]) or item["id"] in {it.id for it in found}:
            errors.append(f"{where}: an id is a letter and a number, or a number, and no two are alike")
            continue
        if not all(_COMMIT.fullmatch(it) for it in [item["commit"], *item["patch_ids"]]):
            errors.append(f"{where}: commit and patch_ids are written whole, in 40 digits")
            continue
        if len(item["from"]) != len(item["patch_ids"]):
            errors.append(f"{where}: each commit that it was taken from has its patch id")
            continue
        found.append(Correction(
            item["id"], item["fault"], item["author"], tuple(item["from"]), tuple(item["patch_ids"]),
            item.get("changed", ""), item["commit"], tuple(shlex.split(item["tests"])), tuple(item["fails"]),
        ))
    return found, errors


def load(root: Path) -> list[Correction]:
    found, errors = parse(tomllib.loads((root / REGISTRY).read_text(encoding="utf-8")))
    if errors:
        raise Unfit("; ".join(errors))
    return found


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


def check(root: Path, corrections: list[Correction], reasons: dict[str, str]) -> list[str]:
    """What is wrong between the registry, the history and `reasons`, which says why each file differs from the base."""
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


def part_of(corrections: list[Correction], part: str) -> list[Correction]:
    """The corrections of one part, such as `2/4`. The parts together have each of them once."""
    given = re.fullmatch(r"([0-9]+)/([0-9]+)", part)
    if not given or not 1 <= int(given[1]) <= int(given[2]):
        raise Unfit(f"{part!r} is not a part such as 2/4")
    return corrections[int(given[1]) - 1 :: int(given[2])]


def _run(command: list[str], folder: Path, log: Path, limit: int) -> dict:
    """What `cargo test` did in the folder. What it printed is kept in `log`."""
    with log.open("wb") as kept:
        try:
            status = subprocess.run(command, cwd=folder, stdout=kept, stderr=subprocess.STDOUT, timeout=limit).returncode
        except subprocess.TimeoutExpired as error:
            raise Unfit(f"{' '.join(command)}: not done after {limit} seconds") from error
    return {"exit_status": status, **read_log(log.read_text(encoding="utf-8", errors="replace"))}


def judge(correction: Correction, whole: dict, taken_out: dict) -> list[str]:
    """Why the two runs do not show that the correction is one, if they do not."""
    problems: list[str] = []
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
