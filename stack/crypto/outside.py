#!/usr/bin/env python3
# Copyright 2026 Open Rattle contributors
# SPDX-License-Identifier: Apache-2.0
"""Makes test cases for `aead::tests::cases_from_another_implementation`.

    outside.py COUNT SEED > cases.txt

The cases are made by OpenSSL, not by this crate: ChaCha20 with `openssl enc
-chacha20` and Poly1305 with `openssl mac poly1305`, joined by the construction
of RFC 8439 section 2.8 written out below. It needs the `openssl` command line
(3.x) and nothing else: no Python package, no network. A line is
`key nonce aad message sealed valid|invalid` in hex, `-` for nothing. Then:

    RATTLE_CRYPTO_CASES=cases.txt <the crypto test binary> --ignored

One line in four is followed by a copy with one flipped bit, which must be
refused. None of this is part of the normal test run.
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
