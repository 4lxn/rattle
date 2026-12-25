# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from guizo_tools import outside_tests  # noqa: E402


class Twin(unittest.TestCase):
    def test_the_result_of_main_becomes_the_status(self):
        made = outside_tests.twin("#[derive(Drop)]\nstruct A;\n#[derive(Clone, Drop)]\nstruct B;\nfn main() -> u8 { 3 }\n")
        self.assertNotIn("Drop", made)
        self.assertIn("#[derive(Clone)]\nstruct B;", made)
        self.assertIn("fn rattle_main() -> u8 { 3 }", made)
        self.assertIn("std::process::exit(rattle_main() as i32)", made)

    def test_another_main_is_refused(self):
        with self.assertRaises(ValueError):
            outside_tests.twin("fn main() {}")


class Endings(unittest.TestCase):
    def test_a_panic_is_one_ending_in_both(self):
        self.assertEqual(outside_tests.ending(-4), outside_tests.ending(101, b"some output"))

    def test_the_output_counts(self):
        self.assertNotEqual(outside_tests.ending(0, b"1 2"), outside_tests.ending(0, b"2 1"))
        self.assertNotEqual(outside_tests.ending(0), outside_tests.ending(None))
        self.assertEqual(outside_tests.ending(-11)["ended"], "signal 11")

    def test_how_two_differ(self):
        one, other, refused = outside_tests.ending(1), outside_tests.ending(2), {"refused": "error"}
        for compiler, rustc, wanted in ((one, one, None), (one, other, "C≠X"), (refused, one, "C-refuses"),
                                        (one, refused, "X-refuses"), (refused, refused, None)):
            with self.subTest(wanted=wanted):
                self.assertEqual(outside_tests.differences_shown(compiler, rustc), wanted)


class Machine:
    """Stands for the two compilers and for what they make: a source says in its first line how its program ends."""

    def __init__(self):
        self.commands = []

    def __call__(self, command, limit, folder):
        self.commands.append(command)
        if "-o" in command or "--output" in command:
            made = Path(command[command.index("-o" if "-o" in command else "--output") + 1])
            source = Path(command[-1].rpartition("=")[2].split(",")[0])
            says = dict(word.split("=") for word in source.read_text(encoding="utf-8").splitlines()[0].split()[1:])
            wanted = says.get("rustc" if command[0] == "rustc" else "guizo", "0")
            if wanted == "refused":
                return 1, b"", "error: no"
            made.write_text(wanted, encoding="utf-8")
            return 0, b"", ""
        return int(Path(command[0]).read_text(encoding="utf-8")), b"", ""


class Faults(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name) / "home"
        self.items = Path(folder.name) / "items"
        (self.home / "toolchain/steps").mkdir(parents=True)
        (self.home / "toolchain/steps/layout").write_text("BIN=out/bin\nLIBRARY=core,std\nDEPS=std,core\n", encoding="utf-8")
        self.items.mkdir()
        self.machine = Machine()

    def item(self, name, says, expected="C≠X", status="reproduced", dep=False, **more):
        folder = self.items / name
        folder.mkdir()
        about = {"kfb_id": name, "quote": "It | differs", "line": 7, "expected_detection": expected, "status": status, **more}
        (folder / "meta.json").write_text(json.dumps(about), encoding="utf-8")
        if says is not None:
            (folder / "case.rs").write_text(f"// {says}\nfn main() -> u8 {{ 0 }}\n", encoding="utf-8")
        if dep:
            (folder / "dep.rs").write_text("// rustc=0\n", encoding="utf-8")

    def ask(self):
        return outside_tests.faults(self.items, outside_tests.Builds(self.home, self.machine))

    def test_what_is_gone_and_what_is_new(self):
        self.item("A", "guizo=1 rustc=2")
        self.item("B", "guizo=1 rustc=1")
        self.item("C", "guizo=refused rustc=1", expected="C-refuses", status="not-reproduced")
        self.item("D", "guizo=1 rustc=2", expected="R≠C")
        self.item("E", None)
        found = self.ask()
        self.assertEqual((found["items"], found["asked"], found["showed_in_the_base"], found["shows_here"]), (5, 3, 2, 2))
        self.assertEqual((found["gone"], found["new"]), (["B"], ["C"]))

    def test_another_difference_than_the_expected_one_is_not_the_fault(self):
        self.item("A", "guizo=refused rustc=2")
        found = self.ask()["each"][0]
        self.assertEqual((found["found"], found["shows"]), ("C-refuses", False))

    def test_the_second_crate_and_the_edition(self):
        self.item("A", "guizo=1 rustc=refused", expected="X-refuses", dep=True, edition="2021")
        self.assertEqual(self.ask()["gone"], [])
        ours = next(it for it in self.machine.commands if "--unproved" in it)
        self.assertEqual(ours[ours.index("--edition") + 1], "kfb/2021")
        self.assertTrue(ours[-1].endswith("case.rs,dep,std,core"), ours[-1])
        self.assertTrue(any(it.startswith("core=") and it.endswith("core.rti") for it in ours))
        theirs = [it for it in self.machine.commands if it[0] == "rustc"][-1]
        self.assertIn("--extern", theirs)
        self.assertEqual(theirs[theirs.index("--edition") + 1], "2021")

    def test_a_folder_without_items_is_an_error(self):
        with self.assertRaises(ValueError):
            self.ask()


