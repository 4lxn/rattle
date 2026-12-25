<!-- Written by `python3 guizo/tools/run.py refresh` from guizo/registry/features.toml. A change by hand goes there. -->

# What works today

This page has 136 things that you may look for in a language. 106 work, 9 work in part, and 21 are not there yet.

| State | What it takes |
|---|---|
| works | A test in this repository uses it, and that test passed in a public run. |
| partly | A part of it is there. The note says which. |
| not yet | It is not there. The row names an issue, or the page that says so, or nothing when nobody wrote about it. |

A test shows what it tried, and no more. The rarer methods and the corners of a thing may still be missing, and what is not on this page is not promised. [Known limitations](KNOWN_LIMITATIONS.md) has the faults that are open, and [What is guaranteed](GUARANTEES.md) says what is proved and what is only tested.

Most of this is not our work. Of the 106 that work, 83 came with Rattle, which Anthropic wrote, 11 were made here, and 12 came from other projects. The column **From** says it for each row.

`registry-check` compares this list with the tree on every change. It fails when a file that a row names is gone or no longer has the text that shows the thing, when the test is not among those that passed in the last record, and when something that is said to be missing has come in. The tests ran here:

| Run | What it is |
|---|---|
| [original-tests](https://github.com/cfigueiroa/guizo/actions/runs/51791210881) | Rattle's own tests, with the compiler that the site offers. [Record](../measurements/original-tests-run-51791210881.json) |
| [antt-suite](https://github.com/cfigueiroa/guizo/actions/runs/51762147114) | The tests of AnTT, the checker. [Record](../measurements/antt-suite-run-51762147114.json) |
| [programs](https://github.com/cfigueiroa/guizo/actions/runs/51729082800) | The programs of `guizo/programs`, proved and compared with others. [Record](../measurements/programs-run-51729082800.json) |
| [toolchain](https://github.com/cfigueiroa/guizo/actions/runs/51823316823) | The compiler, installed and used as its page says. [Record](../measurements/toolchain-run-51823316823.json) |
| [stack](https://github.com/cfigueiroa/guizo/actions/runs/51841229286) | The libraries of `guizo/stack`, tested and not proved. [Record](../measurements/stack-run-51841229286.json) |
| [async](https://github.com/cfigueiroa/guizo/actions/runs/51833456690) | The runtime of `guizo/stack/runtime`. [Record](../measurements/async-run-51833456690.json) |
| [cargo](https://github.com/cfigueiroa/guizo/actions/runs/51834811494) | The command of `guizo/cargo`. [Record](../measurements/cargo-run-51834811494.json) |

## The language

| What | State | Shown by | From | Note |
|---|---|---|---|---|
| `match` with guards, bindings and slice patterns | works | [`//tests/language/patterns:patterns_test`](../../rattle/tests/language/patterns/src/main.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| `let ... else` | works | [`//tests/arrays/lent:lent_test`](../../rattle/tests/arrays/lent/main.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| Labels, and `break` with a value | works | [`//tests/language/forms/detours:detours_test`](../../rattle/tests/language/forms/detours/main.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| `?` and a `main` that returns a `Result` | works | [`//tests/first_programs/bank:bank_test`](../../rattle/tests/first_programs/bank/src/main.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| The type `!` | works | [`//tests/main:never_test`](../../rattle/tests/main/never.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| `const fn`, statics and `repr(u8)` | works | [`//tests/language/constants:constants_test`](../../rattle/tests/language/constants/src/main.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| `#[derive]` of the usual traits | works | [`//tests/language/derives/total_order:total_order_test`](../../rattle/tests/language/derives/total_order/main.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| `macro_rules!` | works | [`//tests/language/macros/rules:rules_test`](../../rattle/tests/language/macros/rules/src/main.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| `env!` | works | [`//tests/language/macros/variables:variables_test`](../../rattle/tests/language/macros/variables/src/main.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| `offset_of!` | works | [`//tests/language/macros/offsets:offsets_test`](../../rattle/tests/language/macros/offsets/main.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| `#[cfg]` | works | [`//tests/dialect/conditions:conditions_test`](../../rattle/tests/dialect/conditions/src/main.rs) | [Rattle](https://github.com/anthropics/rattle) | |
| Raw strings, byte strings and nested comments | works | [`//tests/language/lexical:lexical_test`](../../rattle/tests/language/lexical/src/main.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| Raw pointers | works | [`//tests/dialect/raw_writes:raw_writes_test`](../../rattle/tests/dialect/raw_writes/src/main.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| A panic when a sum overflows | works | [`//tests/dialect/panics:add_test`](../../rattle/tests/dialect/panics/add.rt) | [Rattle](https://github.com/anthropics/rattle) | A panic ends the process. Nothing unwinds, and no destructor runs. |
| Files that end in `.rs` | works | [`//tests/dialect/rs_files:rs_files_test`](../../rattle/tests/dialect/rs_files/src/main.rs) | [Rattle](https://github.com/anthropics/rattle) | The dialect is close to Rust, and not all of it. Expect to edit what you bring. |
| Procedural macros | not yet | [what says so](../../rattle/docs/REFERENCE.md) | | |
| `union`, `static mut` and `repr(packed)` | not yet | [what says so](../../rattle/docs/REFERENCE.md) | | |
| `asm!` | not yet | [what says so](../../rattle/docs/REFERENCE.md) | | There are whole functions in assembly instead, in [C and Rust](#c-and-rust). |
| `include_bytes!` | not yet | [what says so](../../rattle/docs/REFERENCE.md) | | |

## Types and traits

| What | State | Shown by | From | Note |
|---|---|---|---|---|
| Generic types with constants in them | works | [`//tests/arrays/owned:owned_test`](../../rattle/tests/arrays/owned/src/main.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| Generic associated types, and `for<'a>` bounds | works | [`//tests/language/binders:binders_test`](../../rattle/tests/language/binders/src/main.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| `impl Trait`, taken and returned | works | [`//tests/dialect/returned:returned_test`](../../rattle/tests/dialect/returned/src/main.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| Trait objects, and turning one into its supertrait | works | [`//tests/dialect/upcasts:upcasts_test`](../../rattle/tests/dialect/upcasts/src/main.rs) | [Rattle](https://github.com/anthropics/rattle) | |
| `Any`, and getting the type back | works | [`//tests/dialect/downcasts:downcasts_test`](../../rattle/tests/dialect/downcasts/src/main.rs) | [Rattle](https://github.com/anthropics/rattle) | |
| Closures, boxed and called once | works | [`//tests/dialect/once:once_test`](../../rattle/tests/dialect/once/src/main.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| Operators for your own types | works | [`//tests/language/operators:operators_test`](../../rattle/tests/language/operators/src/main.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| Destructors, and values that must be used up | works | [`//tests/programs/linear:linear_test`](../../rattle/tests/programs/linear/src/main.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| More than one impl of a trait for a type, each with a name | works | [`//tests/language/named_impls:named_impls_test`](../../rattle/tests/language/named_impls/src/main.rt) | [Rattle](https://github.com/anthropics/rattle) | Rust does not have this. |
| Pinned borrows, `&pin mut` | works | [`//tests/language/pins/inferred:inferred_test`](../../rattle/tests/language/pins/inferred/src/main.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| A check, while it builds, of types that grow without end | not yet | [what says so](../../rattle/docs/REFERENCE.md) | | A generic type that is too large, or that contains itself, may build and then stop the program as it runs, even a proved one. |

## Async

| What | State | Shown by | From | Note |
|---|---|---|---|---|
| `async fn` and `.await` | works | [`//tests/language/futures/app:app_test`](../../rattle/tests/language/futures/app/src/main.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| `async fn` in a trait | works | [`//tests/language/hidden/stores:stores_test`](../../rattle/tests/language/hidden/stores/src/main.rs) | [Rattle](https://github.com/anthropics/rattle) | |
| Cancelling a future by dropping it, with a contract | works | [`//tests/programs/cancel:cancel_test`](../../rattle/tests/programs/cancel/src/main.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| `Waker` | works | [`//tests/library/values:waker_test`](../../rattle/tests/library/values/waker.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| Futures in boxes, run by a small executor | works | [`//tests/dialect/executor:executor_test`](../../rattle/tests/dialect/executor/src/main.rs) | [Rattle](https://github.com/anthropics/rattle) | |
| A runtime with timers and sockets | works | [`reconnect`](../../guizo/stack/runtime/examples/reconnect/main.rs) | [open-rattle](https://github.com/openrattleorg/rattle) | One thread. It is tested, and only its queue of tasks is proved. A task that panics ends the whole program. |
| `async` closures that lend what they hold | not yet | [what says so](../../rattle/docs/REFERENCE.md) | | |

## Collections, text and numbers

| What | State | Shown by | From | Note |
|---|---|---|---|---|
| `Vec` | works | [`//tests/library/vec:joined_test`](../../rattle/tests/library/vec/joined.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| `HashMap` and its entries | works | [`//tests/library/collections:tables_test`](../../rattle/tests/library/collections/tables.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| `BTreeMap` | works | [`//tests/library/collections:trees_test`](../../rattle/tests/library/collections/trees.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| `HashSet` and `BTreeSet` | works | [`//tests/library/hints:sets_test`](../../rattle/tests/library/hints/sets.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| `VecDeque` | works | [`//tests/library/queues:wrapped_test`](../../rattle/tests/library/queues/wrapped.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| `BinaryHeap` | works | [`//tests/library/collections:methods_test`](../../rattle/tests/library/collections/methods.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| Sorting | works | [`//tests/library/sorting:sorts_test`](../../rattle/tests/library/sorting/sorts.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| Iterators and their adapters | works | [`//tests/library/iterators:methods_test`](../../rattle/tests/library/iterators/methods.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| Strings: searching, splitting, UTF-8 | works | [`//tests/library/text:parts_test`](../../rattle/tests/library/text/parts.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| Formatting: `{:?}`, `{:#?}`, widths, precision | works | [`//tests/library/formatting:printing_test`](../../rattle/tests/library/formatting/printing.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| Reading numbers from text | works | [`//tests/library/parsing:integers_test`](../../rattle/tests/library/parsing/integers.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| Integers of up to 128 bits | works | [`//tests/library/wide:arithmetic_test`](../../rattle/tests/library/wide/arithmetic.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| Floating point, with `exp` | works | [`//tests/library/floats:exp_test`](../../rattle/tests/library/floats/exp.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| `Rc` and `RefCell` | works | [`//tests/library/pointers:rc_test`](../../rattle/tests/library/pointers/rc.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| Errors in a box, and getting them back | works | [`//tests/library/errors:downcasts_test`](../../rattle/tests/library/errors/downcasts.rs) | [Rattle](https://github.com/anthropics/rattle) | |
| Vectors of numbers, `std::simd` | works | [`//tests/library/simd:integers_test`](../../rattle/tests/library/simd/integers.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| Allocators of your own | partly | [`//library/arena/tests/vector:vector_test`](../../rattle/library/arena/tests/vector/src/main.rt) | [Rattle](https://github.com/anthropics/rattle) | `Vec` and `Box` take one. `String`, the maps, `VecDeque`, `Rc` and `Arc` do not. |
| Contracts for most of the library | not yet | [what says so](../../rattle/docs/REFERENCE.md) | | The library is proved safe. Few of its functions promise more than that, so a proof of yours may have nothing to lean on. |

## Files, time and threads

| What | State | Shown by | From | Note |
|---|---|---|---|---|
| Files and folders | works | [`//tests/files:files_test`](../../rattle/tests/files/src/main.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| Links and metadata | works | [`//tests/library/paths:tree_test`](../../rattle/tests/library/paths/tree.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| Buffered reading and writing | works | [`//tests/library/io:streams_test`](../../rattle/tests/library/io/streams.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| Pipes | works | [`//tests/library/io:pipes_test`](../../rattle/tests/library/io/pipes.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| Environment variables | works | [`//tests/library/process:variables_test`](../../rattle/tests/library/process/variables.rs) | [Rattle](https://github.com/anthropics/rattle) | They can be read, and not set. |
| Exit codes | works | [`//tests/library/process:exit_test`](../../rattle/tests/library/process/exit.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| Clocks and sleeping | works | [`//tests/library/time:clocks_test`](../../rattle/tests/library/time/clocks.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| Signals | works | [`//library/std/tests/system/signals:signals_test`](../../rattle/library/std/tests/system/signals/src/main.rt) | [Rattle](https://github.com/anthropics/rattle) | Seven of them. |
| Threads, also scoped ones | works | [`//tests/library/threads:handles_test`](../../rattle/tests/library/threads/handles.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| `Mutex`, `RwLock`, `Barrier` and `Once` | works | [`//tests/library/threads:locks_test`](../../rattle/tests/library/threads/locks.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| Channels | works | [`//tests/library/threads/dialect:channels_test`](../../rattle/tests/library/threads/dialect/channels.rs) | [Rattle](https://github.com/anthropics/rattle) | |
| Atomics | works | [`//tests/library/threads:atomics_test`](../../rattle/tests/library/threads/atomics.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| Thread locals | works | [`//tests/library/locals:plain_test`](../../rattle/tests/library/locals/plain.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| How many processors there are | works | [`//library/std/tests/system/processors:processors_test`](../../rattle/library/std/tests/system/processors/src/main.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| Starting another program | not yet | [what says so](../../rattle/library/std/README.md) | | There is no `Command`. `run_with_limit` does it by calling C. |
| `mmap` and `io_uring` | not yet | [what says so](../../rattle/docs/REFERENCE.md) | | |

## Networking

| What | State | Shown by | From | Note |
|---|---|---|---|---|
| IPv4 and IPv6 addresses | works | [`//tests/library/net:parsing_test`](../../rattle/tests/library/net/parsing.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| Messages of DNS | works | [`//library/std/tests/system/dns:messages_test`](../../rattle/library/std/tests/system/dns/messages.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| TCP | works | [`runtime::tests::net::many_streams_progress_at_once_on_one_thread`](../../rattle/library/third_party/rust/std/src/net/tcp.rt) | [Rattle](https://github.com/anthropics/rattle) | A test of [the async runtime](../stack/runtime/README.md) uses it, on one machine. No run of ours has asked for the tests of Rattle, which need a network of their own. |
| UDP | works | [`runtime::tests::udp::datagrams_keep_their_ends_and_name_their_sender`](../../rattle/library/third_party/rust/std/src/net/udp.rt) | [Rattle](https://github.com/anthropics/rattle) | The same as for TCP. |
| Looking up the name of a host | partly | [README.md](../../rattle/library/std/README.md) | [Rattle](https://github.com/anthropics/rattle) | The library does it. The test that asks a server needs a network of its own, and no run of ours has asked for it. |
| HTTP/1.1 | partly | [`http::tests::routes_match_whole_segments_first_route_wins`](../../guizo/stack/http/src/lib.rs) | [open-rattle](https://github.com/openrattleorg/rattle) | It reads requests, writes responses and finds the function for a path. It opens no socket. Tested, not proved. |
| HTTP/2 | partly | [`http2::tests::a_get_request_gets_its_response_over_one_connection`](../../guizo/stack/http2/src/lib.rs) | [open-rattle](https://github.com/openrattleorg/rattle) | The server's side of a connection, from bytes to bytes. It opens no socket. Tested, not proved. |
| WebSocket | partly | [`ws::tests::handshake::a_client_opening_is_accepted_by_the_server_and_its_answer_by_the_client`](../../guizo/stack/ws/src/lib.rs) | [open-rattle](https://github.com/openrattleorg/rattle) | Both sides of a connection, over any stream that reads and writes. It opens no socket. Tested, not proved. |
| TLS and QUIC | not yet | [issue 22](https://github.com/cfigueiroa/guizo/issues/22) | | |

## C and Rust

| What | State | Shown by | From | Note |
|---|---|---|---|---|
| Calling C | works | [`//tests/ffi/libc:libc_test`](../../rattle/tests/ffi/libc/src/main.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| Being called from C | works | [`//tests/ffi/called:called_test`](../../rattle/tests/ffi/called/src/main.rt) | [Rattle](https://github.com/anthropics/rattle) | The caller's program has no verdict. |
| A library for a program in C | works | [`//tests/ffi/library:c_main_test`](../../rattle/tests/ffi/library/main.c) | [Rattle](https://github.com/anthropics/rattle) | |
| A library for a program in Rust | works | [`//tests/ffi/rust/host:host_test`](../../rattle/tests/ffi/rust/host/main.rs) | [Rattle](https://github.com/anthropics/rattle) | |
| `#[repr(transparent)]` | works | [`//tests/ffi/transparent:transparent_test`](../../rattle/tests/ffi/transparent/src/main.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| Functions in assembly, proved against a contract | works | [`//tests/programs/assembly:assembly_test`](../../rattle/tests/programs/assembly/src/main.rt) | [Rattle](https://github.com/anthropics/rattle) | The processor needs AVX2. |
| A proof of the machine code of a program that calls C | not yet | [what says so](../../rattle/docs/REFERENCE.md) | | What the C promises is taken as an axiom, and the verdict names it. |
| `#[link]`, `extern "system"` and statics in `extern` blocks | not yet | [what says so](../../rattle/docs/REFERENCE.md) | | |

## Proofs

| What | State | Shown by | From | Note |
|---|---|---|---|---|
| A contract on a function, with a proof that the compiler writes | works | [`//tests/language/proved:proved_test`](../../rattle/tests/language/proved/src/main.rt) | [Rattle](https://github.com/anthropics/rattle) | The compiler cannot write every proof. You write the others in AnTT. |
| A contract on what a program reads and writes | works | [`//tests/programs/cat:cat_test`](../../rattle/tests/programs/cat/src/main.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| A contract on copying a file | works | [`//tests/programs/cp:cp_test`](../../rattle/tests/programs/cp/src/main.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| A promise that a program never panics | works | [`//tests/programs/cp:cp_test`](../../rattle/tests/programs/cp/src/main.rt) | [Rattle](https://github.com/anthropics/rattle) | It may still stop when memory runs out. |
| A promise that every function ends | works | [`//tests/programs/cancel:cancel_test`](../../rattle/tests/programs/cancel/src/main.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| A pattern matcher, proved and compared with `grep -E` | works | [`same-lines`](../../guizo/programs/print_matching_lines/src/main.rt) | Guizo | |
| A generated proof for all safe code | not yet | [what says so](../../rattle/docs/REFERENCE.md) | | The compiler names what it could not prove. |
| Proofs about time | not yet | [what says so](../../guizo/toolchain/README.md) | | A proof says nothing of how long a program takes, nor of what its time gives away. |

## The command `guizo`

| What | State | Shown by | From | Note |
|---|---|---|---|---|
| `guizo run`, for a file or a folder | works | [`run`](../../guizo/toolchain/try.sh) | Guizo | Without `--proved` it checks no proof, and says so. |
| `guizo prove`: a program only if its proof holds | works | [`prove`](../../guizo/toolchain/try.sh) | Guizo | |
| A refusal that names the broken promise | works | [`mistake`](../../guizo/toolchain/try.sh) | Guizo | |
| `guizo check`, and `--only` for one function | works | [`check-only`](../../guizo/toolchain/try.sh) | Guizo | |
| `guizo new` | works | [`page-write`](../../guizo/toolchain/try.sh) | Guizo | |
| A refusal of an axiom that nobody allowed | works | [`own-axiom`](../../guizo/toolchain/try.sh) | Guizo | |
| `guizo test` | works | [`test`](../../guizo/cargo/cargo-guizo) | [open-rattle](https://github.com/openrattleorg/rattle) | It comes with the version after v0.1.0-alpha.4, and works with that one from a clone of the repository. A test proves nothing. |
| Packages, and the commands of Cargo | partly | [`run-with-package`](../../guizo/cargo/cargo-guizo) | [open-rattle](https://github.com/openrattleorg/rattle) | Packages come from a folder, an archive or a git repository, and there is a lock file. Nothing comes from crates.io. `cargo-guizo` comes with the version after v0.1.0-alpha.4. |

## Tools

| What | State | Shown by | From | Note |
|---|---|---|---|---|
| Errors that show the line and what was expected | works | [`//tests/errors:bodies_test`](../../rattle/tests/errors/bodies.stderr) | [Rattle](https://github.com/anthropics/rattle) | |
| Building again only what changed | works | [`//tests/unproved:incremental_test`](../../rattle/tests/unproved/incremental.sh) | [Rattle](https://github.com/anthropics/rattle) | |
| Optimised builds, at O3 | works | [`//tests/arrays/lent:lent.o3_test`](../../rattle/tests/arrays/lent/main.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| `#[test]` and `#[should_panic]` | works | [`//tests/runner/headers:headers_test`](../../rattle/tests/runner/headers/src/lib.rt) | [Rattle](https://github.com/anthropics/rattle) | |
| A formatter | works | [`//tools/format/tests:format_tests_test`](../../rattle/tools/format/tests/src/lib.rt) | [Rattle](https://github.com/anthropics/rattle) | It is not in the archive that you install. |
| An interpreter that looks for undefined behaviour | works | [`//compiler/interpreter/tests:interpreter_tests_test`](../../rattle/compiler/interpreter/tests/src/lib.rt) | [Rattle](https://github.com/anthropics/rattle) | It is not in the archive that you install. |
| A language server for proofs | works | [`what_the_front_end_caught_is_a_diagnostic`](../../antt/crates/antt-lsp/src/tests.rs) | [Rattle](https://github.com/anthropics/rattle) | For AnTT, and not for the programs. It is not in the archive that you install. |
| Formatting proofs in the editor as `antt fmt` does | works | [`the_editor_formats_as_antt_fmt_does_and_says_why_it_does_not`](../../antt/crates/antt/tests/cli_fmt_operators.rs) | [Rattle](https://github.com/anthropics/rattle) | |
| Names in a debugger or a profile | partly | [REFERENCE.md](../../rattle/docs/REFERENCE.md) | [Rattle](https://github.com/anthropics/rattle) | Functions have names. There are no line numbers, and an inlined function shows as its caller. |
| A language server for programs | not yet | Nothing of it is in the tree | | There is one for proofs only. |

## Libraries for programs

| What | State | Shown by | From | Note |
|---|---|---|---|---|
| JSON, read and written | works | [`message-tests`](../../guizo/programs/coilson/src/lib.rt) | [coilson](https://github.com/iluebbe/coilson) | |
| Regular expressions | works | [`pattern-tests`](../../guizo/programs/coilregex/src/regex.rt) | [coilregex](https://github.com/iluebbe/coilregex) | |
| The wire format of Protocol Buffers | works | [`message-tests`](../../guizo/programs/coilproto/src/fixed.rt) | [coilproto](https://github.com/iluebbe/coilproto) | There is no compiler for `.proto` files. |
| SHA-256 | works | [`vectors`](../../guizo/programs/sha256/src/lib.rt) | [rattle-sha256](https://github.com/martinshane/rattle-sha256) | EXPERIMENTAL, and not for secrets. |
| The binary format of the crate `postcard` | works | [`same-messages`](../../guizo/programs/postcard/src/lib.rt) | Guizo | The parts that our messages need. |
| Facts about the machine, in JSON | works | [`same-facts`](../../guizo/programs/report_host/src/main.rt) | Guizo | |
| A command with a time limit | works | [`same-limits`](../../guizo/programs/run_with_limit/src/main.rt) | Guizo | It calls C, and its verdict names the three functions that it takes on trust. |
| CSV, read and written | works | [`csv::tests::a_record_written_is_read_back_as_the_same_fields`](../../guizo/stack/csv/src/lib.rs) | [open-rattle](https://github.com/openrattleorg/rattle) | Tested, not proved. |
| TOML, read | works | [`toml::tests::the_specification_example_reads`](../../guizo/stack/toml/src/lib.rs) | [open-rattle](https://github.com/openrattleorg/rattle) | Tested, not proved. |
| Dates, durations and time zones | works | [`datetime::tests::a_zone_file_and_its_rule_give_the_offset_at_each_instant`](../../guizo/stack/datetime/src/lib.rs) | [open-rattle](https://github.com/openrattleorg/rattle) | Tested, not proved. |
| gzip, zlib and DEFLATE, both ways | works | [`compress::tests::every_input_comes_back_from_inflate`](../../guizo/stack/compress/src/lib.rs) | [open-rattle](https://github.com/openrattleorg/rattle) | Tested, not proved. |
| JSON Pointer and JSON Patch | works | [`json::patch::tests::a1_adding_an_object_member`](../../guizo/stack/json/src/lib.rs) | [open-rattle](https://github.com/openrattleorg/rattle) | Tested, not proved. |
| A small SQL database in one file | works | [`db::stress_tests::index_is_rebuilt_after_commit_and_reopen`](../../guizo/stack/db/src/lib.rs) | [open-rattle](https://github.com/openrattleorg/rattle) | Tested, not proved. |
| An interface on a screen or in a browser | partly | [`ui::tests::rendered_html_parses_back_to_the_same_tree`](../../guizo/stack/ui/src/lib.rs) | [open-rattle](https://github.com/openrattleorg/rattle) | It makes the HTML of a page. Nothing of it runs in the browser or draws on a screen. Tested, not proved. |
| Encryption | not yet | [issue 21](https://github.com/cfigueiroa/guizo/issues/21) | | |
| A web server or a web framework | not yet | Nothing of it is in the tree | | |
| A client for PostgreSQL or Redis | not yet | Nothing of it is in the tree | | |

## Systems

| What | State | Shown by | From | Note |
|---|---|---|---|---|
| Programs for Linux on x86-64 | works | [`run-proved-crate`](../../guizo/toolchain/try.sh) | Guizo | The record of the run names the systems that it was tried on. |
| AnTT, the checker, on Linux on ARM64 | partly | [antt-recheck-run-50836164735-arm64.json](../../guizo/measurements/antt-recheck-run-50836164735-arm64.json) | Guizo | It built there and checked its library twice. Its tests have not run there, and the compiler does not go there. |
| Programs for ARM64 | not yet | [what says so](../../guizo/docs/GUARANTEES.md), [issue 27](https://github.com/cfigueiroa/guizo/issues/27) | | |
| macOS | not yet | [what says so](../../guizo/docs/KNOWN_LIMITATIONS.md) | | |
| Programs for Windows | not yet | [what says so](../../guizo/docs/KNOWN_LIMITATIONS.md) | | The repository checks out there. The compiler does not run there. |
