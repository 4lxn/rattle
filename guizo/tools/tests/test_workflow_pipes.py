# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0
"""No step of a workflow hides a failure behind a pipe.

GitHub starts the shell of a step without `pipefail` unless the step, the job or the workflow says `shell: bash`. In
`first | second` the step then passes when `first` fails.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
# A bar that is no `||` and no `|&`, and not the one behind `run:` that starts a block.
PIPE = re.compile(r"(?<!\|)\|(?![|&])")
QUOTED = re.compile(r"'[^'\n]*'")


def steps(lines: list[str]) -> list[tuple[int, int]]:
    """Where each item of a `steps:` list starts and ends, by the number of its first line, from 0."""
    found, inside, dash, start = [], -1, -1, -1
    for number, line in enumerate([*lines, "end:"]):
        depth = len(line) - len(line.lstrip())
        if not line.strip():
            continue
        if inside >= 0 and (depth < inside or (depth == inside and not line.lstrip().startswith("- "))):
            if start >= 0:
                found.append((start, number))
            inside = dash = start = -1
        if line.strip() == "steps:":
            inside = depth
        elif inside >= 0 and line.lstrip().startswith("- ") and dash in (-1, depth):
            if start >= 0:
                found.append((start, number))
            dash, start = depth, number
    return found


def covered(lines: list[str]) -> set[int]:
    """The lines for which `defaults` says the shell: those of its job, or all where it stands at the margin."""
    found: set[int] = set()
    for number, line in enumerate(lines):
        depth = len(line) - len(line.lstrip())
        if line.strip() == "defaults:" and [it.strip() for it in lines[number + 1:number + 3]] == ["run:", "shell: bash"]:
            others = (at for at in range(number, len(lines)) if lines[at].strip() and not lines[at].startswith(" " * depth))
            found.update(range(number, next(others, len(lines))) if depth else range(len(lines)))
    return found


def hidden(text: str) -> list[int]:
    """The lines, from 1, on which a step starts that has a pipe and a shell without `pipefail`."""
    lines = text.split("\n")
    found, told = [], covered(lines)
    for start, end in steps(lines):
        if start in told:
            continue
        body = [line for line in lines[start:end] if not line.lstrip().startswith("#")]
        script = "\n".join(re.sub(r"^\s*(- )?run: *[|>][-+]?$|^\s*(- )?run: ", "", line) for line in body)
        runs = any(re.match(r"\s*(- )?run:", line) for line in body)
        safe = any(re.match(r"\s*(- )?shell: bash$", line) for line in body) or "pipefail" in script
        if runs and not safe and PIPE.search(QUOTED.sub("", script)):
            found.append(start + 1)
    return found


class Pipes(unittest.TestCase):
    def test_no_step_hides_a_failure(self) -> None:
        files = sorted((ROOT / ".github/workflows").glob("*.yml"))
        self.assertTrue(files)
        found = [f"{it.name}:{line}" for it in files for line in hidden(it.read_text(encoding="utf-8"))]
        self.assertEqual(found, [], "say `shell: bash` in these steps")

    def test_a_pipe_without_the_shell_is_found(self) -> None:
        head = "jobs:\n  one:\n    steps:\n      - uses: a/b@c\n      - name: Machine\n"
        for run in ("        run: facts.sh | tee out\n", "        run: |\n          true\n          facts.sh | tee out\n"):
            self.assertEqual(hidden(head + run), [5])
            self.assertEqual(hidden(head + "        shell: bash\n" + run), [])
            self.assertEqual(hidden("defaults:\n  run:\n    shell: bash\n" + head + run), [])

    def test_what_is_no_pipe_is_left_alone(self) -> None:
        head = "jobs:\n  one:\n    steps:\n      - name: Machine\n"
        for run in ("        run: one || two\n", "        run: |\n          one\n", "        run: grep -E 'a|b' out\n",
                    "        # one | two\n        run: one\n"):
            self.assertEqual(hidden(head + run), [], run)

    def test_the_shell_of_one_step_is_not_that_of_the_next(self) -> None:
        text = ("jobs:\n  one:\n    steps:\n      - run: a | b\n        shell: bash\n      - run: c | d\n"
                "  two:\n    steps:\n    - run: e | f\n")
        self.assertEqual(hidden(text), [6, 9])

    def test_the_defaults_of_one_job_are_not_those_of_the_next(self) -> None:
        text = ("jobs:\n  one:\n    defaults:\n      run:\n        shell: bash\n    steps:\n      - run: a | b\n"
                "  two:\n    steps:\n      - run: c | d\n")
        self.assertEqual(hidden(text), [10])


if __name__ == "__main__":
    unittest.main()
