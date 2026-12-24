# coilproto

This library reads and writes the wire format of Protocol Buffers. It was written and proved in Rattle by another project. It is here as it was there, and [postcard](../postcard/README.md) uses its numbers: both formats write a number as the same varint, 7 bits in each byte, the lowest first.

| | |
|---|---|
| Origin | [iluebbe/coilproto](https://github.com/iluebbe/coilproto) |
| Commit | `d060e380b7cb191b413326cb5909b7e6d1b017b1` |
| Licence | Apache-2.0, with the origin's own [LICENSE](LICENSE). Its NOTICE says: Copyright 2026 the coilproto authors. |
| What was taken | The whole folder `coilproto` of the origin: `src`, `specs`, `proofs` and `BUILD.bazel`. Its command line program, its scripts and its tests in Python were left there. |
| What was changed | Each file starts with a note that says where it came from. Without the note, each one has the bytes of the origin (VERIFIED, by a script that compared all 22 files). |
| What was added | This page |

## What is proved

| Function | What the proof says |
|---|---|
| `read_varint` | It gives a number and the bytes after it exactly when the bytes start with a varint of at most 10 bytes whose number is below 2^64. |
| `push_varint` | It appends a varint of the number, and the shortest one. |
| `fold` and `unfold` | One of them numbers the integers 0, -1, 1, -2 and so on, and the other one goes back. |
| The rest | The functions for fields, for lists of numbers and for numbers of fixed size have contracts of the same kind, in [src](src). Nothing here uses them. |

The specification is in [specs](specs). Every function is `#[total]`: it does not panic, and it ends.

[Run 51435117070](https://github.com/cfigueiroa/guizo/actions/runs/51435117070) checked these proofs on 2026-12-23 with the published compiler of this project, and ran the tests that came with the library. The proofs were accepted and the tests pass (MEASURED).

## What was not checked here

- **That the specification is the one of Protocol Buffers.** The origin compares its program with a separate reader and writer in Python. This project did not run that comparison. For varints, the [comparison of messages](../messages/README.md#how-it-was-compared-with-rust) with the Rust crate `postcard` covers the same bytes.
- **Its speed.**

## Using it

```python
deps = ["//coilproto"],  # in the BUILD.bazel of the program
```

```rust
use coilproto::{push_varint, read_varint};
```
