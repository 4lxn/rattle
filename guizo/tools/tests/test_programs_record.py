# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from guizo_tools import programs_record  # noqa: E402

COMPILER = "guizo/measurements/compiler.json"
MACHINE = """### Machine

| Fact | Value |
|---|---|
| Kernel | Linux 7.0 |
| Logical processors | 4 |

"""
PROVED = """INFO: Found 4 targets...
INFO: 9 processes: 2 internal.
INFO: 87 processes: 70 disk cache hit, 12 internal, 5 processwrapper-sandbox.
INFO: Build completed successfully, 87 total actions
"""


class RecordTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.folder.cleanup)
        cls.root = Path(cls.folder.name) / "repository"
        for path, text in {
            "antt/lib/a.antt": "a",
            "rattle/b.rt": "b",
            "guizo/programs/README.md": "a page",
            "guizo/programs/one/src/main.rt": "one",
            "guizo/programs/one/mistakes/wrong-end.diff": "It ends well.\nRefused with: the goal\n--- a\n",
            "guizo/programs/two/mistakes/no-limit.diff": "Refused with: no proof was found\n--- a\n",
            COMPILER: json.dumps({"compiler": {"sha256": "c" * 64}}),
        }.items():
            (cls.root / path).parent.mkdir(parents=True, exist_ok=True)
            (cls.root / path).write_text(text, encoding="utf-8", newline="\n")
        for command in (["init", "-q"], ["-c", "core.autocrlf=false", "add", "."],
                        ["-c", "user.name=test", "-c", "user.email=test@example.com", "commit", "-q", "-m", "one"]):
            subprocess.run(["git", "-C", str(cls.root), *command], check=True, capture_output=True)
        cls.commit = programs_record._git(cls.root, "rev-parse", "HEAD").strip()

    def made(self, conclusion: str = "success", without: str = "", **changed: str) -> dict:
        """The record of a good run in which some files have another text, or are not there."""
        files = {
            "failures.txt": "",
            "facts.tsv": f"compiler_sha256\t{'c' * 64}\none_sha256\t{'1' * 64}\nmistakes_refused\t2\n",
            "steps.tsv": "prove\t43\t0\t13854796\t48\nsame-answers\t1\t0\t-\t-\nmistake-wrong-end\t2\t1\t14251480\t80\n",
            "machine.md": MACHINE,
            "prove.log": PROVED,
            "prove.out": "",
            "same-answers.out": "same answers: ok\n\n  939 list(s) compared\n",
            "mistake-wrong-end.first-error.txt": "error: no\n  12 | the goal is open\n",
            "mistake-no-limit.first-error.txt": "error: no proof was found\n",
            **{name.replace("__", "-").replace("_", "."): text for name, text in changed.items()},
        }
        with tempfile.TemporaryDirectory() as folder:
            for name, text in files.items():
                if name != without:
                    (Path(folder) / name).write_text(text, encoding="utf-8", newline="\n")
            run = {"databaseId": 7, "headSha": self.commit, "conclusion": conclusion}
            return programs_record.record(self.root, Path(folder), run, COMPILER)

    def refused(self, words: str, **given: str) -> None:
        with self.assertRaisesRegex(programs_record.Unfit, words):
            self.made(**given)

    def test_a_good_run(self) -> None:
        made = self.made()
        self.assertEqual(sorted(made["trees"]), ["antt/lib", "guizo/programs/one", "guizo/programs/two", "rattle"])
        self.assertEqual(made["machine"], {"kernel": "Linux 7.0", "logical_processors": "4"})
        self.assertEqual(made["actions_of_prove"], {"disk cache hit": 70, "internal": 12, "processwrapper-sandbox": 5})
        self.assertEqual([it["seconds"] for it in made["steps"]], [43, 1, 2])
        self.assertIsNone(made["steps"][1]["most_swap_in_use_kb"])
        self.assertEqual(made["said"], {"same-answers": ["same answers: ok", "  939 list(s) compared"]})
        self.assertEqual(made["mistakes"][0], {
            "file": "guizo/programs/one/mistakes/wrong-end.diff", "refused_with": "the goal",
            "line_of_the_first_error": "12 | the goal is open"})

    def test_a_run_that_failed_has_no_record(self) -> None:
        self.refused("the run failed", conclusion="failure")
        self.refused("the run failed", failures_txt="a test failed\n")

    def test_the_compiler_is_the_one_of_its_record(self) -> None:
        self.refused("another compiler", facts_tsv=f"compiler_sha256\t{'d' * 64}\nmistakes_refused\t2\n")

    def test_a_mistake_is_refused_with_its_own_words(self) -> None:
        self.refused("wrong-end.diff is not refused with", mistake__wrong__end_first__error_txt="error: something else\n")

    def test_the_mistakes_are_those_of_the_commit(self) -> None:
        self.refused("other mistakes: mistake-no-limit", without="mistake-no-limit.first-error.txt")
        self.refused("other mistakes: mistake-third", mistake__third_first__error_txt="error: no\n")

    def test_the_run_counted_the_same_mistakes(self) -> None:
        self.refused("refused 1 mistakes, and the commit has 2", facts_tsv=f"compiler_sha256\t{'c' * 64}\nmistakes_refused\t1\n")


if __name__ == "__main__":
    unittest.main()
