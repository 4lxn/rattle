# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Tests of the comparison between two programs in Guizo and the Rust crate sysinfo.

No compiler runs here, nothing is put over /proc, and none of the three programs is needed. Small Python programs
take their places: they read the texts from a folder, and answer right or with one mistake.
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))

from guizo_tools import same_facts  # noqa: E402

MEMINFO = b"""MemTotal:       16373792 kB
MemFree:         1234567 kB
MemAvailable:   15000001 kB
Buffers:           98304 kB
Cached:          2000000 kB
SwapCached:            7 kB
SwapTotal:       4194300 kB
SwapFree:        4194044 kB
Shmem:             40000 kB
SReclaimable:     300000 kB
"""
STAT = b"""cpu  100 20 30 4000 50 6 7 8 9 10
cpu0 60 10 10 2000 20 3 3 4 5 5
cpu1 40 10 20 2000 30 3 4 4 4 5
intr 12345 0 1
btime 1700000000
"""
OWN = {"meminfo": MEMINFO, "stat": STAT, "uptime": b"12345.67 54321.00\n", "loadavg": b"0.52 1.05 12.34 1/389 12345\n"}
SAID = {
    "memory_total_kb": 16373792, "memory_free_kb": 1234567, "memory_available_kb": 15000001, "swap_total_kb": 4194300,
    "swap_free_kb": 4194044, "processors": 2, "busy_ticks": 163, "all_ticks": 4221, "started_at": 1700000000,
    "uptime_seconds": 12345, "load_1_hundredths": 52, "load_5_hundredths": 105, "load_15_hundredths": 1234,
    "processes": 3,
}
SYSINFO = {**SAID, "busy_ticks": None, "all_ticks": None}
SAYS = "import sys; sys.stdout.buffer.write({line!r}); sys.exit({status})"
# The use between two readings, in the way of Guizo's program and in the way of sysinfo. `extra` is a mistake.
USAGE = """
import sys
from fractions import Fraction
sys.path.insert(0, {tools!r})
from guizo_tools.same_facts import ticks
def use(before, after):
    (busy, whole), (busy_then, whole_then) = ticks(after), ticks(before)
    return Fraction(10000 * (busy - busy_then), whole - whole_then) if whole > whole_then else Fraction(0)
if sys.argv[1:] == []:
    texts = sys.stdin.buffer.read().split(b"\\0")[:-1]
    for before, after in zip(texts, texts[1:]):
        print(min(int(use(before, after)), 10000) + {extra})
else:
    for before, after in zip(sys.argv[2::2], sys.argv[3::2]):
        before, after = (open(name, "rb").read() for name in (before, after))
        stolen = int(after.split()[8]) - int(before.split()[8])
        whole = ticks(after)[1] - ticks(before)[1]
        print(float(use(before, after) + (Fraction(10000 * stolen, whole) if whole > 0 else 0)) + {drift})
"""


def line(members: dict[str, int | None]) -> str:
    return json.dumps(members, separators=(",", ":")) + "\n"


def says(members: dict[str, int | None], status: int = 0) -> list[str]:
    """A program that writes this line, whatever it is asked."""
    return [sys.executable, "-c", SAYS.format(line=line(members).encode(), status=status)]


class Lines(unittest.TestCase):
    def test_a_whole_line_is_read(self) -> None:
        self.assertEqual(same_facts.facts(line(SAID).encode()), SAID)
        self.assertEqual(same_facts.facts(line(SYSINFO).encode()), SYSINFO)

    def test_the_members_are_the_ones_of_the_program(self) -> None:
        self.assertEqual(tuple(SAID), same_facts.MEMBERS)

    def test_any_other_line_is_refused(self) -> None:
        fewer = {name: value for name, value in SAID.items() if name != "processes"}
        for said in (line(fewer), line({**fewer, "tasks": 1}), line(dict(reversed(SAID.items()))), line(SAID).strip(),
                     line(SAID) * 2, line({**SAID, "processes": True}), "", "7\n", "[1]\n", "{}\n",
                     line(SAID).replace("163", "163.0"), line(SAID).replace("}", ",\"processes\":3}")):
            with self.subTest(said), self.assertRaises(same_facts.Broken):
                same_facts.facts(said.encode())


