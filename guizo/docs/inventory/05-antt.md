# AnTT: the type theory and proof assistant

- Baseline commit: `3237c1496bb7566637d2bacf51c67d8c984d4e56` (fork of anthropics/rattle, called Guizo).
- Inventory date: 2026-12-20.
- Scope: everything under `antt/`: crates, kernels, docs, standard library, ports, third-party material, fixtures, tools, editors, benchmarks and the Mathlib translation folder. Two scripts under `rattle/` are cited only to show how Rattle calls AnTT.
- Method: reading only. Nothing was built, run or tested. Counts of files and lines were taken from the checked-out tree and from `git ls-files`; a count of lines is of physical lines, comments and tests included, and is therefore larger than the code-line figures that upstream quotes.
- Labels. Every fact carries exactly one:
  - VERIFIED: the code, script, test or project file that shows it was read.
  - DOCUMENTED UPSTREAM: stated by upstream documentation, not independently checked here.
  - UNKNOWN: could not be determined.
  - ABSENT: searched and not found; the search is stated.
- Caution on the sources. Most soundness statements below can only be DOCUMENTED UPSTREAM: they report runs, attacks and proofs that are not in the tree. Where upstream documents disagree with the code, both sides are given.

## Summary

1. DOCUMENTED UPSTREAM: AnTT is a proof assistant for predicative Cartesian cubical type theory, written in Rust, used for the contract and proof layers of Rattle. Upstream labels it "Research preview. Not maintained and not accepting contributions." (`antt/README.md:3`, `antt/README.md:7`).
2. VERIFIED: the Cargo workspace has 26 members (20 crates under `antt/crates`, 5 kernel crates under `antt/kernels`, and `tools/agda2antt`) and a third-party allowlist of four crates: `libc`, `mimalloc`, `serde_json`, `num-bigint` (`antt/Cargo.toml:13-45`). `antt/Cargo.lock` holds 47 packages, 21 of them from the registry.
3. DOCUMENTED UPSTREAM: two kernels are published. `kernels/judge` (the "main" or "fast" kernel) decides in `antt check` and has no proof. `kernels/proved` (the "slow" kernel) rechecks finished files in `antt-core`; its consistency proof in Lean is not published, and it covers rules of its own, not AnTT's written theory (`antt/README.md:69`, `antt/README.md:87`, `antt/docs/kernel/proved.md:4`, `antt/docs/kernel/proved.md:19`). Both kernels are described as "only days old" (`antt/docs/overview.md:12`).
4. DOCUMENTED UPSTREAM: the old kernel, the reference checker, the Lean proof, most law tests and the lists of open faults are not published (`antt/docs/overview.md:12`, `antt/docs/overview.md:14`, `antt/docs/overview.md:88`, `antt/docs/soundness-record.md:10`). The soundness ledger describes the old, unpublished kernel (`antt/docs/soundness-ledger.md:3`).
5. DOCUMENTED UPSTREAM: the soundness record counts 591 wrong yeses on the trunk since Aug 31, 31 of them a false statement checked, 8 of those still open (`antt/docs/overview.md:75-79`, `antt/docs/soundness-record.md:16-25`). The main kernel itself admitted four closed proofs of ⊥ in December, all reported mended (`antt/docs/soundness-record.md:60-66`).
6. VERIFIED: AnTT has no I/O surface for the programs it evaluates. The Rust sources of `antt/crates` and `antt/kernels` contain no `std::net`, `TcpStream`, `UdpSocket`, `TcpListener` or `tokio`. Programs "run" only as normal forms printed by `antt nf`; Rattle's stage 0 calls it one process per step (`rattle/bootstrap/modules.sh:21-29`, `rattle/reference/stage0/stage0.sh:8-9`).
7. VERIFIED: three native extensions bind types (`nat` with 15 operations, `string` with 7, `char` with 1) and a fourth, `list`, is a name only (`antt/crates/antt-native/src/lib.rs:32`, `nat.rs:87-103`, `string.rs:64-72`, `char.rs:29`, `list.rs:25-27`). Their answers are trusted, not compared with the definitions (`antt/docs/native-extensions.md:16`).
8. VERIFIED: the command's exit status is 0 accepted, 1 refused, 2 called incorrectly, 3 could not tell (`antt/crates/antt-cli/src/lib.rs:1163-1188`). Default limits: 50,000,000 kernel steps and 8 GiB of values per task (`antt/crates/antt-terms/src/store/limits.rs:49-53`).
9. DOCUMENTED UPSTREAM: the cache is on by default, admits cached items on trust without retyping them, and is called "its weakest part" (`antt/docs/what-accepted-says.md:11-14`, `antt/docs/overview.md:89`). A verdict of record needs an empty cache folder or `--no-cache` (`antt/docs/overview.md:58`).
10. DOCUMENTED UPSTREAM: verdicts are vouched for on x86-64 Linux builds with overflow checks only; macOS compiles untested and lacks the cache, the memory watch and the proved kernel (`antt/docs/overview.md:57`). ABSENT: no statement about Windows (searched `Windows|WSL|msvc` in `antt/README.md`, `antt/docs/*.md`, `antt/docs/kernel/*.md`: 0 matches).

## Inventory table

