# SHA-256

This library was written and proved in Rattle by another project. It is here as it was there, so that the programs of this project can use it and nobody has to write it again.

**It is EXPERIMENTAL. Do not use it for secrets.** Nobody has shown that it takes the same time for every message of one length, and it leaves in memory what it read.

| | |
|---|---|
| Origin | [martinshane/rattle-sha256](https://github.com/martinshane/rattle-sha256) |
| Commit | `bd319e6cc852d661daab32e78f1e088259e488a0` |
| Licence | Apache-2.0, with the origin's own [LICENSE](LICENSE). The origin has no NOTICE file, and no file taken here names a copyright holder. |
| What was taken | `src`, `specs`, `proofs`, `lemmas` and `BUILD.bazel` |
| What was changed | Each file starts with a note that says where it came from. Without the note, each one has the bytes of the origin. |
| What was added | This page and the folder `mistakes` |
| Level | VALIDATED, in [ports.toml](../../registry/ports.toml) |

## What is proved

| Function | What the proof says |
|---|---|
| `digest` | For every message shorter than 2^61 bytes, the 32 bytes that it returns are `sha256` of the message, as [specs/Lib.antt](specs/Lib.antt) defines it. |
| `Sha256::new`, `update` and `finalize` | They take a message in pieces. [Streaming.antt](lemmas/Streaming.antt) shows that the pieces give the digest of the whole message, wherever it was cut. The whole message has to be shorter than 2^61 bytes here too. |
| `compress` | It does to the state what the specification says for one block. |

Every function of the library is marked `#[total]`: it does not panic, and it ends. The limit of 2^61 bytes is the one of the standard, which says 2^64 bits. A program that uses the library has to show that its message is under the limit, or it is not proved.

[Run 51246766775](https://github.com/cfigueiroa/guizo/actions/runs/51246766775) checked these proofs on 2026-12-23, with the compiler that this project had built from source, and ran the 22 tests that came with the library. The proofs were accepted and the tests pass (MEASURED).

That makes the library VALIDATED, and not PROVEN, in the words of the [porting policy](../../docs/PORTING_POLICY.md#what-a-port-may-be-called). PROVEN asks for a specification that was reviewed and for a proof that was checked from source. No person has reviewed this specification yet, and the compiler came from an earlier run.

## How the specification was checked

A proof says that the code does what the specification says. It cannot say that the specification is SHA-256. This was looked at on 2026-12-23:

- **It was read against the standard**, FIPS 180-4: the padding, the order of the bytes, the schedule, the rounds, the sum after them and the way from one block to the next. The functions on single words are not in this folder. They come from Rattle, in [Sha256.antt](../../../rattle/logic/semantics/denotation/src/Sha256.antt), and were read as well. No difference was found (VERIFIED). A language model did this reading. No person has done it yet.
- **The constants were worked out again.** The standard takes them from the roots of the first prime numbers. A script worked them out from there. The 8 words of the first state and the 64 constants of the rounds are the same in the code and in the specification (VERIFIED).
- **Nothing is taken for granted in these files.** They have no axiom, no hole, and no function that is left without a proof (VERIFIED, by a search and by reading).
- **The answers were compared with another program's.** [`print_sha256`](../print_sha256/src/main.rt) and Python's `hashlib` give the same digest for each of 3,205 messages (MEASURED, [record](../../measurements/programs-run-51248747422.json)). By the proof, the specification gives those digests too.

## What is not proved

- **That the time does not depend on the message.** It cannot be proved in Rattle today ([KNOWN_LIMITATIONS.md](../../docs/KNOWN_LIMITATIONS.md)). In the source, no branch and no index depends on the bytes of the message, only on its length (VERIFIED, by reading). Nobody has looked at what the compiler makes of it.
- **That nothing stays in memory.** The code does not wipe its buffers or its state.
- **Its speed.** It works one word at a time, without the processor's own instructions for SHA-256, and was not measured here.
- **The tools under the proof.** The compiler, the checker of proofs, Linux and the machine are trusted, as for [the other programs](../README.md#what-is-not-proved).

The origin says more about itself, and nothing on this page rests on it.

## The mistakes

Each file in `mistakes` changes one place of the library: a constant, a rotation, the padding, the place where a message is cut. The proof has to refuse every one of them, for the reason that the file names. [The page of the programs](../README.md#adding-a-mistake) says how that works. [Run 51248747422](https://github.com/cfigueiroa/guizo/actions/runs/51248747422) refused all eleven on 2026-12-23 (MEASURED, [record](../../measurements/programs-run-51248747422.json)). All but one, `majority-of-two-pairs`, are changes that the origin tried on its own copy and lists in its `MUTATIONS.md`.

## Using it

[print_sha256](../print_sha256/src/main.rt) is the program here that uses it. A program names the library and copies nothing:

```python
deps = ["//sha256"],  # in the BUILD.bazel of the program
```

```rust
use sha256::digest;
```
