# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

import contextlib
import copy
import hashlib
import io
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from guizo_tools import bootstrap_record, cli  # noqa: E402

MEASUREMENTS = Path(__file__).resolve().parents[2] / "measurements"
RECORDS = sorted(MEASUREMENTS.glob("bootstrap-run-*.json"))

EARLIER = [
    "2026-12-21T01:16:30Z\tstage1-work\t0\tfresh",
    "2026-12-21T01:16:30Z\tplan\t0\tstarting at stage 1",
    "2026-12-21T01:31:48Z\tstage0\t918\tfinished",
    "2026-12-21T06:05:40Z\tstage1\t16432\tfinished",
    "2026-12-21T06:36:29Z\tstage2\t1849\tinterrupted",
]
OWN = [
    "2026-12-21T06:52:43Z\tstage1-work\t0\tkept",
    "2026-12-21T06:52:43Z\tplan\t0\tstarting at stage 2",
    "2026-12-21T07:06:08Z\tstage0\t805\tfinished",
    "2026-12-21T07:43:26Z\tstage2\t2238\tfinished",
    "2026-12-21T07:51:26Z\tstage3\t480\tfinished",
    "2026-12-21T07:55:40Z\tstage4\t254\tfinished",
    "2026-12-21T07:58:20Z\tstage5\t160\tfinished",
    "2026-12-21T07:58:21Z\tfinish\t3938\tstages 4 and 5 are equal",
]
COMPILER = b"\x7fELF stand-in for the compiler\n" * 512
COMPILER_SHA = hashlib.sha256(COMPILER).hexdigest()
ARTIFACT_SHA = "9edb6b87b4586c4410fb8cd1ee29a95fadb64d212dc9a4bb5319f1cafe395a7d"


def full_timings(record: dict) -> list[str]:
    return record.get("timings_tsv_of_the_earlier_run", []) + record["timings_tsv"]


def log(timings: list[str] = OWN) -> str:
    steps = {
        "Set up job": ["Current runner version: '2.338.2'", "##[group]Runner Image", "Image: ubuntu-24.04",
                       "Version: 20261129.29.1", "##[endgroup]"],
        "Machine and room": [
            "| Kernel | Linux 7.0.0-1020-azure |", "| System | Ubuntu 24.04.5 LTS |",
            "| Processor | AMD EPYC 9V74 80-Core Processor |", "| Logical processors | 4 |", "| AVX2 | yes |",
            "| Memory | 15.6 GiB |", "| Swap | 3.0 GiB |", "| Free disk here | 84G |",
            "               total        used        free      shared  buff/cache   available",
            "Mem:              15           0          12           0           2          14",
            "Swap:             26           0          26",
            "Filesystem      Size  Used Avail Use% Mounted on", "/dev/root       145G   58G   87G  40% /"],
        "Toolchain": ["  nightly-2026-08-15-x86_64-unknown-linux-gnu installed - "
                      "rustc 1.99.0-nightly (d453bdd8f 2026-08-14)"],
        "Inputs are numbers": ["  BUDGET_MINUTES: 320", "  CONTINUE_RUNS: 0"],
        "Restore the state of an earlier run": ["Cache restored from key: bootstrap-26714e60-50706143396"],
        "Bootstrap": [*timings, f"{COMPILER_SHA}  build/rattle"],
        "Save the state": ["Sent 1807856420 of 1807856420 (100.0%), 120.3 MBs/sec",
                           "Cache saved with key: bootstrap-26714e60-50745791588"],
        "Run actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02": [
            "With the provided path, there will be 10 files uploaded",
            f"SHA256 digest of uploaded artifact zip is {ARTIFACT_SHA}",
            "Finalizing artifact upload",
            "Artifact bootstrap-record-50745791588 has been successfully uploaded! Final size is 46753646 bytes. "
            "Artifact ID is 17417119817"],
    }
    return "".join(f"bootstrap\t{step}\t2026-12-21T06:52:40.1234567Z {line}\n"
                   for step, lines in steps.items() for line in lines)


def checksums(**changed: str) -> str:
    entries = {"rattle": COMPILER_SHA, "cargo/release/antt": "1" * 64, "stage1/bootstrap": "2" * 64,
               "stage2/rattle": "3" * 64, "stage3/rattle": "4" * 64, "stage4/rattle": COMPILER_SHA,
               "stage5/rattle": COMPILER_SHA}
    entries.update(changed)
    return "".join(f"{digest}  {path}\n" for path, digest in entries.items())


