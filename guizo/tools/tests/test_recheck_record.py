# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

import contextlib
import copy
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from guizo_tools import cli, recheck_record  # noqa: E402

MEASUREMENTS = Path(__file__).resolve().parents[2] / "measurements"
RECORDS = sorted(MEASUREMENTS.glob("antt-recheck-run-*.json"))

JOB = "recheck (arm64)"
OTHER_JOB = "recheck (x86-64)"
COMMIT = "c" * 40
TREE = "6" * 40
KEY = f"antt-Linux-ARM64-{TREE}-{'0' * 64}"
MISS = recheck_record.CACHE_MISS + KEY
HIT = recheck_record.CACHE_HIT + KEY
CONTROL = 'antt-core: "/tmp/tmp.dS4uHyD0HC/broken": Parse: no data type `std.Nat.ℕ` is installed'
METRICS = {
    "schema": 1, "what": "antt release build", "command": "cargo build --release -p antt -p antt-core",
    "commit": COMMIT, "antt_tree": TREE, "toolchain": "rustc 1.99.0-nightly (d453bdd8f 2026-08-14)",
    "seconds": 603, "peak_rss_kib_of_largest_process": 9655600, "logical_processors": 4,
    "memory_kib": 16324084, "antt_bytes": 50444176, "antt_core_bytes": 6051256, "antt_sha256": "5" * 64,
}


def table(processor: str) -> list[str]:
    return ["### Machine", "", "| Fact | Value |", "|---|---|", "| Kernel | Linux 7.0.0-1020-azure |",
            "| System | Ubuntu 24.04.5 LTS |", "| Architecture | aarch64 |", f"| Processor | {processor} |",
            "| Logical processors | 4 |", "| AVX2 | not an x86-64 machine |", "| Memory | 15.6 GiB |", ""]


def log(job: str = JOB, cache: str | None = MISS, built: bool = True, machine: bool = True) -> str:
    """The log of a run as gh run view --log prints it: another job first, then the job."""
    jobs = [(OTHER_JOB, [("Machine", table("Other"))]),
            (job, [("Set up job", ["Current runner version: '2.338.2'"]),
                   ("Machine", table("Neoverse-V3") if machine else ["no table here"]),
                   ("Look for a binary of the same sources", [cache] if cache else []),
                   ("Build", json.dumps(METRICS, indent=2).splitlines() if built else []),
                   ("Check the library, then check it again with the proved kernel", ["passed"])])]
    lines = []
    for name, steps in jobs:
        for step, texts in steps:
            for at, text in enumerate(texts):
                mark = "\ufeff" if at == 0 else ""
                lines.append(f"{name}\t{step}\t{mark}2026-12-21T15:38:{len(lines) % 60:02d}.1234567Z {text}")
    return "\n".join(lines) + "\n"


def artifact(folder: Path, recheck_row: bool = True) -> Path:
    folder.mkdir(parents=True)
    rows = ["### AnTT's library checked again by the proved kernel", "", "| Fact | Value |", "|---|---|",
            f"| Commit | `{COMMIT}` |", f"| Tree of `antt` | `{TREE}` |",
            "| `antt check lib` into an empty cache | status 0, 1 s |",
            "| Files in the cache | 167, 9268147 bytes |"]
    if recheck_row:
        rows.append("| `antt-core -j 4 --show std.Nat.add_comm` | status 0, last line `passed`, 0 s |")
    rows.append(f"| Control: the same without the 3 file(s) that hold `add_comm` | status 1, last line `{CONTROL}` |")
    (folder / "summary.md").write_text("\n".join(rows) + "\n", encoding="utf-8")
    (folder / "check.log").write_text(
        "lib/src/Nat.antt: 14 declaration(s) admitted, 0 rejected, 0 with holes\n"
        "lib/antt-project.json: 1 library checked together: 85 module(s), 2178 declaration(s) admitted, 0 not, "
        "in 0.86 s\n", encoding="utf-8")
    (folder / "recheck.log").write_text(
        '"/tmp/tmp.dS4uHyD0HC/cache": 85 modules checked; not checked: 0 files with statements alone\n'
        "checked: 6343 items\n"
        "-- it rests on 9 other items; items that took an answer from native code: 0; axioms: none\n"
        "passed\n", encoding="utf-8")
    (folder / "control.log").write_text(CONTROL + "\n", encoding="utf-8")
    (folder / "control-removed.txt").write_text("judged\nstd.Nat.oantt\nrecords/std.Nat.decls.oantt\n", encoding="utf-8")
    return folder


def run(event: str = "pull_request", jobs: tuple[str, ...] = (JOB,)) -> dict:
    return {"databaseId": 1001, "url": "https://github.com/owner/repo/actions/runs/1001", "headSha": "a" * 40,
            "headBranch": "topic", "event": event, "createdAt": "2026-12-21T15:38:03Z", "conclusion": "success",
            "workflowName": "antt-recheck",
            "jobs": [{"databaseId": 2000 + at, "name": name,
                      "steps": [{"name": "Build", "conclusion": "success",
                                 "startedAt": "2026-12-21T15:38:20Z", "completedAt": "2026-12-21T15:48:30Z"}]}
                     for at, name in enumerate(jobs)]}