| Capability | Status | Classification | Evidence | Notes |
|---|---|---|---|---|
| Type theory: Π, records with η, paths, extension types, `coe`/`hcom`/`com`, V types, univalence that computes, indexed and higher inductive types | exists | DOCUMENTED UPSTREAM | `antt/docs/overview.md:22-23` | Rules specified in `antt/docs/kernel/` (21 files, about 800 KB) |
| `Prop`, proof irrelevance, K/UIP, cumulativity, coercions, tactic scripts, macros, reflection, `with`, copatterns | missing by design | DOCUMENTED UPSTREAM | `antt/docs/overview.md:37` | |
| Inductive-inductive and inductive-recursive types; tactics written in AnTT | missing | DOCUMENTED UPSTREAM | `antt/docs/overview.md:38` | |
| Coinduction, general recursion, nested types | partial | DOCUMENTED UPSTREAM | `antt/docs/overview.md:39` | Only by library encodings (M-types, well-founded recursion or fuel) |
| Surface language parser, layout, mixfix, scope checker, formatter | exists | VERIFIED (crate present), DOCUMENTED UPSTREAM (roles) | `antt/crates/antt-elab/`, `antt/docs/layout.md:20-26` | 575 `.rs` files, 647,240 physical lines |
| Elaborator core (bidirectional rules, unifier) | exists | DOCUMENTED UPSTREAM | `antt/docs/layout.md:29`, `antt/docs/elaborator/crates.md:31-36` | "as new as the main kernel" (`antt/docs/overview.md:13`) |
| Compiler of matches | exists | DOCUMENTED UPSTREAM | `antt/docs/layout.md:31` | `crates/antt-matches` |
| Tactics (`rw`, `simp`, `grw`, `cc`, `omega`, `search`, `grind`, `grind_qf`, `hlevel`, `assumption`, `reify`, `first_of`) | exists | DOCUMENTED UPSTREAM | `antt/docs/elaborator/crates.md:39-41` | Tactics are terms, not scripts; "hours of attack behind them" (`antt/docs/overview.md:63`) |
| Main kernel (`antt-judge`) | exists | VERIFIED (crate, deps), DOCUMENTED UPSTREAM (behaviour) | `antt/kernels/judge/Cargo.toml`, `antt/docs/kernel/judge.md:3-13` | Unproved; depends on `libc` and `num-bigint` only |
| Proved kernel (`antt-proved`, 4 crates) | partial | DOCUMENTED UPSTREAM | `antt/docs/kernel/proved.md:3-32` | Code published; proof, translators' patches and proof scripts not published; Linux only |
| Old kernel and reference checker | missing | DOCUMENTED UPSTREAM | `antt/docs/overview.md:12`, `antt/docs/overview.md:118` | Named by many pages; not in the tree |
| `antt-core` recheck without elaborator | exists | VERIFIED (crate, deps), DOCUMENTED UPSTREAM (semantics) | `antt/crates/antt-core/Cargo.toml`, `antt/docs/core-checker.md:3-7` | Links both kernels, no elaborator crate |
| Evaluator for normal forms (`antt nf`) | exists | VERIFIED (CLI help), DOCUMENTED UPSTREAM (confirmation by kernel) | `antt/crates/antt-cli/src/lib.rs:84-92`, `antt/docs/what-accepted-says.md:7` | The only way a program "runs" |
| Code generation, machine words, arrays | missing | DOCUMENTED UPSTREAM | `antt/docs/overview.md:33` | "no machine words, arrays or machine code" |
| File, network, clock, randomness primitives in the language | missing | ABSENT | search described under "How AnTT runs programs" | |
| Native extensions `nat`, `char`, `string` | exists | VERIFIED | `antt/crates/antt-native/src/lib.rs:32` | Trusted Rust answers |
| Native extension `list` | missing (name only) | VERIFIED | `antt/crates/antt-native/src/list.rs:25-27` | |
| Host-defined native extensions with literals | missing | DOCUMENTED UPSTREAM | `antt/docs/overview.md:38`, `antt/docs/native-extensions.md:7` | Interface exists "on trust"; a session with another extension that has literals is refused |
| Export format for outside checkers | exists | DOCUMENTED UPSTREAM | `antt/docs/export-format.md:3-16` | `crates/antt-export`; admissions are believed, not covered by digests |
| Parallel checking (`-j`) | exists | DOCUMENTED UPSTREAM | `antt/docs/parallelism.md:152`, `antt/docs/parallelism.md:185-187` | Default: cores, at most 8; five listed exceptions to determinism |
| Step, memory, stack, arena and process limits | exists | VERIFIED (step and memory defaults), DOCUMENTED UPSTREAM (the rest of the table) | `antt/crates/antt-terms/src/store/limits.rs:49-53`, `antt/docs/slow-checks.md:37-48` | |
| Declaration-level cache | exists | DOCUMENTED UPSTREAM | `antt/docs/what-accepted-says.md:11-19` | On by default; trusted; not on macOS |
| Standard library `std` and five more (`native`, `text`, `reals`, `reals_classical`, `solver`) | exists | VERIFIED (trees and project files), DOCUMENTED UPSTREAM (contents) | `antt/lib/antt-project.json:1`, `antt/lib/README.md:22-59` | Many files are symbolic links into `antt/third_party` |
| Ports: cubical Agda, mathlib slice, Iris-style separation logic | exists | VERIFIED (trees), DOCUMENTED UPSTREAM (contents) | `antt/docs/layout.md:55-65`, `antt/port/` | 481 of the tracked files under `antt/port` are symbolic links |
| Mathlib translation and GRH demo | exists (library); demo is generated | DOCUMENTED UPSTREAM | `antt/mathlib/README.md:5-6`, `antt/mathlib/README.md:24` | On three axioms (`antt/mathlib/antt-project.json:14-18`) |
| Conversion tools: `agda2antt`, Lean translator | exists | VERIFIED (folders), DOCUMENTED UPSTREAM (behaviour) | `antt/tools/agda2antt/README.md:3-4`, `antt/mathlib/tools/` | `agda2antt` needs Agda 2.8.0 |
| Fixtures with pinned verdicts | exists | VERIFIED (counts), DOCUMENTED UPSTREAM (contract) | `antt/fixtures/README.md:3-22` | Counts under "Fixtures and tests" |
| Language server (`antt lsp`) | exists | VERIFIED (crate), DOCUMENTED UPSTREAM (features) | `antt/crates/antt-lsp/`, `antt/docs/tooling.md:10-13` | |
| Editor grammars (TextMate, tree-sitter) | partial | VERIFIED (files), DOCUMENTED UPSTREAM (status) | `antt/editors/antt.tmLanguage.json`, `antt/editors/tree-sitter/README.md:3-12` | Generated tree-sitter parser not kept; "No gate builds or runs it" (`antt/docs/layout.md:75`) |
| Editor client, Unicode input method | missing | DOCUMENTED UPSTREAM | `antt/docs/overview.md:122` | |
| Library versioning, package registry | missing | DOCUMENTED UPSTREAM | `antt/docs/packaging.md:283` | "Libraries have no versions" |
| Bazel rules for AnTT libraries | missing | DOCUMENTED UPSTREAM | `antt/docs/packaging.md:289` | "the Bazel package drawn here is not built" |
| Embedding as a Rust library with plug-ins | exists | VERIFIED (module doc), DOCUMENTED UPSTREAM (contract) | `antt/crates/antt-elab/src/plugin.rs:4-21`, `antt/README.md:16` | Hosts must set `overflow-checks = true` |
| Pinned Rust toolchain | exists | VERIFIED | `antt/rust-toolchain.toml:6-9` | `nightly-2026-08-15` |

## Details per topic

### What AnTT is

- DOCUMENTED UPSTREAM: "a proof assistant implementing predicative Cartesian cubical type theory", "most directly inspired by (Cubical) Agda and cooltt", used "for the contract and proof layers of Rattle" (`antt/README.md:7`). It is "designed for large-scale verification projects consisting primarily of agent-authored code" (`antt/README.md:9`).
- DOCUMENTED UPSTREAM: the surface language is "a small Agda with Rust's modules and tactics as terms" (`antt/docs/overview.md:9`). Definitions are opaque by default, with controlled unfolding (`unfolding`, `abbrev`, `unfoldable`) (`antt/README.md:13-14`, `antt/docs/overview.md:26`).
- DOCUMENTED UPSTREAM: classical logic is opt-in by named axioms; excluded middle (`lem`) and choice (`ac`) are built-in axioms that a project accepts by name (`antt/docs/overview.md:27`). VERIFIED: shipped project files do so, for example `"axioms": ["Prim.Axiom.lem", "Prim.Axiom.ac"]` (`antt/lib/reals-classical/antt-project.json:5`).
- DOCUMENTED UPSTREAM: neither kernel has a termination, positivity or coverage checker; functions arrive as eliminators and the signature grammar admits strictly positive data only (`antt/docs/overview.md:55`).

### Workspace, crates and their roles

VERIFIED: members are `crates/*`, `kernels/*` and `tools/agda2antt`; edition 2024; `publish = false` (`antt/Cargo.toml:13-19`). All 26 workspace packages have version `0.0.0` in `antt/Cargo.lock`.

Roles below are DOCUMENTED UPSTREAM from `antt/docs/layout.md:11-49` and `antt/docs/elaborator/crates.md:10-41`. File and line counts are VERIFIED from the tree (physical lines of `.rs` files, comments and tests included).

| Crate | Role | `.rs` files / lines |
|---|---|---|
| `crates/antt` | the program `antt`, and the fixture gate (its `tests/` folder has 212 entries) | 221 / 101,954 |
| `crates/antt-cli` | the commands of `antt`, as a library | 3 / 7,486 |
| `crates/antt-elab` | surface language: lexer, layout rule, parser, scope checking with mixfix, the session, messages, formatter, editor front end, cache, plug-ins | 575 / 647,240 |
| `crates/antt-refiner` | core of the elaborator: bidirectional rules, unifier, derived definitions | 87 / 58,582 |
| `crates/antt-matches` | compiler of matches | 60 / 51,939 |
| `crates/antt-tactics` | the tactics, each a function from a call's task to a term | 189 / 82,700 |
| `crates/antt-values` | the elaborator's copy of the main kernel's evaluator and conversion, with blanks (metavariables) | 44 / 33,402 |
| `crates/antt-tree` | data exchanged between front end, core, tactics and session | 14 / 6,214 |
| `crates/antt-terms` | a session's terms, levels, declarations and tables; admits, names and orders items; no checker | 44 / 19,809 |
| `crates/antt-text` | textual core format: parser, scope checker, printer, content hashes, and `door`, which hands items to a kernel | 66 / 62,995 |
| `crates/antt-bytes` | byte formats of terms, names, sums, the kernels' interface | 11 / 2,623 |
| `crates/antt-formats` | layouts of checked files, parts and interfaces | 8 / 3,759 |
| `crates/antt-appendvec` | append-only reserved tables under the term arena; SHA-256 compression by CPU instructions; `unsafe` blocks checked under Miri | 6 / 1,468 |
| `crates/antt-native` | native extensions `nat`, `list`, `char`, `string` | 8 / 2,767 |
| `crates/antt-export` | export of a session's items as bytes for outside checkers | 18 / 4,161 |
| `crates/antt-core` | the program `antt-core` (recheck without elaborator) | 17 / 4,143 |
| `crates/antt-ide` | traits between a front end and the editor | 1 / 432 |
| `crates/antt-lsp` | the language server | 6 / 3,583 |
| `crates/antt-meter` | watch on the resident memory of the process (`--process-memory`) | 1 / 509 |
| `crates/antt-process-sys` | system calls that std does not offer safely | 1 / 104 |
| `kernels/judge` | main kernel `antt-judge` | 38 / 23,174 |
| `kernels/proved` (+ `kernel`, `store`, `wide`) | proved kernel `antt-proved` | 75 / 20,751 |

