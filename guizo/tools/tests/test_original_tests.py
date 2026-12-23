# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

import contextlib
import copy
import gzip
import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from guizo_tools import cli, original_tests  # noqa: E402

REPOSITORY = Path(__file__).resolve().parents[3]


def built(label: str) -> dict:
    return {"id": {"targetCompleted": {"label": label, "configuration": {"id": "a"}}}, "completed": {"success": True}}


def not_built(label: str, message: str = "") -> dict:
    completed = {"failureDetail": {"message": message}} if message else {}
    return {"id": {"targetCompleted": {"label": label, "configuration": {"id": "a"}}}, "completed": completed}


def aborted(kind: str, label: str, reason: str) -> dict:
    return {"id": {kind: {"label": label}}, "aborted": {"reason": reason, "description": "why"}}


def tested(label: str, status: str) -> dict:
    return {
        "id": {"testSummary": {"label": label, "configuration": {"id": "a"}}},
        "testSummary": {"totalRunCount": 1, "overallStatus": status, "totalRunDurationMillis": "12"},
    }


def finished(code: int) -> dict:
    # The code 0 is not written, as in any JSON of a protocol buffer.
    exit_code = {"name": "SUCCESS"} if code == 0 else {"name": "OTHER", "code": code}
    return {"id": {"buildFinished": {}}, "finished": {"exitCode": exit_code}}


STARTED = {"id": {"started": {}}, "started": {"command": "test"}}


class Folders(unittest.TestCase):
    def setUp(self):
        kept = tempfile.TemporaryDirectory()
        self.addCleanup(kept.cleanup)
        self.home = Path(kept.name)

    def part(self, name: str, status: int, events: list[dict], *, packed: bool = True, tail: str = "") -> Path:
        folder = self.home / name
        folder.mkdir()
        facts = {"part": name, "kind": "tests", "targets": f"//{name}/...", "seconds": "90", "exit_status": str(status)}
        folder.joinpath("facts.tsv").write_text(
            "".join(f"{key}\t{value}\n" for key, value in facts.items()), encoding="utf-8", newline="\n"
        )
        text = "".join(json.dumps(event) + "\n" for event in events) + tail
        if packed:
            folder.joinpath("events.json.gz").write_bytes(gzip.compress(text.encode("utf-8")))
        else:
            folder.joinpath("events.json").write_text(text, encoding="utf-8", newline="\n")
        return folder


