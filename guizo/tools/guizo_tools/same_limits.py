# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0
"""Compares what `run_with_limit` does with a command to what `timeout` of the GNU coreutils does with it.

The library `time_limit` has proofs that its answers are the ones of its `specs/Rules.antt`. Nothing proves that these
are the rules of `timeout`, nor that the functions of C do what their manual pages say. So this runs the same commands
under both. It compares the status, what the command wrote, whether a process that it started is still there, and how
long the run took. For the lock file, `flock` stands before `timeout`. A comparison can miss a difference. It is here
to find one, and not to show that there is none.
"""

from __future__ import annotations

import os
import signal
import subprocess
import tempfile
import threading
import time
import uuid
from collections import Counter
from collections.abc import Callable, Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path
from typing import IO

NAME = "run_with_limit"
# How many times a command ends just when its time is up, when nobody asks for more.
ROUNDS = 200
# So many seconds may a run take longer than it has to, and after so many it hangs.
SPARE, HANGS = 1.0, 60.0
# How long a process that was told to end may still be listed.
LINGERS = 0.5
# Every process that a command starts has this variable, with another value in each run.
MARK = "SAME_LIMITS_RUN"
# The starts of the lines that the two write on standard error about themselves.
OWN = (b"timeout: ", b"Try 'timeout ", b"run_with_limit: ", b"usage: run_with_limit ")
# `-o` keeps the lock from the command, as Guizo's program does.
FLOCK = ("flock", "-n", "-o", "-E", "123")


@dataclass(frozen=True)
class Case:
    """A command, its two times in seconds, and what has to come of it under both."""

    name: str
    command: tuple[str, ...]
    status: int
    limit: str = "10"
    grace: str = "10"
    # How many seconds the run takes at least.
    lasts: float = 0.0
    # Whether a process that the command started is still there when the run is over.
    leaves: bool = False
    data: bytes = b""
    # The status that Guizo's program gives, where the two are known to differ.
    apart: int | None = None


@dataclass(frozen=True)
class Ended:
    """How a run ended. The status is as a shell has it, and the errors are without the lines of the two themselves."""

    status: int
    output: bytes = b""
    errors: bytes = b""
    leaves: bool = False
    seconds: float = 0.0


Run = Callable[..., Ended]


def shell(text: str) -> tuple[str, ...]:
    return "sh", "-c", text


def with_timeout(case: Case) -> list[str]:
    return ["timeout", "-k", case.grace, case.limit, *case.command]


def with_guizo(program: str, case: Case) -> list[str]:
    return [program, case.limit, case.grace, *case.command]


def cases(folder: Path) -> Iterator[Case]:
    """The commands. Some are files in the folder that FILES has."""
    for status in (0, 1, 124, 126, 137, 255):
        yield Case(f"ends at once with {status}", shell(f"exit {status}"), status)
    for number in (1, 9, 11, 15):
        yield Case(f"ends by signal {number}", shell(f"kill -{number} $$"), 128 + number)
    yield Case("is over the limit", ("sleep", "30"), 124, "0.5", lasts=0.5)
    yield Case("ends within a limit that has a fraction", ("sleep", "0.2"), 0, "0.75", lasts=0.2)
    yield Case("ignores SIGTERM", shell("trap '' TERM; sleep 30; sleep 30"), 137, "0.5", "0.5", lasts=1.0)
    yield Case("hears SIGTERM and ends with 3", shell("trap 'echo heard; exit 3' TERM; sleep 30 & wait"), 124, "0.5",
               lasts=0.5)
    yield Case("has stopped when the time is up", shell("kill -STOP $$; echo goes on"), 124, "0.5", lasts=0.5)
    yield Case("ends, and leaves a process behind", shell("sleep 30 & exit 0"), 0, leaves=True)
    yield Case("is over the limit with two more in its group", shell("sleep 30 & sleep 30 & sleep 30"), 124, "0.5",
               lasts=0.5)
    yield Case("ends when asked, and one of its group ignores that", shell("(trap '' TERM; sleep 30) & sleep 30"), 124,
               "0.5", "0.5", lasts=0.5, leaves=True)
    yield Case("starts one that leaves its group", shell("setsid sleep 30 & sleep 30"), 124, "0.5", lasts=0.5,
               leaves=True)
    yield Case("is not there", ("not-there",), 127)
    yield Case("is not there, by its path", ("/not/there",), 127)
    yield Case("is a file that can't be executed", (str(folder / "plain"),), 126)
    yield Case("is a folder", (str(folder),), 126)
    yield Case("names a program that is not there", (str(folder / "names-none"),), 127)
    yield Case("writes more than a pipe holds", shell("head -c 1000000 /dev/zero"), 0)
    yield Case("needs SIGPIPE", shell("yes | head -1"), 0)
    yield Case("says which signals it blocks and ignores", ("grep", "-E", "^Sig(Blk|Ign)", "/proc/self/status"), 0)
    yield Case("reads its input", ("cat",), 0, data=b"some input\n" * 1000)
    yield Case("has arguments with spaces, and an empty one", ("printf", "%s|", "a b", "", "c\nd", "*"), 0)
    yield Case("has the folder, the variables and the descriptors", shell("pwd; echo $PATH; ls /proc/self/fd"), 0)
    yield Case("has a limit of more seconds than a word holds", ("true",), 0, "99999999999999999999")
    yield Case("has a limit that is no number", ("true",), 125, "soon")
    yield Case("is not named", (), 125)
    # `timeout` gives a file like this to `sh`. For it, 0 is no limit, and a time may have a unit.
    yield Case("has no line that names a program", (str(folder / "script"),), 0, apart=126)
    yield Case("has a limit of 0", ("true",), 0, "0", apart=125)
    yield Case("has a limit with a unit", ("true",), 0, "1m", apart=125)


