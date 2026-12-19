# rattle-crypto

SHA-2 (256/512), HMAC, and constant-time compare for Rattle.

One package, two rungs:
- **Rung 1 (`proved = false`)** — compiles, proved safe, not yet proved correct.
- **Rung 2** — contracts that state the properties and prove them.

## What is here

| Module | Function | Notes |
|---|---|---|
| `sha2` | `sha256(bytes) -> [u8;32]`, `sha512(bytes) -> [u8;64]` | FIPS 180-4 |
| `sha2` | `Sha256::new/update/finish` | Streaming: TLS records and large uploads |
| `hmac` | `hmac_sha256(key, msg) -> [u8;32]` | RFC 2104 |
| `ct` | `eq(a, b) -> bool` | Constant-time equality — the one function a crypto library gets wrong most often (timing leaks) |

## Honest status

Rung 1. The SHA-2 compression round is the part most worth proving: it is
where a subtle bug (a wrong rotation constant, a missing `and` mask) hides
behind a plausible output. Rung 2 will state `sha256(x)` agrees with the
reference vector for every input length in 0..=1024 and prove it.

## Tests

`tests/` runs against the FIPS 180-4 / RFC 2104 vectors. A pass means the
implementation is *correct on the vectors*, not that it is *proved correct* —
the proof is rung 2.