def artifact(folder: Path, timings: list[str] = EARLIER + OWN, with_compiler: bool = True) -> Path:
    record = folder / "guizo-bootstrap"
    record.mkdir(parents=True)
    (record / "status.json").write_text(
        json.dumps({"schema": 1, "state": "complete", "next": "none", "sources": "26714e60"}), encoding="utf-8")
    (record / "timings.tsv").write_text("".join(line + "\n" for line in timings), encoding="utf-8")
    (record / "files.sha256").write_text(checksums(), encoding="utf-8", newline="\n")
    if with_compiler:
        (record / "rattle.sha256").write_text(f"{COMPILER_SHA}  build/rattle\n", encoding="utf-8")
        (folder / "rattle").write_bytes(COMPILER)
    return folder


RUN = {
    "url": "https://github.com/owner/repo/actions/runs/50745791588", "event": "workflow_dispatch", "attempt": 1,
    "headBranch": "main", "headSha": "a" * 40, "createdAt": "2026-12-21T06:52:00Z", "conclusion": "success",
    "jobs": [{"url": "https://github.com/owner/repo/actions/runs/50745791588/job/1",
              "startedAt": "2026-12-21T06:52:04Z", "completedAt": "2026-12-21T08:03:13Z", "conclusion": "success",
              "steps": [{"name": "Bootstrap", "conclusion": "success"}]}],
}


class RecordsInTheRepository(unittest.TestCase):
    """The parsers, run on the records already written by hand."""

    def test_there_are_records(self):
        self.assertGreaterEqual(len(RECORDS), 4)

    def test_the_lines_of_each_run_are_split_as_the_record_splits_them(self):
        for path in RECORDS:
            record = json.loads(path.read_text(encoding="utf-8"))
            with self.subTest(record=path.name):
                earlier, own = bootstrap_record.split_timings(full_timings(record))
                self.assertEqual(earlier, record.get("timings_tsv_of_the_earlier_run", []))
                self.assertEqual(own, record["timings_tsv"])

    def test_the_seconds_of_each_stage_are_those_of_the_record(self):
        for path in RECORDS:
            record = json.loads(path.read_text(encoding="utf-8"))
            with self.subTest(record=path.name):
                resumed = bool(record.get("timings_tsv_of_the_earlier_run"))
                seconds = bootstrap_record.stage_seconds(record["timings_tsv"], resumed)
                self.assertTrue(seconds)
                written = {key: value for key, value in record["seconds"].items()
                           if re.fullmatch(r"stage\d|all_stages(_of_this_run)?", key)}
                self.assertEqual(seconds, written)

    def test_a_resumed_run_opens_its_file_with_the_whole_file_of_the_run_it_went_on_from(self):
        resumed = 0
        for path in RECORDS:
            record = json.loads(path.read_text(encoding="utf-8"))
            earlier_record = record.get("started_from", {}).get("earlier_record")
            if not earlier_record:
                continue
            resumed += 1
            earlier = json.loads((MEASUREMENTS.parents[1] / earlier_record).read_text(encoding="utf-8"))
            with self.subTest(record=path.name):
                self.assertEqual(record["timings_tsv_of_the_earlier_run"], full_timings(earlier))
        self.assertGreaterEqual(resumed, 2)


