# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0
"""Compares the digests of a program in Guizo with those of Python's hashlib.

`print_sha256` has a proof that it writes what `specs/Lib.antt` says. Nothing proves that this is the
SHA-256 of the standard, FIPS 180-4, which a reader has to compare. So this gives the program messages
whose digest was published, and gives the program and `hashlib` the same messages. A comparison can miss
a difference. It is here to find one, and not to show that there is none.
"""

from __future__ import annotations

import hashlib
import random
import subprocess
from collections.abc import Iterable, Iterator

# What the program is given when nobody asks for more.
ROUNDS, SEED = 3000, 20261223
# Examples that NIST published for the standard. The last one is its long message.
PUBLISHED = (
    (b"", "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"),
    (b"abc", "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"),
    (b"abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq",
     "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1"),
    (b"a" * 1_000_000, "cdc76e5c9914fb9281a1c7e284d73e67f1809a48a497200e046d39ccc7112cd0"),
)
# The padding depends on the length of the message, and starts again every 64 bytes.
LONGEST = 200


def in_python(message: bytes) -> tuple[bytes, str]:
    """The message with the digest that hashlib gives for it."""
    return message, hashlib.sha256(message).hexdigest()


def each_length() -> Iterator[tuple[bytes, str]]:
    """A message of each length from none to LONGEST, with another byte in each place."""
    yield from (in_python(bytes(range(length))) for length in range(LONGEST + 1))


def drawn(rounds: int, seed: int) -> Iterator[tuple[bytes, str]]:
    """Messages of drawn bytes, the same ones for the same seed. A few are long."""
    # Not for a secret: the seed makes a failure repeat.
    draw = random.Random(seed)
    for _ in range(rounds):
        yield in_python(draw.randbytes(draw.randint(0, draw.choice((64, 128, 1000, 1000, 5000, 200_000)))))


def messages(rounds: int, seed: int) -> Iterator[tuple[str, Iterable[tuple[bytes, str]]]]:
    """The messages with their digests, by the name of their kind."""
    yield "published examples", PUBLISHED
    yield f"each length from 0 to {LONGEST}", each_length()
    yield f"messages drawn with the seed {seed}", drawn(rounds, seed)


def difference(command: list[str], message: bytes, digest: str, timeout: float = 60) -> str | None:
    """How the program's answer to a message differs from its digest, or None."""
    done = subprocess.run(command, input=message, capture_output=True, timeout=timeout, check=False)
    if done.returncode == 0 and done.stdout == digest.encode() + b"\n":
        return None
    which = f"for a message of {len(message)} bytes that starts with {message[:16]!r}"
    if done.returncode != 0:
        return f"{which} the exit status is {done.returncode}, and it has to be 0"
    return f"{which} the program wrote {done.stdout[:200]!r}, and the digest is {digest}"


def differences(command: list[str], messages: Iterable[tuple[bytes, str]], most: int = 5) -> tuple[int, list[str]]:
    """How many messages were compared, and the first differences. It stops at the last one it keeps."""
    count, found = 0, []
    for message, digest in messages:
        count += 1
        difference_found = difference(command, message, digest)
        if difference_found:
            found.append(difference_found)
            if len(found) == most:
                break
    return count, found
