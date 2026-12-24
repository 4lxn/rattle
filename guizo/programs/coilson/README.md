# coilson

This library reads JSON into a tree and writes a tree as JSON. It was written and proved in Rattle by another project. It is here as it was there, and [messages](../messages/README.md) uses it for the lines that people read.

| | |
|---|---|
| Origin | [iluebbe/coilson](https://github.com/iluebbe/coilson) |
| Commit | `21ad7073eb4210c91eb3564391a5488dfbb6db36` |
| Licence | Apache-2.0, with the origin's own [LICENSE](LICENSE). Its NOTICE says: Copyright 2026 the coilson authors. |
| What was taken | The whole folder `coilson` of the origin: `src`, `specs`, `proofs` and `BUILD.bazel`. Its command line program, its scripts and its other tests were left there, and so was the archive with the JSONTestSuite. |
| What was changed | Each file starts with a note that says where it came from. Without the note, each one has the bytes of the origin (VERIFIED, by a script that compared all 33 files). |
| What was added | This page |

## What is proved

| Function | What the proof says |
|---|---|
| `read` | It gives the tree that the text is by [specs/Read.antt](specs/Read.antt), and `None` if the text is none, if a string in it is not UTF-8, or if more than 128 arrays and objects are open at once. |
| `write` | It gives the text of the tree by [specs/Write.antt](specs/Write.antt), with no spaces. If the tree is no deeper than 128, `read` gives the same tree back from it. |
| `Json::get` | It gives the last member with that name. |
| `Number` | It keeps a number as it was written, and gives it as a `u64`, an `i64` or an `f64`. |

Every function is `#[total]`: it does not panic, and it ends.

[Run 51435117070](https://github.com/cfigueiroa/guizo/actions/runs/51435117070) checked these proofs on 2026-12-23 with the published compiler of this project, and ran the tests that came with the library. The proofs were accepted and the tests pass (MEASURED).

## What was not checked here

- **That the specification is JSON.** The origin runs its program on the JSONTestSuite and compares it with Python's `json` and with `serde_json`. This project did not run that comparison. It compared only the lines of its own messages with those of `serde_json` ([how](../messages/README.md#how-it-was-compared-with-rust)).
- **Its speed.**

The origin says where the library and `serde_json` differ. A number of any size is a number here, `1e400` too, and arrays and objects may be one level deeper. Neither matters for the messages.

## Using it

```python
deps = ["//coilson"],  # in the BUILD.bazel of the program
```

```rust
let tree = coilson::read(b"{\"nonce\":7}")?;
```
