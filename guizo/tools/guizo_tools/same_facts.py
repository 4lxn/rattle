# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0
"""Compares what two programs in Guizo say of a machine with what the Rust crate sysinfo says of it.

The library `host_facts` has proofs that it says what its `specs/Proc.antt` makes of the texts in `/proc`. Nothing
proves that Linux means this with them, nor that `report_host` gives it the whole texts and the right number of
processes. So this gives the same texts to a program in Rust that asks sysinfo, and compares the answers. sysinfo
opens the paths in `/proc` and no others, so the texts are put over these paths, in a mount namespace where nothing
else sees them. The namespace has processes of its own too, so both programs count the same ones. A comparison can
miss a difference. It is here to find one, and not to show that there is none.
"""

from __future__ import annotations

import json
import os
import random
import re
import subprocess
import sys
import tempfile
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path

# How many pairs of readings are drawn when nobody asks for more.
ROUNDS, SEED = 4000, 20261223
TEXTS = ("meminfo", "stat", "uptime", "loadavg")
MEMORY = {
    "memory_total_kb": "MemTotal", "memory_free_kb": "MemFree", "memory_available_kb": "MemAvailable",
    "swap_total_kb": "SwapTotal", "swap_free_kb": "SwapFree",
}
# sysinfo keeps the ticks to itself, so they are compared with a sum made here.
TICKS = ("busy_ticks", "all_ticks")
MEMBERS = (*MEMORY, "processors", *TICKS, "started_at", "uptime_seconds", "load_1_hundredths", "load_5_hundredths",
           "load_15_hundredths", "processes")
# The greatest number that a word holds.
MOST = 2**64 - 1
# On a machine that nothing holds still, the second program finds other numbers than the first. By so much at most.
MOVES = {
    "memory_free_kb": 65536, "memory_available_kb": 65536, "swap_free_kb": 1024, "uptime_seconds": 1,
    "load_1_hundredths": 100, "load_5_hundredths": 25, "load_15_hundredths": 10, "processes": 8,
}
# sysinfo works with floats of 32 bits, and its answer is so near the exact one, in hundredths of a percent.
ROUNDING = Fraction(1, 100)
# Where standard output takes only so many bytes, the start of the answer has to be there, and the exit status 1.
SHORT = 100
ALONE = ("sudo", "unshare", "--mount", "--pid", "--fork", "--mount-proc")
# A process with as many threads beside its first one as it is told. It says when it has them, and ends with its input.
WAITS = """
import sys, threading
for _ in range(int(sys.argv[1])):
    threading.Thread(target=threading.Event().wait, daemon=True).start()
print("ready", flush=True)
sys.stdin.read()
"""

Facts = Mapping[str, int | None]
Texts = Mapping[str, bytes]


class Broken(Exception):
    """A program did not give an answer that can be compared."""


@dataclass(frozen=True)
class Programs:
    """The commands of `report_host`, of `report_usage` and of the program in Rust."""

    report: list[str]
    usage: list[str]
    sysinfo: list[str]


@dataclass(frozen=True)
class Case:
    """Texts for both programs, and the members where they are known to differ: what Guizo's says, and sysinfo."""

    name: str
    texts: Texts
    apart: Mapping[str, tuple[int | None, int | None]] = field(default_factory=dict)


def run(command: Sequence[str], data: bytes = b"") -> bytes:
    done = subprocess.run(command, input=data, capture_output=True, timeout=300, check=False)
    if done.returncode != 0 or done.stderr:
        raise Broken(f"{Path(command[0]).name} ended with {done.returncode} and wrote {done.stderr[-300:]!r}")
    return done.stdout


def facts(line: bytes) -> Facts:
    """The members of a line, which has to have each of them once, in order, and nothing else."""
    try:
        members = json.loads(line, object_pairs_hook=list)
        whole = [name for name, _ in members] == list(MEMBERS) and line.endswith(b"}\n") and line.count(b"\n") == 1
    except (TypeError, ValueError):
        whole = False
    if not whole or not all(value is None or type(value) is int for _, value in members):
        raise Broken(f"this is not the line of a report: {line[:300]!r}")
    return dict(members)


