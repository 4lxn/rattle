# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from guizo_tools import compiler_corrections, corrections  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
HEADING = f'exec ${{PAGER:-/usr/bin/less}} "$0" || exit 1\nExecuting tests from //a\n{"-" * 77}\n'
REFUSED, STAYS = "//tests/errors:one_test", "//tests/dialect/one:kept_test"
PRINTS, UNBUILT = "//tests/dialect/two:two_test", "//tests/dialect/three:three_test"


def correction(name, tests, fails):
    entry = {
        "id": name,
        "fault": "A fault.",
        **{it: "A word." for it in ("title", "part", "base", "here")},
        "credit": "The correction is by Somebody.",
        "author": "Somebody",
        "from": [],
        "patch_ids": [],
        "commit": "c" * 40,
        "asks": "bazel",
        "tests": " ".join(tests),
        "fails": fails,
    }
    found, errors = corrections.parse({"schema": 1, "correction": [entry]})
    assert not errors, errors
    return found[0]


TAKEN = [
    correction("one-two", [REFUSED, STAYS], [f"{REFUSED} is not refused"]),
    correction("two-three", [PRINTS, UNBUILT], [f"{PRINTS} differ: char 5", f"{UNBUILT} `i32` can't be dereferenced"]),
]


class ResultsTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def file(self, text):
        path = self.folder / f"a file {len(list(self.folder.iterdir()))}"
        path.write_text(text, encoding="utf-8")
        return path.as_uri()

    def ran(self, label, end, said="", log="test.log"):
        """The events of a test that ran."""
        return [
            {"id": {"targetCompleted": {"label": label}}, "completed": {"success": True}},
            {
                "id": {"testResult": {"label": label}},
                "testResult": {"testActionOutput": [{"name": log, "uri": self.file(HEADING + said)}]},
            },
            {"id": {"testSummary": {"label": label}}, "testSummary": {"overallStatus": end}},
        ]

    def unbuilt(self, label, said):
        """The events of a test whose program the compiler refused."""
        return [
            {
                "id": {"actionCompleted": {"label": label.removesuffix("_test")}},
                "action": {"exitCode": 1, "stderr": {"name": "stderr", "uri": self.file(said)}},
            },
            {"id": {"targetCompleted": {"label": label}}, "completed": {"failureDetail": {"message": "rattle failed"}}},
        ]

    def without(self, **changed):
        """What a run without the corrections has to say, with some of it changed."""
        events = {
            "refused": self.ran(REFUSED, "FAILED"),
            "stays": self.ran(STAYS, "PASSED", "exited with 0\n"),
            "prints": self.ran(PRINTS, "FAILED", "expected.txt output differ: char 5, line 1\n"),
            "unbuilt": self.unbuilt(UNBUILT, "error: `i32` can't be dereferenced\n --> main.rs:1:1\n"),
        } | changed
        return [event for part in events.values() for event in part]

    def problems(self, half, events):
        return [problem for it in compiler_corrections.results(TAKEN, half, events) for problem in it["problems"]]

    def test_without_the_corrections_each_test_fails_by_its_fault(self):
        made = compiler_corrections.results(TAKEN, "without", self.without())
        self.assertEqual([it["problems"] for it in made], [[], []])
        self.assertEqual(made[0]["tests"], {REFUSED: "FAILED", STAYS: "PASSED"})
        self.assertEqual(made[1]["tests"], {PRINTS: "FAILED", UNBUILT: "not built"})
        self.assertEqual(made[0]["said"], {REFUSED: ""})
        self.assertEqual(made[1]["said"][PRINTS], "expected.txt output differ: char 5, line 1")
        self.assertIn(f"| one-two | `{REFUSED}` FAILED<br>`{STAYS}` PASSED | as it has to be |", compiler_corrections.markdown(made))

    def test_what_does_not_show_a_fault_is_said(self):
        for changed, words in (
            ({"refused": self.ran(REFUSED, "PASSED")}, f"{REFUSED} has to fail, and it is PASSED"),
            ({"refused": self.ran(REFUSED, "TIMEOUT")}, f"{REFUSED} has to fail, and it is TIMEOUT"),
            ({"refused": self.ran(REFUSED, "FAILED", "+++ other words\n")}, f"take the program of {REFUSED}, and it does not"),
            ({"refused": self.unbuilt(REFUSED, "")}, f"take the program of {REFUSED}, and it does not"),
            ({"stays": self.ran(STAYS, "FAILED", "exited with 1\n")}, f"without it, {STAYS} has to pass, and it is FAILED"),
            ({"prints": self.ran(PRINTS, "FAILED", "exited with 139\n")}, f"{PRINTS} fails, and does not say 'differ: char 5'"),
            ({"prints": self.ran(PRINTS, "FAILED", "differ: char 5", log="test.xml")}, f"{PRINTS} fails, and does not say"),
            ({"unbuilt": self.unbuilt(UNBUILT, "error: something else\n")}, f"{UNBUILT} fails, and does not say"),
            ({"unbuilt": self.ran(UNBUILT, "PASSED")}, f"{UNBUILT} has to fail, and it is PASSED"),
            ({"unbuilt": []}, f"{UNBUILT} has to fail, and it is not run"),
        ):
            with self.subTest(words=words):
                found = self.problems("without", self.without(**changed))
                self.assertEqual(len(found), 1, found)
                self.assertIn(words, found[0])

    def test_with_the_corrections_every_test_passes(self):
        passed = [event for label in (REFUSED, STAYS, PRINTS, UNBUILT) for event in self.ran(label, "PASSED")]
        self.assertEqual(self.problems("with", passed), [])
        found = self.problems("with", self.without())
        self.assertEqual(
            found,
            [
                f"with it, {REFUSED} has to pass, and it is FAILED",
                f"with it, {PRINTS} has to pass, and it is FAILED",
                f"with it, {UNBUILT} has to pass, and it is not built",
            ],
        )

    def test_the_words_are_read_from_files_of_this_machine_alone(self):
        events = self.ran(REFUSED, "FAILED")
        events[1]["testResult"]["testActionOutput"][0]["uri"] = "bytestream://elsewhere/blobs/1"
        with self.assertRaisesRegex(ValueError, "is not a file of this machine"):
            compiler_corrections.results(TAKEN, "without", events)

    def test_the_events_are_read_a_line_at_a_time(self):
        file = self.folder / "events.json"
        file.write_text("".join(json.dumps(event) + "\n" for event in self.without()), encoding="utf-8")
        self.assertEqual(self.problems("without", compiler_corrections.read(file)), [])


class RegistryTest(unittest.TestCase):
    def test_the_labels_are_told_once_and_in_order(self):
        again = correction("one-more", [STAYS, PRINTS], [f"{PRINTS} says this"])
        self.assertEqual(compiler_corrections.labels([*TAKEN, again]), [REFUSED, STAYS, PRINTS, UNBUILT])

    def test_the_tests_of_the_registry_are_targets_of_this_tree(self):
        """A label whose package is gone would only be noticed an hour into a run."""
        for label in compiler_corrections.labels(corrections.asked_of(corrections.load(ROOT), corrections.BAZEL)):
            package = label.removeprefix("//").partition(":")[0]
            self.assertTrue((ROOT / "rattle" / package / "BUILD.bazel").is_file(), label)


if __name__ == "__main__":
    unittest.main()