- VERIFIED: `kernels/judge` depends on `libc` and `num-bigint` only; `kernels/proved` depends on its three sub-crates only, of which `wide` takes `num-bigint` (the `[dependencies]` tables of `antt/kernels/judge/Cargo.toml`, `antt/kernels/proved/Cargo.toml`, `antt/kernels/proved/wide/Cargo.toml`, `antt/kernels/proved/kernel/Cargo.toml`).
- VERIFIED: `antt-core` links `antt-judge`, `antt-proved`, `antt-terms`, `antt-text`, `antt-native`, `antt-meter` and `mimalloc`, and no elaborator crate (`antt/crates/antt-core/Cargo.toml`). DOCUMENTED UPSTREAM: "It links no part of the elaborator, its cache or its loader; the gate holds it to that." (`antt/docs/core-checker.md:6`).
- VERIFIED: `unsafe_code = "deny"` at workspace level, with six named exceptions: `antt-appendvec`, `antt-judge`, `antt-values`, `antt-process-sys`, `antt-proved-store` and `antt-proved` (`antt/Cargo.toml:72-75`). In `antt/kernels/judge/src` the word `unsafe` occurs in two files only, `raw.rs` (48 times) and `term.rs` (4 times), which agrees with upstream's "`unsafe` in one file and four calls of it" (`antt/docs/overview.md:49`).
- DOCUMENTED UPSTREAM versus VERIFIED, on size: upstream quotes code lines "without comments and tests": main kernel 17,238, proved kernel 16,574, elaborator 410,123, whole 501,743 (`antt/docs/overview.md:45-53`, `antt/docs/overview.md:99`). The physical-line counts above are larger because they include comments and tests. The two were not reconciled.

### The kernels

There are two independent Rust implementations in the tree, and neither is an independent judge of the other in the strict sense.

- DOCUMENTED UPSTREAM: `kernels/judge` "is a kernel for finished terms. It decides the theory ... with typed conversion, and answers yes, no, or that it met a limit"; it "has no metavariables, prints no term, and links no other crate of AnTT" (`antt/docs/kernel/judge.md:3-4`). It runs long computations as bytecode ("Lowered code") and has a set of cost devices, each of which "can change a verdict if it is wrong" (`antt/docs/kernel/judge.md:19`, `antt/docs/kernel/judge.md:28`). A build by `tools/cfg/plain-way.toml` turns most devices off for testing.
- DOCUMENTED UPSTREAM: the interface to a kernel is a byte frame and a yes/no answer (`Kernel::open`, `Kernel::connect`, `Door::exchange`) (`antt/docs/kernel/wire.md:8-16`).
- DOCUMENTED UPSTREAM: `kernels/proved` "was written from the main one's code, so where the theorem is silent it is no independent judge" (`antt/docs/overview.md:64`). The theorem: a set of definitions that the translated kernel accepts, "If it has no axiom and lacks no body, it has a model", so none proves ⊥ (`antt/docs/kernel/proved.md:8-11`). Not proved: AnTT's own rules of `theory.md` ("the consistency of `theory.md` doesn't follow"), a model under any axiom, a live session, that a "no" is right, and that the driver runs as described (`antt/docs/kernel/proved.md:19-23`).
- DOCUMENTED UPSTREAM: "Charon and Aeneas translate its rules to Lean, where that translation is proved sound. The proof is not published, and is kept outside this tree." (`antt/docs/kernel/proved.md:4`); "Neither the proof nor our patches of the translators are published, so you have our word for it" (`antt/docs/overview.md:64`).
- DOCUMENTED UPSTREAM: the proved kernel "runs on Linux alone" and each of its heaps "reserves up to 128 GiB of address space" (`antt/docs/kernel/proved.md:55`). VERIFIED: `antt-core` refuses the proved kernel off Linux with the words "the proved kernel runs on Linux alone; use --kernel new" and exit status 2 (`antt/crates/antt-core/src/lib.rs:243-245`).
- DOCUMENTED UPSTREAM: a third and a fourth checker are named but not published: the old kernel, "which decided until December", and a reference checker of some 9,900 lines (`antt/docs/overview.md:12`, `antt/docs/overview.md:70`). A rival kernel "is not in this folder" (`antt/docs/soundness-record.md:71`).
- DOCUMENTED UPSTREAM: `antt-core --kernel proved|new|both` selects which kernel rechecks; the proved one is the default (`antt/docs/core-checker.md:29`).

### The trusted base

DOCUMENTED UPSTREAM, quoted from `antt/README.md:69`: "`antt check` trusts the fast kernel, the serializer and other code that pass terms to it, any cache from previous runs, any enabled native extensions, the third-party crates `libc`, `num-bigint`, and `mimalloc`, and the Rust toolchain. It also trusts that the elaborator and any plugins transform your source into the intended statement."

Further items, all DOCUMENTED UPSTREAM:

- The code that hands terms to the kernel (`door` in antt-text, `wire` in antt-bytes, `crates/antt-elab/src/session/kernel.rs`), the tables of `crates/antt-terms`, and "seven built-in definitions that only a test checks" (`antt/docs/overview.md:49`).
- The elaborator is unverified for meaning: "It decides which statement a text means, and no second program checks that." (`antt/docs/overview.md:63`).
- In a build without debug assertions the derivation of eliminators from a data signature is trusted (`antt/docs/soundness-ledger.md:10`, `antt/docs/soundness-record.md:792`).
- The recommended final check is a fresh cache plus the slow kernel: `export ANTT_CACHE_DIR=$(mktemp -d)`, `antt check src`, `antt-core --show NAME $ANTT_CACHE_DIR` (`antt/README.md:72-74`). `antt-core` does not read the project file, so axioms and native extensions are passed by `--allow-axioms` and `--allow-native-ext` (`antt/README.md:78`).
- Hosts that link the crates must set `overflow-checks = true`, "so that wrapping arithmetic does not yield proofs of `⊥`" (`antt/README.md:16`). VERIFIED: the workspace release profile sets `overflow-checks = true` (`antt/Cargo.toml:142`).

### The soundness ledger and the soundness record

- DOCUMENTED UPSTREAM: `antt/docs/soundness-ledger.md` states invariants I1 to I18, a table of eleven areas "in which checkers of this kind go wrong", and a list of what lies "Outside every published theorem". Its first line says "This page is of the old kernel as it stood until December" and that its checker and evaluator "are not published" (`antt/docs/soundness-ledger.md:3`). It is therefore a design record, not a description of the code that now decides.
- DOCUMENTED UPSTREAM: outside every published theorem, by the ledger: η at an empty type; decidability and canonicity of the rules for V and formal composite types ("conjectured, not proven" by their author); the combination of the cofibration logic with the universe and data schemas; extension types and constructor boundaries with arbitrary boundaries; decidability of conversion; uniqueness of types for neutrals and injectivity of formers; and a model for `lem` and `ac` (`antt/docs/soundness-ledger.md:45`).
- DOCUMENTED UPSTREAM: `antt/docs/soundness-record.md` classifies rows as F (a false statement admitted), S (stale or not what the text meant), N (a rule not enforced), Q (a wrong query answer) (`antt/docs/soundness-record.md:13`). Counts are lower bounds, since "Faults cured before 2026-11-02 were not all kept" (`antt/docs/soundness-record.md:6`).

The eight F rows that upstream lists as open (`antt/docs/soundness-record.md:18-25`), all DOCUMENTED UPSTREAM:

| Row | Who meets it | Short description |
|---|---|---|
| E291 | the command | A file very deep, behind some 40 links, in a closed folder or below a module that does not parse is not seen; a mount or left-over interface can stand over it and an allowed axiom reads otherwise |
| C116 (a class) | the command | What AnTT fills in, in or beneath an allowed axiom's statement (a tactic's term, an instance, an implicit argument) can differ between runs; ⊥ was drawn at default limits in made-up texts |
| C93 | the command and hosts | A changed axiom passes the link by steps not run again; ⊥ passes with no axiom where a file is overwritten in place during a run |
| E280 (a class) | the command, from source, and hosts | A name, operator, fixity or import read otherwise than the rules say can give ⊥ under an allowed axiom |
| E273 | hosts | A plug-in tactic's own set turned by another library's line |
| C104 | hosts, and a check of a folder below a library's root | A stale facade lists no axiom |
| C117 | hosts | An axiom over a plug-in's fall-back reads otherwise from run to run |
| C125 | hosts | A step's old parts cannot be moved away; give each step an empty folder |