def differences(guizo: Facts, sysinfo: Facts, apart: Mapping[str, tuple[int | None, int | None]],
                moves: Mapping[str, int] | None = None) -> list[str]:
    """How the two differ. A member that is known to differ has to do so, and one that moves may a little."""
    found = []
    for name in MEMBERS:
        ours, theirs = guizo[name], sysinfo[name]
        if name in TICKS:
            if theirs is not None:
                found.append(f"{name}: sysinfo says {theirs}, and it was not known to say any")
        elif name in apart:
            if (ours, theirs) != apart[name]:
                found.append(f"{name}: known to be {apart[name]}, and here it is {(ours, theirs)}")
        elif ours != theirs and (moves is None or name not in moves or ours is None or theirs is None
                                 or abs(ours - theirs) > moves[name]):
            found.append(f"{name}: Guizo's program says {ours}, and sysinfo {theirs}")
    return found


# ---- Texts

def number(text: bytes, name: str) -> int | None:
    """The number after a name at the start of a line, whatever its size."""
    found = re.search(rb"^%s\D*(\d+)" % name.encode(), text, re.MULTILINE)
    return int(found[1]) if found else None


def ticks(stat: bytes) -> tuple[int, int]:
    """How long the processors worked and how long they were there, as Linux explains the columns.

    The columns are user, nice, system, idle, iowait, irq, softirq, steal, guest and guest_nice. The time of a guest
    is in user or in nice too.
    """
    times = [int(column) for column in stat.split(b"\n", 1)[0].split()[1:9]]
    busy = times[0] + times[1] + times[2] + times[5] + times[6]
    return min(busy, MOST), min(busy + times[3] + times[4] + times[7], MOST)


def with_member(meminfo: bytes, name: str, value: int | None) -> bytes:
    """The text with another number for a member, or without it."""
    line = b"" if value is None else b"%-16s%8d kB\n" % (name.encode() + b":", value)
    text, count = re.subn(rb"^%s:.*\n" % name.encode(), lambda _: line, meminfo, flags=re.MULTILINE)
    if count != 1:
        raise Broken(f"/proc/meminfo has {count} lines about {name}")
    return text


def with_processors(stat: bytes, numbers: Iterable[int]) -> bytes:
    """The text with a line for each of these processors, and the same line about all of them."""
    lines = stat.splitlines(keepends=True)
    times = lines[0].split(maxsplit=1)[1]
    others = [line for line in lines if not line.startswith(b"cpu")]
    return b"".join([lines[0], *(b"cpu%d %s" % (one, times) for one in numbers), *others])


def guess(meminfo: bytes) -> int:
    """What sysinfo says is available where MemAvailable is missing: a sum of other members."""
    def said(name: str) -> int:
        value = number(meminfo, name + ":")
        return 0 if value is None or value > MOST else value

    return max(0, said("MemFree") + said("Buffers") + said("Cached") + said("SReclaimable") - said("Shmem"))


