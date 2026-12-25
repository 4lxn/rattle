# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""The reading list: what is new in the projects beside this one, and what of it nobody has read yet.

`watch` says that a project moved. This says which of its commits are left to read. Most are not, and
each of these reasons is found without a person:

taken     The fork has it. The number of the commit, or that of its patch, stands in a file that says
          what was taken, or a commit of the fork's own makes the same patch.
left      It was read and not taken: a [[left]] entry of the registry names it, or its patch.
undone    A later commit of the same project takes it back.
same      Another commit of the list makes the same patch, or one that was read before, so it is
          read once.
quiet     It only touches files that the registry calls quiet, such as texts.
apart     It only touches files that the fork does not have, such as those of a new program of theirs.
merge     It joins two lines of history and has no patch of its own.

The number of a patch is that of `git patch-id --stable`. It stays the same wherever the patch is
applied, so a correction that went from fork to fork is known again under any commit.

The registry holds what people decided: whom to follow, and what was left and why. The marks hold how
far the list was read: the head of each project, the newest item of the tracker, the repositories and
the projects seen. `--mark` moves them, and only a reviewed change commits them.

One request to the forge covers everything while no list needs a second page. The commits come over
git, which costs no request: one fetch for each followed project, and one for all the forks together,
since the forge keeps a base and its forks in one store.
"""

from __future__ import annotations

import datetime
import fnmatch
import hashlib
import http.client
import json
import re
import secrets
import subprocess
import tomllib
import urllib.error
import urllib.request
from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path

from .registry import Upstream, date_ok
from .watch import Transport

SCHEMA = 1
REGISTRY = "guizo/registry/followed.toml"
MARKS = "guizo/registry/snapshots/followed.json"
VERDICTS = ("later", "declined")
STATES = ("read", "taken", "left", "undone", "same", "quiet", "apart", "merge")
FORGE = "https://github.com/"
# A list of the forge comes in pages of this many, and no run asks for more pages than that.
PAGE = 100
PAGES = 40
# A longer change is not compared line by line with the files of the fork.
LONG = 3000
# No index comes near this many bytes. A longer answer is refused, and not read to its end.
MOST_BYTES = 64 * 1024 * 1024

_REPO = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")
_OWNER = re.compile(r"[A-Za-z0-9_.-]+")
_NUMBER = re.compile(r"[0-9a-f]{40}")
_NUMBERS = re.compile(r"\b[0-9a-f]{40}\b")
_REVERTS = re.compile(r"[Tt]his reverts commit ([0-9a-f]{7,40})")
# Where the files of the fork name a commit with its project.
_ADDRESS = re.compile(re.escape(FORGE) + r"([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)/commit/([0-9a-f]{40})\b")
_LISTS = ("forks", "issues", "pulls")
# What is kept of an entry of the index. All of it is text.
_OF_A_PROJECT = ("id", "name", "repo", "license", "description", "created")
# These part the answers of git. They are drawn in each run, because the title of a commit or a line of a file
# can hold any text that is known before, and would then pass for another field, or for a commit of its own.
_RECORD, _FIELD = secrets.token_hex(16), secrets.token_hex(16)

Reader = Callable[[str], bytes]


class Unfit(ValueError):
    """The registry, the marks or the sources are not what the list needs."""


@dataclass(frozen=True)
class Left:
    """A commit that was read and not taken."""

    repo: str
    commit: str
    patch_id: str
    verdict: str
    why: str
    read_on: str


@dataclass(frozen=True)
class Plan:
    """What the registry asks for."""

    followed: dict[str, str]  # the repository, and its branch when that is not the default one
    base: str = ""
    base_commit: str = ""
    forks: bool = False
    tracker: bool = False
    owners: tuple[str, ...] = ()
    index: str = ""
    taken_in: tuple[str, ...] = ()
    quiet: tuple[str, ...] = ()
    areas: tuple[str, ...] = ()
    read_within_days: int = 0
    left: tuple[Left, ...] = ()
    gone: dict[str, str] = field(default_factory=dict)  # a project or an owner, and the day on which it was seen to be gone


@dataclass(frozen=True)
class Commit:
    number: str
    repo: str
    parents: int
    date: str
    text: str
    files: tuple[str, ...]
    lines: int

    @property
    def subject(self) -> str:
        return self.text.strip().split("\n", 1)[0]


@dataclass
class Entry:
    """A commit of the list, what became of it, and what a reader wants to know first."""

    commit: Commit
    patch_id: str = ""
    state: str = "read"
    also: list[str] = field(default_factory=list)
    stands: str = ""


@dataclass
class Seen:
    """What the forge answered."""

    heads: dict[str, str] = field(default_factory=dict)
    licences: dict[str, str] = field(default_factory=dict)
    releases: dict[str, str] = field(default_factory=dict)
    forks: dict[str, str] = field(default_factory=dict)
    repositories: dict[str, dict[str, str]] = field(default_factory=dict)
    items: list[dict] = field(default_factory=list)
    projects: list[dict] = field(default_factory=list)
    requests: int = 0
    problems: list[str] = field(default_factory=list)
    gone: list[str] = field(default_factory=list)
    back: list[str] = field(default_factory=list)


# The registry and the marks.


def parse(document: object) -> tuple[Plan, list[str]]:
    """The plan that a registry holds, and what is wrong with it."""
    if not isinstance(document, dict) or document.get("schema") != SCHEMA:
        return Plan({}), [f"schema must be {SCHEMA}"]
    errors: list[str] = []
    known = {"schema", "taken_in", "quiet", "areas", "read_within_days", "base", "followed", "owner", "index", "left"}
    if set(document) - known:
        errors.append(f"unknown keys: {', '.join(sorted(set(document) - known))}")

    def tables(name: str, needs: set[str], may: set[str]) -> list[dict]:
        good = []
        for position, item in enumerate(document.get(name, []), start=1):
            if not isinstance(item, dict) or not needs <= set(item) <= needs | may:
                errors.append(f"{name} {position}: needs {', '.join(sorted(needs))}, and may have {', '.join(sorted(may)) or 'nothing else'}")
            elif not all(isinstance(value, str) and value.strip() for value in item.values()):
                errors.append(f"{name} {position}: every value is a text that is not empty")
            else:
                good.append(item)
        return good

    def texts(name: str) -> tuple[str, ...]:
        value = document.get(name, [])
        if not isinstance(value, list) or not all(isinstance(one, str) and one for one in value):
            errors.append(f"{name} is a list of texts")
            return ()
        return tuple(value)

    base = document.get("base", {})
    if base and not (isinstance(base, dict) and {"repo", "commit"} <= set(base) <= {"repo", "commit", "forks", "tracker"}
                     and _REPO.fullmatch(str(base["repo"])) and _NUMBER.fullmatch(str(base["commit"]))):
        errors.append("base: needs repo as owner/name and commit in 40 digits, and may have forks and tracker")
        base = {}
    projects, named = tables("followed", {"repo", "why"}, {"branch", "gone"}), tables("owner", {"login"}, {"why", "gone"})
    followed: dict[str, str] = {}
    for item in projects:
        if not _REPO.fullmatch(item["repo"]) or item["repo"] in followed:
            errors.append(f"followed {item['repo']}: a repository is owner/name, and stands once")
            continue
        followed[item["repo"]] = item.get("branch", "")
    owners = [item["login"] for item in named]
    errors += [f"owner {login}: not a name of the forge" for login in owners if not _OWNER.fullmatch(login)]
    gone = {item.get("repo") or item["login"]: item["gone"] for item in [*projects, *named] if "gone" in item}
    errors += [f"{name}: gone is a day, written YYYY-MM-DD" for name, day in gone.items() if not date_ok(day)]
    left: list[Left] = []
    for item in tables("left", {"repo", "commit", "verdict", "why", "read_on"}, {"patch_id"}):
        entry = Left(item["repo"], item["commit"], item.get("patch_id", ""), item["verdict"], item["why"], item["read_on"])
        where = f"left {entry.commit[:9]}"
        if not _NUMBER.fullmatch(entry.commit) or (entry.patch_id and not _NUMBER.fullmatch(entry.patch_id)):
            errors.append(f"{where}: commit and patch_id are written whole, in 40 digits")
        if entry.verdict not in VERDICTS:
            errors.append(f"{where}: the verdict is one of {', '.join(VERDICTS)}")
        if entry.commit in {it.commit for it in left}:
            errors.append(f"{where}: stands twice")
        left.append(entry)
    index = document.get("index", {})
    if index and not (isinstance(index, dict) and set(index) == {"url"} and str(index["url"]).startswith("https://")):
        errors.append("index: needs url, and that begins with https://")
        index = {}
    days = document.get("read_within_days", 0)
    if not isinstance(days, int) or days < 0:
        errors.append("read_within_days is a number of days")
        days = 0
    return Plan(followed, base.get("repo", ""), base.get("commit", ""), bool(base.get("forks")), bool(base.get("tracker")),
                tuple(owners), index.get("url", ""), texts("taken_in"), texts("quiet"), texts("areas"), days, tuple(left), gone), errors


def load(path: Path) -> Plan:
    plan, errors = parse(tomllib.loads(path.read_text(encoding="utf-8")))
    if errors:
        raise Unfit("; ".join(errors))
    return plan


def load_marks(path: Path) -> dict:
    """The marks. An unreadable file is refused: to begin again would hide what nobody has read."""
    if not path.is_file():
        return {}
    try:
        marks = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise Unfit(f"{path.name} cannot be read: {error}") from error
    if not isinstance(marks, dict) or marks.get("schema") != SCHEMA or not isinstance(marks.get("heads"), dict):
        raise Unfit(f"{path.name}: schema must be {SCHEMA}, with a table of heads")
    return marks


def digest(project: str) -> str:
    """What the marks keep of a project of the index: enough to know it again, and not its name."""
    return hashlib.sha256(project.encode("utf-8")).hexdigest()[:8]


# The forge.

_BRANCH = "{ name target { oid } }"


def _repository(alias: str, repo: str, fields: str) -> str:
    owner, name = repo.split("/", 1)
    return f"{alias}: repository(owner: {json.dumps(owner)}, name: {json.dumps(name)}) {{ {fields} }}"


def _list(which: str, after: str) -> str:
    """One page of a list of the base, the newest first."""
    call, order, nodes = {
        "forks": ("forks", "PUSHED_AT", f"nameWithOwner pushedAt licenseInfo {{ spdxId }} branch: defaultBranchRef {_BRANCH}"),
        "issues": ("issues", "CREATED_AT", "number title createdAt state"),
        "pulls": ("pullRequests", "CREATED_AT", "number title createdAt state headRefOid"),
    }[which]
    start = f", after: {json.dumps(after)}" if after else ""
    return (f"{which}: {call}(first: {PAGE}, orderBy: {{field: {order}, direction: DESC}}{start}) "
            f"{{ pageInfo {{ hasNextPage endCursor }} nodes {{ {nodes} }} }}")


def build_query(plan: Plan, pages: dict[str, str], everything: bool = True) -> str:
    """The query for the pages asked for, and with `everything` for all else that the plan names."""
    parts = []
    if everything:
        for index, (repo, branch) in enumerate(plan.followed.items()):
            head = f"branch: ref(qualifiedName: {json.dumps('refs/heads/' + branch)}) {_BRANCH}" if branch else f"branch: defaultBranchRef {_BRANCH}"
            parts.append(_repository(f"f{index}", repo, f"nameWithOwner licenseInfo {{ spdxId }} releases(first: 1, orderBy: {{field: CREATED_AT, direction: DESC}}) {{ nodes {{ tagName }} }} {head}"))
        for index, login in enumerate(plan.owners):
            parts.append(f"o{index}: repositoryOwner(login: {json.dumps(login)}) {{ repositories(first: {PAGE}, ownerAffiliations: OWNER, "
                         f"orderBy: {{field: CREATED_AT, direction: DESC}}) {{ nodes {{ name description }} }} }}")
    if pages:
        parts.append(_repository("base", plan.base, " ".join(_list(which, after) for which, after in pages.items())))
    return "query { " + " ".join(parts) + " }"


def ask(plan: Plan, marks: dict, transport: Transport) -> Seen:
    """Everything that the plan names, in one request unless a list of the base needs another page."""
    seen = Seen()
    pages = {which: "" for which in _LISTS if plan.base and (plan.forks if which == "forks" else plan.tracker)}
    since, item = marks.get("read_on", ""), marks.get("item", 0)
    everything = True
    while everything or pages:
        payload = _asked(transport, build_query(plan, pages, everything))
        seen.requests += 1
        data = payload.get("data") or {}
        if everything:
            _read_named(plan, data, seen)
        everything = False
        base = data.get("base") or {}
        following: dict[str, str] = {}
        for which in pages:
            page = base.get(which)
            if not isinstance(page, dict):
                said = "; ".join(str(one.get("message", "")) for one in payload.get("errors") or [])[:200]
                seen.problems.append(f"{plan.base}: the forge did not answer with its {which}. {said}".strip())
                continue
            older = False
            for node in page.get("nodes") or []:
                if which == "forks":
                    older = bool(since) and node.get("pushedAt", "") < since
                    head = ((node.get("branch") or {}).get("target") or {}).get("oid", "")
                    if not older and head and head != plan.base_commit:
                        seen.forks[node["nameWithOwner"]] = head
                        seen.licences[node["nameWithOwner"]] = (node.get("licenseInfo") or {}).get("spdxId") or "undetected"
                else:
                    older = node.get("number", 0) <= item
                    if not older:
                        seen.items.append({"kind": "pull request" if which == "pulls" else "issue", **node})
                if older:
                    break
            info = page.get("pageInfo") or {}
            if not older and info.get("hasNextPage"):
                following[which] = info.get("endCursor", "")
        pages = following
        if pages and seen.requests >= PAGES:
            seen.problems.append(f"{plan.base}: more than {PAGES} pages of {', '.join(pages)}, so the oldest are not in the list")
            break
    seen.items.sort(key=lambda one: one["number"], reverse=True)
    return seen


def _asked(transport: Transport, query: str) -> dict:
    """A connection that does not come about is tried once more. A refusal of the forge is not."""
    try:
        return transport(query)
    except (OSError, RuntimeError) as error:
        if isinstance(error, urllib.error.HTTPError) or "HTTP" in str(error):
            raise
        return transport(query)


def _read_named(plan: Plan, data: dict, seen: Seen) -> None:
    for index, repo in enumerate(plan.followed):
        node = data.get(f"f{index}") or {}
        head = ((node.get("branch") or {}).get("target") or {}).get("oid", "")
        if not _there(plan, seen, repo, bool(head), "the forge does not have it, or not the branch that is followed"):
            continue
        seen.heads[repo] = head
        seen.licences[repo] = (node.get("licenseInfo") or {}).get("spdxId") or "undetected"
        seen.releases[repo] = next((one["tagName"] for one in (node.get("releases") or {}).get("nodes") or []), "")
    for index, login in enumerate(plan.owners):
        node = data.get(f"o{index}")
        if not _there(plan, seen, login, isinstance(node, dict), "the forge does not have this owner"):
            continue
        listed = (node.get("repositories") or {}).get("nodes") or []
        seen.repositories[login] = {one["name"]: one.get("description") or "" for one in listed}


def _there(plan: Plan, seen: Seen, name: str, found: bool, problem: str) -> bool:
    """Whether the forge has a project or an owner. One that the registry calls gone is no problem, and it is said when it is back."""
    day = plan.gone.get(name, "")
    if found and day:
        seen.back.append(f"{name} resolves again, and the registry says that it was gone on {day}")
    elif day:
        seen.gone.append(f"{name}, seen on {day}")
    elif not found:
        seen.problems.append(f"{name}: {problem}")
    return found


def read_index(plan: Plan, reader: Reader, seen: Seen) -> None:
    """The projects of the public index: a JSON document with a list `entries`, each with an `id`.

    Anybody can stand in it, so a value of another kind than it should be is left out.
    """
    if not plan.index:
        return
    try:
        entries = json.loads(reader(plan.index))["entries"]
        seen.projects = [{**{key: _whole(one[key]) for key in _OF_A_PROJECT if isinstance(one.get(key), str)},
                          "stars": one["stars"] if isinstance(one.get("stars"), int) else 0}
                         for one in entries if isinstance(one, dict) and isinstance(one.get("id"), str) and one["id"]]
    except Unfit as error:
        seen.problems.append(f"the index {plan.index} could not be read: {error}")
    except (OSError, ValueError, KeyError, TypeError, RecursionError, http.client.HTTPException) as error:
        seen.problems.append(f"the index {plan.index} could not be read: {type(error).__name__}")


def _whole(text: str) -> str:
    """JSON can hold half a character, which no file can. It becomes a question mark."""
    return text.encode("utf-8", "replace").decode("utf-8")


def https_reader(address: str) -> bytes:
    request = urllib.request.Request(address, headers={"User-Agent": "guizo-upstream-watch"})
    with urllib.request.urlopen(request, timeout=60) as response:  # noqa: S310 (the registry only takes https)
        data = response.read(MOST_BYTES + 1)
    if len(data) > MOST_BYTES:
        raise Unfit(f"it is longer than {MOST_BYTES} bytes")
    return data


# The commits.


class Objects:
    """A scratch repository that borrows the objects of the fork. What is fetched never enters the fork's."""

    def __init__(self, folder: Path, root: Path):
        self.folder = folder
        self.root = root
        self.fetches = 0
        if not (folder / "HEAD").is_file():
            subprocess.run(["git", "init", "--quiet", "--bare", str(folder)], check=True, capture_output=True)
        lender = git(root, "rev-parse", "--path-format=absolute", "--git-path", "objects").decode("utf-8").strip()
        lenders = folder / "objects" / "info" / "alternates"
        lent = lenders.read_text(encoding="utf-8").splitlines() if lenders.is_file() else []
        if lender not in lent:
            lenders.write_text("\n".join([*lent, lender]) + "\n", encoding="utf-8", newline="\n")

    def lacks(self, commits: Iterable[str]) -> list[str]:
        asked = list(dict.fromkeys(commits))
        said = git(self.folder, "cat-file", "--batch-check", stdin="".join(f"{one}\n" for one in asked)).decode("utf-8")
        return [line.split()[0] for line in said.split("\n") if line.endswith(" missing")]

    def fetch(self, address: str, commits: Iterable[str]) -> list[str]:
        """Brings the commits that are not here yet. Returns those that did not come, after a second try."""
        wanted = self.lacks(commits)
        for _ in range(2):
            if wanted:
                self.fetches += 1
                subprocess.run(["git", "-C", str(self.folder), "-c", "gc.auto=0", "-c", "maintenance.auto=false", "fetch", "--quiet",
                                "--no-tags", "--no-write-fetch-head", "--stdin", address],
                               input="".join(f"{one}\n" for one in wanted).encode("ascii"), capture_output=True)
                wanted = self.lacks(wanted)
        return wanted

    def log(self, heads: dict[str, str], without: Iterable[str]) -> list[Commit]:
        """The commits behind the heads and not behind `without`, the newest first."""
        if not heads:
            return []
        names = {head: repo for repo, head in reversed(heads.items())}
        said = git(self.folder, "-c", "core.quotePath=false", "log", "--no-color", "--numstat", "--no-renames",
                   _RECORD.join(("--format=", _FIELD.join(("%H", "%S", "%P", "%cs", "%B", "")))),
                   "--stdin", stdin=_range(names, without)).decode("utf-8", "replace")
        found = []
        for block in said.split(_RECORD)[1:]:
            number, source, parents, date, text, rest = block.split(_FIELD, 5)
            counted = [line.split("\t", 2) for line in rest.split("\n") if line.count("\t") >= 2]
            lines = sum(int(one) for row in counted for one in row[:2] if one.isdigit())
            found.append(Commit(number, names.get(source, source), len(parents.split()), date, text,
                                tuple(row[2] for row in counted), lines))
        return found