Other open figures, DOCUMENTED UPSTREAM: stale cache answers 84 found, 21 open; texts that meant another term 167 found, 65 open; a tactic's choice moving with spelling, order, cache or an option 148 found, 78 open; a rule not enforced 161 found, 82 open (`antt/docs/overview.md:80-83`). Upstream keeps unpublished lists "of some 750 open faults, and of some 1,200 from the attacks since the new elaborator came" (`antt/docs/overview.md:88`).

Rows of the record whose last cell begins with "open", counted here from the tables of `antt/docs/soundness-record.md` (the count is VERIFIED as a count of rows; what the rows say is DOCUMENTED UPSTREAM): the new elaborator 102 of 139 rows; the kernel through its Rust API 2 of 13; native extensions 3 of 4; reading of text 1 of 10; the cache 30 of 114; the elaborator 122 of 299. That is 260 open rows, and the per-section figures agree with the summary table at `antt/docs/soundness-record.md:33-36` (102 = 74 + 1 + 27; 30 = 5 + 1 + 2 + 20 + 1 + 1; 122 = 3 + 68 + 51).

Open rows that concern a host program linking AnTT as a library, which is how Rattle uses it (`antt/Cargo.toml:9-11`), DOCUMENTED UPSTREAM:

- A6: "bare handles of another session ... read as own: well typed as printed", marked "open (as designed)" (`antt/docs/soundness-record.md:266`).
- A10: "public queries fooled, eight ways run; `infer` types a closed term as `Empty`; the admitting call refused each that was followed up" (`antt/docs/soundness-record.md:270`).
- N1 to N3: a native operation bound to a definition not written for it gives a closed ⊥; a host's own extension under one of AnTT's names is bound to the new kernel's operations by number (`antt/docs/soundness-record.md:279-281`). Upstream does not count N1 to N3 among the eight, since they are "what a trusted extension computes" (`antt/docs/soundness-record.md:16`).

The main kernel's own record, DOCUMENTED UPSTREAM (`antt/docs/soundness-record.md:60-66`): J1 (an abstract definition equaled its body, kind N), J2 and J3 (closed proofs of ⊥, Dec 11), J4 and J5 (closed proofs of ⊥ by counts cut to 32 bits, Dec 14, needing 16 GiB or more). All five are marked fixed on the day found. Still listed as "not done": "a proof; a reading by a person; months of use" (`antt/docs/soundness-record.md:79`).

Open against the proved kernel, DOCUMENTED UPSTREAM: "a forged file can keep it running past its limits; and a made twin of a 64-bit hash makes it refuse a true text; and a count that wraps lets a crafted file skip the class check of its variables" (`antt/docs/soundness-record.md:91`).

Upstream's own summary of the case against, DOCUMENTED UPSTREAM: "AnTT is three months old, both kernels and the elaborator's core are days old, no checker here was written apart from the main kernel, and there are few users; it was written and attacked by one family of models, and no outside person has audited it; the cache is its weakest part" (`antt/docs/overview.md:89`).

### Native extensions

- DOCUMENTED UPSTREAM: an extension gives one data type, with no parameters or indices, a fast representation; it ships as a checked AnTT module `Prim.Native.<Name>` plus Rust that computes some of its definitions. "Where an operation is applied to such values, the kernel calls the Rust and takes its answer. **It never compares that answer with the module's definition.** That is the trust." (`antt/docs/native-extensions.md:11-18`).
- DOCUMENTED UPSTREAM: the contract is eleven duties; a wrong value costs consistency ("a closed proof of `⊥` is admitted (run)") (`antt/docs/native-extensions.md:30-40`, `antt/docs/native-extensions.md:48`). Checked: shapes at session start and duties 3 and 9 per call; trusted: duties 1, 2, 6, 10, 11 (`antt/docs/native-extensions.md:57`).
- VERIFIED: the registry list is `ALL = [nat, list, char, string]` (`antt/crates/antt-native/src/lib.rs:32`).
  - `nat`: 15 operations: `+ * - / % compare ^ min max bit_and bit_or bit_xor shift_left shift_right log2` (`antt/crates/antt-native/src/nat.rs:87-103`); arithmetic by machine words when they fit, else by `BigUint` (`nat.rs:226-245`).
  - `string`: 7 operations: `++ len count compare char_at slice find`; lengths and positions count UTF-8 bytes (`antt/crates/antt-native/src/string.rs:64-72`, `string.rs:193-195`). It requires `nat` and `char` (`string.rs:121`).
  - `char`: 1 operation, `len_utf8`; a character is a `nat` field plus a proof field (`antt/crates/antt-native/src/char.rs:27-29`).
  - `list`: "a name only so far: it binds no type and computes nothing" (`antt/crates/antt-native/src/list.rs:25-27`).
- Docs versus code: `antt/docs/native-extensions.md:295` speaks of "each of our 20 operations"; `antt/docs/tooling.md:593` says "fifteen operations" for `nat` and `antt/docs/tooling.md:600` says "eight operations" for text. The code has 15 + 7 + 1 = 23 (VERIFIED). The tooling page agrees with the code; the "20" was not reconciled.
- DOCUMENTED UPSTREAM: switching on: `antt check --allow-native-ext nat FILE` or `"native-extensions": ["nat"]` in `antt-project.json`; "nothing is enabled implicitly"; "**No run with an extension on is clean.**" (`antt/docs/native-extensions.md:90-92`).
- DOCUMENTED UPSTREAM: both published kernels have their own code for `nat`, `char` and `string`; "the proved one checks the laws of each operation where it is bound" (`antt/docs/native-extensions.md:7`).

### How AnTT runs programs

- VERIFIED: `antt nf FILE NAME` checks the file and prints the β-normal form of a definition; `--whole` prints it however long, `--shared` prints it as a module that keeps sharing, `--proofs` computes proofs too (`antt/crates/antt-cli/src/lib.rs:84-92`).
- DOCUMENTED UPSTREAM: the normal form is "computed by the elaborator's evaluator, and given out only after the kernel has judged the definition equal to the result" (`antt/docs/what-accepted-says.md:7`).
- VERIFIED: Rattle's bootstrap uses this as its interpreter. Each step writes a module `abbrev pub value : TYPE` and runs `"$ANTT" nf --whole --step-limit 400000000000 --memory-limit 256GiB ... "src/Step$1.antt" value` (`rattle/bootstrap/modules.sh:10-29`). The reason is stated in the script: "antt reads no files, and frees no memory while it evaluates. So each step is a process, which prints a module for later ones." (`rattle/reference/stage0/stage0.sh:8-9`).
- VERIFIED: no network API in the tool's Rust sources: 0 matches for `std::net`, `TcpStream`, `UdpSocket`, `TcpListener`, `tokio` and `socket(` under `antt/crates` and `antt/kernels`. The only `async fn` are two in `antt/crates/antt-elab/src/session/task.rs:12` and `:97`, and no async runtime crate is in `antt/Cargo.lock`.
- ABSENT: I/O, clock or randomness names in the libraries: 0 matches for the words `socket`, `Socket`, `clock`, `Clock`, `random`, `Random`, `readFile`, `read_file`, `IO` in `.antt` files under `antt/lib`; in `antt/crates/antt-native/modules` the same words plus `Word`, `u8`, `u64`, `Byte` gave one match, a comment (`antt/crates/antt-native/modules/Char.antt:36`).
- DOCUMENTED UPSTREAM: "no machine words, arrays or machine code; the main kernel runs long computations as bytecode" (`antt/docs/overview.md:33`).

### Performance and parallelism

