# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Upstream watch: takes a snapshot of every tracked repository and reports what changed.

One GraphQL request covers a batch of repositories, so a full pass costs a handful of requests.
The transport is a plain function from a query to the decoded response, which keeps the logic
testable without the network.
"""

from __future__ import annotations

import json
import subprocess
import urllib.request
from collections.abc import Callable, Iterable
from dataclasses import dataclass

from .registry import Upstream, license_ids

Transport = Callable[[str], dict]

_FIELDS = (
    "nameWithOwner isArchived pushedAt licenseInfo { spdxId } "
    "defaultBranchRef { name target { ... on Commit { oid committedDate } } } "
    "latestRelease { tagName publishedAt }"
)
# What the forge answers when it found a licence file that it could not classify.
_UNCLASSIFIED = frozenset({None, "", "NOASSERTION"})


@dataclass(frozen=True)
class Event:
    """Something a maintainer should look at."""

    upstream: str
    kind: str
    detail: str


def build_query(repos: list[str]) -> str:
    """One query that asks for every repository, each under the alias r<index>."""
    parts = []
    for index, repo in enumerate(repos):
        owner, name = repo.split("/", 1)
        parts.append(f"r{index}: repository(owner: {json.dumps(owner)}, name: {json.dumps(name)}) {{ {_FIELDS} }}")
    return "query { " + " ".join(parts) + " }"


def parse_response(repos: list[str], payload: dict) -> dict[str, dict]:
    """Turns a response into one flat record per repository. A missing one has exists = False."""
    data = payload.get("data") or {}
    records: dict[str, dict] = {}
    for index, repo in enumerate(repos):
        node = data.get(f"r{index}")
        if not isinstance(node, dict):
            records[repo] = {"exists": False}
            continue
        branch = node.get("defaultBranchRef") or {}
        target = branch.get("target") or {}
        release = node.get("latestRelease") or {}
        records[repo] = {
            "exists": True,
            "name_with_owner": node.get("nameWithOwner"),
            "archived": bool(node.get("isArchived")),
            "pushed_at": node.get("pushedAt"),
            "license_spdx": (node.get("licenseInfo") or {}).get("spdxId"),
            "default_branch": branch.get("name"),
            "head_oid": target.get("oid"),
            "head_date": target.get("committedDate"),
            "release_tag": release.get("tagName"),
            "release_date": release.get("publishedAt"),
        }
    return records


def snapshot(upstreams: Iterable[Upstream], transport: Transport, generated_at: str, batch: int = 40) -> dict:
    """Asks the forge about every upstream that has a repository."""
    tracked = [entry for entry in upstreams if entry.repo]
    repos = sorted({entry.repo for entry in tracked})
    records: dict[str, dict] = {}
    for start in range(0, len(repos), batch):
        chunk = repos[start : start + batch]
        records.update(parse_response(chunk, transport(build_query(chunk))))
    return {
        "schema": 1,
        "generated_at": generated_at,
        "source": "github-graphql",
        "upstreams": {entry.id: {"repo": entry.repo, **records[entry.repo]} for entry in tracked},
    }


def diff(upstreams: Iterable[Upstream], old: dict | None, new: dict) -> list[Event]:
    """Compares a new snapshot with the registry and with the previous snapshot."""
    events: list[Event] = []
    before = (old or {}).get("upstreams", {})
    after = new.get("upstreams", {})
    for entry in upstreams:
        if not entry.repo:
            continue
        now = after.get(entry.id)
        if not now or not now.get("exists"):
            if not entry.gone:
                events.append(Event(entry.id, "MISSING", f"{entry.repo} did not resolve"))
            continue
        if entry.gone:
            events.append(Event(entry.id, "BACK", f"{entry.repo} resolves again, and the registry says that it was gone on {entry.gone}"))
        if entry.relation == "base" and now.get("head_oid") != entry.base_commit:
            events.append(
                Event(entry.id, "BASE_MOVED", f"upstream head is {now.get('head_oid')}, the fork is based on {entry.base_commit}")
            )
        detected = now.get("license_spdx")
        declared = entry.license
        if declared not in ("n/a", "UNKNOWN") and detected not in _UNCLASSIFIED and detected not in license_ids(declared):
            events.append(Event(entry.id, "LICENSE_MISMATCH", f"registry says {declared}, the forge detects {detected}"))
        if now.get("name_with_owner") and now["name_with_owner"].lower() != entry.repo.lower():
            events.append(Event(entry.id, "RENAMED", f"{entry.repo} now resolves to {now['name_with_owner']}"))

        then = before.get(entry.id)
        if not then or not then.get("exists"):
            events.append(Event(entry.id, "FIRST_SEEN", f"{entry.repo} at {now.get('head_oid')}"))
            continue
        if then.get("head_oid") != now.get("head_oid"):
            events.append(Event(entry.id, "HEAD_MOVED", f"{then.get('head_oid')} -> {now.get('head_oid')}"))
        if then.get("release_tag") != now.get("release_tag"):
            events.append(Event(entry.id, "NEW_RELEASE", f"{then.get('release_tag')} -> {now.get('release_tag')}"))
        if then.get("license_spdx") != now.get("license_spdx"):
            events.append(Event(entry.id, "LICENSE_CHANGED", f"{then.get('license_spdx')} -> {now.get('license_spdx')}"))
        if bool(then.get("archived")) != bool(now.get("archived")):
            events.append(Event(entry.id, "ARCHIVED" if now.get("archived") else "UNARCHIVED", entry.repo))
    return events


def render_markdown(upstreams: Iterable[Upstream], new: dict, events: list[Event]) -> str:
    """A report for a job summary or an issue body."""
    lines = [f"# Upstream watch, {new.get('generated_at', 'undated')}", ""]
    if events:
        lines += ["| Upstream | Event | Detail |", "|---|---|---|"]
        lines += [f"| {event.upstream} | {event.kind} | {event.detail} |" for event in events]
    else:
        lines.append("No event: nothing changed since the previous snapshot.")
    lines += ["", "| Upstream | Repository | Head | Head date | Latest release | Licence | Archived |", "|---|---|---|---|---|---|---|"]
    records = new.get("upstreams", {})
    for entry in upstreams:
        record = records.get(entry.id)
        if not record:
            continue
        if not record.get("exists"):
            lines.append(f"| {entry.id} | {entry.repo} | {f'gone, seen on {entry.gone}' if entry.gone else 'missing'} | | | | |")
            continue
        lines.append(
            "| {id} | {repo} | {head} | {date} | {release} | {license} | {archived} |".format(
                id=entry.id,
                repo=entry.repo,
                head=(record.get("head_oid") or "")[:12],
                date=(record.get("head_date") or "")[:10],
                release=record.get("release_tag") or "none",
                license=record.get("license_spdx") or "undetected",
                archived="yes" if record.get("archived") else "no",
            )
        )
    return "\n".join(lines) + "\n"


def urllib_transport(token: str, url: str = "https://api.github.com/graphql") -> Transport:
    """Talks to the forge directly. The token never leaves the process."""

    def call(query: str) -> dict:
        request = urllib.request.Request(
            url,
            data=json.dumps({"query": query}).encode("utf-8"),
            headers={
                "Authorization": f"bearer {token}",
                "Content-Type": "application/json",
                "User-Agent": "guizo-upstream-watch",
            },
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=60) as response:  # noqa: S310 (fixed https URL)
            return json.loads(response.read().decode("utf-8"))

    return call


def gh_cli_transport() -> Transport:
    """Uses the gh command line tool and its own credentials. One process per batch."""

    def call(query: str) -> dict:
        done = subprocess.run(
            ["gh", "api", "graphql", "--input", "-"],
            input=json.dumps({"query": query}),
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        # A query that names a missing repository exits non-zero and still prints the data.
        try:
            return json.loads(done.stdout)
        except json.JSONDecodeError as problem:
            raise RuntimeError(f"gh api graphql failed: {done.stderr.strip()[:300]}") from problem

    return call