FILES = (("plain", "no program\n", 0o644), ("names-none", "#!/not/there\n", 0o755), ("script", "echo ran\n", 0o755))


def status(returncode: int) -> int:
    """The status as a shell has it. `timeout` ends itself with the signal that ended the command."""
    return returncode if returncode >= 0 else 128 - returncode


def without_own(errors: bytes) -> bytes:
    return b"".join(line for line in errors.splitlines(keepends=True) if not line.startswith(OWN))


def differences(case: Case, theirs: Ended, ours: Ended) -> list[str]:
    """How the two runs differ from each other, and from what the case says."""
    found = []
    wanted = case.status if case.apart is None else case.apart
    for name, ended, own in (("timeout", theirs, case.status), (NAME, ours, wanted)):
        if ended.status != own:
            found.append(f"{name} ended with {ended.status}, and it has to be {own}")
        if not case.lasts <= ended.seconds <= case.lasts + SPARE:
            found.append(f"{name} took {ended.seconds:.3f} s, and it has to be from {case.lasts} s to "
                         f"{case.lasts + SPARE} s")
        if ended.leaves != case.leaves:
            found.append(f"{name} left {'a process' if ended.leaves else 'no process'} running")
    if case.apart is None:
        for part in ("output", "errors"):
            our, their = getattr(ours, part), getattr(theirs, part)
            if our != their:
                found.append(f"{part}: {our[:100]!r} with {NAME}, and {their[:100]!r} with timeout")
    return found


def just_in_time(program: str, rounds: int, run: Run) -> tuple[list[str], str]:
    """A command that ends when its time is up. It may be in time or not, but nothing else may come of it."""
    found: list[str] = []
    counts: Counter[tuple[str, int]] = Counter()
    for place in range(rounds):
        # The shell needs some time too, so the limit goes from a bit too short to a bit too long.
        case = Case("", shell("sleep 0.05; echo done"), 0, f"0.0{50 + place % 10}")
        for name, command in (("timeout", with_timeout(case)), (NAME, with_guizo(program, case))):
            ended = run(command)
            counts[name, ended.status] += 1
            is_whole = ended.output == b"done\n" or (ended.status == 124 and ended.output == b"")
            is_in_time = 0.05 <= ended.seconds <= 0.05 + SPARE
            if ended.status not in (0, 124) or ended.leaves or ended.errors or not is_whole or not is_in_time:
                found.append(f"with a limit of {case.limit} s, {name} gives {ended}")
    del found[5:]
    said = [f"{name} ended {count} time(s) with {ended}" for (name, ended), count in sorted(counts.items())]
    return found, ", ".join(said)


# ---- On Linux only

def marked(mark: str) -> list[int]:
    """The processes that have this variable. One that has ended and is still listed has none."""
    found = []
    for name in os.listdir("/proc"):
        if name.isdigit():
            try:
                if mark.encode() in Path("/proc", name, "environ").read_bytes().split(b"\0"):
                    found.append(int(name))
            except OSError:  # It has ended, or belongs to somebody else.
                continue
    return found


def end(mark: str) -> None:
    for process in marked(mark):
        try:
            os.kill(process, signal.SIGKILL)
        except ProcessLookupError:
            continue


def give(stream: IO[bytes] | None, data: bytes) -> None:
    """Writes to a command that may not want it, and then says that this is all."""
    if stream:
        with suppress(BrokenPipeError), stream:
            stream.write(data)


def take(stream: IO[bytes] | None) -> bytes:
    return stream.read() if stream else b""