class WithAnArtifact(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: shutil.rmtree(self.folder, ignore_errors=True))
        self.artifact = artifact(self.folder / "a")


class LinesOfAJob(unittest.TestCase):
    def test_the_job_the_step_the_mark_and_the_stamp_are_taken_off(self):
        lines = recheck_record.lines_of_job(log(), JOB)
        self.assertEqual(lines[0], "Current runner version: '2.338.2'")
        self.assertIn("### Machine", lines)
        self.assertFalse([line for line in lines if "\ufeff" in line or line.startswith("2026-")])

    def test_only_the_named_job_counts(self):
        self.assertNotIn("| Processor | Other |", recheck_record.lines_of_job(log(), JOB))
        self.assertIn("| Processor | Other |", recheck_record.lines_of_job(log(), None))


class Draft(WithAnArtifact):
    def test_every_measured_field_is_read(self):
        new = recheck_record.draft(log(), self.artifact, run(), JOB, "arm64")
        self.assertEqual(new["run"]["databaseId"], 1001)
        self.assertNotIn("jobs", new["run"])
        self.assertEqual((new["commit"], new["antt_tree"]), (COMMIT, TREE))
        self.assertEqual(new["binaries"], recheck_record.BUILT_AFTER_MISS)
        self.assertEqual(new["build"], {"step": "Build", "seconds_measured": 610, "metrics": METRICS})
        self.assertEqual(new["check"], {
            "command": "antt check lib", "exit_status": 0, "modules": 85, "declarations_admitted": 2178,
            "declarations_not_admitted": 0, "seconds_reported": 0.86, "seconds_measured": 1})
        self.assertEqual(new["cache"], {"files": 167, "bytes": 9268147})
        self.assertEqual(new["recheck"], {
            "command": "antt-core -j 4 --show std.Nat.add_comm CACHE", "exit_status": 0, "last_line": "passed",
            "modules_checked": 85, "items_checked": 6343, "shown": "std.Nat.add_comm", "shown_rests_on_items": 9,
            "native_answers": 0, "axioms": "none", "seconds_measured": 0})
        self.assertEqual(new["control"]["exit_status"], 1)
        self.assertEqual(new["control"]["removed_files"], ["judged", "std.Nat.oantt", "records/std.Nat.decls.oantt"])
        self.assertEqual((new["lane"], new["job"]), ("arm64", {"databaseId": 2000, "name": JOB}))
        self.assertEqual((new["machine"]["Processor"], new["machine"]["Architecture"]), ("Neoverse-V3", "aarch64"))

    def test_where_the_binaries_came_from(self):
        cases = [(MISS, True, "pull_request", recheck_record.BUILT_AFTER_MISS),
                 (MISS, True, "workflow_dispatch", recheck_record.BUILT_AFTER_MISS),
                 (None, True, "workflow_dispatch", recheck_record.BUILT_CLEAN),
                 (None, True, "schedule", recheck_record.BUILT_ON_SCHEDULE),
                 (HIT, False, "pull_request", recheck_record.CACHED)]
        for cache, built, event, said in cases:
            with self.subTest(cache=cache and cache[:20], event=event):
                new = recheck_record.draft(log(cache=cache, built=built), self.artifact, run(event), JOB)
                self.assertEqual(new["binaries"], said)
                self.assertEqual("build" in new, built)

    def test_the_temporary_folder_is_not_kept(self):
        said = recheck_record.draft(log(), self.artifact, run(), JOB)["control"]["said"]
        self.assertIn('"TMP/broken"', said)
        self.assertNotIn("/tmp/", said)

    def test_a_run_with_two_jobs_needs_the_name_of_one(self):
        both = run(jobs=(OTHER_JOB, JOB))
        with self.assertRaisesRegex(ValueError, "name one with --job"):
            recheck_record.draft(log(), self.artifact, both)
        self.assertEqual(recheck_record.draft(log(), self.artifact, both, JOB)["job"]["databaseId"], 2001)


class Refusals(WithAnArtifact):
    def refused(self, text: str, said: str, event: str = "pull_request") -> None:
        with self.assertRaisesRegex(ValueError, said):
            recheck_record.draft(text, self.artifact, run(event), JOB)

    def test_a_build_and_a_binary_from_the_cache_are_refused(self):
        self.refused(log(cache=HIT), "also a binary restored")

    def test_neither_a_build_nor_a_binary_from_the_cache_is_refused(self):
        self.refused(log(cache=None, built=False), "neither a build nor")

    def test_a_build_without_a_look_into_the_cache_is_refused_where_the_workflow_looks(self):
        self.refused(log(cache=None), "no look into the cache")

    def test_a_log_without_the_table_of_the_machine_is_refused(self):
        self.refused(log(machine=False), "no table of the machine")

    def test_metrics_that_do_not_end_are_refused(self):
        cut = "".join(line for line in log().splitlines(keepends=True) if not line.rstrip("\n").endswith("Z }"))
        self.refused(cut, "do not end")

    def test_a_log_without_the_job_is_refused(self):
        self.refused(log(job="another"), "no line of the job")

    def test_a_summary_without_the_recheck_is_refused(self):
        shutil.rmtree(self.artifact)
        artifact(self.artifact, recheck_row=False)
        self.refused(log(), "lacks the row")