class ReadingAPart(Folders):
    def test_each_target_and_each_test_keeps_its_end(self):
        folder = self.part("library", 3, [
            STARTED,
            built("//library:a"), built("//library:a.tests"), built("//library:b.tests"),
            tested("//library:b.tests", "FAILED"), tested("//library:a.tests", "PASSED"),
            finished(3),
        ])
        part = original_tests.read_part(folder)
        self.assertEqual("library", part["part"])
        self.assertTrue(part["whole"])
        self.assertEqual({"asked": 3, "built": 3, "left_out": 0}, part["targets"])
        self.assertEqual({"FAILED": ["//library:b.tests"], "PASSED": ["//library:a.tests"]}, part["tests"])
        self.assertEqual({}, part["not_built"])
        self.assertEqual("90", part["facts"]["seconds"])

    def test_a_target_that_was_not_built_has_its_reason_on_one_line(self):
        folder = self.part("examples", 1, [
            not_built("//examples:a", "the proof of\n  `f` was\nrefused"), not_built("//examples:b"), finished(1),
        ])
        self.assertEqual(
            {"//examples:a": "the proof of `f` was refused", "//examples:b": "failed"},
            original_tests.read_part(folder)["not_built"],
        )

    def test_a_target_that_is_not_for_this_platform_is_counted_apart(self):
        folder = self.part("rest", 0, [aborted("targetCompleted", "//rest:mac", "SKIPPED"), built("//rest:a"), finished(0)])
        part = original_tests.read_part(folder)
        self.assertEqual({"asked": 2, "built": 1, "left_out": 1}, part["targets"])
        self.assertEqual({}, part["not_built"])

    def test_the_events_are_read_packed_or_not(self):
        events = [built("//tests:a"), tested("//tests:a", "PASSED"), finished(0)]
        packed = original_tests.read_part(self.part("tests", 0, events))
        plain = original_tests.read_part(self.part("tests-dialect", 0, events, packed=False))
        self.assertEqual(packed["tests"], plain["tests"])
        self.assertTrue(plain["whole"])

    def test_a_bazel_that_was_stopped_is_not_whole(self):
        folder = self.part("proved", 8, [
            tested("//compiler:one", "PASSED"), aborted("targetCompleted", "//compiler:two", "USER_INTERRUPTED"),
            aborted("testSummary", "//compiler:two", "USER_INTERRUPTED"), finished(8),
        ])
        part = original_tests.read_part(folder)
        self.assertFalse(part["whole"])
        self.assertEqual({"//compiler:two": "aborted: USER_INTERRUPTED"}, part["not_built"])
        self.assertEqual(["//compiler:two"], part["tests"]["aborted: USER_INTERRUPTED"])

    def test_a_bazel_that_was_killed_leaves_a_cut_line_and_is_not_whole(self):
        folder = self.part("proved", 137, [tested("//compiler:one", "PASSED")], tail='{"id":{"targetCom')
        part = original_tests.read_part(folder)
        self.assertFalse(part["whole"])
        self.assertEqual({"PASSED": ["//compiler:one"]}, part["tests"])

    def test_events_without_an_end_are_not_whole(self):
        self.assertFalse(original_tests.read_part(self.part("tests", 0, [built("//tests:a")]))["whole"])


class WhatIsRefused(Folders):
    def refused(self, folder: Path, words: str) -> None:
        with self.assertRaisesRegex(ValueError, words):
            original_tests.read_part(folder)

    def test_a_folder_where_nothing_ran(self):
        self.refused(self.home, "has no facts.tsv")

    def test_a_folder_without_events(self):
        folder = self.part("tests", 0, [finished(0)])
        folder.joinpath("events.json.gz").unlink()
        self.refused(folder, "has no events of Bazel")

    def test_a_line_of_the_events_that_is_not_json_before_the_last(self):
        folder = self.part("tests", 0, [], packed=False, tail='{"id":\n{"id":{}}\n')
        self.refused(folder, "line 1 of the events is not JSON")

    def test_facts_that_do_not_name_the_part_or_the_status(self):
        folder = self.part("tests", 0, [finished(0)])
        for left, words in (("exit_status\t0\n", "does not say the part"), ("part\ttests\n", "does not say the exit status")):
            folder.joinpath("facts.tsv").write_text(left, encoding="utf-8", newline="\n")
            self.refused(folder, words)

    def test_facts_that_are_not_a_name_and_a_value(self):
        folder = self.part("tests", 0, [finished(0)])
        folder.joinpath("facts.tsv").write_text("part tests\n", encoding="utf-8", newline="\n")
        self.refused(folder, "is not NAME<tab>VALUE")

    def test_a_status_that_is_not_a_number(self):
        folder = self.part("tests", 0, [finished(0)])
        folder.joinpath("facts.tsv").write_text("part\ttests\nexit_status\tgood\n", encoding="utf-8", newline="\n")
        self.refused(folder, "not a number")

    def test_a_status_that_the_events_deny(self):
        self.refused(self.part("tests", 0, [finished(3)]), "Bazel ended with 0, and its events say 3")

    def test_a_test_with_two_ends(self):
        self.refused(self.part("tests", 3, [tested("//tests:a", "PASSED"), tested("//tests:a", "FAILED"), finished(3)]),
                     "//tests:a ended twice")


