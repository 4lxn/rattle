#!/usr/bin/env python3
# Copyright 2026 Open Rattle contributors
# SPDX-License-Identifier: Apache-2.0
"""Makes test cases for `aead::tests::cases_from_another_implementation` and
`x25519::tests::cases_from_another_implementation`.

    outside.py COUNT SEED > cases.txt          # ChaCha20-Poly1305
    outside.py x25519 COUNT SEED > x.txt       # X25519
    outside.py x25519-wycheproof FILE > x.txt  # Wycheproof's x25519_test.json

The cases are made by OpenSSL, not by this crate: ChaCha20 with `openssl enc
-chacha20` and Poly1305 with `openssl mac poly1305`, joined by the construction
of RFC 8439 section 2.8 written out below. It needs the `openssl` command line
(3.x) and nothing else: no Python package, no network. A line is
`key nonce aad message sealed valid|invalid` in hex, `-` for nothing. Then:

    RATTLE_CRYPTO_CASES=cases.txt <the crypto test binary> --ignored

One line in four is followed by a copy with one flipped bit, which must be
refused. None of this is part of the normal test run.

The X25519 cases are made by OpenSSL too, with `openssl pkey` (the public key of
a secret) and `openssl pkeyutl -derive` (the shared secret), the keys written as
DER by hand. A line is `secret peer shared` in hex, where `shared` is `-` if
OpenSSL refuses because the result is all zeros (so does `shared_secret`):

    RATTLE_X25519_CASES=x.txt <the crypto test binary> --ignored x25519
"""
import os, random, struct, subprocess, sys, tempfile

def run(args, data=b""):
    return subprocess.run(args, input=data, capture_output=True, check=True).stdout

def stream(key, counter, nonce, data):
    iv = struct.pack("<I", counter) + nonce
    return run(["openssl", "enc", "-chacha20", "-K", key.hex(), "-iv", iv.hex()], data)

def poly(key, data):
    fd, name = tempfile.mkstemp()
    os.write(fd, data); os.close(fd)
    try:
        return bytes.fromhex(run(["openssl", "mac", "-macopt", "hexkey:" + key.hex(), "-in", name, "poly1305"]).decode().strip())
    finally:
        os.unlink(name)

def seal(key, nonce, aad, msg):
    otk = stream(key, 0, nonce, bytes(32))
    ct = stream(key, 1, nonce, msg) if msg else b""
    pad = lambda b: b + bytes(-len(b) % 16)
    return ct + poly(otk, pad(aad) + pad(ct) + struct.pack("<QQ", len(aad), len(ct)))

hexed = lambda b: b.hex() or "-"

# X25519 keys as DER: the fixed header of PKCS #8 and of SubjectPublicKeyInfo, then the 32 bytes.
X_PRIVATE = bytes.fromhex("302e020100300506032b656e04220420")
X_PUBLIC = bytes.fromhex("302a300506032b656e032100")
P = 2**255 - 19
# The seven encodings below 2^255 of the points of small order (RFC 7748 section 6.1).
SMALL_ORDER = [bytes.fromhex(h) for h in (
    "00" * 32, "01" + "00" * 31,
    "e0eb7a7c3b41b8ae1656e3faf19fc46ada098deb9c32b1fd866205165f49b800",
    "5f9c95bca3508c24b1d0b1559c83ef5b04445cc4581c8e86d8224eddd09f1157",
    "ec" + "ff" * 30 + "7f", "ed" + "ff" * 30 + "7f", "ee" + "ff" * 30 + "7f")]

def with_file(data, then):
    fd, name = tempfile.mkstemp()
    os.write(fd, data); os.close(fd)
    try:
        return then(name)
    finally:
        os.unlink(name)

def x_public(secret):
    """OpenSSL's public key of a secret."""
    der = with_file(X_PRIVATE + secret, lambda n: run(["openssl", "pkey", "-inform", "DER", "-in", n, "-pubout", "-outform", "DER"]))
    assert der[:len(X_PUBLIC)] == X_PUBLIC
    return der[len(X_PUBLIC):]

