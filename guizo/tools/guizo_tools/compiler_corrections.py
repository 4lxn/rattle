# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""The corrections of the compiler: their tests fail without them, and pass with them.

The tests of these corrections are targets of Bazel, and what they ask is a compiler. To take one
correction out alone, a compiler has to be built without it, which takes an hour. So all of them are
taken out at once: guizo/ci/compiler-correction.sh runs the tests with the compiler of the base over
its own sources, and with the compiler of the fork over the fork's. Without the corrections each test
that the registry names under `fails` has to fail with the words that it gives there, which are those
of the fault. The other tests show what a correction must not refuse, so they pass both times.

How a test ended is read from the events that Bazel writes, and what it said from the files that the
events name. So this runs on the machine of the run, before Bazel runs again.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import url2pathname

from .corrections import Correction
from .original_tests import read_events

WITH, WITHOUT = "with", "without"
HALVES = (WITH, WITHOUT)

# What the registry says of a program that the compiler has to refuse and takes. The test of such a
# program is errors_test of rattle/tests/defs.bzl. It compares what the compiler printed only when the
# compiler ended with 1, and otherwise it fails without a word.
NOT_REFUSED = "is not refused"
NOT_BUILT = "not built"
NOT_RUN = "not run"

# The heading that Bazel gives a log ends with a line of dashes.
_HEADING = re.compile(r"\A.*?^-{40,}\n", re.DOTALL | re.MULTILINE)
_MOST_KEPT = 600


def labels(corrections: list[Correction]) -> list[str]:
    """Every test of the corrections once, in the order of the registry."""
    return list(dict.fromkeys(label for it in corrections for label in it.tests))


def read(path: Path) -> list[dict]:
    """The events of a run of Bazel, one JSON object to a line."""
    return [json.loads(line) for line in path.read_text(encoding="utf-8").split("\n") if line.strip()]


def _text(address: str) -> str:
    """The text of a file of this machine, by the address that an event gives."""
    parts = urlsplit(address)
    if parts.scheme != "file":
        raise ValueError(f"{address} is not a file of this machine")
    return Path(url2pathname(parts.path)).read_text(encoding="utf-8", errors="replace")


def _said(events: list[dict]) -> dict[str, str]:
    """What each test printed, and what each step of a build printed that failed, by the label."""
    said: dict[str, list[str]] = {}
    for event in events:
        named = event.get("id", {})
        if "testResult" in named:
            for file in event.get("testResult", {}).get("testActionOutput", []):
                if file.get("name") == "test.log":
                    said.setdefault(named["testResult"]["label"], []).append(_HEADING.sub("", _text(file["uri"])))
        elif "actionCompleted" in named and "stderr" in event.get("action", {}):
            said.setdefault(named["actionCompleted"]["label"], []).append(_text(event["action"]["stderr"]["uri"]))
    return {label: "\n".join(texts) for label, texts in said.items()}


def _package(label: str) -> str:
    return label.partition(":")[0]


def results(corrections: list[Correction], half: str, events: list[dict]) -> list[dict]:
    """How the tests of each correction ended, and why that is not what this half has to show, if it is not."""
    ended, said = read_events(events), _said(events)
    made: list[dict] = []
    for it in corrections:
        ends, words, problems = {}, {}, []
        for label in it.tests:
            end = ended["tests"].get(label)
            text = said.get(label, "")
            if end is None:
                end = NOT_BUILT if ended["targets"].get(label, "built") != "built" else NOT_RUN
                # The step that failed belongs to the program that the test runs, beside the test.
                text = "\n".join(it for name, it in said.items() if _package(name) == _package(label))
            ends[label] = end
            wanted = it.words.get(label) if half == WITHOUT else None
            if end != "PASSED":
                words[label] = text.strip()[:_MOST_KEPT]
            if wanted is None:
                if end != "PASSED":
                    problems.append(f"{half} it, {label} has to pass, and it is {end}")
            elif end not in ("FAILED", NOT_BUILT):
                problems.append(f"without it, {label} has to fail, and it is {end}")
            elif wanted == NOT_REFUSED:
                if end != "FAILED" or text.strip():
                    problems.append(f"without it, the compiler has to take the program of {label}, and it does not")
            elif wanted not in text:
                problems.append(f"without it, {label} fails, and does not say {wanted!r}")
        made.append({"id": it.id, "commit": it.commit, "tests": ends, "said": words, "problems": problems})
    return made


def markdown(made: list[dict]) -> str:
    """The results as a table for a reader."""
    rows = ["| Correction | Its tests | Verdict |", "|---|---|---|"]
    for it in made:
        tests = "<br>".join(f"`{label}` {end}" for label, end in it["tests"].items())
        rows.append(f"| {it['id']} | {tests} | {'; '.join(it['problems']) or 'as it has to be'} |")
    return "\n".join(rows) + "\n"
