# What this fork changes in upstream's files

Open Rattle adds files freely, but every file it **edits, renames or deletes** from [anthropics/rattle](https://github.com/anthropics/rattle) is listed here with the reason. Each one can conflict when we merge upstream, and Apache 2.0 section 4(b) asks that changed files say so.

Rules:

- Prefer a new file to an edit of an upstream file: wrap, don't edit.
- An edit, rename or delete of an upstream file adds or updates its row here in the same PR. `.github/scripts/fork_changes.py` checks this list against the real diff from upstream.
- When upstream takes one of these changes, the row goes away.

| File | Change | Why |
|---|---|---|
| `AGENTS.md` | edited | Point agents at this fork's process and checks |
| `CLAUDE.md` | edited | This fork's merge rules: topic branch, PR, CI, merge commit |
| `NOTICE` | edited | Upstream's notice kept; a paragraph saying this is a community fork added |
| `README.md` | edited | Fork name, how to contribute, roadmap and governance links |
| `rattle/REPO.bazel` | edited | `tests/packages` is a module of its own (#69) |
| `rattle/docs/REFERENCE.md` | edited | How to use a package through cargo rattle (#69); `--target x86_64-windows`, which `build` refuses, the files `NAME.windows.rt` and `link` through the program `link_windows`, with the Windows functions that it imports (#294); a Windows `rattle` reads a root given with `\`, and `#![targets]` may list `x86_64-windows`, and what a crate with no such line supports, and what `std` supports on Windows (#291); a step that lays out a crate checks its `#![targets]` against `--target` (#294); a table of how a process ends (a panic prints a message, running out of room and a refused `spawn` print nothing), and to use `Builder::spawn` to stay alive; what `as` does in `rattle build --unproved` and with `--lossy-casts` |
| `rattle/docs/GUIDE.md` | edited | Say what `as` does in `rattle build --unproved` |
| `rattle/examples/zlib/benchmark/README.md` | edited | Document the warm-up for large files (#90) |
| `rattle/examples/zlib/benchmark/time-batch.js` | edited | Warm up even when every partner file is at least 12 MiB (#90) |
| `rattle/library/std/README.md` | edited | Say the resolver keeps a nameserver whose IPv6 address has a zone (#148, #105); a refused `spawn` ends silently, so use a `Builder` |
| `rattle/library/std/src/net/dns/settings.rt` | edited | Read a nameserver's zone as its scope id instead of skipping the line (#148, #105) |
| `rattle/library/std/tests/system/dns/messages.rt` | edited | Test a nameserver with a zone (#148) |
| `rattle/library/std/tests/system/dns/messages.txt` | edited | Expected output for that test (#148) |
| `antt/.gitignore` | edited | Ignore the marker files the tool self-tests use |
| `antt/Cargo.lock` | edited | Dependency for reading the macOS build id; `antt-meter` uses `antt-process-sys` on macOS and Windows |
| `antt/crates/antt-cli/src/lib.rs` | edited | Include proof goals in project JSON reports on request (#127) |
| `antt/crates/antt-tactics/tests/calls.rs` | edited | Forbid unsafe code in the integration test crate |
| `antt/crates/antt-tactics/src/grind/shown.rs` | edited | Show inputs before derived subterms in short counterexamples (#91) |
| `antt/crates/antt/tests/cli_no_module.rs` | edited | Test `lay_tree` idempotence for escaped and named blocks |
| `antt/crates/antt/tests/grind.rs` | edited | Check that a deciding field survives the value limit in text and JSON (#91); Windows: write the project file's paths with `/` (#289) |
| `antt/crates/antt/tests/cli_flags.rs` | edited | Check that report accepts the goals flag (#127); Windows: a cache folder that is absolute there (#289) |
| `antt/crates/antt/tests/cli_report_project.rs` | edited | Check project goals against file reports and over the cache (#127) |
| `antt/docs/tooling.md` | edited | Document how to read a project's goals in one run (#127) |
| `antt/README.md` | edited | macOS cache support, the gate CI runs, Linux and ARM64 notes |
| `antt/crates/antt-cli/src/lib.rs` | edited | `antt check` writes the project YAML templates a repository lacks |
| `antt/crates/antt/build.rs` | edited | Windows: ask the linker for a hash of the program, the build id there (#16) |
| `antt/crates/antt-elab/src/tests/modules.rs` | edited | Exercise the stack limit with and without incremental compilation and check the reason for refusal; Windows: links through `try_link`, names that Windows cannot hold left out, the built-in file only where the program has a build id (#16) |
| `antt/crates/antt-elab/src/interface.rs` | edited | Windows: read at a place with `seek_read` (#16) |
| `antt/crates/antt-elab/src/session/below.rs` | edited | Windows: hold a folder of parts open by its file id (`antt-process-sys`), so that a folder that a step replaced is seen there as on Unix (#16) |
| `antt/crates/antt-values/src/bitset.rs` | edited | Test `BitSet::add_up` at word and iteration widths |
| `antt/crates/antt-values/src/raw.rs` | edited | Windows: the five memory calls over `VirtualAlloc`, behind the code that Unix runs; a test in steps of 64 KiB; `Words` and `Cells` reserve their whole range there and commit it as they grow (#16) |
| `antt/docs/overview.md` | edited | Say this fork takes contributions and describe the macOS cache and process memory limit |
| `antt/crates/antt-core/tests/core/shown.rs` | edited | Skip the `/dev/full` case off Linux: macOS and Windows have none |
| `antt/crates/antt-core/tests/core/forged.rs` | edited | Windows: leave out file names that it does not have |
| `antt/crates/antt-core/tests/core/honest.rs` | edited | The same, and `mkfifo` |
| `antt/crates/antt-core/src/lib.rs` | edited | Windows: the proved kernel runs there too (#16) |
| `antt/crates/antt-core/tests/common/mod.rs` | edited | Windows: no `timeout` of coreutils |
| `antt/crates/antt-elab/Cargo.toml` | edited | Dependency for reading the macOS build id |
| `antt/crates/antt-elab/build.rs` | edited | Stamp the source state, so the cache can tell builds apart |
| `antt/crates/antt-elab/src/artifact.rs` | edited | Use the Mach-O `LC_UUID` as the build id on macOS (trusted base: the cache identity) |
| `antt/crates/antt-lsp/src/server.rs` | edited | No `..` in the URI of a definition (#43); read `file:/a` and `file://localhost/a` as local paths (#44) |
| `antt/crates/antt-ide/src/lib.rs` | edited | Let analyses share file observations during one import check (#832) |
| `antt/crates/antt-elab/src/ide.rs` | edited | Compare each analysis against shared source hashes and file types within one poll (#832) |
| `antt/crates/antt-lsp/src/server.rs` | edited | No `..` in the URI of a definition (#43); no answer for a position that the text does not have (#42) |
| `antt/crates/antt-lsp/src/position.rs` | edited | Bound repeated UTF-16 prefix scans on long lines with sparse checkpoints (#94) |
| `antt/crates/antt-lsp/src/server.rs` | edited | Reuse the line index across requests and unchanged saves (#94). Share one import check across open documents (#832) |
| `antt/crates/antt-lsp/src/info.rs` | edited | Reuse the main text's line map for diagnostics in `antt info` and `antt tokens` |
| `antt/crates/antt-lsp/src/tests.rs` | edited | Check UTF-16 positions on long lines and index replacement after edits (#94). Check that each answer indexes the main text once |
| `antt/crates/antt-elab/Cargo.toml` | edited | Dependency for reading the build id on macOS and Windows |
| `antt/crates/antt-elab/build.rs` | edited | Stamp the source state, so the cache can tell builds apart; on Windows as on macOS |
| `antt/crates/antt-elab/src/artifact.rs` | edited | Use the Mach-O `LC_UUID` as the build id on macOS, and the hash of `/Brepro` on Windows (trusted base: the cache identity) |
| `antt/crates/antt-lsp/src/server.rs` | edited | No `..` in the URI of a definition (#43) |
| `antt/crates/antt-lsp/src/server.rs` | edited | URIs of paths with a drive letter (#289); semantic tokens reject unopened documents |
| `antt/crates/antt-lsp/src/tests.rs` | edited | Tests for the changes to `server.rs` |
| `antt/crates/antt-lsp/src/tests.rs` | edited | Test for the URIs of paths with a drive letter (#289); test semantic tokens rejection for unopened documents |
| `antt/crates/antt-refiner/src/call.rs` | edited | Follows the rename of `con.rs` (#33) |
| `antt/kernels/judge/miri-checked` | edited | The record of the Miri run over the changed `raw.rs` (#16) |
| `antt/kernels/judge/src/conv.rs` | edited | Windows: a test of a heap larger than the kernel ever takes there is ignored (#16) |
| `antt/kernels/judge/src/raw.rs` | edited | Windows: the five memory calls over `VirtualAlloc`, behind the code that Unix runs; there the machine's memory is reserved whole and committed as the machine comes to it (#16) |
| `antt/kernels/proved/miri-checked` | edited | The record of the newest run |
| `antt/kernels/proved/store/src/raw.rs` | edited | Windows: `mmap`, `munmap` and `madvise` over `VirtualAlloc` and `VirtualFree`, behind the calls that Unix makes, so `antt-core` links there, and the bytes that may still be committed, so a heap grows as it is used (#16) |
| `antt/kernels/proved/store/src/hint.rs` | edited | Windows: what may still be committed limits a heap (#16) |
| `antt/kernels/proved/store/src/life/tests.rs` | edited | The test under `ulimit` is for Unix |
| `antt/kernels/proved/tests/ulimit.rs` | edited | These tests are for Unix |
| `antt/kernels/proved/store/src/raw/tests.rs` | edited | Tests of a large heap after a reset, and of the steps on Windows |
| `antt/mathlib/GUIDE.md` | edited | Say that the module for `Con` is `Names.Con_` (#33) |
| `antt/mathlib/third_party/mathlib/src/Names/Con.antt` | renamed to `Names/Con_.antt` | `CON` is a reserved name on Windows, so the file could not be checked out there (#33) |
| `antt/tools/agda2antt/src/emit/mod.rs` | edited | Override file names escape the characters Windows refuses (`*` as `%2A`) (#33) |
| `antt/tools/agda2antt/src/main.rs` | edited | Look overrides up by the escaped file name (#33) |
| `antt/third_party/cubical/overrides/Cubical.Hits.Pushout.Properties/pushout_iso*.antt` | renamed to `pushout_iso%2A.antt` | `*` cannot stand in a file name on Windows (#33) |
| `antt/port/cubical/overrides/Cubical.Hits.Pushout.Properties/pushout_iso*.antt` | renamed to `pushout_iso%2A.antt` | The link to the file above, renamed with it (#33) |
| `antt/third_party/cubical/src/Cubical/Hits/Pushout/Properties.antt` | edited | The comment naming the override file gives its new name (#33) |
| `antt/crates/antt-refiner/src/con.rs` | renamed to `constructors.rs` | `CON` is a reserved name on Windows, so the file could not be checked out there (#33) |
| `antt/crates/antt-refiner/src/lib.rs` | edited | Follows the rename of `con.rs` (#33) |
| `antt/crates/antt-process-sys/src/lib.rs` | edited | macOS process limits, resident size and physical memory; Windows: `pid_alive` by `OpenProcess`, the unix-only calls gated; the running program's image on Windows; what a process and the machine hold of memory there; who an open file or folder is (`file_id`); how many names a file has (`link_count`), so that `antt fmt` keeps hard links on Windows; `committed_bytes`, the private commit of the running process on Windows (#16) |
| `antt/crates/antt-meter/src/lib.rs` | edited | Read with `seek_read` on Windows. Watch process memory and set a default limit on Windows and macOS |
| `antt/crates/antt-meter/Cargo.toml` | edited | Use `antt-process-sys` for memory readings on macOS and Windows |
| `antt/crates/antt-appendvec/miri-checked` | edited | New Miri record for the Windows `reserve.rs` (Miri run by @AlxcBTW, #83); new Miri record for the commit by use (#289) |
| `antt/crates/antt-appendvec/src/reserve.rs` | edited | Windows: reserve and commit with `VirtualAlloc`; generalize the `TooLarge` diagnostic, the system calls behind a per-OS `sys` module; commit a table in chunks that grow from 256 KiB to 64 MiB, and an index tier exactly, so that commit charge follows use (#289) |
| `antt/docs/debug-only-checks.md` | edited | The `reserve.rs` row follows the release into the per-OS `sys` module |
| `antt/crates/antt/tests/cli_cache_on_trust.rs` | edited | Skip the `/dev/full` case off Linux |
| `antt/crates/antt/tests/cli_streams_that_cannot_be_written.rs` | edited | Skip the `/dev/full` and `ulimit -v` cases on macOS; Windows: leave out the case that needs a shell, and write an editor's URI (#289) |
| `antt/devloop.sh` | edited | `DEVLOOP_SERIAL=1`, so the landing gate fits a 16 GB free runner |
| `antt/docs/README.md` | edited | Index rows for the macOS build page, the first-proof tutorial and the Windows build id |
| `antt/devloop.sh` | edited | `DEVLOOP_SERIAL=1`, so the landing gate fits a 16 GB free runner; a Miri record as `miri.sh` writes it in this tree is taken |
| `antt/docs/README.md` | edited | Index rows for the macOS build page and the first-proof tutorial |
| `antt/tools/long-mismatches/long_mismatches.py` | edited | Self-test stand-ins signalled by a marker file, not an environment variable |
| `antt/tools/paste-back/paste_back.py` | edited | Same as above |
| `antt/tools/sketch-sweep/sweep.py` | edited | Its self-test passes on macOS |
| `antt/tools/par-tests/par_tests.py` | edited | Reject empty paths for `--ignored` and `--without` before running tests (#146) |
| `x86-model/x86-examples/nginx/run.sh` | edited | Stop the server only if the pid that the guest wrote is a process of this run (#97) |
| `x86-model/x86-examples/doom/run.sh` | edited | Keep the guest's frame names whole and out of `mv`'s options, and replace its links rather than follow them (#97) |
| `x86-model/x86-run/host.c` | edited | A forked runner drops the timers it copied, and `signal` is atomic, since `watch` reads it while the runner sets it (#136) |
| `x86-model/x86-run/timers.c` | edited | `forget_timers`, for a forked runner (#136) |
| `x86-model/x86-run/timers.h` | edited | Declare `forget_timers` (#136) |
| `antt/crates/antt-cli/src/lib.rs` | edited | `antt interface` replaces nothing at FILE or FILE.record but its own interface and record, or a link (#103) |
| `antt/crates/antt/tests/cli_interface.rs` | edited | A test for the change to `antt interface` (#103); Windows: leave out what needs links (#289) |
| `antt/docs/tooling.md` | edited | Say which files `antt interface` will not write over (#103) |
| `antt/docs/core-checker.md` | edited | The proved kernel runs on Windows too |
| `antt/crates/antt-cli/src/lib.rs` | edited | `antt help NAME` for no command is a usage error, as `antt NAME --help` is (#130) |
| `antt/crates/antt-cli/src/lib.rs` | edited | Help describes `--process-memory` on Windows and macOS |
| `antt/crates/antt/tests/cli_process_memory.rs` | edited | Run the process memory tests on macOS as well as Linux |
| `antt/crates/antt-cli/src/lib.rs` | edited | `antt info` takes a path with a drive letter (#289). `antt tokens` and `antt info` count columns from marks within long lines |
| `antt/docs/layout.md` | edited | Describe the memory limit on Windows and macOS; `antt-elab` links `antt-process-sys` on Windows (#16) |
| `antt/docs/packaging.md` | edited | What `antt-process-sys` asks on Windows and macOS, and of an open folder (#16) |
| `antt/crates/antt/tests/cli_flags.rs` | edited | A test for `antt help NAME` with no such command (#130) |
| `antt/README.md` | edited | The `Bag` example in the form `antt fmt` writes (#135) |
| `antt/docs/images/example-dark.svg` | edited | The `Bag` example in the form `antt fmt` writes (#135) |
| `antt/docs/images/example-light.svg` | edited | The `Bag` example in the form `antt fmt` writes (#135) |
| `antt/docs/primer/src/Snippets.antt` | edited | Drop three unused imports (#132) |
| `rattle/compiler/cli/rattle/src/inputs.rt` | edited | Hash only the value of `--env` that counts, the last (#122) |
| `rattle/logic/floats/antt-project.json` | edited | Enable the `char` and `string` extensions its mounted libraries use (#131) |
| `rattle/compiler/resolve/src/attributes.rt` | edited | `#[inline]` takes one lone word at most, and only once (#121) |
| `rattle/compiler/resolve/src/error.rt` | edited | Messages name `"win64"` among the accepted ABIs, and the message for a safe block names it (#294) |
| `rattle/compiler/resolve/src/headers.rt` | edited | Export `function_abi` for pointer types (#294) |
| `rattle/compiler/resolve/src/headers/extern_function.rt` | edited | Mark win64 imports and `extern "win64" fn` items in their signature (#294) |
| `rattle/compiler/resolve/src/headers/function.rt` | edited | Destructure `Foreign::Function` with `..` for its new field (#294) |
| `rattle/compiler/resolve/src/headers/lang.rt` | edited | `Win64Fn` is a struct lang item with one type parameter (#294) |
| `rattle/compiler/resolve/src/scope/implicit.rt` | edited | A `Win64Fn` holds a C-like pointer, which is not assumed unconditional (#294) |
| `rattle/compiler/resolve/src/scope/lifetime.rt` | edited | `extern "win64" fn(..)` in a type (#294) |
| `rattle/compiler/typeck/proofs/Answers/Message.antt` | edited | The hand proof of `pieces_of` has one more case, for the new `extern "win64" fn(` arm, and the names of later cases move by one (#294) |
| `rattle/compiler/typeck/src/checker/calls/function_values.rt` | edited | A win64 function used as a value is a `Win64Fn` that wraps the same `ExternFn` (#294) |
| `rattle/compiler/types/lang_items/src/expected.rt` | edited | How `Win64Fn` is declared (#294) |
| `rattle/compiler/types/proofs/Answers/Items.antt` | edited | One more lang item in the tag proof (#294) |
| `rattle/compiler/types/proofs/Answers/Lang.antt` | edited | One more lang item in the encoding proof (#294) |
| `rattle/compiler/types/specs/Closure/Mentions.antt` | edited | Parameters and sort of `Win64Fn` (#294) |
| `rattle/compiler/types/specs/Formats/LangLangItem.antt` | edited | `Win64Fn` in the list of lang items (#294) |
| `rattle/compiler/types/specs/Tags/LangLangItem.antt` | edited | Tag 172 for `Win64Fn` (#294) |
| `rattle/compiler/types/src/closed.rt` | edited | Sort and parameters of `Win64Fn` (#294) |
| `rattle/compiler/types/src/lang.rt` | edited | The lang item `Win64Fn`, 172, "win64_fn" (#294) |
| `rattle/library/core/src/ffi/function.rt` | edited | The struct `Win64Fn` (#294) |
| `rattle/third_party/rust/compiler/resolve/src/scope/ty.rt` | edited | Build `Win64Fn<fn(..)>` for `extern "win64" fn(..)` (#294) |
| `rattle/compiler/typeck/src/message.rt` | edited | `extern "win64" fn(..)` in the names of types (#294) |
| `rattle/compiler/types/proofs/Answers/Item/Signature.antt` | edited | The hand proofs of `Signature`'s decode and encode have one more step, for the new `is_win64` field (#294) |
| `rattle/compiler/types/specs/Formats/Items/ItemSignature.antt` | edited | Format of the new `is_win64` field (#294) |
| `rattle/compiler/types/src/item/members.rt` | edited | `Signature::is_win64` and `make_win64` (#294) |
| `rattle/compiler/types/src/item/signature.rt` | edited | New `is_win64` field, encoded after `is_extern_c` (#294) |
| `rattle/tests/errors/foreign/blocks.stderr` | edited | Expected message names `"win64"` (#294) |
| `rattle/tests/errors/foreign/definitions.stderr` | edited | Expected message names `"win64"` (#294) |
| `rattle/tests/errors/foreign/pointers.stderr` | edited | Expected text of the two layout messages (#294) |
| `rattle/tests/errors/foreign/transparent.stderr` | edited | Expected text of the layout message (#294) |
| `rattle/tests/errors/linked/blocks.stderr` | edited | Expected text of the message for a safe block (#294) |
| `rattle/tests/ffi/transparent/errors/hidden.stderr` | edited | Expected text of the layout message (#294) |
| `rattle/third_party/rust/compiler/typeck/src/checker/calls.rt` | edited | A win64 function used as a value is a `Win64Fn`, which wraps the same `ExternFn` (#294) |
| `rattle/third_party/rust/compiler/typeck/src/checker/structs.rt` | edited | Only the library may name the field of a `Win64Fn`, as for `PinRef`'s, since it holds an `ExternFn` that user code could call with the C convention (#294) |
| `rattle/compiler/backend/abi/ffi/README.md` | edited | Section on `"win64"`: what it does and what it does not (#294) |
| `rattle/compiler/cli/src/messages/compile.rt` | edited | The two layout messages say foreign code, not C, since `"win64"` is foreign code too (#294) |
| `rattle/compiler/resolve/tests/src/errors.rt` | edited | Tests for malformed and repeated `#[inline]` (#121), that `#![targets]` may list `x86_64-windows`, and what a crate with no such line supports (#291) |
| `rattle/compiler/syntax/expand/src/erase/attribute.rt` | edited | Accept boolean values in inert attributes and require each literal to fill the entire value (#101) |
| `rattle/compiler/syntax/expand/src/fragment.rt` | edited | Share the literal check with inert attribute erasure (#101) |
| `rattle/compiler/syntax/expand/tests/src/lib.rt` | edited | Register regression tests for inert attribute values (#101) |
| `antt/mathlib/README.md` | edited | Require Python 3.11.6+, as 3.10's process pool can hang `check.py` (#106) |
| `rattle/bootstrap/recheck/caches.sh` | edited | List every cache a recheck needs, built compiler logic or not (#107) |
| `rattle/compiler/backend/codegen/quick/src/sweep/sets.rt` | edited | Drop a repeated `#[inline(always)]` so the compiler's own sources pass the repeated-attribute rule (#121) |
| `rattle/compiler/types/src/well_formed/view.rt` | edited | Drop a repeated `#[inline]` so the compiler's own sources pass the repeated-attribute rule (#121) |
| `rattle/compiler/interpreter/src/machine/memory.rt` | edited | Register lazy static allocations by address (#215) |
| `rattle/compiler/syntax/specs/Grammar/Types.antt` | edited | Hint bracket before a char literal; `for` before a quoted token is not a bound (#210) |
| `rattle/compiler/syntax/specs/Hints.antt` | edited | Hint bracket before a char literal; `for` before a quoted token is not a bound (#210) |
| `rattle/compiler/syntax/specs/Internal/Tests.antt` | edited | Hint bracket before a char literal; `for` before a quoted token is not a bound (#210); `As` imported for `at_impl_generics` (#425) |
| `rattle/compiler/syntax/src/parser/hints.rt` | edited | Hint bracket before a char literal; `for` before a quoted token is not a bound (#210) |
| `rattle/compiler/syntax/src/parser/types.rt` | edited | Hint bracket before a char literal; `for` before a quoted token is not a bound (#210) |
| `x86-model/x86-run/confine.c` | edited | A zero-length socket address names no peer (#208) |
| `antt/crates/antt-tactics/src/grind/equal.rs` | edited | Grind peels char and text literals (#211) |
| `antt/crates/antt-tactics/src/grind/witness.rs` | edited | Grind builds record witnesses field by field (#217) |
| `rattle/compiler/syntax/lemmas/Grammar/Items.antt` | edited | impl blocks that start with a qualified path (#219); the fitting proof of `impl_item` follows its generics branch (#425) |
| `rattle/compiler/syntax/lemmas/Grammar/Depth/Items.antt` | edited | The depth of `impl_item` follows its new generics branch (#425) |
| `rattle/compiler/syntax/proofs/Answers/Parser/Items.antt` | edited | The answers for `impl_item` follow its generics branch (#425) |
| `rattle/compiler/syntax/specs/Grammar/Items.antt` | edited | impl blocks that start with a qualified path (#219) |
| `rattle/compiler/syntax/specs/Internal/Productions/Items.antt` | edited | impl blocks that start with a qualified path (#219) |
| `rattle/compiler/syntax/src/parser/items.rt` | edited | impl blocks that start with a qualified path (#219) |
| `rattle/compiler/syntax/tests/src/items.rt` | edited | impl blocks that start with a qualified path (#219) |
| `antt/crates/antt-text/src/parser.rs` | edited | Bound parser error spans to UTF-8 boundaries and the logical block end |
| `antt/crates/antt-text/src/session.rs` | edited | Bound parser error spans to UTF-8 boundaries and the logical block end |
| `antt/crates/antt-text/src/tests.rs` | edited | Test UTF-8, EOF, invalid-offset and logical-block-end parser error spans |
| `antt/crates/antt-text/src/copy.rs` | edited | copier writes Path as Printer does in core text (#441) |
| `x86-model/x86-run/docs/DETAILS.md` | edited | x86-run bars TIOCSTI keystroke injection (#455) |
| `rattle/compiler/backend/refinement/linux/tests/src/lib.rt` | edited | SPDX header on the refinement test crates (#479) (#479) |
| `rattle/compiler/backend/refinement/x86/tests/src/lib.rt` | edited | SPDX header on the refinement test crates (#479) (#479) |
| `antt/docs/kernel/proved.md` | edited | The proved kernel runs on macOS |
| `antt/crates/antt-elab/src/tests/elab.rs` | edited | Mutual blocks cut by call components (#488) |
| `antt/crates/antt-elab/src/tests/matches_words_of_texts.rs` | edited | Mutual blocks cut by call components (#488) |
| `antt/crates/antt-elab/src/tests/matter_matches.golden.txt` | edited | Mutual blocks cut by call components (#488) |
| `antt/crates/antt-elab/src/tests/matter_matches.rs` | edited | Mutual blocks cut by call components (#488) |
| `antt/crates/antt-elab/src/tests/matter_session.rs` | edited | Mutual blocks cut by call components (#488); Windows: put a file under its folders part by part (#16) |
| `antt/crates/antt-elab/src/tests/tickets.rs` | edited | Mutual blocks cut by call components (#488) |
| `antt/crates/antt-matches/src/rec/fixtures.rs` | edited | Mutual blocks cut by call components (#488) |
| `antt/crates/antt-matches/src/rec/tests.rs` | edited | Mutual blocks cut by call components (#488); test remapping `barred_by` after member splitting |
| `antt/crates/antt-matches/src/rec/together.rs` | edited | Mutual blocks cut by call components (#488) |
| `antt/crates/antt-matches/src/why.rs` | edited | Mutual blocks cut by call components (#488); remap `barred_by` call sites after member splitting |
| `antt/docs/elaborator/matches/s11.md` | edited | Mutual blocks cut by call components (#488) |
| `antt/crates/antt-elab/src/tests/the_walk/a_child_and_an_item.rs` | edited | Tests pass on macOS's case-blind filesystem (#447) |
| `antt/crates/antt-elab/src/tests/the_walk/behind_a_row.rs` | edited | Tests pass on macOS's case-blind filesystem (#447) |
| `antt/crates/antt/tests/project_gate.rs` | edited | List the callers example as held by a test of its own; Windows: a project's folder is written with `/` before it is looked up in the lists (#16) |
| `antt/crates/antt-cli/src/lib.rs` | edited | On Windows the default cache folder is `%LOCALAPPDATA%\antt\cache` (was `$HOME/.cache/antt`, which a plain Windows shell does not set); `antt fmt` rewrites a hard-linked file in place there too, as on Unix (#16) |
| `antt/docs/packaging.md` | edited | Say where the default cache folder is on Windows |
| `antt/docs/what-accepted-says.md` | edited | Say where the default cache folder is on Windows |
| `antt/crates/antt-export/tests/command.rs` | edited | Windows: leave out the tests that need links, a socket or `ulimit` (#289) |
| `antt/crates/antt/tests/cli_axioms.rs` | edited | Windows: compare paths with `/`; leave out the test that needs links (#289) |
| `antt/crates/antt/tests/cli_fmt_operators.rs` | edited | Windows: leave out the row that needs a link (#289) |
| `antt/crates/antt/tests/cli_import_at_a_limit.rs` | edited | Windows: compare paths with `/` (#289) |
| `antt/crates/antt/tests/cli_imports.rs` | edited | Windows: compare paths with `/` (#289) |
| `antt/crates/antt/tests/cli_in_part.rs` | edited | Windows: compare paths with `/` (#289) |
| `antt/crates/antt/tests/cli_info_fillings.rs` | edited | Windows: compare paths with `/`, in JSON too (#289) |
| `antt/crates/antt/tests/cli_like_a_constructor.rs` | edited | Windows: compare paths with `/` (#289) |
| `antt/crates/antt/tests/cli_many_holes.rs` | edited | Windows: compare paths with `/` (#289) |
| `antt/crates/antt/tests/cli_native_flag.rs` | edited | Windows: an editor's URI has a third slash before the drive letter (#289) |
| `antt/crates/antt/tests/cli_no_huge_pages.rs` | edited | Only on Linux: it reads `/proc` (#289) |
| `antt/crates/antt/tests/cli_opened_field_cache.rs` | edited | Windows: compare paths with `/` (#289) |
| `antt/crates/antt/tests/cli_print_json.rs` | edited | Windows: compare paths with `/`; leave out a path and a command line longer than it takes (#289) |
| `antt/crates/antt/tests/cli_progress.rs` | edited | Windows: leave out the tests that need a pseudo-terminal (#289) |
| `antt/crates/antt/tests/cli_summary.rs` | edited | Windows: compare paths with `/` (#289) |
| `antt/crates/antt/tests/cli_unused_use.rs` | edited | Windows: compare paths with `/` (#289) |
| `antt/crates/antt/tests/common/consumer.rs` | edited | Windows: make the link to this tree there too (#289) |
| `antt/crates/antt/tests/common/mod.rs` | edited | Windows: helpers that write the paths in antt's output with `/`, and an editor's URI (#289) |
| `antt/crates/antt/tests/common/seen.rs` | edited | A cache's files are named with `/` on Windows too, so `records/` is told from the rest there |
| `antt/crates/antt/tests/descent_second_reading/main.rs` | edited | Trees and texts are named with `/` on Windows too, so the floors of `DESCEND_AT_LEAST` apply there |
| `antt/crates/antt/tests/formers.rs` | edited | Windows: write the project file's paths with `/` (#289) |
| `antt/crates/antt/tests/m_types.rs` | edited | Windows: write the project file's paths with `/` (#289) |
| `antt/crates/antt/tests/omega.rs` | edited | Windows: write the project file's paths with `/` (#289) |
| `antt/crates/antt/tests/report.rs` | edited | Windows: compare paths with `/` (#289) |
| `antt/crates/antt/tests/search_omega.rs` | edited | Windows: write the project file's paths with `/`; leave out the test that needs a shell (#289) |
| `antt/crates/antt/tests/cli_dir_cache.rs` | edited | The sweep test starts `antt --help` for a finished process: Windows has no `true` |
| `antt/crates/antt/tests/incremental_oracle.rs` | edited | A workspace's paths are written with `/` on Windows too, as `EDITS.jsonl` has them |
| `antt/crates/antt-appendvec/src/index.rs` | edited | antt-appendvec: precompute index tier bounds (THEMANnt) (#542); Windows: commit an index tier by tier, as its writer comes to each, and not whole when the session opens; `make_room` asks for that room ahead of an insert (#289) |
| `antt/crates/antt-appendvec/src/tests.rs` | edited | Tests of the growth over every tier boundary with readers, of `make_room`, and of the bytes committed (#289) |
| `antt/crates/antt-terms/src/syntax.rs` | edited | The interners ask their index for room before they push anything, so that a refused commit of its next tier raises the arena's commit refusal with the tables as they were; a test no longer leaks three sessions (#289) |
| `antt/docs/parallelism.md` | edited | The arena's storage text says that tables and indexes commit by growing steps (#289) |
| `rattle/compiler/backend/abi/ffi/adapters/proofs/Answers/Code.antt` | edited | `eqb-refl`, which `code-assemble-loop-step-preserved` uses, since a `Continue` binds the label that a `LoadContinuation` opened (#294) |
| `rattle/compiler/backend/abi/ffi/adapters/proofs/Invariants.antt` | edited | Export the invariants of `code-shim` (#294) |
| `rattle/compiler/backend/abi/ffi/adapters/proofs/Invariants/Code.antt` | edited | Invariants of `assemble` (the one label that can be open is the continuation) and of the two loops of `shim` (#294) |
| `rattle/compiler/backend/abi/ffi/adapters/specs/Allows.antt` | edited | Allow the derived `Clone` of the new `plan::Spill` (#294) |
| `rattle/compiler/backend/abi/ffi/adapters/src/code.rt` | edited | Adapter code for the Microsoft x64 convention, the shim that keeps `rdi`, `rsi` and `xmm6` to `xmm15` whole for a win64 export, and nothing written below `rsp` or skipping a page; `vector_move`, `LOAD_VECTOR` and `STORE_VECTOR` are public; `read_part` takes its start as a `u16` and `assemble` refuses a continuation without its pair, so that the crate's proofs hold (#294) |
| `rattle/compiler/backend/abi/ffi/adapters/src/lib.rt` | edited | A win64 export is a shim plus the ordinary adapter as its body (#294); `add_windows` makes the imports of foreign code (the shims of `extern "Rust"`, and `extern "C"`) follow Microsoft's convention; `vector_move` and the two opcodes `LOAD_VECTOR` and `STORE_VECTOR` are public, for the thread start of a Windows program; it lists `x86_64-windows` beside `x86_64-linux` (#291) |
| `rattle/compiler/backend/abi/ffi/adapters/src/plan.rt` | edited | Slot assignment for the Microsoft x64 convention (by position, shadow space, copies, in-memory results) (#294) |
| `rattle/compiler/backend/abi/ffi/foreign/src/crossing.rt` | edited | A crossing carries its ABI (`Abi::C` or `Abi::Win64`); the C encoding is unchanged byte for byte (#294); `in_platform_convention` turns the ABI of an import to `Abi::Win64` |
| `rattle/compiler/backend/abi/ffi/foreign/src/lib.rt` | edited | Export `Abi` (#294); it lists `x86_64-windows` beside `x86_64-linux` (#291) |
| `rattle/compiler/backend/abi/ffi/foreign/src/c.rt` | edited | A `Win64Fn` is a pointer that is never null, like `ExternFn` (#294) |
| `rattle/compiler/elaborate/src/closures/pointed.rt` | edited | A call through a `Win64Fn` makes a pointed item that is marked win64 (#294) |
| `rattle/compiler/elaborate/src/emit/values.rt` | edited | A call through a `Win64Fn` is a pointed call, like one through an `ExternFn` (#294) |
| `rattle/compiler/lower/tests/statement/specs/Bounded.antt` | edited | `is_win64 = false` in the signature record (#294) |
| `rattle/compiler/lower/tests/statement/specs/Crate.antt` | edited | `is_win64 = false` in the signature record (#294) |
| `rattle/compiler/lower/tests/statement/specs/Library.antt` | edited | `is_win64 = false` in the signature record (#294) |
| `rattle/compiler/lower/tests/statement/specs/Seated.antt` | edited | `is_win64 = false` in the signature record (#294) |
| `rattle/compiler/proving/prover/src/theorem/foreign.rt` | edited | A verdict refuses a win64 function until its axioms cover the convention (#294) |
| `rattle/compiler/resolve/src/collect/foreign.rt` | edited | Accept `unsafe extern "win64"` blocks and record the ABI on each import (#294) |
| `rattle/compiler/antt-facade/BUILD.bazel` | edited | Run the facade's unit tests, which cover reading a stored interface by position (#291) |
| `rattle/compiler/antt-facade/src/interface.rs` | edited | Windows: read a stored interface by position with `seek_read`, and unit tests for it (#291) |
| `rattle/bootstrap/image/allocator.rs` | edited | Windows: reserve address space and commit each span, `DiscardVirtualMemory` for `madvise`; Unix unchanged (#291) |
| `rattle/bootstrap/steps.sh` | edited | `write_shims`, so that the image's Rust source can be written without a full stage 2 (#291); `dependencies` adds the crates of a `windows.deps` file when `TARGET=x86_64-windows` is set (#291) |
| `rattle/library/std/specs/Allows.antt` | edited | The system calls of the DNS settings' functions that may read an interface's index, which #148 left out, so that std's theorem holds again |
| `rattle/compiler/cli/rattle/src/build/crates.rt` | edited | A crate says whether it is built for Windows (#294) |
| `rattle/compiler/cli/rattle/src/build/jobs.rt` | edited | A build's session is told the target (#294); `as` keeps the low bits of a number that doesn't fit, as in Rust, since a build proves nothing |
| `rattle/compiler/cli/rattle/src/config.rt` | edited | `object -O3 --target x86_64-windows` makes its workers for Windows (#294) |
| `rattle/compiler/cli/src/arguments.rt` | edited | `--target`, and the steps that refuse `x86_64-windows` (#294), `build` too, in a program that does not run on Windows (`host::links_windows`), and with a dev or `-O3` build or `--incremental` in one that does, except `link`, which only `link_windows` does (#294); a Windows program spells each source root with `/` (#291); `object -O3` takes the target too (#294); `--lossy-casts CRATE`, which the steps that make or check a proof refuse |
| `rattle/compiler/cli/proofs/Invariants.antt` | edited | Takes the invariant of `Arguments::parse_on`, which `parse` now calls (#291) |
| `rattle/compiler/cli/proofs/Invariants/Arguments.antt` | edited | The loop invariant is that of `Arguments::parse_on`, which `parse` now calls (#291) |
| `rattle/compiler/cli/rattle/src/build.rt` | edited | The note after a build for Windows says that nothing models Windows (#291) |
| `rattle/compiler/cli/rattle/src/build/incremental.rt` | edited | `note_unproved` takes the arguments (#291) |
| `rattle/compiler/cli/src/steps.rt` | edited | A step's session is told the target (#294); `link_inputs` refuses the Windows target and names `link_windows` through `windows_link`, and `open_objects` is public for it; `link_error` words a Windows link's errors with `messages::windows_link_error`; `--lossy-casts` reaches the step's session |
| `rattle/compiler/cli/src/messages.rt` | edited | `windows_link_error`: `link::Error::TooLarge` for a Windows executable names the loader's limit of 2 GiB, not the Linux one (#294) |
| `rattle/compiler/driver/src/modules.rt` | edited | For Windows, `NAME.windows.rt` takes the place of `NAME.rt` (#294); a U+FEFF at the start of a source is dropped, as in rustc (#291); `set_lossy_casts` |
| `rattle/compiler/syntax/expand/src/conditions.rt` | edited | `Configuration::has_lossy_casts`, for an unproved build's `as` |
| `rattle/compiler/driver/src/modules/included.rt` | edited | `include_str!` keeps a U+FEFF at the start of its file, as in rustc (#291) |
| `rattle/compiler/driver/src/session.rt` | edited | The session holds the target (#294) |
| `rattle/compiler/driver/src/outputs.rt` | edited | A crate's `#![targets]` is checked against the session's target, not always Linux (#294) |
| `rattle/compiler/driver/tests/src/lib.rt` | edited | Run the tests of the twin rule (#294), of a source's byte order mark (#291), of the Windows spelling of source roots (#291) and of `build` refusing the Windows target and of `link` taking it (#294) |
| `rattle/tests/unproved/BUILD.bazel` | edited | Run the test of `--target`, the test of the Windows part of `std` (which also checks the closed list of Windows imports against it), the test of the Windows twins of `std::path` and the test of the directory calls of the Windows part (#294); run the test of `as` in unproved builds |
| `rattle/compiler/driver/src/modules/again.rt` | edited | A reload checks the files with the same rule (#294) |
| `antt/crates/antt/tests/mutual_confirmation_cost.rs` | edited | Mutual blocks cut by call components (#488): the side without sibling calls keeps its three functions joined in a ring, so both sides are still one whole block |
| `antt/crates/antt/tests/small_texts/walked_further.txt` | edited | Mutual blocks cut by call components (#488): a function beside one that no call joins is now judged alone, as its plain twin is |
| `antt/fixtures/surface/accept/clauses.antt` | edited | Mutual blocks cut by call components (#488): a line for the new accept fixture |
| `antt/fixtures/surface/accept/clauses/EachFunctionOfABlockRecursesOnOneOfItsArgumentsTwin.antt` | edited | Mutual blocks cut by call components (#488): the twin follows the reject fixtures, which now join their functions by a call |
| `antt/fixtures/surface/reject/clauses.antt` | edited | Mutual blocks cut by call components (#488): a line for the renamed reject fixture |
| `antt/fixtures/surface/reject/clauses/AFunctionOfABlockMatchesNothingAndNothingCallsIt.antt` | edited | Mutual blocks cut by call components (#488): `f` calls `g`, so a call keeps it in the block |
| `antt/fixtures/surface/reject/clauses/AFunctionOfABlockMatchesNothingBesideTwoThatAreBlameless.antt` | edited | Mutual blocks cut by call components (#488): `k` calls `f`, so a call keeps it in the block |
| `antt/fixtures/surface/reject/clauses/AFunctionOfABlockRecursesOnAnUnrelatedType.antt` | renamed to `ACallOfABlockToAFunctionOnAnotherTypeDoesNotGetSmaller.antt` | Mutual blocks cut by call components (#488): joined to the block by a call, `k` is refused at that call (NotStructural), so the file's old name no longer says what it pins; the accepted case moved to `AMutualBlockWhoseFunctionsNoCallJoinsIsCutApart.antt` |
| `antt/fixtures/surface/reject/clauses/SeveralFunctionsOfAMutualBlockOnOneTypeInTwoUniverses.antt` | edited | Mutual blocks cut by call components (#488): `Shape` calls `size`, so a call keeps it in the block |
| `antt/crates/antt/tests/descent_second_reading/strikes.rs` | edited | Mutual blocks cut by call components (#488): the renamed reject fixture `ACallOfABlockToAFunctionOnAnotherTypeDoesNotGetSmaller` is one more fixture pinned NotStructural whose calls descend as written (38) |
| `rattle/tests/ffi/callbacks/callers.c` | edited | A C function of the test was named `call_once`, which `stdlib.h` declares in C23 (glibc 2.43; C23 is the default of gcc 15), so the file did not compile there: renamed |
| `antt/crates/antt-elab/src/matter/tests.rs` | edited | Windows: file names found by the source scans are told with `/` (#16) |
| `antt/crates/antt-elab/src/project.rs` | edited | Windows: a test (in `mod tests`) makes its link through `try_link`; a folder is resolved by itself and not by the real path of the folder above it, since its name can be spelled as an 8.3 short name or in another case (#16); a test spells a folder with its real 8.3 short name. Allow the editor to reuse module path lookups within one poll (#832) |
| `antt/crates/antt-elab/src/project/file/tests.rs` | edited | Windows: links through `try_link`, refusal texts told with `/`, one test ignored there (#16) |
| `antt/crates/antt-elab/src/tests/below.rs` | edited | Windows: links through `try_link`, one test ignored there for want of a build id, a folder's date left out of `holds` (#16) |
| `antt/crates/antt-elab/src/tests/below/archive.rs` | edited | Windows: one test ignored, as a path through a file reads as not found there (#16) |
| `antt/crates/antt-elab/src/tests/build.rs` | edited | Windows: the caller's file name told with `/` (#16) |
| `antt/crates/antt-elab/src/tests/carried.rs` | edited | Windows: the built-in file is expected only where the program has a build id (#16) |
| `antt/crates/antt-elab/src/tests/entry.rs` | edited | Windows: the built-in module is listed only where the program has a build id (#16) |
| `antt/crates/antt-elab/src/tests/faults.rs` | edited | Windows: file names under `src` told with `/` (#16) |
| `antt/crates/antt-elab/src/tests/ide.rs` | edited | Windows: paths built and compared with the system's separators, a link made through `try_link` (#16). Test two analyses holding different versions of a shared import across successive polls (#832) |
| `antt/crates/antt-elab/src/tests/lower.rs` | edited | Windows: file names under `src` told with `/` (#16) |
| `antt/crates/antt-elab/src/tests/message.rs` | edited | Windows: file names under `src` told with `/` (#16) |
| `antt/crates/antt-elab/src/tests/mod.rs` | edited | Helpers for Windows: `try_link`, `slashed`, `has_a_build_id` (#16) |
| `antt/crates/antt-elab/src/tests/names.rs` | edited | Windows: file names under `src` told with `/` (#16) |
| `antt/crates/antt-elab/src/tests/native_children.rs` | edited | Windows: one test ignored there for want of a build id (#16) |
| `antt/crates/antt-elab/src/tests/native_key.rs` | edited | Windows: the project file's path built from parts (#16) |
| `antt/crates/antt-elab/src/tests/progress.rs` | edited | Windows: the folder's name escaped as `Debug` writes it (#16) |
| `antt/crates/antt-elab/src/tests/the_walk/from_below.rs` | edited | Windows: paths compared by their parts (#16) |
| `antt/crates/antt-elab/src/tests/visibility.rs` | edited | Windows: a file's path built with the system's separator (#16) |
| `rattle/compiler/syntax/proofs/Answers/Parser/Primaries.antt` | edited |  (#611) |
| `rattle/compiler/syntax/src/parser/primaries.rt` | edited |  (#611) |
| `rattle/compiler/syntax/tests/src/expressions.rt` | edited |  (#611) |
| `rattle/third_party/rust/compiler/syntax/lemmas/Grammar/Depth/Expressions.antt` | edited |  (#611) |
| `rattle/third_party/rust/compiler/syntax/lemmas/Grammar/Expressions.antt` | edited |  (#611) |
| `rattle/third_party/rust/compiler/syntax/specs/Grammar/Expressions.antt` | edited |  (#611) |
| `rattle/third_party/rust/compiler/syntax/specs/Internal/Productions/Expressions.antt` | edited |  (#611) |
| `rattle/compiler/syntax/lemmas/Grammar/Calculus.antt` | edited |  (#612) |
| `rattle/compiler/syntax/lemmas/Grammar/Calculus/Single.antt` | edited |  (#612) |
| `rattle/compiler/syntax/lemmas/Grammar/Depth/Steps.antt` | edited |  (#612) |
| `rattle/compiler/syntax/lemmas/Hints.antt` | edited |  (#612) |
| `rattle/compiler/syntax/proofs/Answers/Parser/Hints.antt` | edited |  (#612) |
| `rattle/compiler/syntax/proofs/Invariants/Parser/Hints.antt` | edited |  (#612) |
| `rattle/compiler/syntax/specs/Grammar/Words.antt` | edited |  (#612) |
| `rattle/compiler/syntax/specs/Internal/Steps.antt` | edited |  (#612) |
| `rattle/compiler/syntax/src/parser/blocks.rt` | edited |  (#612) |
| `antt/tools/agda2antt/tests/the_project_file_first.rs` | edited | Windows: the stand-in for Agda is a batch file, and the permission call is Unix only (#16) |
| `antt/third_party/agda/tools/agda2antt/src/agda.rs` | edited | Windows: the three tests with a shell stand-in for Agda are ignored there (#16) |
| `rattle/compiler/backend/codegen/optimizing/passes/alloc/proofs/Answers/Liveness.antt` | edited | Answer `liveness-ranges_of-propagate-blocks-requires` by hand: `grind` no longer closes it since #217 |
| `rattle/compiler/backend/codegen/optimizing/passes/vector/proofs/Answers/Body/Memory/Joined.antt` | edited | Answer `body-memory-joined-lanes_at-{b,c,d}-requires` by hand: `grind` no longer closes them since #217 |
| `rattle/examples/zlib/benchmark/run.sh` | edited |  (#648) |
| `rattle/examples/zlib/benchmark/report.js` | edited | Group the 11 Canterbury files from one archive as a single source when computing benchmark leads; see also #649 |
| `rattle/compiler/cli/src/lib.rt` | edited | Declare the modules `host`, `paths` and `windows_link`, which spell a source root for a Windows program (#291) and link one (#291); it lists `x86_64-windows` beside `x86_64-linux` (#291) |
| `rattle/compiler/cli/rattle/src/main.rt` | edited | Spell the source roots of the command line for a Windows program before parsing it (#291); it lists `x86_64-windows` beside `x86_64-linux` (#291) |
| `rattle/compiler/driver/tests/BUILD.bazel` | edited | The driver's tests depend on `//compiler/cli`, to test the spelling of source roots (#291) |
| `antt/tools/recursion-audit/allowed.txt` | edited | Excuse `antt_matches::rec::together::one_part`, whose recursion through `together` is three levels at most: a part of a cut `mutual` block is not cut again |
| `rattle/NOTICE` | edited | Name what is ported from or follows Rust's standard library for Windows: the four twins of `std::path`, the command-line parser, and the splitting and joining of path lists in `std::env` (#294) |
| `rattle/library/std/generate-linux.sh` | edited | After it writes `src/os/linux.rt`, run the seam generator, so that the Windows twins `os/linux.windows.rt` and `intrinsics.windows.rt` are written in the same step (#294) |
| `rattle/compiler/backend/codegen/src/lib.rt` | edited | Modules `fills`, `program` and `system_calls` are public, for `compiler/backend/windows` (#294); it lists `x86_64-windows` beside `x86_64-linux` (#291) |
| `rattle/compiler/backend/abi/ffi/hosted/src/lib.rt` | edited | It lists `x86_64-windows` beside `x86_64-linux` (#291) |
| `rattle/compiler/backend/bodies/src/lib.rt` | edited | It lists `x86_64-windows` beside `x86_64-linux` (#291) |
| `rattle/compiler/backend/build/assembled/src/lib.rt` | edited | It lists `x86_64-windows` beside `x86_64-linux` (#291) |
| `rattle/compiler/backend/build/beside/src/lib.rt` | edited | It lists `x86_64-windows` beside `x86_64-linux` (#291) |
| `rattle/compiler/backend/build/lanes/src/lib.rt` | edited | It lists `x86_64-windows` beside `x86_64-linux` (#291) |
| `rattle/compiler/backend/build/objects/src/lib.rt` | edited | It lists `x86_64-windows` beside `x86_64-linux` (#291) |
| `rattle/compiler/backend/build/specializing/src/lib.rt` | edited | It lists `x86_64-windows` beside `x86_64-linux` (#291) |
| `rattle/compiler/backend/build/src/lib.rt` | edited | It lists `x86_64-windows` beside `x86_64-linux` (#291) |
| `rattle/compiler/backend/codegen/common/assembly/src/lib.rt` | edited | It lists `x86_64-windows` beside `x86_64-linux` (#291) |
| `rattle/compiler/backend/codegen/quick/src/lib.rt` | edited | It lists `x86_64-windows` beside `x86_64-linux` (#291) |
| `rattle/compiler/backend/link/versions/src/lib.rt` | edited | It lists `x86_64-windows` beside `x86_64-linux` (#291) |
| `rattle/compiler/backend/passes/atomics/pass/src/lib.rt` | edited | It lists `x86_64-windows` beside `x86_64-linux` (#291) |
| `rattle/compiler/backend/passes/optimize/apply/src/lib.rt` | edited | It lists `x86_64-windows` beside `x86_64-linux` (#291) |
| `rattle/compiler/backend/passes/optimize/rewrite/src/lib.rt` | edited | It lists `x86_64-windows` beside `x86_64-linux` (#291) |
| `rattle/compiler/backend/passes/optimize/src/lib.rt` | edited | It lists `x86_64-windows` beside `x86_64-linux` (#291) |
| `rattle/compiler/backend/passes/prune/pass/src/lib.rt` | edited | It lists `x86_64-windows` beside `x86_64-linux` (#291) |
| `rattle/compiler/backend/passes/quick-specialize/src/lib.rt` | edited | It lists `x86_64-windows` beside `x86_64-linux` (#291) |
| `rattle/compiler/backend/passes/statics/pass/src/lib.rt` | edited | It lists `x86_64-windows` beside `x86_64-linux` (#291) |
| `rattle/compiler/driver/src/lib.rt` | edited | It lists `x86_64-windows` beside `x86_64-linux` (#291) |
| `rattle/compiler/proving/prover/src/lib.rt` | edited | It lists `x86_64-windows` beside `x86_64-linux` (#291) |
| `rattle/compiler/backend/codegen/src/program.rt` | edited | `declare_main` and `byte_routines` are public, for `compiler/backend/windows` (#294) |
| `rattle/compiler/backend/codegen/src/fills.rt` | edited | `unproved`, `check_short` and `holders` are public, for `compiler/backend/windows` (#294) |
| `rattle/compiler/backend/codegen/src/system_calls.rt` | edited | `in_objects` is public, for `compiler/backend/windows` (#294) |
| `rattle/compiler/backend/link/src/lib.rt` | edited | Modules `contents`, `elf`, `layout`, `parts`, `reach`, `section` and `stubs` are public, for `compiler/backend/windows` (#294); it lists `x86_64-windows` beside `x86_64-linux` (#291) |
| `rattle/compiler/backend/link/src/parts.rt` | edited | The fields of `Parts` are public, for `compiler/backend/windows` (#294) |
| `rattle/compiler/backend/runtime/src/lib.rt` | edited | Module `inputs`, and `at`, `routine`, `settings`, `table_bytes`, `breakpoint`, `ud2` and the thread helpers `fill_in_pointers`, `load_locals_size` and `record_settings` are public, for `compiler/backend/windows` (#294); it lists `x86_64-windows` beside `x86_64-linux` (#291) |
| `rattle/compiler/backend/runtime/src/fills.rt` | edited | `make_tables` is public, for `compiler/backend/windows` (#294) |
| `rattle/compiler/backend/runtime/src/wanted.rt` | edited | `Calls::has` is public, for `compiler/backend/windows` (#294) |
| `rattle/compiler/cli/src/stored.rt` | edited | `load_crossings`, `load_reached` and `load_whole` are public, for `compiler/cli/link_windows` (#294) |
| `rattle/compiler/backend/codegen/optimizing/emission/given/lemmas/Joined.antt` | edited | The red zone is a parameter of the theory instead of the constant 128 (#294) |
| `rattle/compiler/backend/codegen/optimizing/emission/tests/lemmas/Relay.antt` | edited | Tests take the red zone as an argument (#294) |
| `rattle/compiler/backend/codegen/optimizing/emission/tests/lemmas/Right.antt` | edited | Tests take the red zone as an argument (#294) |
| `rattle/compiler/backend/codegen/optimizing/emission/tests/lemmas/Stacking.antt` | edited | Tests take the red zone as an argument (#294) |
| `rattle/compiler/backend/codegen/optimizing/emission/tests/lemmas/Standing.antt` | edited | Tests take the red zone as an argument (#294) |
| `rattle/compiler/backend/codegen/optimizing/emission/tests/lemmas/Unrelated.antt` | edited | Tests take the red zone as an argument (#294) |
| `rattle/compiler/backend/codegen/optimizing/emission/theory/lemmas/Calls.antt` | edited | The red zone is a parameter of the theory instead of the constant 128 (#294) |
| `rattle/compiler/backend/codegen/optimizing/emission/theory/lemmas/Lines.antt` | edited | The red zone is a parameter of the theory instead of the constant 128 (#294) |
| `rattle/compiler/backend/codegen/optimizing/emission/theory/lemmas/Single/Shifting.antt` | edited | The red zone is a parameter of the theory instead of the constant 128 (#294) |
| `rattle/compiler/backend/codegen/optimizing/emission/theory/lemmas/Standing.antt` | edited | The red zone is a parameter of the theory instead of the constant 128 (#294) |
| `rattle/compiler/backend/codegen/optimizing/emission/theory/lemmas/Theorem.antt` | edited | The red zone is a parameter of the theory instead of the constant 128 (#294) |
| `rattle/compiler/backend/codegen/optimizing/emission/theory/specs/Assembled.antt` | edited | The red zone is a parameter of the theory instead of the constant 128 (#294) |
| `rattle/compiler/backend/codegen/optimizing/emission/theory/specs/Internal/Setup.antt` | edited | The red zone is a parameter of the theory instead of the constant 128 (#294) |
| `rattle/compiler/backend/codegen/optimizing/emission/theory/specs/Rewritten.antt` | edited | The red zone is a parameter of the theory instead of the constant 128 (#294) |
| `rattle/compiler/backend/codegen/optimizing/emission/theory/specs/Stances.antt` | edited | The red zone is a parameter of the theory instead of the constant 128 (#294) |
| `rattle/compiler/backend/codegen/optimizing/emit/lemmas/Assembling.antt` | edited | The red zone is a parameter of the theory instead of the constant 128 (#294) |
| `rattle/compiler/backend/codegen/optimizing/emit/lemmas/Basing.antt` | edited | The red zone is a parameter of the theory instead of the constant 128 (#294) |
| `rattle/compiler/backend/codegen/optimizing/emit/lemmas/Planning.antt` | edited | The red zone is a parameter of the theory instead of the constant 128 (#294) |
| `rattle/compiler/backend/codegen/optimizing/emit/lemmas/Shifting.antt` | edited | The red zone is a parameter of the theory instead of the constant 128 (#294) |
| `rattle/compiler/backend/codegen/optimizing/emit/proofs/Answers/Delay.antt` | edited | The red zone is a parameter of the theory instead of the constant 128 (#294) |
| `rattle/compiler/backend/codegen/optimizing/emit/proofs/Answers/Plan.antt` | edited | The red zone is a parameter of the theory instead of the constant 128 (#294) |
| `rattle/compiler/backend/codegen/optimizing/emit/proofs/Answers/Root.antt` | edited | The red zone is a parameter of the theory instead of the constant 128 (#294) |
| `rattle/compiler/backend/codegen/optimizing/emit/proofs/Answers/Shift.antt` | edited | The red zone is a parameter of the theory instead of the constant 128 (#294) |
| `rattle/compiler/backend/codegen/optimizing/emit/proofs/Invariants/Plan.antt` | edited | The red zone is a parameter of the theory instead of the constant 128 (#294) |
| `rattle/compiler/backend/codegen/optimizing/emit/specs/Planned.antt` | edited | The red zone is a parameter of the theory instead of the constant 128 (#294) |
| `rattle/compiler/backend/codegen/optimizing/emit/specs/Shifted.antt` | edited | The red zone is a parameter of the theory instead of the constant 128 (#294) |
| `rattle/compiler/backend/codegen/optimizing/emit/specs/TheConstants.antt` | edited | The red zone is a parameter of the theory instead of the constant 128 (#294) |
| `rattle/compiler/backend/codegen/optimizing/emit/src/delay.rt` | edited | The pass takes the red zone as an argument instead of a constant (#294) |
| `rattle/compiler/backend/codegen/optimizing/emit/src/lib.rt` | edited | The pass takes the red zone as an argument instead of a constant (#294); it lists `x86_64-windows` beside `x86_64-linux` (#291) |
| `rattle/compiler/backend/codegen/optimizing/emit/src/pieces.rt` | edited | The pass takes the red zone as an argument instead of a constant (#294) |
| `rattle/compiler/backend/codegen/optimizing/emit/src/plan.rt` | edited | The pass takes the red zone as an argument instead of a constant (#294) |
| `rattle/compiler/backend/codegen/optimizing/emit/src/shift.rt` | edited | The pass takes the red zone as an argument instead of a constant (#294) |
| `rattle/compiler/backend/codegen/optimizing/emit/src/stack.rt` | edited | The pass takes the red zone as an argument instead of a constant (#294) |
| `rattle/compiler/backend/codegen/optimizing/emit/tests/src/main.rt` | edited | Tests pass the red zone; cases with zone 0 (#294) |
| `rattle/compiler/backend/codegen/optimizing/emit/tests/stack/src/main.rt` | edited | Tests pass the red zone; cases with zone 0 (#294) |
| `rattle/compiler/backend/codegen/optimizing/emit/tests/stdout` | edited | Tests pass the red zone; cases with zone 0 (#294) |
| `rattle/compiler/backend/codegen/optimizing/passes/src/options.rt` | edited | New field `red_zone` (usual: 128) (#294) |
| `rattle/compiler/backend/codegen/quick/tests/settled/src/main.rt` | edited | Take the low 64 bits of a negative number with a mask, so that the `as` after it always fits |
| `rattle/compiler/backend/codegen/optimizing/passes/tests/order/src/main.rt` | edited | Test sets the new `Options` field (#294) |
| `rattle/compiler/backend/codegen/optimizing/pipeline/proofs/Answers/Root.antt` | edited | The red zone is a parameter of the theory instead of the constant 128 (#294) |
| `rattle/compiler/backend/codegen/optimizing/pipeline/src/lib.rt` | edited | The pass takes the red zone as an argument instead of a constant (#294); it lists `x86_64-windows` beside `x86_64-linux` (#291) |
| `rattle/compiler/backend/codegen/optimizing/worker/src/lib.rt` | edited | A worker can be made for Windows, where its code uses no red zone (#294); it lists `x86_64-windows` beside `x86_64-linux` (#291) |
| `rattle/compiler/backend/tests/pause/src/tests.rt` | edited | Test sets the new `Options` field (#294) |
| `rattle/compiler/resolve/src/collect/options.rt` | edited | `BuildTarget::X64Windows`: `#![targets("x86_64-windows")]` is accepted, and the interface file keeps it; a crate with no `#![targets]` line supports what all its dependencies do (#291); a crate's `.rt` files get `lossy_casts` when its configuration asks for them |
| `rattle/compiler/resolve/specs/Formats/CollectOptionsBuildTarget.antt` | edited | The format of a target has its second value (#291) |
| `rattle/compiler/resolve/tests/src/fixture.rt` | edited | `core_listing` and `listing`, small crates with a `#![targets(..)]` line (#291) |
| `rattle/compiler/backend/x86/machine/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/ir/ids/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/ir/refusal/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/hooks/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/passes/common/evidence/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/x86/inst/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/base/memo/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/cli/header/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/limits/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/limits/optimizing/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/ir/ids_func/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/ir/image/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/ir/low/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/ir/mid/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/support/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/x86/asm/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/x86/convention/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/x86/halves/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/x86/support/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/base/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/base/stack/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/pool/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/ir/equation/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/ir/low_func/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/x86/low/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/fallback/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/profile/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/x86/encode/parts/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/base/shallow/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/base/walk/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/driver/files/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/encoding/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/engine/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/pool/parallel/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/syntax/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/antt/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/ir/equation_func/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/ir/mid_func/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/passes/alloc/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/passes/order/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/object/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/x86/encode/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/mir/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/syntax/expand/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/types/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/abi/layout/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/ir/low_pairs/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/ir/mid_flow/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/ir/mid_pairs/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/x86/assemble/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/link/prune/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/passes/common/resume/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/x86/assembler/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/body/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/proving/drafts/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/proving/known-logic/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/proving/quote/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/traits/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/types/lang_items/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/homes/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/passes/check_alloc/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/passes/check_rename/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/passes/check_reshape/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/passes/loops/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/x86/target/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/passes/recursion/pass/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/interpreter/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/known/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/lower/order/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/proving/descriptions/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/proving/statements/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/traits/held/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/abi/tables/recipes/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/passes/expand/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/passes/select_base/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/passes/tails/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/x86/double/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/x86/layout/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/borrowck/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/lower/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/proving/goals/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/proving/levels/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/proving/validation/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/resolve/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/abi/tables/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/baseline/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/passes/share/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/passes/vector/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/x86/select/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/proving/derivation/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/typeck/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/passes/simplify/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/elaborate/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/proving/proof-terms/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/common/graph/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/passes/columns/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/quick/ir/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/passes/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/common/words/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/lowering/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/codegen/optimizing/src/lib.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `rattle/compiler/backend/abi/tables/listings/line.rt` | edited | Lists `x86_64-windows` beside `x86_64-linux`, so that the crate compiles for Windows (#291) |
| `antt/kernels/judge/src/machine.rs` | edited | Windows: the heap, stack, code and row tables are committed as the machine reaches them; what Unix runs is unchanged (#16) |
| `antt/kernels/judge/src/raw/tests.rs` | edited | A Windows test that counts the committed pages; two tests ask for their memory before they write it (#16) |
| `antt/crates/antt-ide/src/lib.rs` | edited | Normalize `Span::visible` starts to UTF-8 character boundaries and test the behavior |
| `rattle/library/core/src/slice.rt` | edited | A failed index check names the length and the index, as Rust does (#125) |
| `rattle/library/third_party/rust/core/src/panicking.rt` | edited | `abort_bounds`: a panic message with two numbers in it, for bounds checks (#125) |
| `rattle/library/third_party/rust/alloc/src/vec/editing.rt` | edited | `insert`, `remove`, `swap_remove` and `split_off` panic with Rust's words and numbers (#125) |
| `rattle/tests/dialect/messages/messages.txt` | edited | Expected output for those messages (#125) |
| `rattle/tests/buffer_lists/src/main.rt` | edited | `#![targets("x86_64-linux")]`, so that a build for Windows refuses it: it calls `std::os::linux` sockets (`socket`, `bind`), which are raw Linux system calls. |
| `rattle/tests/dialect/views/src/main.rs` | edited | `#![targets("x86_64-linux")]`, so that a build for Windows refuses it: it expects `/` as the path separator (`PathBuf::set_file_name` gives `winds/cover.svg`). |
| `rattle/tests/files/src/main.rt` | edited | `#![targets("x86_64-linux")]`, so that a build for Windows refuses it: it expects the Linux file mode bits (`100700`) that `mode(0o700)` gives. |
| `rattle/tests/library/formatting/failed_impl.rt` | edited | `#![targets("x86_64-linux")]`, so that a build for Windows refuses it: it uses `linux::dup2` to send standard error to standard output. |
| `rattle/tests/library/formatting/failed_print.rt` | edited | `#![targets("x86_64-linux")]`, so that a build for Windows refuses it: it uses `linux::dup2` and expects the Linux `Broken pipe` text. |
| `rattle/tests/library/forms/two_views.rs` | edited | `#![targets("x86_64-linux")]`, so that a build for Windows refuses it: it expects `/` as the path separator and `:` as the separator of `PATH`. |
| `rattle/tests/library/io/extensions.rt` | edited | `#![targets("x86_64-linux")]`, so that a build for Windows refuses it: it reads `rdev` of `/dev/null` and uses `std::os::linux` extensions. |
| `rattle/tests/library/paths/every_short_path.rt` | edited | `#![targets("x86_64-linux")]`, so that a build for Windows refuses it: it hashes paths, which depend on `/` as the separator. |
| `rattle/tests/library/paths/listing.rt` | edited | `#![targets("x86_64-linux")]`, so that a build for Windows refuses it: its expected output prints a directory entry with `/` as the separator. |
| `rattle/tests/library/paths/long.rt` | edited | `#![targets("x86_64-linux")]`, so that a build for Windows refuses it: it needs a working directory over 260 characters, which Windows refuses. |
| `rattle/tests/library/paths/own_path.rs` | edited | `#![targets("x86_64-linux")]`, so that a build for Windows refuses it: it uses Unix paths such as `/b`, `/` and `/no/such/file`, with `/` as the separator. |
| `rattle/tests/library/paths/owners.rt` | edited | `#![targets("x86_64-linux")]`, so that a build for Windows refuses it: it uses Unix paths such as `/home/user`, and expects `/` as the separator. |
| `rattle/tests/library/paths/paths.rt` | edited | `#![targets("x86_64-linux")]`, so that a build for Windows refuses it: it expects `/` as the separator and Unix path rules (`/usr/lib`). |
| `rattle/tests/library/paths/shared.rt` | edited | `#![targets("x86_64-linux")]`, so that a build for Windows refuses it: it uses Unix paths such as `/c`, and expects `/` as the separator. |
| `rattle/tests/library/paths/tree.rt` | edited | `#![targets("x86_64-linux")]`, so that a build for Windows refuses it: it makes a file whose name is the byte `\xff`, which is not UTF-8 and which Windows refuses. |
| `rattle/tests/library/process/variables.rs` | edited | `#![targets("x86_64-linux")]`, so that a build for Windows refuses it: it expects `.so` and `lib` as the suffix and prefix of a shared library (`env::consts`). |
| `rattle/tests/programs/linux/others/src/main.rt` | edited | `#![targets("x86_64-linux")]`, so that a build for Windows refuses it: it makes raw Linux system calls (`pipe`, `tee`, `splice`, `select`, `renameat2`, `fstat`). |
| `rattle/tests/programs/linux/unclaimed/src/main.rt` | edited | `#![targets("x86_64-linux")]`, so that a build for Windows refuses it: it makes raw Linux system calls with every kind of parameter. |
| `rattle/library/core/proofs/Invariants/Panicking.antt` | edited | The proofs that #917's bounds messages need |
| `rattle/library/core/proofs/Invariants.antt` | edited | The proofs that #917's bounds messages need |
| `rattle/library/core/proofs/Numbers/Operators/Indices.antt` | edited | The proofs that #917's bounds messages need |
