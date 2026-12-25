# Libraries for programs

These libraries are tested, not proved. They read and write common formats, read and write HTTP, keep a small database, and make web pages. All of them come from [Open Rattle](https://github.com/openrattleorg/rattle), another fork of Rattle, and its contributors wrote them.

They are ordinary Rust, in the part of the language that the compiler of Guizo takes, and use only the standard library. A program that uses one is built and not proved: nothing here has a contract, and `guizo prove` takes one crate. Where a comment in a source says that something is proved, it speaks of the origin, and nobody checked that here. For JSON with a proof, see [coilson](../programs/coilson/README.md).

They are EXPERIMENTAL. No person of this project has audited them, and `http`, `http2` and `ws` read what strangers send.

## What is here

Each crate was built from one source with two compilers, the published one of this project and `rustc`, and its tests ran with both.

| Library | What it does | Tests that pass with Guizo | With `rustc` | Who wrote it |
|---|---|---|---|---|
| [`json`](json/src/lib.rs) | JSON values, read and written. JSON Pointer, JSON Patch, and a part of JSON Schema | 110 | 110 | noler-projects, PrivacyOnion, AlxcBTW, ABOY-lm, Simon.Driescher, Cassian433 |
| [`csv`](csv/src/lib.rs) | CSV, read in pieces of any size and written | 36 | 36 | PrivacyOnion |
| [`toml`](toml/src/lib.rs) | A reader of TOML 1.0, for settings | 30 | 30 | PrivacyOnion |
| [`datetime`](datetime/src/lib.rs) | Dates, times, time zones and durations, and the date formats of the web | 28 | 28 | PrivacyOnion, THEMAN, AlxcBTW, ABOY-lm, noler-projects |
| [`compress`](compress/src/lib.rs) | DEFLATE, gzip and zlib, both ways, with a limit on the output | 57 | 57 | Farouk Umar, PrivacyOnion, noler-projects, David Niessen, AlxcBTW |
| [`http`](http/src/lib.rs) | HTTP/1.1: reads requests, writes responses, and finds the function for a path. It opens no socket | 65 | 65 | AlxcBTW, noler-projects, Alec Fritsch, PrivacyOnion, David Niessen, ZeroTrustZein, ajvikram |
| [`http2`](http2/src/lib.rs) | HTTP/2: header compression, frames, streams, and the server's side of a connection. It opens no socket | 36 | 36 | noler-projects, virp-mta, AlxcBTW |
| [`ws`](ws/src/lib.rs) | WebSocket (RFC 6455): the opening, frames, messages and compression, for both sides of a connection. It opens no socket | 156 | 156 | PrivacyOnion, Farouk Umar, AlxcBTW, noler-projects, Alec Fritsch |
| [`db`](db/src/lib.rs) | A small SQL database in one file | 82 | 82 | ABOY-lm, tony-aikit, PrivacyOnion, noler-projects |
| [`no-panic`](no-panic/src/lib.rs) | Finds the places in a source file that can panic | 15 | 15 | AlxcBTW |
| [`ui`](ui/src/lib.rs) | Web pages as a tree of elements: HTML, the difference between two trees, styles | 85 | 96 | noler-projects, PrivacyOnion, THEMAN, AlxcBTW, David Niessen, virp-mta, ABOY-lm, Novatory, ethaenall |
| [`ui-primitives`](ui-primitives/src/lib.rs) | The parts of a page, such as menus, dialogs and tables, with the keyboard and for screen readers | 140 | 140 | noler-projects, THEMAN, ABOY-lm, Fabian, David Niessen |
| [`ui-charts`](ui-charts/src/lib.rs) | Line, bar and pie charts as SVG, with a table for screen readers | 14 | 14 | noler-projects |

These are the results of [run 51841229286](https://github.com/cfigueiroa/guizo/actions/runs/51841229286) on 2026-12-25, with Guizo v0.1.0-alpha.4 and `rustc` 1.99.0-nightly of 2026-08-14 (MEASURED). No test failed with either. The names are those of the commits that touched the `src` folder of each library, as the history of the origin has them, without its bots.

The 11 tests of `ui` that only `rustc` runs carry a condition of the origin, `#[cfg(panic = "unwind")]`, which leaves them out of a build with Rattle. Seven start another program, which the library of Guizo can't do yet. Three make a link to a folder, and one tests a helper of the others. No other test ends in another way, or exists in one build only.

## Using them

You need [the toolchain](../toolchain/README.md) and a checkout of this repository. [`build.sh`](build.sh) builds a program with the libraries that you name, and checks no proof:

```sh
guizo/stack/build.sh guizo/stack/examples/csv_to_json.rs csv_to_json csv json
printf 'name,city\nAna,Recife\n' | ./csv_to_json
```

This prints `{"name":"Ana","city":"Recife"}`. [The example](examples/csv_to_json.rs) is 65 lines. A test builds it with both compilers and compares what they say, for good input and for bad.

The first lines of `src/lib.rs` of each library say what it promises and where it stops. The origin has a longer page for each: they are in [its folder `stack`](https://github.com/openrattleorg/rattle/tree/a0582d826dd6f805ca2345c12ac156852eceab3c/stack), at the commit that was taken.

## What was taken and what was not

Open Rattle has 65 crates there. 32 of them do cryptography or use a crate that does, and this project has not decided about those. The other 33 were built and tested in [run 51824366384](https://github.com/cfigueiroa/guizo/actions/runs/51824366384), with Guizo v0.1.0-alpha.3. A crate comes in only if it builds, all of its tests pass, and the same holds for what it uses.

None of the thirteen that came in has a cipher or random numbers of its own, and one has a cryptographic hash. `ws` has a SHA-1, in [`src/sha1.rs`](ws/src/sha1.rs), because RFC 6455 makes the first answer of a server with it. That answer shows that the server read the request, and protects nothing. SHA-1 is broken, so the module is private to the crate, and nothing outside it can call it. The random numbers that a client needs come from its caller. Encryption is the work of what carries the connection, and nothing here does it. `compress` has the checksums of its formats, CRC-32 and Adler-32, and `db` and `ui` have FNV-1a. In `db` it finds a damaged file, and not one that somebody changed on purpose. In `ui` it makes names. Some tests make their input with a generator that starts from a fixed number.

| Crate | Why it is not here |
|---|---|
| `image` | All of its 42 tests pass. Its JPEG part says that it follows the code of libjpeg step by step, and names no licence of libjpeg. A person has to look at that first. |
| `ui-state` | The library builds, and its tests do not: [a function is no `Any`](missing/function_as_any.rs). They meet that error each time that they give a function as a component, which is how the library is used. |
| `ui-web`, `ui-desktop` | They use `ui-state`. |
| `ui-terminal`, `bindgen`, `lsp` | [No `std::process::Command`](missing/process.rs). |
| `jobs`, `docs`, `server` | The libraries build. Some of their tests start a program, so none of their tests build. |
| `log`, `metrics`, `middleware` | 2, 2 and 1 of their tests fail, because [nothing can catch a panic](missing/catch_unwind.rs). They use `server` too. |
| `files` | All of its 50 tests pass, and it uses `server`. |
| `gpu` | [No `extern "system"`](missing/extern_system.rs). |
| `foreign` | It is empty on Linux. |
| `cbindgen`, `deploy`, `gpu-core` | They pass. They are for exporting to C, for cloud hosts and for `gpu`, and nothing here needs them yet. |

[`runtime`](runtime/README.md), for asynchronous programs, came in by itself, with a page of its own. One of its tests fails here, because nothing can catch a panic, and that page says what follows from it.

## What the compiler lacks

Each program in [`missing/`](missing) is the smallest one that shows something that `rustc` takes and Guizo doesn't. A test asks for the same answer each time, so the day that the compiler learns one, the test says so.

| Program | What Guizo says | What Open Rattle did |
|---|---|---|
| [process.rs](missing/process.rs) | Nothing is named `Command` | [Commit 5af1825b](https://github.com/openrattleorg/rattle/commit/5af1825b57a624d4e40808028a68f3f82aabf805) adds the types, and still starts no program: the model of Linux leaves `fork` and `execve` out |
| [function_as_any.rs](missing/function_as_any.rs) | A function's type doesn't implement `Any` | [Commit e675a650](https://github.com/openrattleorg/rattle/commit/e675a6501864145c9c67866738bf25a109310b82) |
| [extern_system.rs](missing/extern_system.rs) | Not supported yet | [Commit 57315e14](https://github.com/openrattleorg/rattle/commit/57315e1454214fe63cdead4605e56b8447a6c03c) |
| [catch_unwind.rs](missing/catch_unwind.rs) | It builds, and the panic ends the program | Nothing: a panic ends the program there too |

## Following the origin

| | |
|---|---|
| Origin | [openrattleorg/rattle](https://github.com/openrattleorg/rattle), folder `stack` |
| Commit | `a0582d826dd6f805ca2345c12ac156852eceab3c` |
| Licence | Apache-2.0, with the origin's [LICENSE](LICENSE). Copyright 2026 Open Rattle contributors. |
| What was changed | Each source starts with a note of where it came from. In one file, `toml/src/tests.rs`, a comment stands after three example addresses, because a check of this project asks for it. |

[`take.py`](take.py) writes the files from a checkout of the origin, with their notes. With `--check` it compares every file, and the workflow [`stack`](../../.github/workflows/stack.yml) does that on each run. To take a newer commit, change `COMMIT` there, run it, and run the tests.
