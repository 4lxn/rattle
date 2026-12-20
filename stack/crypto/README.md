# rattle-crypto

SHA-2 (256/512), HMAC-SHA-256, HKDF, PBKDF2, ChaCha20-Poly1305 and constant-time
compare for Rattle.

## Read this first

This is plain Rust, **tested and not proved**. No theorem covers any of it, and
no AnTT specification exists yet (the plan is `rfcs/0000-https.md`). It has had
**no outside review**. **Nothing about timing is checked by a machine**: the
code is written to avoid branches and indexes that depend on secrets, but no
tool has confirmed that the running time is independent of them, and it does not
wipe keys from memory. Do not rely on it to guard anything on the internet.

## What is here

| Module | Function | Notes |
|---|---|---|
| `sha2` | `sha256(bytes) -> [u8;32]`, `sha512(bytes) -> [u8;64]` | FIPS 180-4 |
| `sha2` | `Sha256::new/update/finish`, `Clone` | Streaming: TLS records and large uploads. A copy taken in the middle reads the digest so far while the original goes on (TLS transcript hash) |
| `hmac` | `HmacSha256::new/update/finish/verify`, `hmac_sha256(key, msg)` | RFC 2104: `H((K xor opad) \|\| H((K xor ipad) \|\| m))`. In pieces. `verify` uses `ct::eq` and wants all 32 bytes |
| `hkdf` | `extract`, `expand`, `expand_label` | RFC 5869 and `HKDF-Expand-Label` of TLS 1.3 (RFC 9846, 7.1). An error, not a panic, for a bad length, label or context |
| `pbkdf2` | `pbkdf2_sha256(password, salt, iterations, out)` | RFC 8018, 5.2, any output length. Checked against RFC 7914's vectors. SCRAM's `Hi` and the `auth` crate's password hashes |
| `ct` | `eq(a, b) -> bool` | Constant-time equality, the one function a crypto library gets wrong most often (timing leaks) |
| `chacha20` | `block`, `apply` | RFC 8439 sections 2.1 to 2.4; the counter never wraps |
| `poly1305` | `mac`, `Poly1305` | RFC 8439 section 2.5; limbs mod 2^130 - 5 |
| `aead` | `seal`, `open`, `seal_in_place`, `open_in_place` | RFC 8439 section 2.8; the tag is checked before anything is decrypted |

## Status and what the tests show

The tests are in a `mod tests` at the bottom of each source file in `src/`.
Run them with `stack/test.sh crypto`. They check:

- FIPS 180-4 vectors and the digests of every message length from 0 to 200
  bytes, in pieces of many sizes (from Python's `hashlib`);
- all seven cases of RFC 4231 for HMAC-SHA-256, and keys and messages at the
  borders of the 64-byte block;
- the SHA-256 cases (1 to 3) of RFC 5869, appendix A, and the 255-block limit;
- the key schedule of RFC 8448, section 3, through `expand_label`, and the bytes
  of the `HkdfLabel` it builds.

A pass means the code is correct on these vectors, not that it is proved
correct. `stack/controls.py` plants a realistic bug for each guard (a wrong
counter byte in HKDF, the two pads swapped, a tag cut short in `verify`, a wrong
limit) and checks that the tests catch it.

Outside the committed tests, the same code was compared with Python's `hmac` and
`hashlib` on random cases and run on Wycheproof's `hmac_sha256_test.json` and
`hkdf_sha256_test.json`. Those files are not in this repository.

## ChaCha20-Poly1305 (RFC 8439)

Step 3 of [the HTTPS plan](../../rfcs/0000-https.md): the cipher that TLS 1.3
will use first. Plain Rust, `std` only, no `unsafe`.

- **Timing.** No branch and no table lookup depends on a key, a plaintext or a
  tag: the cipher is add, rotate and xor, and Poly1305 is multiplications and
  masks. The last reduction of Poly1305 selects with a mask, not an `if`. But
  nothing checks this on the compiled code. The compiler may turn a mask into a
  branch (it is allowed to), and 64-bit multiplication is constant time on
  current x86-64 and 64-bit Arm cores because of the processor, not because of
  this code. Rattle cannot state timing properties yet (the plan says so). Keys
  and the one-time Poly1305 key are not wiped from memory.
- **Nonce.** The caller must never use one nonce twice under one key; this code
  cannot see it. TLS 1.3 builds the nonce from a record counter.
- **Counter.** One key and nonce cover at most 2^32 blocks. `chacha20::apply`
  returns an error before changing anything if the data would need more; the
  counter never wraps. In the AEAD that makes the longest message 2^38 - 64
  bytes, the RFC's limit, an error for `seal` and `open`.
- **Misuse.** `open` and `open_in_place` check the tag with `ct::eq` before they
  decrypt. If it does not match, the buffer is exactly as it was: no plaintext
  of a forged message is ever visible. A Poly1305 key is made fresh for each
  message from block 0 of the cipher.
- **Poly1305.** Five limbs of 26 bits; the module doc says why no sum or
  product can reach 2^64, and `mul`, `carry` and `freeze` are small separate
  functions so that each can be proved equal to arithmetic mod 2^130 - 5 later.

### Tests

`stack/test.sh crypto` runs every vector of RFC 8439 (quarter round alone and
in a state, block function with its states, stream, Poly1305 with the edge
cases of appendix A.3, key generation, AEAD of 2.8.2 and A.5), messages of
every length from 0 to 300 sealed and opened (also in place), every single
flipped bit of the tag, ciphertext, additional data, nonce and key refused, the
length and counter limits, and 3000 random Poly1305 inputs against a plain
big-number implementation written in the test. Each test that matters has a
planted bug in `stack/controls.py`.

Another implementation, on request (not part of the normal run). With the
`openssl` command line (3.x) and the test binary that `test.sh` builds:

    python3 stack/crypto/outside.py 3000 7 > cases.txt
    RATTLE_CRYPTO_CASES=cases.txt $STACK_OUT/crypto-tests --ignored

`outside.py` makes the cases with OpenSSL's own ChaCha20 and Poly1305, joined by
the construction of RFC 8439 section 2.8, so the result does not come from this
crate. What was run for this change: 3000 valid cases (0 to 16 KiB, additional
data of 0 to 100 bytes) and 750 copies with one flipped bit; all agree. The
vectors in `src/rfc8439_vectors.rs` were compared with the text of RFC 8439,
field by field, and run through OpenSSL the same way.
Wycheproof's `chacha20_poly1305_test.json` was not run.

### Speed

`seal_in_place` of a 16 KiB record, built with `rustc -O`, on one core of an
AMD EPYC 9B45: about 630 MiB/s, 25 microseconds a record. ChaCha20 alone about
800 MiB/s and Poly1305 alone about 2250 MiB/s. It is plain scalar code, no
SIMD; that is enough for now and can be improved later.

## Next

A specification in AnTT and a proof that this code equals it come later, as the
plan says (`rfcs/0000-https.md`, steps 1 and 10). Until then the word for this
crate is "tested".
