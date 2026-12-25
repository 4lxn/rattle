# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0
"""Compares the lines that `print_matching_lines` prints with those of `grep -E`.

The program has a proof that it prints what `specs/Lib.antt` says. Nothing proves that a pattern means there what it
means to others. So this gives the program and `grep` the same patterns and the same texts, byte by byte (LC_ALL=C), and
compares what they print and their exit statuses. The patterns are of the kinds that both know: `\\d` is only the
program's here, and `^`, `$` and `{2,5}` are only grep's. A comparison can miss a difference. It is here to find one,
and not to show that there is none.
"""

from __future__ import annotations

import os
import random
import subprocess
from collections.abc import Iterable, Iterator

# What the program is given when nobody asks for more.
ROUNDS, SEED = 3000, 20261225
GREP = ("grep", "-a", "-E", "-e")
WRITTEN = (
    (b"", b"a\n\nb\n"),  # The empty pattern is in every line, and in none if there is no line.
    (b"", b""),
    (b"a", b""),
    (b"a", b"a"),  # The last line has no end, and gets one.
    (b"a", b"b\na"),
    (b"b*", b"\n\n"),
    (b"b+", b"\n\n"),
    (b"a.b", b"a\nb\na b\n"),  # A match stays within its line.
    (b"cat|category", b"a category\nact\n"),
    (b"(ab|c)+d", b"xabcabd\nabab\ncd\nd\n"),
    (b"[0-9]+:[0-5][0-9]", b"at 23:59\nat 23:69\n:10\n"),
    (b"[^a-z ]", b"all small\nNot all\n"),
    (b"[a-]", b"b\n-\n"),
    (b"\\.\\*\\(", b".*(\nabc\n"),
    (b"a\r", b"a\r\na\n"),  # A carriage return is a byte like others.
    (b"x", b"x\n" * 3),  # Lines that are the same are printed each time.
    (b"(a*)*b", b"a" * 2000 + b"\n" + b"a" * 2000 + b"b\n"),
)
# None of these is a pattern of the program, so it has to print nothing and end with 2.
REFUSED = (b"a**", b"(a", b"a)", b"*", b"[]", b"[b-a]", b"a{2}", b"^a", b"a$", b"\\")


def pattern(draw: random.Random, depth: int = 3) -> bytes:
    """A drawn pattern, of the kinds that both programs know."""
    kind = draw.randrange(10 if depth else 4)
    if kind < 2:
        return draw.choice((b"a", b"b"))
    if kind == 2:
        return draw.choice((b".", b" ", b"\\.", b"c"))
    if kind == 3:
        return draw.choice((b"[ab]", b"[^a]", b"[b-d]", b"[^ab]", b"[a-]"))
    if kind < 7:
        return b"".join(pattern(draw, depth - 1) for _ in range(draw.randint(1, 3)))
    if kind == 7:
        return b"(" + pattern(draw, depth - 1) + b"|" + pattern(draw, depth - 1) + b")"
    return b"(" + pattern(draw, depth - 1) + b")" + draw.choice((b"*", b"+", b"?"))


def text(draw: random.Random) -> bytes:
    """Drawn lines. One in ten texts has any byte but 0, which grep treats in its own way."""
    if draw.randrange(10) == 0:
        return bytes(draw.randint(1, 255) for _ in range(draw.randint(0, 300)))
    return bytes(draw.choice(b"aaabbbcd .-\n\n") for _ in range(draw.randint(0, draw.choice((5, 40, 400)))))


def drawn(rounds: int, seed: int) -> Iterator[tuple[bytes, bytes]]:
    """Patterns with their texts, the same ones for the same seed."""
    # Not for a secret: the seed makes a failure repeat.
    draw = random.Random(seed)
    for _ in range(rounds):
        yield pattern(draw), text(draw)


def questions(rounds: int, seed: int) -> Iterator[tuple[str, Iterable[tuple[bytes, bytes]]]]:
    """The patterns and texts, by the name of their kind."""
    yield "written by hand", WRITTEN
    yield f"drawn with the seed {seed}", drawn(rounds, seed)


def answer(command: list[str], wanted: bytes, given: bytes, timeout: float = 60) -> tuple[int, bytes]:
    """The exit status, and what was printed."""
    done = subprocess.run([*command, os.fsdecode(wanted)], input=given, capture_output=True, timeout=timeout,
                          check=False, env={**os.environ, "LC_ALL": "C"})
    return done.returncode, done.stdout


def differences(command: list[str], asked: Iterable[tuple[bytes, bytes]], most: int = 5,
                other: tuple[str, ...] = GREP) -> tuple[int, list[str]]:
    """How many questions were asked, and the first differences. It stops at the last one it keeps."""
    count, found = 0, []
    for wanted, given in asked:
        count += 1
        ours, theirs = answer(command, wanted, given), answer(list(other), wanted, given)
        if ours != theirs:
            found.append(f"for the pattern {wanted!r} and the text {given[:80]!r} the program gives {ours[0]} and "
                         f"{ours[1][:80]!r}, and grep gives {theirs[0]} and {theirs[1][:80]!r}")
            if len(found) == most:
                break
    return count, found


def not_refused(command: list[str]) -> list[str]:
    """What the program does with each text that is no pattern, where that isn't a refusal."""
    given = ((wanted, answer(command, wanted, b"a\n")) for wanted in REFUSED)
    return [f"{wanted!r} is no pattern, and the program gives {status} and {printed!r}"
            for wanted, (status, printed) in given if (status, printed) != (2, b"")]