class Differences(WithAnArtifact):
    def setUp(self):
        super().setUp()
        self.new = recheck_record.draft(log(), self.artifact, run(), JOB, "arm64")

    def test_a_record_with_the_same_fields_agrees(self):
        self.assertEqual(recheck_record.differences(self.new, copy.deepcopy(self.new)), [])

    def test_each_changed_field_is_named(self):
        for path in [("binaries",), ("recheck", "items_checked"), ("machine", "Processor"),
                     ("build", "metrics", "antt_sha256"), ("control", "exit_status"), ("job", "databaseId")]:
            with self.subTest(field=".".join(path)):
                record = copy.deepcopy(self.new)
                holder = record
                for key in path[:-1]:
                    holder = holder[key]
                holder[path[-1]] = "something else"
                found = recheck_record.differences(self.new, record)
                self.assertEqual(len(found), 1, found)
                self.assertTrue(found[0].startswith(".".join(path) + ":"), found)

    def test_what_the_draft_did_not_measure_is_not_compared(self):
        record = copy.deepcopy(self.new)
        record["what"] = "written by hand"
        record["build"]["seconds_measured"] = 999
        self.new["build"]["seconds_measured"] = None
        self.assertEqual(recheck_record.differences(self.new, record), [])

    def test_a_record_without_a_build_disagrees_with_a_draft_that_built(self):
        record = copy.deepcopy(self.new)
        del record["build"]
        found = recheck_record.differences(self.new, record)
        self.assertTrue([line for line in found if line.startswith("build: the draft and the record")], found)


class RecordsInTheRepository(unittest.TestCase):
    """The records already written, held to what the workflow can have done."""

    def test_there_are_records(self):
        self.assertGreaterEqual(len(RECORDS), 3)

    def test_where_the_binaries_came_from_agrees_with_the_run(self):
        events = {recheck_record.BUILT_CLEAN: {"workflow_dispatch"},
                  recheck_record.BUILT_ON_SCHEDULE: {"schedule"},
                  recheck_record.BUILT_AFTER_MISS: {"pull_request", "workflow_dispatch"},
                  recheck_record.CACHED: {"pull_request", "workflow_dispatch"}}
        for path in RECORDS:
            record = json.loads(path.read_text(encoding="utf-8"))
            with self.subTest(record=path.name):
                self.assertIn(record["binaries"], events)
                self.assertIn(record["run"]["event"], events[record["binaries"]])
                self.assertEqual("build" in record, record["binaries"] != recheck_record.CACHED)

    def test_the_build_names_the_commit_and_the_tree_of_the_record(self):
        for path in RECORDS:
            record = json.loads(path.read_text(encoding="utf-8"))
            with self.subTest(record=path.name):
                if "build" in record:
                    metrics = record["build"]["metrics"]
                    self.assertEqual((metrics["commit"], metrics["antt_tree"]), (record["commit"], record["antt_tree"]))

    def test_the_recheck_passed_and_the_control_failed(self):
        for path in RECORDS:
            record = json.loads(path.read_text(encoding="utf-8"))
            with self.subTest(record=path.name):
                self.assertEqual((record["check"]["exit_status"], record["check"]["declarations_not_admitted"]), (0, 0))
                self.assertEqual((record["recheck"]["exit_status"], record["recheck"]["last_line"]), (0, "passed"))
                self.assertNotEqual(record["control"]["exit_status"], 0)


class CommandLine(WithAnArtifact):
    def setUp(self):
        super().setUp()
        (self.folder / "run.log").write_text(log(), encoding="utf-8")
        (self.folder / "run.json").write_text(json.dumps(run(jobs=(OTHER_JOB, JOB))), encoding="utf-8")

    def run_cli(self, *extra: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(["recheck-record", "--log", str(self.folder / "run.log"), "--artifact", str(self.artifact),
                             "--run-json", str(self.folder / "run.json"), "--job", JOB, "--lane", "arm64", *extra])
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
        record["machine"]["Processor"] = ""
        (self.folder / "record.json").write_text(json.dumps(record), encoding="utf-8")
        code, _, err = self.run_cli("--compare", str(self.folder / "record.json"), "--out",
                                    str(self.folder / "again.json"))
        self.assertEqual(code, 1)
        self.assertIn("machine.Processor", err)

    def test_a_broken_artifact_fails_with_the_reason(self):
        (self.artifact / "recheck.log").unlink()
        code, _, err = self.run_cli("--out", str(self.folder / "draft.json"))
        self.assertEqual(code, 1)
        self.assertIn("recheck.log", err)


if __name__ == "__main__":
    unittest.main()
