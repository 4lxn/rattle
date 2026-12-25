# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""One command for all the checks that a change needs before it is pushed.

The idea of one command that shows every failure in one go, and then prints a line for the pull
request, comes from `tools/check.py` of Open Rattle (https://github.com/openrattleorg/rattle,
Apache-2.0). No code of it is here.

Each step is a command that anyone can also run alone. test_before_push.py compares the steps with
those of the workflow guizo-checks, so that neither can have one that the other lacks.
"""

from __future__ import annotations

import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

RUN = "guizo/tools/run.py"
TABLES = ("guizo/ci/mutations/ci-shell.tsv", "guizo/ci/mutations/tools-py.tsv")


@dataclass(frozen=True)
class Step:
    name: str
    command: tuple[str, ...]
    # What to do when it fails and what it prints does not say so.
    help: str = ""


STEPS = (
    Step("tests of the tools", ("-W", "error", "-m", "unittest", "discover", "-s", "guizo/tools/tests"),
         "To run one test alone: python3 -m unittest discover -s guizo/tools/tests -k NAME"),
    Step("registries", (RUN, "registry-check")),
    Step("files that came from Rattle", (RUN, "provenance-check", "--worktree"),
         "A file outside guizo/ and .github/ belongs to Rattle. guizo/docs/DIVERGENCES.md says how to declare a change of one."),
    Step("secrets and paths, in the files", (RUN, "leak-scan", "--worktree")),
    Step("secrets and paths, in the commits", (RUN, "leak-scan", "--commits")),
    Step("addresses of the commits", (RUN, "identity-check"),
         "The forge gives you an address that is not private: https://github.com/settings/emails. Then:\n"
         '    git config user.email "NUMBER+NAME@users.noreply.github.com"\n'
         "    git commit --amend --no-edit --reset-author"),
    Step("links and numbers of the pages", (RUN, "docs-check", "--worktree"),
         "If a page fell behind: python3 guizo/tools/run.py refresh, and commit what it wrote."),
    Step("names that Windows refuses", (RUN, "windows-paths", "--worktree")),
    Step("lines that the pages cite", (RUN, "citation-check", "--worktree")),
    Step("tables of the mutations", (RUN, "mutation-gate", "--check", *TABLES),
         "A row quotes a line of the code. If you changed that line, change the row too."),
)

Ask = Callable[[Step], tuple[int, str]]


def ask(root: Path) -> Ask:
    """Runs a step in the folder of the repository, and gives its exit status and what it printed."""

    def run(step: Step) -> tuple[int, str]:
        done = subprocess.run([sys.executable, *step.command], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
        return done.returncode, done.stdout.decode("utf-8", "replace").strip()

    return run


def shown(step: Step) -> str:
    return " ".join(("python3", *step.command))


def run(steps: tuple[Step, ...], asked: Ask, say: Callable[[str], None]) -> list[Step]:
    """Runs every step, also after one that failed, and gives those that failed."""
    failed = []
    for number, step in enumerate(steps, 1):
        # Said first: the tests can take minutes on a slow machine.
        say(f"[{number}/{len(steps)}] {step.name}")
        code, printed = asked(step)
        say("  ok" if code == 0 else "  FAILED")
        if code != 0:
            failed.append(step)
            say(f"\n{printed}\n\n  this step alone: {shown(step)}")
            if step.help:
                say(f"  {step.help}")
            say("")
    return failed


def verdict(steps: tuple[Step, ...], failed: list[Step], commit: str, changed: bool) -> str:
    """The last line, which goes into the pull request when nothing failed."""
    if failed:
        return f"{len(failed)} of {len(steps)} checks failed: {', '.join(step.name for step in failed)}"
    line = f"All {len(steps)} checks passed at {commit}."
    if changed:
        return f"{line}\nSome files are not committed yet. Commit them and run this again: the checks of the commits did not see them."
    return f"{line}\nPut that line under Evidence in your pull request."