class Draft(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: shutil.rmtree(self.folder, ignore_errors=True))

    def test_every_measured_field_is_read(self):
        new = bootstrap_record.draft(log(), artifact(self.folder / "a"), RUN)
        self.assertEqual(new["not_measured"], [])
        self.assertEqual(new["inputs"], {"budget_minutes": 320, "continue_runs": 0})
        self.assertEqual(new["machine"]["processor"], "AMD EPYC 9V74 80-Core Processor")
        self.assertEqual(new["machine"]["logical_processors"], 4)
        self.assertIs(new["machine"]["avx2"], True)
        self.assertEqual(new["machine"]["runner_image"], "ubuntu-24.04, version 20261129.29.1")
        self.assertEqual(new["machine"]["after_preparation"]["df_h"],
                         "/dev/root 145G size, 58G used, 87G available, 40% used, mounted on /")
        self.assertEqual(new["toolchain"], {"channel": "nightly-2026-08-15",
                                            "rustc": "rustc 1.99.0-nightly (d453bdd8f 2026-08-14)"})
        self.assertEqual(new["timings_tsv_of_the_earlier_run"], EARLIER)
        self.assertEqual(new["timings_tsv"], OWN)
        self.assertTrue(new["timings_in_the_log_equal_the_lines_of_this_run"])
        self.assertEqual(new["seconds"], {"stage0": 805, "stage2": 2238, "stage3": 480, "stage4": 254,
                                          "stage5": 160, "all_stages_of_this_run": 3938,
                                          "waiting_for_a_machine": 4, "job": 4269})
        self.assertEqual(new["compiler"]["sha256"], COMPILER_SHA)
        self.assertEqual(new["compiler"]["bytes"], len(COMPILER))
        self.assertTrue(new["compiler"]["the_three_agree"])
        self.assertEqual(new["files_sha256"]["lines"], 7)
        self.assertEqual(new["files_sha256"]["lines_by_folder"],
                         {"(top)": 1, "cargo": 1, "stage1": 1, "stage2": 1, "stage3": 1, "stage4": 1, "stage5": 1})
        self.assertEqual(new["state_saved"], {"cache_key": "bootstrap-26714e60-50745791588", "bytes": 1807856420})
        self.assertEqual(new["artifact"], {"name": "bootstrap-record-50745791588", "id": 17417119817,
                                           "files": 10, "bytes": 46753646, "sha256": ARTIFACT_SHA})
        self.assertEqual(new["restore_step"], ["Cache restored from key: bootstrap-26714e60-50706143396"])

    def test_a_run_from_nothing_counts_all_its_stages(self):
        first = [line.replace("kept", "fresh") for line in OWN]
        new = bootstrap_record.draft(log(first), artifact(self.folder / "a", timings=first), RUN)
        self.assertEqual(new["timings_tsv_of_the_earlier_run"], [])
        self.assertIn("all_stages", new["seconds"])
        self.assertNotIn("all_stages_of_this_run", new["seconds"])

    def test_what_the_inputs_did_not_hold_is_listed(self):
        new = bootstrap_record.draft(log(), artifact(self.folder / "a", with_compiler=False), None)
        self.assertIsNone(new["compiler"])
        self.assertNotIn("run", new)
        joined = "\n".join(new["not_measured"])
        self.assertIn("no compiler", joined)
        self.assertIn("no JSON of the run", joined)

    def test_a_log_that_printed_other_timings_is_listed(self):
        new = bootstrap_record.draft(log(OWN[:-1]), artifact(self.folder / "a"), RUN)
        self.assertFalse(new["timings_in_the_log_equal_the_lines_of_this_run"])
        self.assertTrue(any("printed" in item for item in new["not_measured"]))

    def test_a_list_that_disagrees_with_the_compiler_is_listed(self):
        folder = artifact(self.folder / "a")
        (folder / "guizo-bootstrap" / "files.sha256").write_text(checksums(rattle="f" * 64), encoding="utf-8")
        new = bootstrap_record.draft(log(), folder, RUN)
        self.assertTrue(any("another SHA-256" in item for item in new["not_measured"]))


class Differences(unittest.TestCase):
    def setUp(self):
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: shutil.rmtree(folder, ignore_errors=True))
        self.new = bootstrap_record.draft(log(), artifact(folder / "a"), RUN)

    def test_a_record_with_the_same_fields_agrees(self):
        record = copy.deepcopy(self.new)
        record["what"] = "prose that the draft does not write"
        self.assertEqual(bootstrap_record.differences(self.new, record), [])

    def test_each_changed_field_is_named(self):
        for path in bootstrap_record.MEASURED_FIELDS:
            record = copy.deepcopy(self.new)
            holder = record
            for key in path[:-1]:
                holder = holder[key]
            holder[path[-1]] = "changed"
            with self.subTest(field=".".join(path)):
                found = bootstrap_record.differences(self.new, record)
                self.assertEqual(len(found), 1, found)
                self.assertTrue(found[0].startswith(".".join(path) + ":"))

    def test_a_missing_second_and_a_missing_earlier_line_are_named(self):
        record = copy.deepcopy(self.new)
        del record["seconds"]["stage2"]
        record["timings_tsv_of_the_earlier_run"] = EARLIER[:-1]
        found = bootstrap_record.differences(self.new, record)
        self.assertEqual(len(found), 2, found)
        self.assertTrue(any(item.startswith("seconds.stage2:") and "absent" in item for item in found))
        self.assertTrue(any(item.startswith("timings_tsv_of_the_earlier_run:") for item in found))