def _range(heads: Iterable[str], without: Iterable[str]) -> str:
    return "".join(f"{one}\n" for one in heads) + "".join(f"^{one}\n" for one in without)


def git(folder: Path, *arguments: str, stdin: str = "") -> bytes:
    done = subprocess.run(["git", "-C", str(folder), *arguments], input=stdin.encode("utf-8"), capture_output=True)
    if done.returncode != 0:
        raise Unfit(f"git {' '.join(arguments[:2])}: {done.stderr.decode('utf-8', 'replace').strip()[:300]}")
    return done.stdout


# The settings of a person's git would change the text of a patch, and so its number.
_PLAIN = [part for setting in ("diff.algorithm=myers", "diff.context=3", "diff.interHunkContext=0", "diff.noprefix=false",
                               "diff.mnemonicPrefix=false", "diff.renames=true", "diff.renameLimit=1000",
                               "diff.suppressBlankEmpty=false", "diff.indentHeuristic=true") for part in ("-c", setting)]


def patch_ids(folder: Path, heads: Iterable[str], without: Iterable[str]) -> dict[str, str]:
    """The number of the patch of each commit. Two processes in all, however many commits there are."""
    heads = list(heads)
    if not heads:
        return {}
    log = subprocess.Popen(["git", "-C", str(folder), *_PLAIN, "log", "-p", "--no-merges", "--no-color", "--no-ext-diff",
                            "--no-textconv", "--format=commit %H", "--stdin"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    ids = subprocess.Popen(["git", "-C", str(folder), "patch-id", "--stable"], stdin=log.stdout, stdout=subprocess.PIPE)
    log.stdout.close()
    log.stdin.write(_range(heads, without).encode("ascii"))
    log.stdin.close()
    said = ids.communicate()[0].decode("ascii")
    if log.wait() != 0 or ids.returncode != 0:
        raise Unfit("git log and git patch-id did not finish")
    return {commit: patch for patch, commit in (line.split() for line in said.split("\n") if line)}


def read_before(folder: Path, base: str, behind: list[str]) -> set[str]:
    """The numbers of the patches behind the marks. A scratch repository that is kept remembers them."""
    memory = folder / "patches-behind-the-marks"
    heads: list[str] = []
    patches: set[str] = set()
    if memory.is_file():
        first, *rest = memory.read_text(encoding="ascii").splitlines()
        heads, patches = first.split(), set(rest)
    new = [one for one in behind if one not in heads and one != base]
    if new:
        patches |= set(patch_ids(folder, new, [base, *heads]).values())
        memory.write_text("\n".join([" ".join([*heads, *new]), *sorted(patches)]) + "\n", encoding="ascii", newline="\n")
    return patches


def taken_numbers(root: Path, files: Iterable[str]) -> dict[str, str]:
    """Every commit and patch that the files of the fork name. What they name was taken. A name with a star is a pattern.

    With each stands the project that it came from, when a file gives the address of the commit, and nothing otherwise.
    """
    paths = [path for name in files for path in (sorted(root.glob(name)) if "*" in name else [root / name])]
    texts = [path.read_text(encoding="utf-8") for path in paths]
    found = {number: "" for text in texts for number in _NUMBERS.findall(text)}
    return found | {number: repo for text in texts for repo, number in _ADDRESS.findall(text)}


def is_quiet(path: str, patterns: Iterable[str]) -> bool:
    """A pattern that ends with a slash is a folder at the root. Another is matched with the path and with its last name."""
    return any(path.startswith(one) if one.endswith("/") else fnmatch.fnmatchcase(path, one) or fnmatch.fnmatchcase(path.rsplit("/", 1)[-1], one)
               for one in patterns)


def sort_out(commits: list[Commit], ids: dict[str, str], taken: dict[str, str], left: Iterable[Left], quiet: Iterable[str],
             before: Iterable[str] = ()) -> tuple[list[Entry], list[str]]:
    """The state of each commit, and what the list has to say first: a commit taken here that its authors took back.

    Anybody can write in a fork that a commit of another project is taken back. That says nothing about it, so
    such words count only for a commit of the project that they stand in.
    """
    put_aside = {number for one in left for number in (one.commit, one.patch_id) if number}
    entries = [Entry(commit, ids.get(commit.number, "")) for commit in commits]
    projects = {entry.commit.number: entry.commit.repo for entry in entries}
    reverts: dict[str, str] = {}
    undone: set[str] = set()
    warnings: list[str] = []
    for entry in reversed(entries):
        for named in _REVERTS.findall(entry.commit.text):
            whole = next((one for one, repo in projects.items() if one.startswith(named) and repo == entry.commit.repo), "")
            if whole:
                # To take back a commit that took another back puts that other one in force again.
                undone.discard(reverts.get(whole, ""))
                undone |= {whole, entry.commit.number}
                reverts[entry.commit.number] = whole
            elif any(one.startswith(named) and repo.lower() == entry.commit.repo.lower() for one, repo in taken.items()):
                warnings.append(f"{named[:9]} was taken here, and {entry.commit.repo} took it back in {entry.commit.number[:9]}")
    first: dict[str, Entry] = {}
    before = set(before)
    for entry in entries:
        commit = entry.commit
        mine = {commit.number, entry.patch_id} - {""}
        if commit.parents > 1:
            entry.state = "merge"
        elif mine & taken.keys():
            entry.state = "taken"
        elif mine & put_aside:
            entry.state = "left"
        elif commit.number in undone:
            entry.state = "undone"
        elif entry.patch_id in before:
            entry.state = "same"
        elif entry.patch_id in first:
            entry.state = "same"
            if commit.repo != first[entry.patch_id].commit.repo and commit.repo not in first[entry.patch_id].also:
                first[entry.patch_id].also.append(commit.repo)
        elif commit.files and all(is_quiet(path, quiet) for path in commit.files):
            entry.state = "quiet"
        if entry.patch_id:
            first.setdefault(entry.patch_id, entry)
    return entries, warnings


def compare_lines(root: Path, folder: Path, entries: list[Entry]) -> None:
    """Says of each entry how its lines stand to the files of the fork, and sets apart those with no file here.

    A correction that was written again, or taken in part, has another patch. Its lines tell more: when
    those that it adds are all here and those that it removes are all gone, the fork most likely has it.
    """
    listed = [entry for entry in entries if entry.commit.files]
    here = _lines_here(root, sorted({path for entry in listed for path in entry.commit.files}))
    for entry in listed:
        if not any(path in here for path in entry.commit.files):
            entry.state = "apart"
    short = {entry.commit.number: entry for entry in listed if entry.state == "read" and entry.commit.lines <= LONG}
    if not short:
        return
    said = git(folder, *_PLAIN, "-c", "core.quotePath=false", "log", "-p", "--no-walk=unsorted", "--no-renames", "--unified=0", "--no-color",
               "--no-ext-diff", "--no-textconv", f"--format={_RECORD}%H", "--stdin", stdin=_range(short, ())).decode("utf-8", "replace")
    for block in said.split(_RECORD)[1:]:
        number, _, patch = block.partition("\n")
        added = standing = removed = remaining = 0
        lines: set[str] | None = None
        for line in patch.split("\n"):
            if line.startswith("diff --git "):
                lines = None
            elif line.startswith(("--- a/", "+++ b/")):
                lines = here.get(line[6:].rstrip("\t"), lines)
            elif lines is not None and line[:1] in ("+", "-") and not line.startswith(("+++ ", "--- ")) and len(line[1:].strip()) > 12:
                if line[0] == "+":
                    added += 1
                    standing += line[1:].strip() in lines
                else:
                    removed += 1
                    remaining += line[1:].strip() in lines
        entry = short[number]
        if added and standing == added and not remaining:
            entry.stands = "stands here"
        elif removed and remaining == removed:
            entry.stands = "fits"
        elif added or removed:
            entry.stands = "differs" if removed else "adds"


def _lines_here(root: Path, paths: list[str]) -> dict[str, set[str]]:
    """The lines of the files of the fork's head, for those of the paths that it has."""
    said = git(root, "cat-file", "--batch", stdin="".join(f"HEAD:{path}\n" for path in paths))
    found: dict[str, set[str]] = {}
    at = 0
    for path in paths:
        end = said.index(b"\n", at)
        header = said[at:end].split()
        at = end + 1
        if header[-1:] == [b"missing"]:
            continue
        size = int(header[-1])
        if header[-2] == b"blob":
            found[path] = {line.strip() for line in said[at:at + size].decode("utf-8", "replace").split("\n")}
        at += size + 1
    return found


# The list.


@dataclass
class Report:
    entries: list[Entry]
    seen: Seen
    new_repositories: list[tuple[str, str]]
    new_releases: list[tuple[str, str]]
    new_projects: list[dict]
    warnings: list[str]
    marks: dict
    since: str
    fetches: int
    overdue: int = 0


def run(root: Path, plan: Plan, marks: dict, transport: Transport, reader: Reader, folder: Path, now: str, source: str = FORGE) -> Report:
    """The whole list. `folder` is the scratch repository, and may be kept from one run to the next."""
    seen = ask(plan, marks, transport)
    read_index(plan, reader, seen)
    objects = Objects(folder, root)
    old = dict(marks.get("heads", {}))
    moved = {repo: head for repo, head in seen.heads.items() if head != old.get(repo)}
    forks = {repo: head for repo, head in seen.forks.items()
             if repo not in plan.followed and head != old.get(repo) and head not in seen.heads.values()}
    lost: set[str] = set()
    for repo, head in moved.items():
        if objects.fetch(f"{source}{repo}", [head]):
            lost.add(repo)
    if forks:
        missing = set(objects.fetch(f"{source}{plan.base}", forks.values()))
        lost |= {repo for repo, head in forks.items() if head in missing}
    seen.problems += [f"{repo}: its commits did not come, so they are not in the list" for repo in sorted(lost)]

    known = [one for one in dict.fromkeys([plan.base_commit, *old.values()]) if one]
    absent = set(objects.lacks([*known, *seen.heads.values()]))
    behind = [one for one in known if one not in absent]
    moved = {repo: head for repo, head in moved.items() if repo not in lost}
    forks = {repo: head for repo, head in forks.items() if repo not in lost}
    # What a followed project has is listed there, and not again under each fork that has it too. The fork that
    # reads is one of the forks of the base itself, and nothing of its own history is new to it.
    own = git(root, "rev-parse", "HEAD").decode("ascii").strip()
    ahead = [*behind, own, *(head for head in seen.heads.values() if head not in absent)]
    commits = objects.log(moved, behind) + objects.log(forks, ahead)
    ids = patch_ids(folder, moved.values(), behind) | patch_ids(folder, forks.values(), ahead)

    # Only a repository that was built on the base has commits and files to compare with. One that keeps
    # patches for the base, or writes it again in another language, has neither.
    built_on = bool(plan.base_commit) and not subprocess.run(["git", "-C", str(root), "cat-file", "-e", plan.base_commit], capture_output=True).returncode
    taken = taken_numbers(root, plan.taken_in)
    if built_on:
        taken = dict.fromkeys(patch_ids(root, ["HEAD"], [plan.base_commit]).values(), "") | taken
    before = read_before(folder, plan.base_commit, behind) if plan.base_commit and ids else set()
    entries, warnings = sort_out(commits, ids, taken, plan.left, plan.quiet, before)
    if built_on:
        compare_lines(root, folder, [entry for entry in entries if entry.state == "read"])
    for item in seen.items:
        item["taken"] = item.get("headRefOid", "") in taken

    owned = marks.get("repositories", {})
    new_repositories = [(f"{login}/{name}", about) for login, listed in seen.repositories.items() if login in owned
                        for name, about in sorted(listed.items()) if name not in owned[login]]
    releases = marks.get("releases", {})
    new_releases = [(repo, tag) for repo, tag in seen.releases.items() if tag and repo in releases and tag != releases[repo]]
    listed = set(marks.get("projects", []))
    new_projects = [one for one in seen.projects if listed and digest(one["id"]) not in listed]
    new_projects.sort(key=lambda one: (-(one.get("stars") or 0), one["id"]))
    report = Report(entries, seen, new_repositories, new_releases, new_projects, warnings,
                    _next_marks(plan, marks, seen, lost, now), marks.get("read_on", ""), objects.fetches)
    if plan.read_within_days and report.since and any(entry.state == "read" for entry in entries):
        waited = datetime.datetime.fromisoformat(now) - datetime.datetime.fromisoformat(report.since)
        report.overdue = waited.days if waited.days >= plan.read_within_days else 0
    return report


def _next_marks(plan: Plan, marks: dict, seen: Seen, lost: set[str], now: str) -> dict:
    """The marks after this list was read. What could not be read keeps its old mark, and comes again."""
    heads = dict(marks.get("heads", {}))
    heads |= {repo: head for repo, head in {**seen.forks, **seen.heads}.items() if repo not in lost}
    whole = not any(problem.startswith(f"{plan.base}:") for problem in seen.problems) if plan.base else True
    return {
        "schema": SCHEMA,
        "read_on": now if whole and not lost else marks.get("read_on", ""),
        "heads": dict(sorted(heads.items())),
        "releases": dict(sorted({**marks.get("releases", {}), **seen.releases}.items())),
        "repositories": {**marks.get("repositories", {}), **{login: sorted(names) for login, names in seen.repositories.items()}},
        "item": max([marks.get("item", 0), *(one["number"] for one in seen.items)]) if whole else marks.get("item", 0),
        "projects": sorted({*marks.get("projects", []), *(digest(one["id"]) for one in seen.projects)}),
    }


def plain(text: str, limit: int = 110) -> str:
    """Words of other projects, so written that no forge takes them for a link or for a call to somebody."""
    text = "".join(one if one.isprintable() else " " for one in text)
    text = re.sub(r"(?<!\w)@(?=\w)", "", re.sub(r"#(?=\d)", "", text)).replace("|", "/").replace("`", "'").replace("<", "‹").replace(">", "›")
    text = re.sub(r"(?i)(?:\b[a-z][a-z0-9+.-]*://|\bwww\.)\S+", "(link)", " ".join(text.split())).replace("](", "] (")
    return text if len(text) <= limit else text[: limit - 3].rstrip() + "..."


def area_of(commit: Commit, areas: Iterable[str]) -> str:
    """The first area that the commit touches, in the order of the registry."""
    return next((area for area in areas if any(path.startswith(area) for path in commit.files)), "elsewhere")


def render(plan: Plan, report: Report, now: str, most: int = 40, few: int = 5) -> str:
    """The list for a person. It has no address of an item, because each would leave a trace in the tracker of others."""
    seen = report.seen
    unread = [entry for entry in report.entries if entry.state == "read"]
    named = [entry for entry in unread if entry.commit.repo in plan.followed]
    lines = [f"# Reading list, {now}", "", f"{len(unread)} commit(s) to read, {len(named)} of them in the followed projects, of "
             f"{len(report.entries)} new since the marks of {report.since or 'never'}. It took {seen.requests} request(s) to the forge and {report.fetches} fetch(es)."]
    if report.overdue:
        lines += ["", f"**Nobody has moved the marks for {report.overdue} days.**"]
    for title, rows in (("Look at these first", report.warnings), ("What could not be read", seen.problems),
                        ("Gone from the forge", seen.gone), ("Back on the forge", seen.back)):
        if rows:
            lines += ["", f"## {title}", "", *(f"- {row}" for row in rows)]
    counts: dict[str, Counter] = {}
    for entry in report.entries:
        counts.setdefault(entry.commit.repo, Counter())[entry.state] += 1
    if counts:
        lines += ["", "| Repository | Licence | New | To read | Taken | Left | Undone | Same | Quiet | Apart | Merges |", "|---|---|---|---|---|---|---|---|---|---|---|"]
        shown = [repo for repo, count in counts.items() if repo in plan.followed or count["read"]]
        for repo in shown:
            count = counts[repo]
            lines.append(f"| {repo} | {seen.licences.get(repo, 'undetected')} | {sum(count.values())} | "
                         + " | ".join(str(count[state]) for state in STATES) + " |")
        if len(counts) > len(shown):
            lines.append(f"| {len(counts) - len(shown)} more with nothing to read | | | | | | | | | | |")
    if unread:
        lines += ["", "## To read", "", "`fits`: the lines that it changes are still here. `stands here`: what it adds is here already. "
                  "`differs`: the fork has other lines there. `adds`: it removes nothing."]
    groups = [(area, most, [entry for entry in named if area_of(entry.commit, plan.areas) == area]) for area in [*plan.areas, "elsewhere"]]
    groups += [(repo, few, [entry for entry in unread if entry.commit.repo == repo]) for repo in counts if repo not in plan.followed]
    for title, limit, rows in groups:
        rows.sort(key=lambda one: ("fits", "adds", "differs", "", "stands here").index(one.stands))
        if rows:
            lines += ["", f"### {title} ({len(rows)})", "", *(_row(entry) for entry in rows[:limit])]
            if len(rows) > limit:
                lines.append(f"- and {len(rows) - limit} more, in the JSON file of this run")
    later = [one for one in plan.left if one.verdict == "later"]
    if later:
        lines += ["", f"## Kept for later ({len(later)})", "", *(f"- `{one.commit[:9]}` {one.repo}: {plain(one.why)}" for one in later)]
    for title, rows in (
        ("New repositories", [f"{name}: {plain(about) or 'no description'}" for name, about in report.new_repositories]),
        ("New releases", [f"{repo} {plain(tag)}" for repo, tag in report.new_releases]),
        ("New items of the tracker", [f"{one['kind']} {one['number']} ({one['createdAt'][:10]}, {one['state'].lower()}): {plain(one['title'])}"
                                      + (", taken here" if one["taken"] else "") for one in seen.items]),
        ("New projects of the index", [f"{plain(one.get('name') or one['id'], 40)} ({plain(one.get('license') or 'no licence', 40)}): "
                                       f"{plain(one.get('description') or 'no description')}" for one in report.new_projects]),
    ):
        if rows:
            lines += ["", f"## {title} ({len(rows)})", "", *(f"- {row}" for row in rows[:most])]
            if len(rows) > most:
                lines.append(f"- and {len(rows) - most} more, in the JSON file of this run")
    return "\n".join(lines) + "\n"


def _row(entry: Entry) -> str:
    commit = entry.commit
    facts = [entry.stands or "not compared", f"{commit.lines} line(s) in {len(commit.files)} file(s)"]
    if any("test" in path for path in commit.files):
        facts.append("with a test")
    if entry.also:
        facts.append(f"also in {len(entry.also)} other(s)")
    return f"- `{commit.number[:9]}` {commit.repo}, {commit.date}: {plain(commit.subject)} ({', '.join(facts)})"


def as_json(report: Report) -> dict:
    """All of the list, for a program. The words of others stay as they wrote them."""
    return {
        "schema": SCHEMA,
        "since": report.since,
        "requests": report.seen.requests,
        "fetches": report.fetches,
        "warnings": report.warnings,
        "problems": report.seen.problems,
        "commits": [{"commit": one.commit.number, "patch_id": one.patch_id, "repo": one.commit.repo, "licence": report.seen.licences.get(one.commit.repo),
                     "date": one.commit.date, "subject": one.commit.subject, "state": one.state, "stands": one.stands, "also": one.also,
                     "lines": one.commit.lines, "files": list(one.commit.files)} for one in report.entries if one.state != "merge"],
        "repositories": [name for name, _ in report.new_repositories],
        "releases": [{"repo": repo, "tag": tag} for repo, tag in report.new_releases],
        "items": report.seen.items,
        "projects": [{key: one.get(key) for key in ("id", "repo", "license", "description", "created")} for one in report.new_projects],
    }


def check(plan: Plan, upstreams: Iterable[Upstream]) -> list[str]:
    """What is wrong between this registry and that of the upstreams: another base, or a project that is gone in one of them alone."""
    errors = []
    for entry in upstreams:
        if entry.relation == "base" and plan.base_commit not in ("", entry.base_commit):
            errors.append(f"the base is {plan.base_commit}, and the registry of upstreams says {entry.base_commit}")
        here = plan.gone.get(entry.repo, "")
        if entry.repo in plan.followed and here != entry.gone:
            errors.append(f"followed {entry.repo}: gone is {here or 'not set'}, and in the registry of upstreams {entry.gone or 'not set'}")
    return errors