class Differences(unittest.TestCase):
    def test_the_same_facts_have_none(self) -> None:
        self.assertEqual(same_facts.differences(SAID, SYSINFO, {}), [])

    def test_each_member_is_compared(self) -> None:
        for name in same_facts.MEMBERS:
            with self.subTest(name):
                other = {**SYSINFO, name: 5}
                self.assertEqual(len(same_facts.differences(SAID, other, {})), 1)

    def test_a_known_difference_has_to_be_there(self) -> None:
        apart = {"swap_free_kb": (None, 0)}
        guizo, sysinfo = {**SAID, "swap_free_kb": None}, {**SYSINFO, "swap_free_kb": 0}
        self.assertEqual(same_facts.differences(guizo, sysinfo, apart), [])
        self.assertIn("known to be (None, 0)", "\n".join(same_facts.differences(SAID, SYSINFO, apart)))

    def test_what_moves_may_move_so_much(self) -> None:
        moves = {"processes": 2}
        self.assertEqual(same_facts.differences(SAID, {**SYSINFO, "processes": 5}, {}, moves), [])
        self.assertEqual(len(same_facts.differences(SAID, {**SYSINFO, "processes": 6}, {}, moves)), 1)
        self.assertEqual(len(same_facts.differences(SAID, {**SYSINFO, "processes": None}, {}, moves)), 1)
        self.assertEqual(len(same_facts.differences(SAID, {**SYSINFO, "started_at": 1700000001}, {}, moves)), 1)

    def test_what_may_move_is_in_the_line(self) -> None:
        self.assertLessEqual(set(same_facts.MOVES), set(same_facts.MEMBERS))


class Texts(unittest.TestCase):
    def test_the_ticks_have_the_guests_once(self) -> None:
        self.assertEqual(same_facts.ticks(STAT), (163, 4221))

    def test_a_member_gets_another_number_or_goes(self) -> None:
        changed = same_facts.with_member(MEMINFO, "MemFree", 7)
        self.assertIn(b"\nMemFree:               7 kB\n", changed)
        self.assertEqual(changed.count(b"\n"), MEMINFO.count(b"\n"))
        self.assertNotIn(b"MemFree", same_facts.with_member(MEMINFO, "MemFree", None))
        with self.assertRaises(same_facts.Broken):
            same_facts.with_member(MEMINFO, "MemSpare", 7)

    def test_the_processors_are_the_ones_asked_for(self) -> None:
        changed = same_facts.with_processors(STAT, [0, 5])
        self.assertEqual(changed.splitlines()[:3], [STAT.splitlines()[0], b"cpu0 100 20 30 4000 50 6 7 8 9 10",
                                                    b"cpu5 100 20 30 4000 50 6 7 8 9 10"])
        self.assertTrue(changed.endswith(b"intr 12345 0 1\nbtime 1700000000\n"))

    def test_the_guess_is_the_sum_of_sysinfo(self) -> None:
        self.assertEqual(same_facts.guess(MEMINFO), 1234567 + 98304 + 2000000 + 300000 - 40000)

    def test_each_case_has_the_four_texts_and_a_name_of_its_own(self) -> None:
        cases = list(same_facts.cases(OWN))
        self.assertEqual(len({case.name for case in cases}), len(cases))
        for case in cases:
            with self.subTest(case.name):
                self.assertEqual(set(case.texts), set(same_facts.TEXTS))
                self.assertLessEqual(set(case.apart), set(same_facts.MEMBERS))

    def test_only_the_first_case_has_the_texts_as_they_are(self) -> None:
        unchanged = [case.name for case in same_facts.cases(OWN) if case.texts == OWN]
        self.assertEqual(unchanged, ["the texts of this machine"])


class Comparing(unittest.TestCase):
    def compared(self, guizo: list[str], sysinfo: list[str]) -> list[str]:
        programs = same_facts.Programs(guizo, [], sysinfo)
        return same_facts.compared(programs, same_facts.Case("", OWN), 3)

    def test_two_right_programs_agree(self) -> None:
        self.assertEqual(self.compared(says(SAID), says(SYSINFO)), [])

    def test_a_mistake_is_noticed(self) -> None:
        for wrong, said in (
            ({"all_ticks": 4240}, "all_ticks: Guizo's program says 4240, and it is 4221"),
            ({"busy_ticks": None}, "busy_ticks: Guizo's program says None, and it is 163"),
            ({"processors": 3}, "processors: Guizo's program says 3, and sysinfo 2"),
            ({"processes": 4}, "processes: Guizo's program says 4, and sysinfo 3"),
        ):
            with self.subTest(said):
                self.assertIn(said, self.compared(says({**SAID, **wrong}), says(SYSINFO)))

    def test_both_may_not_be_wrong_about_the_processes(self) -> None:
        found = self.compared(says({**SAID, "processes": 9}), says({**SYSINFO, "processes": 9}))
        self.assertEqual(found, ["processes: Guizo's program says 9, and it is 3"])

    def test_a_program_that_fails_is_noticed(self) -> None:
        for guizo, sysinfo in ((says(SAID, 1), says(SYSINFO)), (says(SAID), says(SYSINFO, 101))):
            self.assertIn("ended with", "\n".join(self.compared(guizo, sysinfo)))