class TheRecord(Folders):
    def made(self) -> dict:
        verdicts = self.part("verdicts", 4, [built("//compiler:verdicts"), finished(4)])
        library = self.part("library", 3, [
            built("//library:a"), tested("//library:a", "PASSED"), tested("//library:b", "TIMEOUT"), finished(3),
        ])
        other = self.part("a-part-of-later", 1, [not_built("//later:a", "no"), finished(1)])
        run = {"databaseId": 7, "conclusion": "success", "jobs": ["left out"]}
        return original_tests.record([verdicts, other, library], run)

    def test_the_parts_come_in_the_order_of_the_script_and_are_added_up(self):
        made = self.made()
        self.assertEqual(["library", "verdicts", "a-part-of-later"], [part["part"] for part in made["parts"]])
        self.assertEqual({
            "parts": 3, "parts_not_whole": [], "targets": 3, "targets_built": 2, "targets_left_out": 0,
            "targets_not_built": 1, "tests": {"PASSED": 1, "TIMEOUT": 1},
        }, made["totals"])
        self.assertEqual(7, made["run"]["databaseId"])
        self.assertNotIn("jobs", made["run"])

    def test_a_part_given_twice_is_refused(self):
        folder = self.part("tests", 0, [finished(0)])
        with self.assertRaisesRegex(ValueError, "more than once"):
            original_tests.record([folder, folder])

    def test_a_record_agrees_with_itself_and_with_other_times(self):
        made = self.made()
        other = copy.deepcopy(made)
        other["parts"][0]["facts"]["seconds"] = "4000"
        self.assertEqual([], original_tests.differences(made, other))

    def test_each_difference_is_named(self):
        made = self.made()
        old = copy.deepcopy(made)
        old["parts"][0]["tests"] = {"PASSED": ["//library:a", "//library:b"]}
        old["parts"][1]["whole"] = False
        old["parts"][2]["not_built"] = {}
        self.assertEqual([
            "library: the test //library:b is 'TIMEOUT', and the record says 'PASSED'",
            "verdicts: whole is True, and the record says False",
            "a-part-of-later: //later:a is not built now, and the record says otherwise",
        ], original_tests.differences(made, old))
        del old["parts"][0]
        self.assertIn("library: the record has no such part", original_tests.differences(made, old))

    def test_the_tables_name_what_did_not_pass(self):
        text = original_tests.markdown(self.made())
        self.assertIn("| library | yes | 1 | 1 | 0 | 1 | 1 | 1.5 | 3 |", text)
        self.assertIn("- TIMEOUT: `//library:b`", text)
        self.assertIn("- not built: `//later:a`: no", text)
        self.assertNotIn("- PASSED", text)

    def test_the_command_writes_the_record_and_compares_it(self):
        folder = self.part("tests", 0, [built("//tests:a"), tested("//tests:a", "PASSED"), finished(0)])
        out, table = self.home / "record.json", self.home / "table.md"
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(0, cli.main(["original-tests", str(folder), "--out", str(out), "--markdown", str(table)]))
            self.assertEqual(0, cli.main(["original-tests", str(folder), "--compare", str(out)]))
            changed = json.loads(out.read_text(encoding="utf-8"))
            changed["parts"][0]["tests"] = {"FAILED": ["//tests:a"]}
            out.write_text(json.dumps(changed), encoding="utf-8")
            self.assertEqual(1, cli.main(["original-tests", str(folder), "--compare", str(out)]))
            self.assertEqual(1, cli.main(["original-tests", str(self.home)]))
        self.assertIn("| tests | yes |", table.read_text(encoding="utf-8"))


class TheScript(unittest.TestCase):
    def test_the_parts_are_those_of_the_script(self):
        script = REPOSITORY.joinpath("guizo", "ci", "original-tests.sh").read_text(encoding="utf-8")
        table = script.split("cat << 'END'\n", 1)[1].split("\nEND\n", 1)[0]
        self.assertEqual(original_tests.PARTS, re.findall(r"^([a-z-]+)\t", table, re.MULTILINE))


if __name__ == "__main__":
    unittest.main()