def x_shared(secret, peer):
    """What OpenSSL derives, or None if it refuses (an all-zero result)."""
    def derive(mine, theirs):
        return subprocess.run(["openssl", "pkeyutl", "-derive", "-keyform", "DER", "-inkey", mine,
                               "-peerform", "DER", "-peerkey", theirs], capture_output=True)
    done = with_file(X_PRIVATE + secret, lambda mine: with_file(X_PUBLIC + peer, lambda theirs: derive(mine, theirs)))
    return done.stdout if done.returncode == 0 else None

def runs(rng):
    """32 bytes of runs of 0 and 255, the cases where carries happen."""
    return bytes(rng.choice([0, 255, rng.randrange(256)]) for _ in range(32))

def make_x25519(count, seed):
    rng = random.Random(seed)
    refused = 0
    for _ in range(count):
        secret = rng.randbytes(32) if rng.random() < 0.9 else runs(rng)
        kind = rng.random()
        if kind < 0.45:
            peer = rng.randbytes(32)  # any 32 bytes, the top bit too
        elif kind < 0.65:
            peer = x_public(rng.randbytes(32))
        elif kind < 0.75:
            peer = runs(rng)
        elif kind < 0.85:  # p + j, with and without the top bit: the same number
            peer = (P + rng.randrange(0, 19)).to_bytes(32, "little")
            if rng.random() < 0.5:
                peer = peer[:31] + bytes([peer[31] | 128])
        elif kind < 0.95:  # a point of small order, with or without the top bit
            peer = bytearray(rng.choice(SMALL_ORDER))
            peer[31] |= rng.choice([0, 128])
            peer = bytes(peer)
        else:
            peer = bytes([9]) + bytes(31)
        shared = x_shared(secret, peer)
        refused += shared is None
        print(secret.hex(), peer.hex(), shared.hex() if shared else "-")
    print("x25519: %d cases, %d refused" % (count, refused), file=sys.stderr)

def make_x25519_wycheproof(path):
    import json
    with open(path) as f:
        data = json.load(f)
    count = zero = 0
    for group in data["testGroups"]:
        if group["curve"] != "curve25519":
            continue
        for t in group["tests"]:
            if len(t["public"]) != 64 or len(t["private"]) != 64:
                raise SystemExit("a key of another length: %s" % t["tcId"])
            # "valid" and "acceptable" cases are all kept: a library may refuse an
            # "acceptable" one, but shared_secret computes it, except the all-zero
            # result. No case is "invalid".
            if t["result"] not in ("valid", "acceptable"):
                raise SystemExit("a case to decide by hand: %s" % t["tcId"])
            is_zero = t["shared"] == "00" * 32
            print(t["private"], t["public"], "-" if is_zero else t["shared"])
            count += 1
            zero += is_zero
    print("wycheproof x25519: %d cases, %d with an all-zero result" % (count, zero), file=sys.stderr)

if sys.argv[1:2] == ["x25519"]:
    make_x25519(int(sys.argv[2]), int(sys.argv[3]))
    sys.exit(0)
if sys.argv[1:2] == ["x25519-wycheproof"]:
    make_x25519_wycheproof(sys.argv[2])
    sys.exit(0)
rng = random.Random(int(sys.argv[2]))
edge = [0, 1, 15, 16, 17, 63, 64, 65, 127, 128, 129, 255, 256, 1023, 4096, 16384]
for i in range(int(sys.argv[1])):
    key, nonce = rng.randbytes(32), rng.randbytes(12)
    n = edge[i % len(edge)] if i % 3 == 0 else rng.randrange(0, 700)
    msg = rng.randbytes(n) if rng.random() < 0.8 else bytes([rng.choice([0, 255])]) * n
    aad = rng.randbytes(rng.choice([0, 5, 12, rng.randrange(0, 100)]))
    sealed = seal(key, nonce, aad, msg)
    print(hexed(key), hexed(nonce), hexed(aad), hexed(msg), hexed(sealed), "valid")
    if i % 4 == 0:
        bad, bad_aad = bytearray(sealed), bytearray(aad)
        if aad and rng.random() < 0.3:
            bad_aad[rng.randrange(len(aad))] ^= 1 << rng.randrange(8)
        else:
            bad[rng.randrange(len(bad))] ^= 1 << rng.randrange(8)
        print(hexed(key), hexed(nonce), hexed(bytes(bad_aad)), "-", hexed(bytes(bad)), "invalid")