class Usages(unittest.TestCase):
    def usages(self, extra: str = "0", drift: str = "0", rounds: int = 60) -> same_facts.Usages:
        program = [sys.executable, "-c", USAGE.format(tools=str(TOOLS), extra=extra, drift=drift)]
        with tempfile.TemporaryDirectory() as folder:
            pairs = list(same_facts.drawn(rounds, 3))
            return same_facts.usages(same_facts.Programs([], program, program), pairs, Path(folder))

    def test_two_right_programs_agree(self) -> None:
        result = self.usages()
        self.assertEqual((result.count, result.found), (60, []))
        self.assertLess(result.plain, 1)
        self.assertLess(result.stolen, 1)
        self.assertGreater(result.apart, 1)
        self.assertIn("60 pair(s) compared", result.note())

    def test_a_mistake_is_noticed(self) -> None:
        for wrong, said in (
            ({"extra": "1"}, "Guizo's program says"),
            ({"drift": "0.02"}, "sysinfo says"),
            ({"extra": "nothing"}, "ended with"),
        ):
            with self.subTest(said):
                self.assertIn(said, "\n".join(self.usages(**wrong).found))

    def test_the_same_seed_draws_the_same_pairs(self) -> None:
        self.assertEqual(list(same_facts.drawn(50, 7)), list(same_facts.drawn(50, 7)))
        self.assertNotEqual(list(same_facts.drawn(50, 7)), list(same_facts.drawn(50, 8)))

    def test_the_pairs_are_as_linux_counts(self) -> None:
        back = 0
        for place, (before, after) in enumerate(same_facts.drawn(500, 1)):
            passed = [later - earlier for earlier, later in zip(before, after)]
            self.assertEqual((len(before), len(after)), (10, 10))
            self.assertTrue(before[8] <= before[0] and before[9] <= before[1] and min(before + after) >= 0)
            self.assertTrue(passed[8] <= passed[0] and passed[9] <= passed[1])
            self.assertTrue(min(passed[:4] + passed[5:]) >= 0 and passed[3] + passed[4] >= 0)
            self.assertTrue(place % 2 == 1 or passed[7] == 0)
            back += passed[4] < 0
        self.assertGreater(back, 5)

    def test_the_shares_are_exact(self) -> None:
        nothing = (0,) * 10
        self.assertEqual(same_facts.shares(nothing, (1, 0, 0, 2, 0, 0, 0, 0, 0, 0)), (Fraction(10_000, 3), 0))
        self.assertEqual(same_facts.shares(nothing, (5, 0, 0, 0, 0, 0, 0, 5, 5, 0)), (5000, 5000))
        self.assertEqual(same_facts.shares(nothing, nothing), (0, 0))


class Stopped(unittest.TestCase):
    ANSWER = b"7" * 300

    def stopped(self, status: int, start: bytes) -> list[str]:
        program = [sys.executable, "-c", SAYS.format(line=self.ANSWER, status=0)]
        programs = same_facts.Programs(program, program, [])
        return same_facts.stopped(programs, lambda command, data, size: (status, start))

    def test_the_start_and_a_failure_are_right(self) -> None:
        self.assertEqual(self.stopped(1, self.ANSWER[:same_facts.SHORT]), [])

    def test_a_mistake_is_noticed(self) -> None:
        for status, start in ((0, self.ANSWER[:same_facts.SHORT]), (1, b"7"), (1, self.ANSWER)):
            with self.subTest(status=status, size=len(start)):
                self.assertEqual(len(self.stopped(status, start)), 2)

    def test_a_file_takes_only_so_many_bytes(self) -> None:
        if sys.platform != "linux":
            self.skipTest("the limit is Linux's")
        program = [sys.executable, "-c", "import os, sys\nleft = sys.stdin.buffer.read()\ntry:\n    while left:\n"
                   "        left = left[os.write(1, left):]\nexcept OSError:\n    sys.exit(1)"]
        self.assertEqual(same_facts.cut(program, self.ANSWER, 100), (1, self.ANSWER[:100]))
        self.assertEqual(same_facts.cut(program, self.ANSWER, 300), (0, self.ANSWER))


class Order(unittest.TestCase):
    def test_a_failure_in_the_namespace_is_told(self) -> None:
        named = self.names(same_facts.Programs(says(SAID, 1), [], says(SYSINFO)), 1)
        self.assertEqual(named[-1], ("a namespace with the same texts for both", ["it ended with 1"]))

    def names(self, programs: same_facts.Programs, status: int) -> list[tuple[str, list[str]]]:
        if not Path("/proc/stat").exists():
            self.skipTest("the live comparison reads /proc/stat")
        return [(name, found) for name, found, _ in same_facts.comparisons(programs, 1, 1, False, lambda: status)]


if __name__ == "__main__":
    unittest.main()