def run(command: Sequence[str], data: bytes = b"") -> Ended:
    """Runs a command, sees what it leaves, and ends that."""
    value = uuid.uuid4().hex
    mark, pipe = f"{MARK}={value}", subprocess.PIPE
    began = time.monotonic()
    with (subprocess.Popen(command, stdin=pipe, stdout=pipe, stderr=pipe, env={**os.environ, MARK: value}) as started,
          ThreadPoolExecutor(3) as beside):
        hangs = threading.Timer(HANGS, end, [mark])
        hangs.start()
        # These end when nobody holds the pipes any more. What the command leaves behind may hold them for long.
        output, errors = beside.submit(take, started.stdout), beside.submit(take, started.stderr)
        beside.submit(give, started.stdin, data)
        code = started.wait()
        seconds = time.monotonic() - began
        hangs.cancel()
        while (left := marked(mark)) and time.monotonic() < began + seconds + LINGERS:
            time.sleep(0.01)
        end(mark)
        return Ended(status(code), output.result(), without_own(errors.result()), bool(left), seconds)


@dataclass(frozen=True)
class Copies:
    """What came of four commands that ask for one lock."""

    # While the first one holds it.
    second: tuple[int, bytes]
    first: tuple[int, bytes]
    # After the first has ended.
    after: tuple[int, bytes]
    # After one that held it was killed, while its command goes on.
    after_a_killed_one: tuple[int, bytes]


WANTED = Copies(second=(123, b""), first=(0, b"on\n"), after=(0, b"ran\n"), after_a_killed_one=(0, b"ran\n"))


def copies(before: Sequence[str]) -> Copies:
    """Starts commands with these words before each, which ask for a lock."""
    def one() -> tuple[int, bytes]:
        ended = run([*before, "echo", "ran"])
        return ended.status, ended.output

    def holder() -> subprocess.Popen:
        started = subprocess.Popen([*before, *shell("echo holds; read line; echo $line")], stdin=subprocess.PIPE,
                                   stdout=subprocess.PIPE)
        if started.stdout is None or started.stdout.readline() != b"holds\n":
            raise ValueError(f"{before[0]} did not start a command that is to hold the lock")
        return started

    started = holder()
    second = one()
    output, _ = started.communicate(b"on\n")
    after = one()
    killed = holder()
    killed.kill()
    os.waitid(os.P_PID, killed.pid, os.WEXITED | os.WNOWAIT)
    after_a_killed_one = one()
    killed.communicate(b"on\n")
    return Copies(second, (status(started.returncode), output), after, after_a_killed_one)


def told_to_end(before: Sequence[str]) -> tuple[int, bool]:
    """The status of the program itself when it gets SIGTERM, and whether its command goes on."""
    value = uuid.uuid4().hex
    started = subprocess.Popen([*before, *shell("echo runs; sleep 30")], stdout=subprocess.PIPE,
                               env={**os.environ, MARK: value})
    if started.stdout is None or started.stdout.readline() != b"runs\n":
        raise ValueError(f"{before[0]} did not start its command")
    started.terminate()
    started.wait()
    time.sleep(LINGERS)
    goes_on = bool(marked(f"{MARK}={value}"))
    end(f"{MARK}={value}")
    started.communicate()
    return status(started.returncode), goes_on


def apart(what: str, found: object, wanted: object) -> list[str]:
    return [] if found == wanted else [f"{what} gives {found}, and it has to be {wanted}"]


def comparisons(program: str, rounds: int) -> Iterator[tuple[str, list[str], str]]:
    """Each one by its name, with its differences and a note."""
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        for file, text, mode in FILES:
            Path(folder, file).write_text(text, encoding="utf-8")
            Path(folder, file).chmod(mode)
        late = {"timeout": 0.0, NAME: 0.0}
        for case in cases(folder):
            theirs, ours = run(with_timeout(case), case.data), run(with_guizo(program, case), case.data)
            for who, ended in (("timeout", theirs), (NAME, ours)):
                late[who] = max(late[who], ended.seconds - case.lasts)
            yield f"a command that {case.name}", differences(case, theirs, ours), ""
        found, note = just_in_time(program, rounds, run)
        yield f"{rounds} times a command that ends when its time is up", found, note
        yield ("two at once, with a lock",
               [*apart("flock with timeout", copies([*FLOCK, str(folder / "theirs"), "timeout", "10"]), WANTED),
                *apart(NAME, copies([program, "--alone", str(folder / "ours"), "10", "10"]), WANTED)], "")
        refused = run([program, "--alone", str(folder / "none" / "lock"), "10", "10", "echo", "ran"])
        yield "a lock whose folder is not there", apart(NAME, (refused.status, refused.output), (125, b"")), ""
        # Guizo's program has no way to hear a signal, so its command goes on without a limit.
        yield ("a SIGTERM to the program itself",
               [*apart("timeout", told_to_end(["timeout", "-k", "10", "10"]), (143, False)),
                *apart(NAME, told_to_end([program, "10", "10"]), (143, True))], "")
        version = subprocess.run(["timeout", "--version"], capture_output=True, check=True).stdout.splitlines()[0]
        yield ("the time that they took", [],
               f"at most {late['timeout']:.3f} s more than needed with {version.decode()}, and {late[NAME]:.3f} s with "
               f"{NAME}")
