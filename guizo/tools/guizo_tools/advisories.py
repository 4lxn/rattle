# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Asks which published security advisories fit the Rust packages that the tree pins.

The answer comes from https://osv.dev, which has the advisories of RustSec and of the forge. Only names and
versions of public packages are sent. An advisory that fits is a problem, unless guizo/registry/advisories.toml
has it with the reason why it does no harm here. An entry there that nothing needs any more is a problem too.
"""

from __future__ import annotations

import json
import tomllib
import urllib.request
from collections.abc import Callable
from pathlib import Path

FILE = "guizo/registry/advisories.toml"
ASK = "https://api.osv.dev/v1/querybatch"
CRATES = "registry+https://github.com/rust-lang/crates.io-index"
Package = tuple[str, str]


def pinned(lock: str) -> list[Package]:
    """The packages of a Cargo.lock that come from crates.io. Those of the tree itself have no source."""
    return sorted({(it["name"], it["version"]) for it in tomllib.loads(lock).get("package", ())
                   if it.get("source") == CRATES})


def ask(packages: list[Package], timeout: float = 60) -> list[dict]:
    """What osv.dev answers, one answer for each package in the same order."""
    question = {"queries": [{"package": {"ecosystem": "crates.io", "name": name}, "version": version}
                            for name, version in packages]}
    request = urllib.request.Request(ASK, data=json.dumps(question).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as reply:
        return json.load(reply)["results"]


def fitting(packages: list[Package], asked: Callable[[list[Package]], list[dict]] = ask) -> dict[Package, list[str]]:
    """The advisories that fit each package. An answer that is not whole is an error, and never none."""
    answers = asked(packages) if packages else []
    if len(answers) != len(packages):
        raise ValueError(f"{len(answers)} answer(s) came for {len(packages)} package(s)")
    if any("next_page_token" in it for it in answers):
        raise ValueError("an answer goes on on another page, which this program does not read")
    return {package: sorted(it["id"] for it in answer["vulns"])
            for package, answer in zip(packages, answers) if answer.get("vulns")}


def problems(found: dict[Package, list[str]], known: list[dict]) -> list[str]:
    """What is not known yet, and what is known and fits nothing any more."""
    listed = {(it["package"], it["version"], it["id"]) for it in known}
    fits = {(name, version, it) for (name, version), ids in found.items() for it in ids}
    out = [f"{name} {version}: {it} fits it: https://osv.dev/vulnerability/{it}" for name, version, it in sorted(fits - listed)]
    out += [f"{name} {version}: {it} is in {FILE} and fits nothing here" for name, version, it in sorted(listed - fits)]
    out += [f"{it['package']} {it['version']}: {it['id']} has no reason in {FILE}" for it in known if not it["reason"].strip()]
    return out


def load(root: Path) -> list[dict]:
    return tomllib.loads((root / FILE).read_text(encoding="utf-8"))["known"]