def cases(own: Texts) -> Iterator[Case]:
    """The texts of this machine, and texts made from them."""
    meminfo, stat = own["meminfo"], own["stat"]

    def case(name: str, apart: Mapping[str, tuple[int | None, int | None]] | None = None, **texts: bytes) -> Case:
        return Case(name, {**own, **texts}, apart or {})

    def all_of(value: int) -> bytes:
        text = meminfo
        for name in MEMORY.values():
            text = with_member(text, name, value)
        return text

    yield case("the texts of this machine")
    yield case("8,192 processors", stat=with_processors(stat, range(8192)))
    yield case("one processor", stat=with_processors(stat, [0]))
    yield case("processors that are off", stat=with_processors(stat, [0, 2, 3, 64]))
    yield case("no swap", meminfo=with_member(with_member(meminfo, "SwapTotal", 0), "SwapFree", 0))
    yield case("8 GiB of swap, some in use",
               meminfo=with_member(with_member(meminfo, "SwapTotal", 8388604), "SwapFree", 8000001))
    yield case("a load over a thousand", loadavg=b"1234.56 1000.00 10240.07 1025/40000 4194303\n")
    yield case("no load", loadavg=b"0.00 0.01 0.05 1/2 3\n")
    yield case("an uptime of thirty years", uptime=b"946080000.42 7568640000.99\n")
    # Linux writes a member that it doesn't know not at all. sysinfo has no way to say so.
    for member, name in MEMORY.items():
        without = with_member(meminfo, name, None)
        theirs = guess(without) if name == "MemAvailable" else 0
        yield case(f"no {name}", {member: (None, theirs)}, meminfo=without)
    # sysinfo counts bytes, so its word is full 1,024 times earlier.
    line = b"cpu  %d 0 0 %d 0 0 0 0 0 0\n" % (MOST, MOST)
    yield case("the greatest numbers that a word holds", {member: (MOST, MOST // 1024) for member in MEMORY},
               meminfo=all_of(MOST), uptime=b"%d.99 0.00\n" % MOST,
               stat=line + b"cpu0" + line[4:] + b"btime %d\n" % MOST)
    # sysinfo leaves out a line whose number a word can't hold.
    large = all_of(MOST + 1)
    yield case("numbers that a word can't hold",
               {member: (MOST, guess(large) if name == "MemAvailable" else 0) for member, name in MEMORY.items()},
               meminfo=large)
    yield case("a member that comes twice", {"memory_total_kb": (number(meminfo, "MemTotal:"), 1)},
               meminfo=meminfo + b"MemTotal:              1 kB\n")


def compared(programs: Programs, case: Case, processes: int | None = None) -> list[str]:
    """How the two reports differ, from each other and from what the texts and the processes are here."""
    try:
        guizo, sysinfo = facts(run(programs.report)), facts(run(programs.sysinfo))
    except Broken as broken:
        return [str(broken)]
    found = differences(guizo, sysinfo, case.apart)
    for name, value in (*zip(TICKS, ticks(case.texts["stat"])), ("processes", processes)):
        if value is not None and guizo[name] != value:
            found.append(f"{name}: Guizo's program says {guizo[name]}, and it is {value}")
    return found


# ---- The use of the processors between two readings

Times = tuple[int, ...]


def reading(times: Times) -> bytes:
    """A text of /proc/stat with one processor and these ten columns."""
    columns = b" ".join(b"%d" % column for column in times)
    return b"cpu  %s\ncpu0 %s\nctxt 1\nbtime 1700000000\n" % (columns, columns)


def drawn(rounds: int, seed: int) -> Iterator[tuple[Times, Times]]:
    """Pairs of readings, the same ones for the same seed. In every other pair no time was stolen."""
    # Not for a secret: the seed makes a failure repeat.
    draw = random.Random(seed)
    for place in range(rounds):
        most = draw.choice((0, 10, 1000, 100_000, 10**9))
        before = [draw.randint(0, draw.choice((0, 1000, 10**7, 10**12))) for _ in range(8)]
        passed = [draw.randint(0, most) if draw.random() < 0.8 else 0 for _ in range(8)]
        if place % 2 == 0:
            passed[7] = 0
        # Linux says that iowait may go back. The rest has gone on by more.
        if draw.random() < 0.1 and passed[3] > 0:
            passed[4] = -min(before[4], draw.randint(0, passed[3]))
        # Guests come last, and are a part of user and of nice.
        before += [draw.randint(0, before[0]), draw.randint(0, before[1])]
        passed += [draw.randint(0, passed[0]), draw.randint(0, passed[1])]
        yield tuple(before), tuple(then + more for then, more in zip(before, passed))


def shares(before: Times, after: Times) -> tuple[Fraction, Fraction]:
    """What part of the time the processors worked, and what part was stolen, in hundredths of a percent."""
    (busy, whole), (busy_then, whole_then) = ticks(reading(after)), ticks(reading(before))
    if whole <= whole_then:
        return Fraction(0), Fraction(0)
    passed = whole - whole_then
    return Fraction(10_000 * (busy - busy_then), passed), Fraction(10_000 * (after[7] - before[7]), passed)


@dataclass
class Usages:
    """What the pairs of readings showed. The differences are in hundredths of a percent."""

    count: int = 0
    found: list[str] = field(default_factory=list)
    # Where no time was stolen, and where some was: with its part taken off sysinfo's answer, and as it came.
    plain: Fraction = Fraction(0)
    stolen: Fraction = Fraction(0)
    apart: Fraction = Fraction(0)

    def note(self) -> str:
        return (f"{self.count} pair(s) compared. Where no time was stolen, sysinfo is at most {float(self.plain):.4f} "
                f"hundredths of a percent away. Where some was, it counts that as use, and is up to "
                f"{float(self.apart):.4f} away, or {float(self.stolen):.4f} without it")


def usages(programs: Programs, pairs: Sequence[tuple[Times, Times]], folder: Path) -> Usages:
    """Compares the use that both programs see between the readings of each pair."""
    result = Usages(len(pairs))
    paths = []
    for place, pair in enumerate(pairs):
        for name, times in zip("ab", pair):
            paths.append(folder / f"{place}{name}")
            paths[-1].write_bytes(reading(times))
    try:
        # Guizo's program also gives the use between the pairs, which is in every other line.
        texts = b"".join(reading(times) + b"\0" for pair in pairs for times in pair)
        ours = [int(line) for line in run(programs.usage, texts).splitlines()][::2]
        lines = run([*programs.sysinfo, "--usage", *map(str, paths)]).splitlines()
        theirs = [Fraction(line.decode()) for line in lines]
        if not len(ours) == len(theirs) == len(pairs):
            raise Broken(f"{len(pairs)} pairs have {len(ours)} answers of Guizo's program and {len(theirs)} of sysinfo")
    except (Broken, ValueError) as broken:
        result.found.append(str(broken))
        return result
    for pair, our, their in zip(pairs, ours, theirs):
        used, stolen = shares(*pair)
        if our != min(int(used), 10_000):
            result.found.append(f"Guizo's program says {our} between {pair}, and it is {float(used):.4f}")
        # Ours is cut to a whole number, so sysinfo may be above it by less than 1.
        away = their - min(used + stolen, Fraction(10_000))
        if abs(away) > ROUNDING:
            result.found.append(f"sysinfo says {float(their):.4f} between {pair}, and it is {float(used + stolen):.4f}")
        if stolen:
            result.apart = max(result.apart, abs(their - our))
            result.stolen = max(result.stolen, abs(their - stolen - our))
        else:
            result.plain = max(result.plain, abs(their - our))
    del result.found[5:]
    return result


# ---- On Linux only

@contextmanager
def beside(threads: Iterable[int]) -> Iterator[None]:
    """While this lasts, there is a process for each number, with so many threads beside its first one."""
    pipe = subprocess.PIPE
    started = [subprocess.Popen([sys.executable, "-c", WAITS, str(count)], stdin=pipe, stdout=pipe)
               for count in threads]
    try:
        for one in started:
            if one.stdout is None or one.stdout.readline() != b"ready\n":
                raise Broken("a process that was to stand beside the programs did not start")
        yield
    finally:
        for one in started:
            one.communicate()


def running() -> int:
    """How many processes there are, with one more that asks."""
    return sum(name.isdigit() for name in os.listdir("/proc")) + 1


def cut(command: Sequence[str], data: bytes, size: int) -> tuple[int, bytes]:
    """The exit status of a program whose standard output is a file that takes so many bytes, and what the file has."""
    import resource  # Not on every system that runs the tests.

    # Linux would end the program with a signal when it writes past the end. Python ignores that signal, and without
    # restore_signals the program does too, so its write fails.
    with tempfile.TemporaryFile() as output:
        done = subprocess.run(command, input=data, stdout=output, timeout=300, check=False, restore_signals=False,
                              preexec_fn=lambda: resource.setrlimit(resource.RLIMIT_FSIZE, (size, size)))
        output.seek(0)
        return done.returncode, output.read()


def stopped(programs: Programs, stop: Callable[[Sequence[str], bytes, int], tuple[int, bytes]] = cut) -> list[str]:
    """What the two programs in Guizo do wrong where standard output takes only the start of their answers."""
    found = []
    readings = b"".join(reading(times) + b"\0" for pair in drawn(SHORT, SEED) for times in pair)
    for command, data in ((programs.report, b""), (programs.usage, readings)):
        try:
            whole = run(command, data)
        except Broken as broken:
            found.append(str(broken))
            continue
        status, start = stop(command, data, SHORT)
        if status != 1 or start != whole[:SHORT]:
            found.append(f"{Path(command[0]).name} ended with {status} and wrote {start!r}")
    return found


def live(programs: Programs) -> tuple[list[str], str]:
    """How the reports differ on this machine as it is, and by how much the members moved that may."""
    try:
        first = ticks(Path("/proc/stat").read_bytes())
        guizo = facts(run(programs.report))
        last = ticks(Path("/proc/stat").read_bytes())
        sysinfo = facts(run(programs.sysinfo))
    except Broken as broken:
        return [str(broken)], ""
    found = differences(guizo, sysinfo, {}, MOVES)
    for name, earlier, later in zip(TICKS, first, last):
        if not earlier <= (guizo[name] or 0) <= later:
            found.append(f"{name}: Guizo's program says {guizo[name]}, and it is from {earlier} to {later}")
    apart = {name: abs((guizo[name] or 0) - (sysinfo[name] or 0)) for name in MOVES}
    moved = [f"{name} by {amount}" for name, amount in apart.items() if amount]
    return found, "moved between the two: " + (", ".join(moved) or "nothing")


def alone(programs: Programs, rounds: int, seed: int) -> Iterator[tuple[str, list[str], str]]:
    """Each comparison by its name, with its differences and a note. For a namespace that ALONE made."""
    own = {name: Path("/proc", name).read_bytes() for name in TEXTS}
    with tempfile.TemporaryDirectory() as folder:
        for name in TEXTS:
            path = Path(folder, name)
            path.write_bytes(own[name])
            subprocess.run(["mount", "--bind", str(path), f"/proc/{name}"], check=True)

        def put(texts: Texts) -> None:
            for name, text in texts.items():
                Path(folder, name).write_bytes(text)

        for case in cases(own):
            put(case.texts)
            yield case.name, compared(programs, case, running()), ""
        plain = Case("", own)
        put(own)
        threads = [0] * 24 + [1, 2, 3, 5, 8, 13] * 2
        with beside(threads):
            count = running()
            yield (f"{len(threads)} more processes, 12 of them with threads", compared(programs, plain, count),
                   f"{count} processes, and {sum(threads)} threads beside the first ones")
        with subprocess.Popen(["true"]) as ended:
            os.waitid(os.P_PID, ended.pid, os.WEXITED | os.WNOWAIT)
            yield "a process that has ended and is still listed", compared(programs, plain, running()), ""
        yield f"a standard output that takes {SHORT} bytes", stopped(programs), ""
        found = usages(programs, list(drawn(rounds, seed)), Path(folder))
        yield f"the use of the processors between readings drawn with the seed {seed}", found.found, found.note()


def comparisons(programs: Programs, rounds: int, seed: int, is_alone: bool,
                again: Callable[[], int]) -> Iterator[tuple[str, list[str], str]]:
    """All of them: on this machine as it is, and then in a namespace, where `again` starts this once more."""
    if is_alone:
        yield from alone(programs, rounds, seed)
        return
    yield ("this machine as it is", *live(programs))
    status = again()
    yield "a namespace with the same texts for both", [] if status == 0 else [f"it ended with {status}"], ""