class Refusals(unittest.TestCase):
    def test_a_file_of_timings_with_a_line_that_is_not_one_is_refused(self):
        with self.assertRaisesRegex(ValueError, "not timings"):
            bootstrap_record.split_timings([*OWN, "stage9 finished"])

    def test_a_file_of_timings_where_no_run_opens_is_refused(self):
        with self.assertRaisesRegex(ValueError, "stage1-work"):
            bootstrap_record.split_timings(OWN[1:])

    def test_a_stage_that_finished_twice_in_one_run_is_refused(self):
        with self.assertRaisesRegex(ValueError, "twice"):
            bootstrap_record.stage_seconds([*OWN, OWN[3]], resumed=True)

    def test_a_malformed_or_repeated_line_of_checksums_is_refused(self):
        with self.assertRaisesRegex(ValueError, "line 2"):
            bootstrap_record.read_checksums(f"{'a' * 64}  rattle\n{'b' * 63}  stage1/bootstrap\n")
        with self.assertRaisesRegex(ValueError, "repeats"):
            bootstrap_record.read_checksums(f"{'a' * 64}  rattle\n{'b' * 64}  rattle\n")

    def test_two_lists_are_compared_path_by_path(self):
        one = bootstrap_record.read_checksums(checksums())
        self.assertTrue(bootstrap_record.compare_checksums(one, dict(one))["equal"])
        changed_only = bootstrap_record.compare_checksums(one, dict(one, **{"stage4/rattle": "9" * 64}))
        self.assertFalse(changed_only["equal"])
        self.assertEqual(changed_only["paths_with_another_checksum"], 1)
        other = dict(one, **{"stage3/rattle": "9" * 64, "stage5/extra": "8" * 64})
        found = bootstrap_record.compare_checksums(one, other)
        self.assertFalse(found["equal"])
        self.assertEqual((found["paths_in_each_list"], found["paths_in_one_list_only"],
                          found["paths_with_another_checksum"]), (7, 1, 1))
        self.assertEqual(found["first_paths_that_differ"], ["stage5/extra", "stage3/rattle"])


class CommandLine(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: shutil.rmtree(self.folder, ignore_errors=True))
        (self.folder / "run.log").write_text(log(), encoding="utf-8")
        (self.folder / "run.json").write_text(json.dumps(RUN), encoding="utf-8")
        artifact(self.folder / "a")

    def run_cli(self, *extra: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(["bootstrap-record", "--log", str(self.folder / "run.log"),
                             "--artifact", str(self.folder / "a"), "--run-json", str(self.folder / "run.json"),
                             *extra])
        return code, out.getvalue(), err.getvalue()

    def test_the_draft_is_written_and_agrees_with_itself(self):
        code, _, _ = self.run_cli("--out", str(self.folder / "draft.json"))
        self.assertEqual(code, 0)
        code, out, err = self.run_cli("--compare", str(self.folder / "draft.json"), "--out",
                                      str(self.folder / "again.json"))
        self.assertEqual(code, 0, err)
        self.assertIn("ok", out)

    def test_a_record_that_disagrees_fails_and_names_the_field(self):
        self.run_cli("--out", str(self.folder / "draft.json"))
        record = json.loads((self.folder / "draft.json").read_text(encoding="utf-8"))
        record["compiler"]["sha256"] = "0" * 64
        (self.folder / "record.json").write_text(json.dumps(record), encoding="utf-8")
        code, _, err = self.run_cli("--compare", str(self.folder / "record.json"), "--out",
                                    str(self.folder / "again.json"))
        self.assertEqual(code, 1)
        self.assertIn("compiler.sha256", err)

    def test_another_list_is_compared(self):
        other = self.folder / "other.sha256"
        other.write_text(checksums(**{"stage2/rattle": "7" * 64}), encoding="utf-8")
        code, _, _ = self.run_cli("--other-list", str(other), "--out", str(self.folder / "draft.json"))
        self.assertEqual(code, 0)
        found = json.loads((self.folder / "draft.json").read_text(encoding="utf-8"))["compared_with_another_list"]
        self.assertEqual(found["first_paths_that_differ"], ["stage2/rattle"])

    def test_a_broken_artifact_fails_with_the_reason(self):
        (self.folder / "a" / "guizo-bootstrap" / "timings.tsv").write_text("not a timing\n", encoding="utf-8")
        code, _, err = self.run_cli("--out", str(self.folder / "draft.json"))
        self.assertEqual(code, 1)
        self.assertIn("not timings", err)


if __name__ == "__main__":
    unittest.main()