def verdicts(new, proved):
    return {"new": {"verdict": new}, "proved": {"verdict": proved}}


class Kernels(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        (self.folder / "campaign").mkdir()
        (self.folder / "facts.tsv").write_text("case\tkernels\nseed\t1\n", encoding="utf-8")

    def left(self, fixtures, mutants):
        rows = [{"file": file, "kernel": kernel, "verdict": verdict, "expect": expect}
                for file, expect, *both in fixtures for kernel, verdict in zip(("new", "proved"), both, strict=True)]
        (self.folder / "baseline.jsonl").write_text("".join(json.dumps(it) + "\n" for it in rows), encoding="utf-8")
        rows = [{"id": str(place), "area": "core", "res": verdicts(*both)} for place, both in enumerate(mutants)]
        (self.folder / "campaign/runs.jsonl").write_text("".join(json.dumps(it) + "\n" for it in rows), encoding="utf-8")
        made = outside_tests.record([self.folder])
        return made["cases"]["kernels"]["found"], outside_tests.problems(made)

    def test_kernels_that_agree(self):
        on_purpose = "accept/core/UsersNameUnderPrimTwin.core.antt"
        found, wrong = self.left([("a", "accept", "accept", "accept"), (on_purpose, "accept", "reject", "reject")],
                                 [("accept", "accept"), ("reject", "reject"), ("reject", "limit")])
        self.assertEqual(wrong, [])
        self.assertEqual((found["mutants"], found["mutants_accepted"], found["mutants_rejected"]), (3, 1, 1))
        self.assertEqual(found["mutants_undecided"], ["2"])

    def test_kernels_that_do_not(self):
        _, wrong = self.left([("a", "reject", "accept", "reject")], [("accept", "reject")])
        self.assertEqual(wrong, ["the kernels do not agree on the fixture a", "the kernels do not agree on the mutant 0",
                                 "antt-core does not say of a what the fixture says"])

    def test_a_kernel_that_was_not_asked(self):
        with self.assertRaises(ValueError):
            self.left([], [("accept", "accept")])
        with self.assertRaises(ValueError):
            self.left([("a", "accept", "accept", "accept")], [])


class Speed(unittest.TestCase):
    def read(self, text):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            (folder / "facts.tsv").write_text("case\tspeed\n", encoding="utf-8")
            (folder / "times.txt").write_text(text, encoding="utf-8")
            return outside_tests.record([folder])

    LINE = "matmul RESULT label={} lang=x variant=naive n=256 reps=5 threads=1 min_ms={} median_ms=9.0 checksum={}\n"

    def test_the_spread_of_the_processes(self):
        made = self.read("".join(self.LINE.format("guizo", took, 5) for took in (3.0, 1.0, 2.0)) + self.LINE.format("rust", 4.0, 5))
        ours, theirs = made["cases"]["speed"]["found"]["times"]
        self.assertEqual((ours["least_ms"], ours["median_ms"], ours["most_ms"], ours["processes"]), (1.0, 2.0, 3.0, 3))
        self.assertEqual(theirs["with"], "rust")
        self.assertEqual(outside_tests.problems(made), [])
        self.assertIn("| matmul | 256 | naive | 1 | guizo | 3 | 1.00 ms | 2.00 ms | 3.00 ms |", outside_tests.markdown(made))

    def test_two_results_are_a_problem(self):
        made = self.read(self.LINE.format("guizo", 1.0, 5) + self.LINE.format("rust", 1.0, 6))
        self.assertEqual(outside_tests.problems(made), ["matmul with n = 256 gave 2 results"])

    def test_no_time_is_an_error(self):
        for text in ("", "matmul something else\n"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                self.read(text)


class TheRecord(unittest.TestCase):
    def made(self, **shows):
        each = [{"id": name, "shows": shown, "showed_in_the_base": True, "says": "It | differs"} for name, shown in shows.items()]
        found = {"asked": len(each), "showed_in_the_base": len(each), "shows_here": sum(shows.values()), "gone": [], "new": [], "each": each}
        return {"cases": {"faults": {"facts": {"version": "v1"}, "found": found}}}

    def test_a_fault_that_comes_back(self):
        old, new = self.made(A=False, B=True), self.made(A=True, B=False)
        self.assertEqual(outside_tests.back_again(new, old), ["A shows, and the record says that it did not"])
        self.assertEqual(outside_tests.back_again(old, old), [])
        self.assertEqual(outside_tests.back_again({"cases": {}}, old), [])

    def test_a_fault_that_the_base_did_not_show_is_a_problem(self):
        made = self.made(A=True)
        made["cases"]["faults"]["found"]["new"] = ["A"]
        self.assertEqual(outside_tests.problems(made), ["A shows here, and did not in the base"])

    def test_the_table_of_the_faults(self):
        self.assertIn("| A | shows | no | It \\| differs |", outside_tests.markdown(self.made(A=False)))

    def test_a_case_that_is_not_known_or_given_twice(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            (folder / "facts.tsv").write_text("case\tother\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                outside_tests.record([folder])
            (folder / "facts.tsv").write_text("case\tfaults\n", encoding="utf-8")
            (folder / "faults.json").write_text("{}", encoding="utf-8")
            self.assertEqual(outside_tests.record([folder], {"databaseId": 7, "other": 1})["run"]["databaseId"], 7)
            with self.assertRaises(ValueError):
                outside_tests.record([folder, folder])


if __name__ == "__main__":
    unittest.main()
