# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Tests of the one command that runs the checks before a push."""

from __future__ import annotations

import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "guizo/tools"))

from guizo_tools import before_push  # noqa: E402
from guizo_tools.before_push import Step  # noqa: E402

ONE = Step("one", ("one.py",))
TWO = Step("two", ("two.py", "--now"), "Do this about two.")
THREE = Step("three", ("three.py",))


def commands_of_the_workflow() -> set[str]:
    """What the workflow runs with Python, but for the runs of the mutations and the question to the proved program."""
    text = (ROOT / ".github/workflows/guizo-checks.yml").read_text(encoding="utf-8")
    found = set()
    for line in re.findall(r"(?m)^\s*(?:run: )?python3 (.+)$", text):
        line = line.split(" | ")[0].strip()
        if "--program" in line or "--markdown" in line:
            continue
        found.add(re.sub(r' (?:-v|--head (?:HEAD|"\$HEAD_SHA"))$', "", line))
    return found


class Steps(unittest.TestCase):
    def test_they_are_those_of_the_workflow(self) -> None:
        ours = {" ".join(word for word in step.command if word != "--worktree") for step in before_push.STEPS}
        self.assertEqual(ours, commands_of_the_workflow())

    def test_each_file_that_they_name_is_there(self) -> None:
        for step in before_push.STEPS:
            for word in step.command:
                if word.startswith("guizo/"):
                    self.assertTrue((ROOT / word).exists(), word)


class Run(unittest.TestCase):
    def run_with(self, codes: dict[str, int]) -> tuple[list[Step], str]:
        lines: list[str] = []
        failed = before_push.run((ONE, TWO, THREE), lambda step: (codes.get(step.name, 0), f"{step.name} printed this"), lines.append)
        return failed, "\n".join(lines)

    def test_all_is_well(self) -> None:
        failed, text = self.run_with({})
        self.assertEqual(failed, [])
        self.assertEqual(text, "[1/3] one\n  ok\n[2/3] two\n  ok\n[3/3] three\n  ok")

    def test_the_steps_after_a_failure_run_too(self) -> None:
        failed, text = self.run_with({"one": 1, "two": 2})
        self.assertEqual(failed, [ONE, TWO])
        self.assertIn("[3/3] three\n  ok", text)

    def test_a_failure_says_what_was_printed_and_what_to_do(self) -> None:
        _, text = self.run_with({"two": 1})
        self.assertIn("two printed this", text)
        self.assertIn("this step alone: python3 two.py --now", text)
        self.assertIn("Do this about two.", text)
        self.assertNotIn("one printed this", text)

    def test_a_step_runs_in_the_folder_of_the_repository(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "here.txt").write_text("x", encoding="utf-8")
            asked = before_push.ask(Path(folder))
            script = "import os, sys; print(os.listdir()); print('and this', file=sys.stderr); sys.exit(3)"
            code, printed = asked(Step("folder", ("-c", script)))
        self.assertEqual(code, 3)
        self.assertIn("here.txt", printed)
        self.assertIn("and this", printed)


class Verdict(unittest.TestCase):
    def test_the_line_for_the_pull_request(self) -> None:
        text = before_push.verdict((ONE, TWO), [], "abc123def", changed=False)
        self.assertTrue(text.startswith("All 2 checks passed at abc123def.\n"))
        self.assertIn("Evidence", text)

    def test_what_is_not_committed_gets_no_line_for_the_pull_request(self) -> None:
        text = before_push.verdict((ONE, TWO), [], "abc123def", changed=True)
        self.assertIn("not committed yet", text)
        self.assertNotIn("Evidence", text)

    def test_failures_are_named(self) -> None:
        self.assertEqual(before_push.verdict((ONE, TWO, THREE), [ONE, THREE], "abc123def", changed=False),
                         "2 of 3 checks failed: one, three")


if __name__ == "__main__":
    unittest.main()