- DOCUMENTED UPSTREAM: "On a cold run, AnTT checks a translation of nearly all of Mathlib in about six minutes on 16 cores (preliminary)" (`antt/README.md:14`). The Rattle figure (52,000 declarations in under a minute at eight jobs) is from "an earlier, unpublished version" under the old kernel (`antt/docs/overview.md:15`).
- DOCUMENTED UPSTREAM: benchmark figures are "preliminary" and most "were taken at different states of the old kernel ... run again before you quote one" (`antt/bench/README.md:3-4`). `bench/cross` compares with smalltt, Agda, Lean 4 and cctt (`antt/bench/README.md:16-17`).
- DOCUMENTED UPSTREAM: from `-j 2` on, modules of a library are elaborated side by side on threads in one session; the default is "the machine's cores, up to 8"; "Each item is checked once, by the one kernel, and nothing forks." (`antt/docs/parallelism.md:152`). VERIFIED: the CLI help says the same default (`antt/crates/antt-cli/src/lib.rs:13-20`).
- DOCUMENTED UPSTREAM: the contract is that output does not depend on the number of threads, with five listed exceptions (arena filling, how much of the cache was opened, orders that go by admission, a host's refused check over stale steps, core text at a limit) (`antt/docs/parallelism.md:166-171`, `antt/docs/parallelism.md:185`). It is tested by `crates/antt/tests/schedule_oracle.rs` at `-j` 1, 4, 16 and 64 (`antt/docs/parallelism.md:187`). VERIFIED: that test file exists, and `devloop.sh --landing` skips it (`antt/devloop.sh:36-38`).
- DOCUMENTED UPSTREAM: the build "takes about 15 minutes and 9 GiB of memory" (`antt/README.md:59`); a PGO build is "about a tenth faster" (`antt/docs/layout.md:142`).

### Memory and step limits

DOCUMENTED UPSTREAM, from the table at `antt/docs/slow-checks.md:37-48`. The first two rows are VERIFIED in code: `DEFAULT_MAX_BYTES = 8 << 30` and `DEFAULT_MAX_STEPS = 50_000_000`, with a ceiling `MOST_STEPS` of 10^16 (`antt/crates/antt-terms/src/store/limits.rs:49-55`), and the help text repeats them (`antt/crates/antt-cli/src/lib.rs:161`):

| Limit | Default | Flag |
|---|---|---|
| Kernel steps per task | 50,000,000 | `--step-limit N` |
| Memory of one task's values | 8 GiB | `--memory-limit SIZE` |
| A tactic's call | 10,000,000 steps | `steps n` at the call, no flag |
| Stack | 1024 MiB | none |
| Whole process | nine tenths of the machine | `--process-memory SIZE` |
| Session term arena | 536,870,912 nodes | `--arena-nodes N`, at most 1,073,741,823 |

- DOCUMENTED UPSTREAM: "Limits are held against each task, so a sum can pass them." (`antt/docs/slow-checks.md:27`). Steps "are the same on every machine and in every run" unless the machine stopped a declaration (`antt/docs/slow-checks.md:33`).
- DOCUMENTED UPSTREAM: with threads, "`--memory-limit` bounds one task, and each thread runs one. Each thread's stack counts as 1 GiB against a limit on the address space" (`antt/docs/parallelism.md:173`).
- VERIFIED: a limit ends with exit status 3, not 1 (`antt/crates/antt-cli/src/lib.rs:1181-1186`).

### The cache and why it is trusted

All DOCUMENTED UPSTREAM, from `antt/docs/what-accepted-says.md`:

- Location: `$ANTT_CACHE_DIR` if it is an absolute path, else `$XDG_CACHE_HOME/antt`, else `~/.cache/antt` (line 12).
- What it does: a module whose source, imports and checking build are unchanged is loaded from its artifact; within a changed module, unchanged declaration groups are installed from records (line 12).
- Trust: "The kernel items so loaded or installed are admitted ON TRUST ... this run's kernel does not check them again" (line 13). A load "runs only the kernel's scope pass on what it reads and types nothing" (line 14).
- Why upstream considers it acceptable: entries carry a build stamp (a hash of the elaborator's sources, `Cargo.lock`, compiler version and settings, joined with the executable's build id), each file is written under a temporary name and renamed, each use is checked against a checksum, and the writer reads back what it wrote before caching (lines 12 and 14).
- What it does not defend against: "an artifact's or record pack's integrity line detects damage, not authorship ... signing is not built" (line 14); "forged or corrupted `oantt` files are not a concern" of the design (line 11).
- Escape: "`antt check --no-cache` elaborates and checks everything from source and rests on nothing on disk" (line 17).
- Record: 21 false statements were checked over the cache, 5 are still open (`antt/docs/soundness-record.md:34`). "For a verdict of record, use an empty cache folder of its own ... never a folder that holds sources, since a check deletes there" (`antt/docs/overview.md:58`).

### The standard library (`antt/lib`)

- VERIFIED: six library trees, each with its own project file: `std` (`antt/lib/antt-project.json:1`), `native` (`antt/lib/native/antt-project.json:1-5`), `text` (`antt/lib/native-text/antt-project.json:1-5`), `reals` (`antt/lib/reals/antt-project.json:1-5`), `reals_classical` (`antt/lib/reals-classical/antt-project.json:1-6`), `solver` (`antt/lib/solver/antt-project.json:1-5`). `std` enables no native extension and accepts no axiom; `native`, `reals` and `solver` enable `nat`; `text` enables `nat`, `char`, `string`; `reals_classical` accepts `Prim.Axiom.lem` and `Prim.Axiom.ac`.
- DOCUMENTED UPSTREAM: `std` follows Lean's core library in names and has `Path`, `Identity`, `HLevel`, `Logic`, `Equiv`, `HProp`, unary `Nat`, `Univalence`, `Bool`, `Fin`, `Int`, `Option`, `Sum`, `List`, `WellFounded`, `Algebra`, `Binary`, `Circle`, `Torus`, `Sip`, `HubSpoke`, `SetTrunc`, `M`, `W`, `Quot` and more (`antt/lib/README.md:22-59`, `antt/lib/README.md:80-145`).
- DOCUMENTED UPSTREAM: `native` bridges unary and native ℕ, carrying lemmas by the structure identity principle; it has `Bits` (laws of `bit_and`, `bit_or`, `bit_xor`, `log2`, `bit_not`, `test_bit`), `List` (`length`, `take`, `drop` at native numbers), `Gcd`, `Int`, `Rat` (`antt/lib/README.md:147-175`). VERIFIED: those module files exist under `antt/lib/native/src`.
- VERIFIED: `antt/lib/native-text/src/TextBytes.antt:52` defines `bytes : String → List ℕ`, a text's UTF-8 as a list of numbers.
- DOCUMENTED UPSTREAM: `reals` holds the Dedekind reals and analysis; `solver` holds `ring`-like and `linarith`-like solvers written in AnTT (`antt/docs/overview.md:35`, `antt/docs/overview.md:39`). VERIFIED: `antt/lib/solver/src` has `Ring.antt`, `Linarith.antt`, `Groebner.antt`, `Simplex.antt`, `NormNum.antt` and others.
- DOCUMENTED UPSTREAM: every module is gated as must-accept by `library_gate` in `crates/antt/tests/fixture_gate.rs` (`antt/lib/README.md:10-12`). VERIFIED: the test file exists.
- VERIFIED: 71 tracked paths under `antt/lib` are symbolic links (mode 120000 in `git ls-files -s`), for example `antt/lib/src/Nat.antt` → `../../third_party/lean4/lib/src/Nat.antt`. DOCUMENTED UPSTREAM: "copy folders such as `lib/` with `cp -rL`" (`antt/README.md:65`). A checkout that does not materialize symbolic links cannot check the library as it stands.

### Ports, third-party material and conversion tools

- VERIFIED: `antt/port` has `collections`, `cubical`, `seplogic`; 481 tracked paths under it are symbolic links into `antt/third_party`.
- DOCUMENTED UPSTREAM: `port/cubical` is generated by `tools/agda2antt` from Agda's cubical library 0.9, pruned to what AnTT admits (`antt/docs/layout.md:55-60`, `antt/NOTICE.md:9`). `agda2antt` translates from Agda's elaborated internal syntax and needs Agda 2.8.0 (`antt/tools/agda2antt/README.md:3-4`).
- DOCUMENTED UPSTREAM: `port/collections` is "ported by hand from Lean's mathlib at 51e6992e. It accepts no axiom." (`antt/port/collections/README.md:3`). VERIFIED: its project file lists no axiom (`antt/port/collections/antt-project.json:1-4`).
- DOCUMENTED UPSTREAM: `port/seplogic` is an Iris-style separation logic (resource algebras, assertions, proof-mode lemmas, program semantics), "a port of an unpublished Lean library of Anthropic's" (`antt/port/seplogic/README.md:3-4`). VERIFIED: it accepts `Prim.Axiom.ac` and `Prim.Axiom.lem` (`antt/port/seplogic/antt-project.json:4`).
- DOCUMENTED UPSTREAM: `antt/mathlib/src` "contains nearly all of Lean's Mathlib as an AnTT library, including all but 88 of the 230,940 theorems outside of its tactics and deprecated names"; the GRH translation "has 1.4 GB of proof terms, so you generate it on your own machine" and needs Lean 4.35.0 (`antt/mathlib/README.md:5-6`, `antt/mathlib/README.md:15`). "The translated Mathlib statements are different, since nothing proves that they mean the same thing as Lean's." (`antt/mathlib/README.md:35`). VERIFIED: the library accepts three axioms, `Prim.Axiom.ac`, `Prim.Axiom.lem`, `coded.Choice.eps` (`antt/mathlib/antt-project.json:14-18`).
- DOCUMENTED UPSTREAM: `antt/NOTICE.md:7-25` lists the upstreams and licenses: Agda's cubical library (MIT), Agda built-ins (MIT), mathlib, Lean core, Batteries, iris-lean (Apache-2.0), Iris and std++ (BSD-3-Clause), cctt and smalltt (MIT), redtt and cooltt (Apache-2.0), elaboration-zoo (BSD-3-Clause), kado, the Unicode Character Database. Files that follow upstream code and live under `third_party/` include `crates/antt-bytes/src/hash.rs` (XZ Utils), `crates/antt-appendvec/src/sha_ni.rs` (sha2) and `crates/antt-lsp/src/framing.rs` (lsp-server) (`antt/NOTICE.md:37-50`). VERIFIED: `antt/third_party` has 31 folders.

### Fixtures and how tests are organised

- DOCUMENTED UPSTREAM: a kernel fixture is one `.core.antt` file under `accept/<area>/` or `reject/<area>/` whose first line pins the verdict (`-- expect: accept`, or `-- expect: reject [Kind] <definition>`); "Rejection with a different kind, or in a different definition, is a failure" (`antt/fixtures/README.md:9-22`). Surface fixtures live under `fixtures/surface` (`antt/fixtures/README.md:6-7`).
- VERIFIED, file counts in the tree: `fixtures/accept` 1,116 `.core.antt`; `fixtures/reject` 1,177; `fixtures/surface/accept` 957 `.antt`; `fixtures/surface/reject` 708; `fixtures/surface/report` 54; `fixtures/surface/libraries` 355; `fixtures/native/accept` 50; `fixtures/native/reject` 45; `fixtures/calls` 123; `fixtures/matches` 2,139. Areas under `accept` and `reject`: `axioms`, `core`, `cube`, `cubical`, `eliminators`, `evaluation`, `hits`, `indexed-families`, `kan-data`, `sealed`, `signatures`, `theory`, `universe`.
- Docs versus tree: upstream quotes "2,423 texts that must pass, 1,928 that must be refused" (`antt/docs/overview.md:72`). The reject trees above sum to 1,930 and the accept trees to 2,123. VERIFIED: upstream's counter goes by a file's first line (`-- expect: accept` or `-- expect: reject`), not by folder (`antt/tools/front-page/counts.py:201-202`), so files with such a header outside the accept and reject trees are counted too; which files make up the difference was not traced.
- VERIFIED: gate and oracle tests in `antt/crates/antt/tests` include `fixture_gate.rs`, `port_gate.rs`, `project_gate.rs`, `primer.rs`, `front_page.rs`, `schedule_oracle.rs`, `parallel_oracle.rs`, `incremental_oracle.rs`, `walks_oracle.rs`, `one_session_oracle.rs`, `library_session_oracle.rs`, `artifact_identity_oracle.rs`.
- DOCUMENTED UPSTREAM: `./devloop.sh` is the gate: fmt, clippy with `-D warnings`, the release profile compiles, tests including fixtures, Miri staleness checks for the `unsafe` crates, dependency checks, audits (`antt/docs/layout.md:114`). It "needs Linux, a C compiler, Python 3.13 ... and the nightly that `crates/antt-appendvec/miri-checked` names" (`antt/docs/layout.md:146`). VERIFIED: `antt/crates/antt-appendvec/miri-checked` records a Miri run dated 2026-12-14 and calls itself "a claim by whoever ran it, which the gate checks for staleness and cannot check for truth".
- DOCUMENTED UPSTREAM: nightly runs, attacks, the reference checker and the law tests run from "scripts outside this tree" (`antt/docs/soundness-record.md:779-780`); "Most of those tests are not published" (`antt/docs/overview.md:14`).

### Editor and tooling support

- DOCUMENTED UPSTREAM: `antt lsp` "speaks LSP over stdio from the one binary: full-text document sync, diagnostics ..., semantic tokens, hover, go-to-definition and whole-document formatting"; "The server watches no files" (`antt/docs/tooling.md:10-18`). VERIFIED: the server dispatches `textDocument/semanticTokens/full`, `textDocument/hover`, `textDocument/definition`, `textDocument/formatting`, the four document notifications (`didOpen`, `didChange`, `didSave`, `didClose`) and publishes `textDocument/publishDiagnostics` (`antt/crates/antt-lsp/src/server.rs:212-261`, `:756`). No completion, rename or code-action method is in that dispatch.
- VERIFIED (CLI help in source): commands `check`, `print`, `nf`, `type`, `fmt`, `lsp`, `info`, `tokens`, `report`, `interface`, `help` (`antt/crates/antt-cli/src/lib.rs:9-115`). `antt report` emits one JSON document with verdicts `accepted | accepted:with-axioms | accepted:with-holes | rejected:user | rejected:elaborator-bug | out-of-memory | out-of-stack | memory-limit | step-limit | body-not-handed | no-module` (`antt/crates/antt-cli/src/lib.rs:159`).
- VERIFIED: `antt/editors/antt.tmLanguage.json` and `antt/editors/tree-sitter/` (`grammar.js`, `queries/highlights.scm`, `src/scanner.c`) exist. DOCUMENTED UPSTREAM: "The generated parser is not kept in the tree"; making it needs Node, a C compiler and `tree-sitter` 0.25 or later (`antt/editors/tree-sitter/README.md:10-12`); "there is no editor client of ours, nor an input method for the Unicode signs" (`antt/docs/overview.md:122`).
- VERIFIED: `antt/tools` has 33 entries, among them `agda2antt`, `cfg` (eight build configurations: `all-shared`, `any-unix`, `audit-comparisons`, `audit-read-back`, `lower-at-once`, `plain-way`, `recheck`, `second-reading`), `pgo`, `limit-ladder`, `paste-back`, `recursion-audit`, `words`, `workspace`.

### Packaging

- DOCUMENTED UPSTREAM: "Libraries have no versions; there is no `antt.toml`; sources lie under `<root>/src/`, or where the project file's `"src"` says; the checker always reads the project file: there is no manifest-free mode." (`antt/docs/packaging.md:283`).
- DOCUMENTED UPSTREAM: a library's root module is `src/Lib.antt`; another file is a module only because its parent says `mod B` or `pub mod B`; "a file under `src/` that no `mod` line names is refused" (`antt/docs/packaging.md:284`).
- VERIFIED: the project file is named `antt-project.json`, is read with `serde_json`, and has exactly six recognised keys: `name`, `src`, `mounts`, `native-extensions`, `axioms`, `edition`; the only edition is `"1"` (`antt/crates/antt-elab/src/project/file.rs:22-30`).
- DOCUMENTED UPSTREAM, meaning of the keys as built (`antt/docs/packaging.md:341-350`): `"name"` (one segment), `"src"` (default `src/` beside the file), `"mounts": {path: folder}` (dependencies, each a folder with its own project file), `"native-extensions": [names]`, `"axioms": [whole names]`, `"edition"` (only `"1"`). A duplicate key is refused; an unknown key is ignored with a note. Strict dependencies: a file may import only its own library and the libraries its project file mounts (`antt/docs/packaging.md:338`).
- DOCUMENTED UPSTREAM: `antt interface DIR FILE` writes interface files for a build in steps; checks under `--interfaces` believe them, and "If they do not [come from one build], a false statement can be accepted" (`antt/docs/what-accepted-says.md:19`).
- ABSENT: prebuilt binaries or an install script (the top-level listing of `antt/` holds sources, `devloop.sh`, docs and manifests only).

### Rust toolchain and dependencies

- VERIFIED: `channel = "nightly-2026-08-15"`, `profile = "minimal"`, `components = ["clippy", "rustfmt"]` (`antt/rust-toolchain.toml:6-9`). DOCUMENTED UPSTREAM: this is "the Rust 1.99 nightly"; "Stable would probably work too, since we don't use any nightly features, but we tested AnTT on nightly" (`antt/README.md:59`, `antt/README.md:86`); "we have not built them on a stable release" (`antt/docs/layout.md:147`).
- VERIFIED: a C compiler is needed, since `mimalloc` is built through `cc` (`cc 1.4.3` and `libmimalloc-sys 0.1.49` in `antt/Cargo.lock`; `antt/README.md:59`).
- VERIFIED: direct third-party dependencies and their stated purposes (`antt/Cargo.toml:26-45`): `libc = "0.2"` (mmap reservations), `mimalloc = "0.1.52"` with `no_thp` (the binary's allocator, "Never a dependency of antt-terms or of a kernel"), `serde_json = "1.0.150"` (LSP, reports, project file reader; "never a kernel"), `num-bigint = "0.4.6"` (native naturals).
- VERIFIED: `antt/Cargo.lock` has 47 packages. Workspace (26): `agda2antt`, `antt`, `antt-appendvec`, `antt-bytes`, `antt-cli`, `antt-core`, `antt-elab`, `antt-export`, `antt-formats`, `antt-ide`, `antt-judge`, `antt-lsp`, `antt-matches`, `antt-meter`, `antt-native`, `antt-process-sys`, `antt-proved`, `antt-proved-kernel`, `antt-proved-store`, `antt-proved-wide`, `antt-refiner`, `antt-tactics`, `antt-terms`, `antt-text`, `antt-tree`, `antt-values`. Registry (21): `autocfg 1.5.0`, `cc 1.4.3`, `find-msvc-tools 0.1.11`, `itoa 1.0.18`, `libc 0.2.189`, `libmimalloc-sys 0.1.49`, `memchr 2.8.3`, `mimalloc 0.1.52`, `num-bigint 0.4.6`, `num-integer 0.1.47`, `num-traits 0.2.19`, `proc-macro2 1.0.107`, `quote 1.0.47`, `serde 1.0.229`, `serde_core 1.0.229`, `serde_derive 1.0.229`, `serde_json 1.0.151`, `shlex 2.0.1`, `syn 3.0.3`, `unicode-ident 1.0.24`, `zmij 1.0.23`.
- DOCUMENTED UPSTREAM: licenses of the registry crates: MIT (`libmimalloc-sys`, `mimalloc`, `zmij`); Unlicense or MIT (`memchr`); MIT or Apache-2.0 with the Unicode License v3 (`unicode-ident`); MIT or Apache-2.0 (all others) (`antt/NOTICE.md:56`).
- VERIFIED: release profile `lto = "fat"`, `codegen-units = 1`, `overflow-checks = true`; dev profile `opt-level = 1`, `debug = 0`; `antt-appendvec` keeps debug assertions in release (`antt/Cargo.toml:125-147`).
- VERIFIED: the only `target_os` named in non-test sources of `antt/crates` and `antt/kernels` is `linux` (in `antt-meter`, `antt-process-sys`, `antt-elab/src/artifact.rs:6494` and `antt-core/src/lib.rs:243`); no `cfg(windows)` or `cfg(unix)` was found there. The main kernel reserves memory by `libc::mmap` (`antt/kernels/judge/src/raw.rs:98`).
- VERIFIED: the two built-in axioms are declared in the prelude: `axiom pub lem` and `axiom pub ac` (`antt/crates/antt-elab/prelude/Axiom.antt:19`, `:29`).
- VERIFIED: the header of `antt/Cargo.toml:9-11` says Rattle links AnTT's library crates and checks its lock against this `Cargo.lock`.

### How to check a small standalone AnTT development

This is the path for a few definitions and theorems with no Rattle code. Every step is DOCUMENTED UPSTREAM unless marked; nothing was run here.

1. Build the tool. "`cargo build --release -p antt -p antt-core`" (`antt/README.md:62`); the programs land in `target/release` (`antt/docs/primer.md:6`, `antt/docs/core-checker.md:10-12`). Needs rustup, the pinned nightly and a C compiler; "about 15 minutes and 9 GiB of memory" (`antt/README.md:59`).
2. Write a project file. The smallest form: "For a scratch file, call it `Lib.antt`, so that it is a root itself. Beside it put an `antt-project.json` that holds `{"name": "scratch", "src": "."}`." (`antt/docs/primer.md:118-119`). For a file with another name: "two files beside it are enough: an `antt-project.json` that holds `{"name": "scratch", "src": "."}`, and a `Lib.antt` that says `mod X`." (`antt/docs/packaging.md:374`).
3. A proper library layout is `antt-project.json` at the root and `src/Lib.antt` as the root module, with one `mod B` or `pub mod B` line per child file (`antt/docs/packaging.md:284`).
4. To use the standard library, mount it: "To `use` a library, name its folder under `mounts`, as `docs/primer/antt-project.json` does: `"mounts": {"std": "../../lib"}`." (`antt/docs/primer.md:120`). VERIFIED: `antt/docs/primer/antt-project.json:1` is `{"name": "toy", "mounts": {"std": "../../lib"}}`. Mounts are relative folder paths, and `lib/` contains symbolic links into `third_party/`, so it must be reached in place or copied with `cp -rL` (`antt/README.md:65`).
5. Commands. "`antt check --allow-holes FILE   # your working command: the goals and errors of one file`" and "`antt check src   # the finishing line: exit 0 only when no hole and no error is left`" (`antt/docs/primer.md:14-15`). "A `mod` line alone brings no child into that check, so `antt check src/Lib.antt` can exit 0 above a child with errors. Finish with `antt check src`" (`antt/docs/primer.md:116-117`). Other commands: `antt info FILE:LINE:COL`, `antt type FILE NAME`, `antt nf FILE NAME`, `antt report FILE` (`antt/docs/primer.md:16-19`).
6. Exit codes. "0: accepted. 1: refused. Something in the text is wrong or unfinished, and it is yours to mend. 2: antt was called incorrectly: a flag, a file that cannot be read or is no module. 3: AnTT could not tell. Nothing was found wrong, and a limit was met (steps, memory, the stack) or AnTT has a bug." (`antt/docs/primer.md:287-292`). VERIFIED in code: `Accepted`, `AcceptedWithAxioms`, `AcceptedWithHoles` → 0; `RejectedUser` → 1; `NoModule` → 2; `RejectedElaboratorBug`, `OutOfMemory`, `OutOfStack`, `MemoryLimit`, `StepLimit`, `BodyNotHanded` → 3 (`antt/crates/antt-cli/src/lib.rs:1175-1188`). "A pipe through `tail` hides the exit status, unless the shell has `set -o pipefail`." (`antt/docs/primer.md:285`).
7. Tactics that need a native extension. "For `omega`, `grind` and `grind_qf` add `"native-extensions": ["nat"]`; they need no mount." (`antt/docs/primer.md:121`). VERIFIED for `omega`: its refusal text says it "builds its proofs from theorems that come with the native extension `nat`, and this call does not have them" (`antt/crates/antt-elab/src/elab/forms/omega.rs:805`). `omega` works over the native numbers `Prim.Native.Nat`, not the unary `std.Nat` (`antt/docs/primer.md:1029`, `antt/docs/primer.md:1060`). The other tactics (`rw`, `simp`, `search`, `grw`, `cc`, `hlevel`, `assumption`, `reify`, `first_of`) are not listed as needing one. Enabling `nat` makes the run not "clean" in the trust report (`antt/docs/native-extensions.md:92`).
8. Axioms. `axiom f : A` is refused "until its whole name is in the list `"axioms"` of `antt-project.json`, or behind `--allow-axioms`; the verdict is then `accepted:with-axioms`" (`antt/docs/primer.md:62-63`). There is no `sorry`: a hole `?` is checked with `--allow-holes` (`antt/docs/primer.md:61`).
9. A verdict of record. Use a fresh cache and the slow kernel: `export ANTT_CACHE_DIR=$(mktemp -d)`, `antt check src`, `antt-core --show NAME $ANTT_CACHE_DIR` (`antt/README.md:72-74`), adding `--allow-native-ext nat` and `--allow-axioms ...` as the project uses them (`antt/README.md:78`). `antt-core` exit status: 0 is `passed`; "Status 1 is a refusal ..., 2 a wrong call or a file that could not be read, 3 a limit; any other is a fault of the program." (`antt/docs/core-checker.md:47`). "a check of one FILE leaves no checked file of that FILE", so fill the folder by checking a directory (`antt/docs/core-checker.md:54`).

## Limitations and known holes relevant to this subsystem

1. DOCUMENTED UPSTREAM: research preview, unmaintained, no contributions accepted (`antt/README.md:3`). Fixes to AnTT are therefore the fork's own work.
2. DOCUMENTED UPSTREAM: eight open ways to a false statement (table above), two of them classes without an enumerated bound (C116, E280). Most concern axioms other than the built-in ones, interface files, hosts and stale builds; upstream's advice is to keep tactic calls out of statements and to write out what AnTT would fill in beneath an axiom (`antt/docs/overview.md:58`).
3. DOCUMENTED UPSTREAM: the deciding kernel is unproved, "days old", and "No person has read it line by line" (`antt/docs/overview.md:62`). It admitted four closed proofs of ⊥ within its first days (`antt/docs/soundness-record.md:63-66`).
4. DOCUMENTED UPSTREAM: the proof for the second kernel is unpublished and cannot be audited from this tree; it is about looser rules, gives no model under any axiom, and the kernel was ported from the main one (`antt/docs/kernel/proved.md:19-23`, `antt/docs/overview.md:64`).
5. DOCUMENTED UPSTREAM: the elaborator decides what a statement means and nothing checks it; 65 open rows are texts that "meant another term than it reads" (`antt/docs/overview.md:81`). Mitigation offered: read `antt print --standalone` or `antt-core --show`.
6. DOCUMENTED UPSTREAM: the cache is trusted and has open stale-answer rows; signing is not built (`antt/docs/what-accepted-says.md:14`).
7. DOCUMENTED UPSTREAM: native extensions are trusted Rust; duty 6 (the value agrees with the definition) "is sampled for our three, and for nobody else" (`antt/docs/native-extensions.md:312`).
8. DOCUMENTED UPSTREAM: the consistency of the whole theory is outside every published theorem, and `lem` and `ac` being consistent with the rules "is expected, not proved" (`antt/docs/overview.md:89`).
9. DOCUMENTED UPSTREAM: the evidence base is largely unpublished: old kernel, reference checker, law tests, nightly scripts, fault lists, the Lean proof (`antt/docs/overview.md:12-14`, `antt/docs/overview.md:88`, `antt/docs/soundness-record.md:779-780`). A reader of this tree cannot reproduce the attack figures.
10. DOCUMENTED UPSTREAM: usability holes: "Some 150 everyday shapes are known to be refused, slow or badly told"; the newest tactics "don't find all that earlier versions did" (`antt/docs/overview.md:63`).
11. DOCUMENTED UPSTREAM: platform: only x86-64 Linux is vouched for; the proved kernel is Linux only; macOS has no cache; a 32-bit build ran only under WebAssembly with a `libc` stand-in "that is not in the tree" (`antt/docs/overview.md:57`).
12. VERIFIED: resource cost: Rattle's own bootstrap asks AnTT for a step limit of 400,000,000,000 and a memory limit of 256 GiB per step (`rattle/bootstrap/modules.sh:25`), because the evaluator "frees no memory while it evaluates" (`rattle/reference/stage0/stage0.sh:8-9`).
13. VERIFIED: 638 of the 24,030 tracked paths under `antt/` are symbolic links (mode 120000 in `git ls-files -s`): 481 in `port`, 71 in `lib`, 26 in `fixtures`, 24 in `tools`, 17 in `crates`, 12 in `bench`, 6 in `mathlib`, 1 in `third_party`. Among the 17 in `crates` are Rust sources that the build needs: `antt-bytes/src/hash.rs`, `antt-appendvec/src/sha_ni.rs`, `antt-terms/src/interval.rs`, `antt-terms/src/sexp.rs`, `antt-text/src/invisible_table.rs`, `antt-elab/src/nearest.rs`, `antt-elab/src/scope/blocks.rs`, `antt-lsp/src/framing.rs`, `antt-tactics/src/int.rs`. A checkout without symbolic links can therefore neither build the crates nor check the libraries.

## Relevance to Aegis

Aegis needs UDP and TCP sockets, timers and monotonic clocks, randomness, threads or asynchronous I/O, cryptography, serialization, bounded parsers and state machines, and later virtual network devices. AnTT supplies none of the runtime parts: it is the proof and contract layer, and a normalizer.

What is usable today:

- VERIFIED and DOCUMENTED UPSTREAM: a pure functional language with inductive types, records, structural recursion and dependent types, in which parsers, serializers and protocol state machines can be written as total functions and their properties stated and checked (`antt/docs/overview.md:22-25`).
- VERIFIED: arbitrary-size naturals with bit operations (`bit_and`, `bit_or`, `bit_xor`, `shift_left`, `shift_right`, `log2`) under the `nat` extension (`antt/crates/antt-native/src/nat.rs:87-103`), with laws in `antt/lib/native/src/Bits.antt`; strings as UTF-8 with a byte view (`antt/lib/native-text/src/TextBytes.antt:52`). These are enough to state byte-level formats and arithmetic specifications of cryptographic primitives.
- DOCUMENTED UPSTREAM: decision procedures useful for bounds proofs in parsers: `omega` (linear arithmetic over native numbers), `grind` and `grind_qf` (equations, cases, arithmetic) (`antt/docs/overview.md:29`).
- DOCUMENTED UPSTREAM: a separation-logic framework (`port/seplogic`) and finite sets, multisets and orders (`port/collections`) that Rattle's logic stands on (`antt/port/collections/README.md:4`).
- DOCUMENTED UPSTREAM: a library of reals and a Mathlib translation, if security arguments need number theory or probability, at the price of classical axioms and `eps` (`antt/mathlib/TRUST.md:10-14`).
- VERIFIED: a machine-readable interface for automation: exit codes 0 to 3 and `antt report` JSON (`antt/crates/antt-cli/src/lib.rs:159`, `:1175-1188`).

What blocks or limits it:

- VERIFIED: no sockets, timers, clocks, randomness, threads or asynchronous I/O exist in the language or its libraries (searches above). These must come from Rattle's compiled code and runtime, which other inventory files cover; on the AnTT side they can only appear as models, contracts or axioms.
- DOCUMENTED UPSTREAM: "no machine words, arrays or machine code" (`antt/docs/overview.md:33`). Fixed-width arithmetic, buffers and constant-time behaviour have to be modelled over ℕ and lists; AnTT cannot express or check timing side channels.
- DOCUMENTED UPSTREAM: any axiom that models the outside world (the network, the clock, an entropy source) falls into the area where the open F rows live: allowed axioms other than the built-in ones (`antt/docs/overview.md:58`). Aegis proofs that rest on such axioms inherit rows C116, E280, C93 and their kin.
- DOCUMENTED UPSTREAM: trust in a proof currently reduces to an unproved kernel that is days old plus an unverified elaborator; the proved kernel's proof is not available for audit (items 3 to 5 of the limitations).
- DOCUMENTED UPSTREAM: executing AnTT terms as programs is only practical for bootstrapping: one process per step, with very large step and memory limits (`rattle/reference/stage0/stage0.sh:8-9`).
- DOCUMENTED UPSTREAM: Linux x86-64 is the only vouched platform, and the build needs a pinned nightly, a C compiler, about 15 minutes and 9 GiB (`antt/README.md:59`, `antt/docs/overview.md:57`).
- DOCUMENTED UPSTREAM: upstream is unmaintained (`antt/README.md:3`), so every fault that Aegis work meets in AnTT has to be fixed and re-argued inside the fork.

## Open questions (UNKNOWN items)

1. UNKNOWN: whether the tree builds and passes `./devloop.sh` at this commit. Nothing was built or run.
2. UNKNOWN: whether AnTT builds or runs on Windows. No document mentions it, the main kernel calls `libc::mmap`, and the gate "needs Linux" (`antt/docs/layout.md:146`).
3. UNKNOWN: whether the pinned toolchain `nightly-2026-08-15` is still obtainable through rustup, and whether a stable toolchain builds the crates (upstream: not tried).
4. UNKNOWN: the content and validity of the Lean proof of the proved kernel; it is not in the tree.
5. UNKNOWN: which of the roughly 750 plus 1,200 open faults in upstream's unpublished lists matter to Aegis; only the rows of `antt/docs/soundness-record.md` are visible.
6. UNKNOWN: which files with an `-- expect: accept` header outside the accept trees make up upstream's 2,423 against the 2,123 counted in those trees, and why `antt/docs/native-extensions.md:295` says 20 operations where the code has 23.
7. UNKNOWN: whether the Mathlib library under `antt/mathlib/src` checks in the quoted six minutes; the figure is marked preliminary and was not reproduced.
8. UNKNOWN: which of the 260 open rows of `antt/docs/soundness-record.md` (lines 94 to 742) bear on Aegis. The rows were counted and the summary tables read, but the rows of the new elaborator, the cache and the elaborator were not read one by one. The same holds for `antt/docs/kernel/theory*.md`, `antt/docs/elaborator/` and `antt/docs/surface-syntax.md`, which were not read.
