# Rattle surface language and front end

- Baseline commit: `3237c1496bb7566637d2bacf51c67d8c984d4e56` (Guizo, a fork of anthropics/rattle)
- Inventory date: 2026-12-20
- Scope: the surface language (grammar, lexer, parser, abstract syntax, contracts, type system, generics, traits, ownership, borrowing, pinning, macros, panics, closures, iterators, patterns, constant evaluation, modules, async, unsafe code, inline assembly, the Rust dialect) and the compiler front end (the crates of `rattle/compiler` from `syntax` to `lower`, and the reference front end under `rattle/reference`). The backend, the program logic, the proof generator, the standard library and AnTT are mentioned only where the front end touches them.
- Method: reading only. Upstream documentation, AnTT specifications, Rattle source and test listings were read. Nothing was built, run, proved or tested, so no claim below is a claim that something works when executed.
- Labels: every fact carries exactly one of
  - **VERIFIED**: read in the code, specification, script or test that shows it.
  - **DOCUMENTED UPSTREAM**: stated by upstream documentation and not independently checked here.
  - **UNKNOWN**: could not be determined in this pass.
  - **ABSENT**: searched for and not found (the search is stated).
- Evidence is given as repository-relative `path:line`. Where a file is a symbolic link in the repository, the target is cited.
- Short names in evidence: `Ast.antt` is `rattle/compiler/syntax/specs/Ast.antt`; `Items.antt`, `Patterns.antt`, `Types.antt` and `Words.antt` are in `rattle/compiler/syntax/specs/Grammar/`; `Expressions.antt` is `rattle/third_party/rust/compiler/syntax/specs/Grammar/Expressions.antt` (the grammar's file of that name links to it); `keyword.rt` and `token.rt` are in `rattle/compiler/syntax/src/`; `attributes.rt` is `rattle/compiler/resolve/src/attributes.rt`; `options.rt` is `rattle/compiler/resolve/src/collect/options.rt`; `RULES.md` is `rattle/reference/RULES.md`; `REFERENCE.md` is `rattle/docs/REFERENCE.md`.

## Summary

1. The front end is a pipeline of ordinary Rattle crates: `syntax` (lexer, parser, tree), `syntax/expand` (macros and `cfg`), `resolve` (names, headers, attributes, dialects), `types` (types and unification), `traits` (solver), `typeck` (inference and checking), `elaborate` (typed bodies with explicit drops), `borrowck`, `known` (admission), `lower` (MIR building) and `mir`, driven by `driver` and `cli`. VERIFIED by listing `rattle/compiler/` and reading `rattle/compiler/driver/src/passes.rt:1-50`.
2. The grammar is a specification written in AnTT (`rattle/compiler/syntax/specs/Grammar.antt` and `Grammar/*.antt`), and the parser's entry points carry contracts that tie them to it (`rattle/compiler/syntax/src/parser.rt:68-70`, `:121-123`). That the proofs check was not run here: DOCUMENTED UPSTREAM (`rattle/compiler/syntax/README.md:3`, `:28-30`).
3. Only the two ends of the front end are specified. Besides the parser, unification has a specification (`rattle/compiler/types/specs/Unify.antt:4-7`), and lowering a typed body to MIR is stated in `rattle/compiler/body/specs/Lowering.antt:4-6` and `rattle/compiler/lower/specs/Lowers.antt:4` (text read: VERIFIED; that the code is proved to meet them: DOCUMENTED UPSTREAM, `rattle/compiler/lower/src/lib.rt:6-7`). The middle is not: "No spec here says how source becomes a body" (`rattle/compiler/body/README.md:49`), so macro expansion, name resolution, trait solving, type checking and elaboration are trusted. Upstream says the front end is proved memory safe but trusted to be correct, and that the source language has no formal semantics yet (`rattle/README.md:10`, `rattle/docs/THREAT_MODEL_DETAILS.md:7`). DOCUMENTED UPSTREAM.
4. The surface language is a Rust dialect with extra syntax: contract clauses holding AnTT text, `ghost` fields, items and imports, `prove!`, `&pin mut` and `&pin const`, `pin` fields and parameters, `level` parameters, named impls (`impl T for S as Name`), `final`, `asm fn`, `safe fn`, and `do { } finally { }`. VERIFIED in the abstract syntax `rattle/compiler/syntax/specs/Ast.antt:21-30`, `:134`, `:150`, `:176-179`, `:190`, `:207`, `:241-242`.
5. Dependent types are not part of the Rattle type system proper. They enter only through AnTT text embedded in clauses, ghost members and `prove!`, which the parser keeps as text (`Ast.antt:150-151`, `:123`, `:190`, `:241`). Rattle's own const generics are limited to `bool`, `char` and integers of up to 64 bits (`rattle/compiler/resolve/src/error.rt:559-560`). VERIFIED.
6. Types are linear by default: a value must be consumed unless its type implements `Drop` (affine) or `Copy`. Every type has a size: `str`, `[T]` and `dyn Trait` are not types, and `&[T]`, `&dyn T`, `Box<dyn T>` are two-word library structs. DOCUMENTED UPSTREAM (`rattle/docs/GUIDE.md:213-246`, `rattle/reference/RULES.md:7`, `:20-22`).
7. Generic code is compiled once and reads sizes, offsets and methods from run-time tables; specialization is an optimization. Generic code can therefore abort at run time on a type that is too large, too deep or self-containing, even in a verified program. DOCUMENTED UPSTREAM (`rattle/docs/GUIDE.md:238-242`, `rattle/docs/REFERENCE.md:442-448`, `rattle/compiler/backend/abi/tables/README.md:3`).
8. The Rust dialect (`#![dialect(Rust)]` or a `.rs` file) is implemented as thirteen per-module boolean settings, twelve of which the dialect turns on (`rattle/compiler/types/src/settings.rt:12-39`, `rattle/compiler/resolve/src/collect/options.rt:59-92`). VERIFIED. Its README lists well over a hundred refused forms and lookup differences from Rust (`rattle/tests/dialect/README.md:93-264`). DOCUMENTED UPSTREAM.
9. Upstream lists as missing: `static mut`, `union`, `repr(packed)`, `repr(C)` and 128-bit `repr` on enums, `asm!`, `core::arch`, `include_bytes!`, procedural macros, build scripts, a package manager, `GlobalAlloc`, `read_volatile`, `#[link]`, `extern "system"` and statics in `extern` blocks (`rattle/docs/REFERENCE.md:520`). Three of these were confirmed in code: `union` (`rattle/compiler/syntax/src/error.rt:41-50`), `static mut` and foreign statics (`rattle/compiler/resolve/src/error.rt:582-583`).
10. Upstream publishes a long list of known front end bugs in which a program silently runs other code than expected and can still get a verdict (`rattle/docs/THREAT_MODEL_DETAILS.md:285-348`), and states that the compiler can hang or run out of memory on valid programs (`:283`). DOCUMENTED UPSTREAM.

## Inventory table

Status: **exists** (present and described as working), **partial** (present with stated gaps), **missing** (not provided).

| Capability | Status | Classification | Evidence | Notes |
|---|---|---|---|---|
| Lexer | exists | VERIFIED | `rattle/compiler/syntax/src/lexer.rt:4`, `rattle/compiler/syntax/src/token.rt:7-128` | Scans one token at a time; macro tokens are taken as they are. Files are limited to `u32::MAX` bytes (`rattle/compiler/limits/src/lib.rt:37`). |
| Keyword table | exists | VERIFIED | `rattle/compiler/syntax/src/keyword.rt:12-69` | 56 entries behind a perfect hash; 12 map to `Reserved` (`abstract`, `become`, `box`, `gen`, `macro`, `override`, `priv`, `try`, `typeof`, `unsized`, `virtual`, `yield`). Rattle adds `ensures`, `requires`, `ghost`, `do`, `final`. |
| Contextual words | exists | VERIFIED | `Words.antt:32-33`, `Items.antt:54`, `:223`, `Types.antt:59-60`, `Expressions.antt:124-134`, `:207`, `rattle/compiler/syntax/specs/Lookahead.antt:85-96` | `pin`, `level`, `logic`, `safe`, `asm`, `finally`, `always`, `canceled`, `panics_only_if`, `spec`, `total_if`, `prove`, `macro_rules` are recognized by position, not as keywords. |
| Grammar as a formal specification | exists | VERIFIED (text read) | `rattle/compiler/syntax/specs/Grammar.antt:27-82`, `rattle/compiler/syntax/specs/Grammar/Items.antt`, `Patterns.antt`, `Types.antt`, `Words.antt` | A function from input to abstract syntax, with no backtracking. `Grammar/Expressions.antt` and `Tokens.antt` are links into `rattle/third_party/rust/`. |
| Parser agrees with the grammar | exists | DOCUMENTED UPSTREAM | `rattle/compiler/syntax/README.md:3`, `:28-30`; contracts at `rattle/compiler/syntax/src/parser.rt:68-70`, `:121-123`; statement at `rattle/compiler/syntax/specs/Parsing.antt:20-35` | The contracts were read; the proofs were not checked here. Spans' coverage, which error is reported, and the expander helpers are only tested. |
| Abstract syntax | exists | VERIFIED | `rattle/compiler/syntax/specs/Ast.antt:15-249` | No positions, comments or parentheses; a function's body is text; AnTT text and macro arguments are kept as text. |
| Concrete tree and typed views | exists | VERIFIED (listing), DOCUMENTED UPSTREAM (design) | `rattle/compiler/syntax/src/tree.rt`, `rattle/compiler/syntax/src/view/`, `rattle/compiler/syntax/README.md:9` | One packed array behind typed views. |
| Bodies parsed separately from items | exists | DOCUMENTED UPSTREAM | `rattle/compiler/syntax/README.md:8`, `rattle/compiler/syntax/src/lib.rt:6-7` | `parse_file` skips bodies; `parse_body` parses one. |
| Contract clauses `requires`, `ensures` | exists | VERIFIED (syntax) | `rattle/third_party/rust/compiler/syntax/specs/Grammar/Expressions.antt:234-243`, `Ast.antt:150-151` | A clause is keyword, optional `*`, optional name, AnTT text in braces. |
| Other clauses: `ghost name: { }`, `total_if`, `panics_only_if`, `canceled`, `always`, `spec`, `for "processor" { }` | exists | VERIFIED (syntax), DOCUMENTED UPSTREAM (meaning) | `rattle/compiler/syntax/specs/Lookahead.antt:85-96`; `rattle/docs/REFERENCE.md:186-197` | Upstream: "The syntax in this section is still changing" (`REFERENCE.md:98`). |
| Marks `#[total]`, `#[never_panics]`, `#[partial]`, `#[unconfined]`, crate-level `#![total]`, `#![total(derives)]` | exists | VERIFIED (recognized), DOCUMENTED UPSTREAM (meaning) | `rattle/compiler/resolve/src/attributes.rt:92-104`, `:141`; `rattle/docs/GUIDE.md:88-97` | `#[partial]` with `#[total]` on one item is an error (`attributes.rt:92-93`). |
| Ghost fields (type invariants), ghost items and trait members, `ghost { from .. use .. };` | exists | VERIFIED (syntax) | `Ast.antt:190-191`, `:241-242`; `rattle/compiler/syntax/specs/Grammar/Items.antt:115-118`, `:189-190` | Meaning: `rattle/docs/REFERENCE.md:210-255`. |
| `prove! { .. }` | exists | VERIFIED (syntax) | `Expressions.antt:127-131`, `Ast.antt:123` | Adds a goal; never runs (`rattle/docs/GUIDE.md:171-179`). |
| Contracts on closures and `async` blocks | exists | VERIFIED (syntax) | `Ast.antt:118-121`, `:132` | Async closures take no clauses (`rattle/docs/REFERENCE.md:495`). |
| Contracts written by macros | partial | DOCUMENTED UPSTREAM | `rattle/docs/MACROS.md:3`, `:32-42` | "This is provisional", with nine listed restrictions. |
| Dependent types in the Rattle type system | missing | VERIFIED | `Ast.antt:59-64`, `:172-175`; `rattle/compiler/resolve/src/error.rt:559-560` | Only const generics of `bool`, `char`, integers up to 64 bits. Dependent types exist in the embedded AnTT text only. |
| Universe level parameters (`level L`, `logic L`, `L >= ..`) | exists | VERIFIED (syntax) | `Ast.antt:176-179`; `Items.antt:54-74` | Meaning not studied here: UNKNOWN beyond syntax. |
| Structs, enums, tuples, arrays, references, raw pointers, function pointers, `dyn`, `impl Trait`, never type | exists | VERIFIED (syntax) | `Ast.antt:66-78` | `slice_type` exists in syntax, but `[T]` is not a type by itself (`rattle/docs/REFERENCE.md:454-456`). |
| `union` | missing | VERIFIED | `rattle/compiler/syntax/src/error.rt:41-50`, `:72-74` | Reported as `Unsupported(Feature::Union)`. No union production in `Items.antt:192-221`. |
| `static mut` | missing | VERIFIED | `Items.antt:208` (parsed), `rattle/compiler/resolve/src/error.rt:583` (refused) | The grammar reads the `mut`; name resolution refuses it. |
| `repr` | partial | VERIFIED | `rattle/compiler/resolve/src/error.rt:561-562` | Accepted: a struct's `C`, `transparent`, `align`; an enum's integer type up to 64 bits. So `repr(packed)` and `repr(C)` on enums are refused. |
| Generics: type, lifetime, const and level parameters, defaults, `where` | exists | VERIFIED (syntax) | `Items.antt:57-86` | |
| Generic associated types | partial | DOCUMENTED UPSTREAM | `rattle/compiler/types/README.md:10-17` | Modeled as two hidden traits; four listed limits. |
| Compilation of generics | exists | DOCUMENTED UPSTREAM | `rattle/docs/REFERENCE.md:442-448`, `rattle/compiler/backend/abi/tables/README.md:3-13` | Compiled once with run-time tables; 256 MiB of address space reserved for tables; type depth limit 128. |
| Traits, impls, supertraits, associated types and constants, default methods | exists | VERIFIED (syntax), DOCUMENTED UPSTREAM (rules) | `Items.antt:148-163`, `:197`; `rattle/reference/RULES.md:29-41` | |
| Named impls (`impl Ord for Point as ByX`) | exists | VERIFIED (syntax) | `Items.antt:161`, `Ast.antt:207-211` | Upstream lists cases where the default impl still runs (`rattle/docs/THREAT_MODEL_DETAILS.md:307-308`, `:338`). |
| Negative impls (`impl !Send`) | exists | VERIFIED (syntax) | `Items.antt:153` | `RULES.md:37` limits them to `Send`, `Sync`, `Unpin`. |
| `final` methods | exists | VERIFIED (syntax) | `Items.antt:229`, `keyword.rt:43` | `rattle/docs/REFERENCE.md:479`. |
| `Sized` and `?Sized` | missing in plain Rattle, sugar in the dialect | DOCUMENTED UPSTREAM | `rattle/reference/RULES.md:20`, `rattle/tests/dialect/README.md:59`, `:85-91` | Every type has a size. |
| Trait solver | exists | VERIFIED (listing) | `rattle/compiler/traits/src/` (`solver.rt`, `matching.rt`, `probing.rt`, `named.rt`) | A witness is a finite term, and a bound may have several since impls can be named (`rattle/compiler/traits/src/lib.rt:4-10`). The crate has no README; search limits exist (`rattle/docs/REFERENCE.md:450-452`). |
| Type inference and unification | exists | DOCUMENTED UPSTREAM | `rattle/compiler/types/README.md:9`, `:29-40` | `unify` is specified; that it returns is not proved. Unification ignores lifetimes and universe levels. |
| Type checker | exists | VERIFIED (listing) | `rattle/compiler/typeck/src/checker/` (`calls`, `closures`, `coercions`, `methods`, `operators`, `patterns`, `pins`) | |
| Ownership: linear by default, `Drop` affine, `Copy` | exists | DOCUMENTED UPSTREAM | `rattle/docs/GUIDE.md:213-232`, `rattle/reference/RULES.md:5-16` | Elaboration writes every drop (`rattle/compiler/body/README.md:8`). |
| Borrow checker (moves, mutability, loans, lifetimes) | exists | DOCUMENTED UPSTREAM | `rattle/compiler/borrowck/README.md:3-13` | Each loan gets a fast check first, and only one that fails is followed path by path. Not trusted; its code is not proved to follow its `specs/`. |
| Two-phase borrows | exists | DOCUMENTED UPSTREAM | `rattle/compiler/borrowck/README.md:26`, `rattle/compiler/body/README.md:24` | |
| Pinning in the language (`&pin mut`, `&pin const`, `pin` fields and parameters) | exists | VERIFIED (syntax), DOCUMENTED UPSTREAM (rules) | `Ast.antt:21-23`, `:186-188`; `Words.antt:32-39`, `:73-80`; `rattle/docs/REFERENCE.md:487-492` | `Pin<&mut T>` and `Pin<Box<T>>` are aliases. |
| `macro_rules!` | exists | VERIFIED (listing), DOCUMENTED UPSTREAM (behavior) | `rattle/compiler/syntax/expand/src/lib.rt:4-16` | Hygiene by marks; "no spec but `SavedToken`'s format, and is tested on programs". |
| Derives | exists | DOCUMENTED UPSTREAM | `rattle/docs/MACROS.md:48-50`, `rattle/compiler/resolve/src/attributes.rt:23-31` | Declarative derives through `#[macro_derive]`; `derive_where`. |
| Procedural macros, build scripts, package manager | missing | DOCUMENTED UPSTREAM; ABSENT in code | `rattle/docs/REFERENCE.md:520` | Search for `proc_macro` and `proc-macro` under `rattle/compiler/syntax`, `resolve`, `driver`, `cli` found nothing. |
| `cfg` | partial | DOCUMENTED UPSTREAM | `rattle/tests/dialect/README.md:19-29` | A `.rt` file has only `cfg(test)`; a `.rs` file has `cfg`, `cfg_attr`, `cfg!`. No lints. |
| `include_bytes!` | missing | DOCUMENTED UPSTREAM | `rattle/docs/REFERENCE.md:520` | The name is reserved for the prelude (`rattle/compiler/resolve/src/names/rules.rt:330-345`). `include_str!` exists with limits (`rattle/tests/dialect/README.md:224`). |
| Panics | exists | DOCUMENTED UPSTREAM | `rattle/docs/REFERENCE.md:436-440` | Abort by `SIGILL`, no unwinding, no destructors. Stack overflow dies by `SIGTRAP`. |
| `?` operator | exists | VERIFIED | `Ast.antt:112`, `rattle/compiler/typeck/src/checker/control/question.rt:4`, `:57-83`, `:200-214`, `:340` | Becomes a `match` in the type checker. Hard-wired to the lang items `Option`, `Result`, `ControlFlow`, and `Poll` around a `Result`; the error goes through `From::from`. No user-extensible `Try` trait was found. |
| Primitive integers | exists | VERIFIED | `rattle/compiler/types/src/head.rt:30-43` | `u8` to `u128`, `usize`, `i8` to `i128`, `isize`. An enum's tag has at most 64 bits (`:46`). |
| `try` blocks, `become`, `box`, `macro` items, trait aliases | missing | VERIFIED | `keyword.rt:35-36`, `:49`, `:61`; `rattle/compiler/syntax/src/error.rt:59`; `Items.antt:197` | The keywords are reserved and give `Unsupported(Feature::Keyword)`. The `trait` production always takes a member list, so `trait A = B;` has no rule. |
| Operators create proof obligations in plain Rattle | exists | DOCUMENTED UPSTREAM | `rattle/docs/REFERENCE.md:399-413` | Overflow, division, shifts, indexing, slicing, casts, float NaN. Not checked at run time. |
| Checked operators in the dialect | exists | VERIFIED (setting), DOCUMENTED UPSTREAM (behavior) | `rattle/compiler/types/src/settings.rt:21-24`, `rattle/tests/dialect/README.md:3`, `:54-57` | They panic (abort) instead of needing a proof. |
| Closures | exists | VERIFIED (syntax), DOCUMENTED UPSTREAM (rules) | `Ast.antt:118-121`; `rattle/reference/RULES.md:38`; `rattle/compiler/body/README.md:27` | `Fn`, `FnMut`, `FnOnce` are not supertraits of each other. A closure is a struct generic in its captures. |
| Iterators and `for` | exists | VERIFIED (syntax), DOCUMENTED UPSTREAM (rules) | `Ast.antt:140-141`; `rattle/docs/REFERENCE.md:512`, `:419` | An iterator may override only `size_hint`, `nth`, `nth_back`, `count`, `last`. A `for` loop drops its iterator, so linear items need `while let`. |
| Generators, `gen`, `yield` | missing | VERIFIED (reserved), DOCUMENTED UPSTREAM | `keyword.rt:45`, `:68`; `rattle/docs/REFERENCE.md:494` | "There are no generators." |
| Pattern matching | exists | VERIFIED (syntax) | `Ast.antt:83-96`; `rattle/compiler/syntax/specs/Grammar/Patterns.antt` | Wildcard, rest, bindings with `ref` and `pin`, `@`, literals, ranges, references, tuples, slices, or-patterns, variants, structs, macros. Also `let else` (`Ast.antt:154-157`) and `let` in conditions (`Ast.antt:124`). |
| Exhaustiveness checking | exists | VERIFIED (listing) | `rattle/compiler/elaborate/src/exhaustive.rt` (a link into `rattle/third_party/rust/compiler/elaborate/src/exhaustive.rt`) | Limits with constants as arms: `rattle/tests/dialect/README.md:192-193`. |
| Constant evaluation | exists | DOCUMENTED UPSTREAM | `rattle/compiler/interpreter/README.md:20`, `:58-66`; `rattle/tests/language/README.md` (section "Constants") | Constants are computed by running MIR in an interpreter that is trusted and not proved to agree with the semantics. |
| `const fn`, `const` blocks, const parameters | exists | VERIFIED (syntax) | `Items.antt:230-232`, `Ast.antt:131`, `:172-175` | A generic-dependent constant is mostly refused (`rattle/tests/dialect/README.md:239`). |
| Modules, `use`, visibility, `extern crate` | exists | VERIFIED (syntax) | `Items.antt:99-110`, `:135-143`, `:209`, `:212-220` | `mod name;` finds `name.rt`, `name.rs` or `name/mod.rs` (`rattle/tests/dialect/README.md:9`). |
| Crates | exists | DOCUMENTED UPSTREAM | `rattle/docs/REFERENCE.md:9-34` | A crate is a Bazel rule (`rattle_library`, `rattle_binary`); its name is the target's. |
| `async fn`, `async` blocks, `await` | exists | VERIFIED (syntax), DOCUMENTED UPSTREAM (rules) | `Ast.antt:28`, `:113`, `:132`; `rattle/compiler/lower/src/coroutine.rt:4`; `rattle/docs/REFERENCE.md:493-503` | Lowered to a frame with create, poll, finish and drop functions. |
| `async` closures | partial | DOCUMENTED UPSTREAM | `rattle/docs/REFERENCE.md:495` | Cannot lend captures, take no clauses, and there is no `AsyncFn`. |
| `do { } finally { }` | exists | VERIFIED (syntax) | `Expressions.antt:207`, `Ast.antt:134` | Rules: `rattle/reference/RULES.md:15`. |
| `unsafe` blocks and functions, raw pointers, `&raw` | exists | VERIFIED (syntax), DOCUMENTED UPSTREAM (proof duty) | `Ast.antt:29`, `:69`, `:104`, `:130`; `rattle/docs/GUIDE.md:183`, `:269` | Raw pointer code needs a handwritten separation logic proof. |
| Inline assembly as `asm fn` | exists | VERIFIED (syntax), DOCUMENTED UPSTREAM (meaning) | `Expressions.antt:133-134`, `Ast.antt:30`; `rattle/logic/assembly/README.md` (opening section) | Machine code as an AnTT term, proved against the function's contract; it can only compute on its arguments. |
| `asm!`, `core::arch` | missing | DOCUMENTED UPSTREAM | `rattle/docs/REFERENCE.md:520` | |
| Foreign ABIs | partial | VERIFIED | `rattle/compiler/resolve/src/error.rt:558`, `:581-582` | Only `"C"`, `"Rattle"`, `"Rust"`; an `extern fn` must be `"C"`; no statics in `extern` blocks. Variadics (`...`) are unsupported (`rattle/compiler/syntax/src/error.rt:43-44`). |
| Rust dialect | exists | VERIFIED (settings), DOCUMENTED UPSTREAM (behavior) | `rattle/compiler/resolve/src/collect/options.rt:59-92`, `rattle/tests/dialect/README.md:39-67` | Desugaring is trusted, "has no spec, and only tests check what it does" (`rattle/tests/dialect/README.md:5`). |
| Editions | partial | VERIFIED | `rattle/compiler/resolve/src/collect/options.rt:30-42`; `rattle/compiler/cli/src/arguments.rt:762-767` | One Rattle edition, `2026`. The Rust years 2015 to 2024 are accepted for `.rs` files and change only when temporaries drop (`options.rt:231-237`, `rattle/tests/dialect/README.md:33-35`). |
| Targets | partial | VERIFIED | `rattle/compiler/resolve/src/collect/options.rt:50-53`, `:174` | Only `x86_64-linux`. |
| Reference front end in AnTT | partial | VERIFIED (listing), DOCUMENTED UPSTREAM (limits) | `rattle/reference/src/` (91 `.antt` files); `rattle/reference/README.md:3`, `:49-93` | Does not define the language; checks no contracts, lifetimes, borrows, moves, mutability, `unsafe` or pinning. |
| Typed bodies (elaboration output) | exists | DOCUMENTED UPSTREAM | `rattle/compiler/body/README.md:3-11`, `:39`, `:49` | Structured control flow with explicit drops, temporaries, coercions and witnesses. Some of its checking rules are "neither tested nor proved", so `elaborate` is trusted to keep them. |
| MIR building (lowering) with a specification | exists | VERIFIED (spec text), DOCUMENTED UPSTREAM (proof) | `rattle/compiler/body/specs/Lowering.antt:4-6`, `rattle/compiler/lower/specs/Lowers.antt:4`, `rattle/compiler/lower/src/lib.rt:4-8`, `rattle/compiler/lower/README.md:12-16` | Gaps stated upstream: built-in types and impls transcribe the code; statics only if the initializer is well formed; C calls stay trusted. |
| Specification of source to typed body (resolution, typing, elaboration) | missing | DOCUMENTED UPSTREAM | `rattle/compiler/body/README.md:49-50` | "No spec here says how source becomes a body". |
| Formal semantics of the source language | missing | DOCUMENTED UPSTREAM | `rattle/docs/THREAT_MODEL_DETAILS.md:7` | Proofs are about MIR. |

## Details per topic

### Front end crates and what each does

Sizes are approximate line counts of `.rt` files in each crate folder, tests included, with links not followed (VERIFIED by counting, not by building).

| Stage | Crate | About | Evidence |
|---|---|---|---|
| Lexer, parser, tree, views | `rattle/compiler/syntax` | 24,000 lines | `src/lexer.rt`, `src/scan.rt`, `src/keyword.rt`, `src/token.rt`, `src/parser.rt`, `src/parser/*.rt`, `src/tree.rt`, `src/view/` |
| Macro expansion, `cfg`, built-in macros, derives | `rattle/compiler/syntax/expand` | inside `syntax` | `src/matcher.rt`, `src/transcribe.rt`, `src/conditions.rt`, `src/erase.rt`, `src/built_in/`, `src/derive.rt` |
| Name resolution, headers, attributes, editions and dialects, macro lookup | `rattle/compiler/resolve` | 57,000 lines | `src/names/`, `src/scope/`, `src/headers/`, `src/attributes.rt`, `src/collect/options.rt`, `src/macros/` |
| Source types, items, unification | `rattle/compiler/types` | 32,000 lines | `README.md:3-10` |
| Trait solving | `rattle/compiler/traits` | 20,000 lines | `src/solver.rt`, `src/matching.rt`, `src/named.rt` |
| Type checking and inference | `rattle/compiler/typeck` | 27,000 lines | `src/checker/` |
| Elaboration to typed bodies (temporaries, drops, captures, exhaustiveness, dialect operators) | `rattle/compiler/elaborate` | 37,000 lines | `src/walk/`, `src/drops/`, `src/closures/`, `src/exhaustive.rt` |
| Typed body format | `rattle/compiler/body` | 8,000 lines | `README.md:3-11` |
| Borrow checking | `rattle/compiler/borrowck` | 31,000 lines | `README.md:3` |
| Admission of items and bodies before borrow checking and lowering | `rattle/compiler/known` | 2,400 lines | `rattle/compiler/known/README.md:1-11`, `rattle/compiler/lower/README.md:3` |
| MIR building | `rattle/compiler/lower` | 15,000 lines | `README.md:1-10`, `src/coroutine.rt:4` |
| MIR data structures | `rattle/compiler/mir` | 4,700 lines | `src/body.rt`, `src/item.rt`, `src/ty.rt` |
| Constant evaluation | `rattle/compiler/interpreter` | 13,000 lines | `README.md:20` |
| Orchestration as queries | `rattle/compiler/driver` | 26,000 lines | `src/front.rt:4`, `src/passes.rt:4-21` |
| Command line | `rattle/compiler/cli` | 11,000 lines | `src/arguments.rt` |

The order inside `driver` is visible in the submodules of `rattle/compiler/driver/src/passes.rt:6-21`: `headers`, `typing`, `bodies`, `borrows`, `constants`, `statics`, `lowering`. VERIFIED (names read; the control flow was not traced end to end).

### Lexer and tokens

- VERIFIED: `TokenKind` has seven generic kinds (`Identifier`, `Lifetime`, `Number`, `Quoted`, `Reserved`, `Unknown`, `End`), 44 keyword kinds, punctuation, and seven kinds that only a macro's fragment brackets produce (`rattle/compiler/syntax/src/token.rt:7-128`).
- VERIFIED: `ensures`, `ghost` and `requires` are keywords only in `.rt` files, and `gen` is a name in `.rs` files (`token.rt:133-144`).
- VERIFIED: the keyword lookup carries a contract against a specification function (`rattle/compiler/syntax/src/keyword.rt:102-103`).
- DOCUMENTED UPSTREAM: a `.rs` file may hold invisible characters in comments and literals and may start with a byte order mark or a `#!` line; a `.rt` file may not hold forbidden characters such as a lone carriage return (`rattle/tests/dialect/README.md:15-16`, `rattle/compiler/syntax/src/error.rt:31-32`).
- VERIFIED: two source files of the syntax crate are links to code ported from rust-analyzer (`src/operator.rt`, `src/parser/expressions.rt`), and `src/raw.rt`, `specs/Tokens.antt` and `specs/Grammar/Expressions.antt` are links to code ported from Rust, under `rattle/third_party/rust-analyzer/compiler/syntax/` and `rattle/third_party/rust/compiler/syntax/`.

### Grammar, parser and abstract syntax

- VERIFIED: the grammar is defined with fuel `2 * size input + 2` and a record of the recursive rules (`rattle/compiler/syntax/specs/Grammar.antt:42-67`); `file`, `body` and `expansion` are its three entry rules (`:74-82`).
- VERIFIED: the entry points promise `IsFile` and `IsBody`: with no errors the result equals what the grammar gives, and with errors the grammar gives nothing (`rattle/compiler/syntax/specs/Parsing.antt:20-35`, `rattle/compiler/syntax/src/parser.rt:68-70`, `:121-123`).
- VERIFIED: the crate root declares `#![total]` and `#![never_panics]` (`rattle/compiler/syntax/src/lib.rt:12-14`).
- DOCUMENTED UPSTREAM: nothing recurses (tasks on a heap stack), so code can nest to any depth; error recovery is outside the grammar; an item with a syntax error becomes a `malformed` node (`rattle/compiler/syntax/README.md:7`, `:11`; `Ast.antt:46`).
- VERIFIED: syntax errors are a closed enum of 18 variants, with four "unsupported" features: `Ellipsis`, `Keyword`, `RawName`, `Union` (`rattle/compiler/syntax/src/error.rt:9-50`). `a < b < c` is refused (`:22-23`).
- VERIFIED: the grammar comment says "Later passes check which items, modifiers and attributes may stand where" (`rattle/compiler/syntax/specs/Grammar/Items.antt:237`), so the grammar accepts more than the language (for example `static mut`).

### Contracts in the surface syntax

- VERIFIED: a clause is one production with three shapes: `ghost NAME: { antt }`, `for "TEXT" { antt }`, and `KEYWORD [*] [NAME] { antt }` (`rattle/third_party/rust/compiler/syntax/specs/Grammar/Expressions.antt:234-240`). The keywords that start a clause are listed at `rattle/compiler/syntax/specs/Lookahead.antt:85-96`.
- VERIFIED: clauses attach to functions (`Ast.antt:213-217`), closures (`:118-121`) and `async` blocks (`:132`). They follow the signature and any `where` (`Items.antt:177-187`).
- VERIFIED: AnTT text is delimited by a hand-written copy of AnTT's own lexical rules (`rattle/compiler/syntax/specs/AnttText.antt`, 123 lines; `rattle/compiler/syntax/README.md:28` says "`AnttText` copies AnTT's rules by hand"). AnTT text written by a macro is an error (`rattle/compiler/syntax/src/error.rt:25-26`), with the provisional exception described in `rattle/docs/MACROS.md`.
- DOCUMENTED UPSTREAM: what each clause means, the `x.now`, `x.old`, `x.new` views of references, named clauses, IO clauses, `requires*` and `ensures*` for raw memory (`rattle/docs/REFERENCE.md:128-197`). How clauses are typed and turned into obligations belongs to the proof generator, outside this file.
- DOCUMENTED UPSTREAM: an impl cannot add clauses to a trait's method (`skills/rattle/SKILL.md:218`).
- DOCUMENTED UPSTREAM: reading a contract is trusted. "Which variable each name in a clause means is decided with the clauses, and that step is trusted" (`rattle/compiler/body/README.md:50`), and upstream lists contracts that mislead (`rattle/docs/THREAT_MODEL_DETAILS.md:187-197`).

### Type system and where dependent types appear

- VERIFIED: type forms in the syntax are named paths, `!`, `_`, references with optional lifetime and an access (pinned, mutable), raw pointers, slices, arrays, tuples, function types with lifetimes, `unsafe`, ABI and levels, `dyn`, `impl`, and macro types (`Ast.antt:66-78`).
- VERIFIED: generic arguments may be types, lifetimes, literals, const expressions, associated type bindings and bounds, and generic associated types (`Ast.antt:59-64`).
- VERIFIED: const parameters are restricted to `bool`, `char` and integers of up to 64 bits (`rattle/compiler/resolve/src/error.rt:559-560`). DOCUMENTED UPSTREAM: past type checking a const argument is only a `usize` holding the value's bits (`rattle/tests/language/README.md`, section "Const parameters").
- VERIFIED: the only places where arbitrary AnTT terms, and so dependent types, enter a program are text fields of the syntax: `contract_clause` (`Ast.antt:150-151`), `ghost_field` (`:190-191`), `ghost_item` (`:241`), `ghost_use` (`:242`) and `ghost_macro` (`:123`).
- DOCUMENTED UPSTREAM: clauses see mathematical values (a `u8` is a natural number, a `Vec` is a list), and a type's `Model` impl chooses that value (`rattle/docs/REFERENCE.md:109`, `:210-236`).
- DOCUMENTED UPSTREAM: unification ignores lifetimes and universe levels, which the borrow checker and the prover infer afterwards (`rattle/compiler/types/README.md:9`).
- DOCUMENTED UPSTREAM: floats: arithmetic on `f32` and `f64` must be proved not to give a NaN in plain Rattle; `MaybeNan<f64>` allows NaN (`rattle/docs/REFERENCE.md:409-413`).

### Generics, traits and how they are compiled

- DOCUMENTED UPSTREAM: a generic function is compiled once, takes sizes and methods at run time, and is proved once for every type that meets its bounds (`rattle/docs/REFERENCE.md:442-444`).
- DOCUMENTED UPSTREAM: costs of this model: 256 MiB of address space reserved for tables that are never freed; a program that fills it aborts, even a proved one; type depth limit of 128 by default; a recursion that adds impls aborts after about 85 calls; nested returned `impl Trait` multiplies sizes (`rattle/docs/REFERENCE.md:446-448`, `:504`).
- DOCUMENTED UPSTREAM: every bound carries a witness in typed bodies, so no pass after elaboration runs the trait solver (`rattle/compiler/body/README.md:9`).
- DOCUMENTED UPSTREAM: a type holds the impl of each of its bounds that has an associated type, and "two routes to one impl can make two types", which produces a family of refusals (`rattle/docs/REFERENCE.md:485`; `rattle/tests/dialect/README.md:115`, `:186-187`).
- VERIFIED: the solver never searches for a named impl; it uses only those that are written or imported (`rattle/compiler/traits/src/named.rt:4`).
- DOCUMENTED UPSTREAM: coherence differs from Rust: an impl may be anywhere in the crate of its type or its trait; any crate may add a named impl; `Copy` does not need `Clone`; `Drop::drop` is never found as a method (`rattle/reference/RULES.md:31-36`, `rattle/docs/REFERENCE.md:509`).
- DOCUMENTED UPSTREAM: method lookup takes the first method that fits by Rattle's types and Rattle's library, which can differ from Rust with no warning (`rattle/tests/dialect/README.md:93-95`).
- DOCUMENTED UPSTREAM: the compiler stops at limits (macro depth, constants, impl search) and refuses the crate; `--max-implied-bounds` is the one limit known to change what a crate means (`rattle/docs/REFERENCE.md:450-452`).

### Ownership, borrowing, lifetimes, aliasing

- DOCUMENTED UPSTREAM: one owner, many `&` readers or one `&mut` writer (`rattle/docs/REFERENCE.md:3`).
- DOCUMENTED UPSTREAM: linearity: a pattern that names every field uses a linear value up; a `match` must take the linear fields in every arm, including an arm that panics; linearity does not rule out leaks (`rattle/docs/REFERENCE.md:415-419`).
- VERIFIED: losing a linear value is a borrow checker error with the text "a value that can't be dropped is lost here; pass it on, or give its type `Drop` by a derive or a bound" (`rattle/compiler/borrowck/src/error.rt:95`), and elaboration refuses to lose a linear struct that is split field by field (`rattle/compiler/elaborate/src/drops/linear.rt:4-7`).
- DOCUMENTED UPSTREAM: destructors: `fn drop(&mut self) { .. }` is called only by the compiler, which then drops each field; a type with a linear field cannot have `Drop`; nothing moves a field out of a type with a destructor (`rattle/docs/REFERENCE.md:432-434`).
- DOCUMENTED UPSTREAM: the borrow checker "checks one typed body's moves, mutability, loans and lifetimes, and changes nothing. It isn't trusted: a mistake here costs a good program or a missing proof, never a false theorem. `specs/` has the rules, which the code isn't proved to follow" (`rattle/compiler/borrowck/README.md:3`).
- DOCUMENTED UPSTREAM: one qualification to "not trusted": a returned closure's contract assumes lifetime bounds that the borrow checker and the prover pick, and its maker's theorem does not show them (`rattle/docs/THREAT_MODEL_DETAILS.md:232`).
- DOCUMENTED UPSTREAM: the checker is stricter than Rust in about thirty listed corner cases and more lenient in about thirteen (`rattle/compiler/borrowck/README.md:17-65`). Examples of leniency: types in unreachable code are not checked; a closure captures only what it reaches through a reference.
- DOCUMENTED UPSTREAM: a typed body means the MIR it lowers to, and that lowering "reads no lifetime and runs no analysis, so a bug in the borrow checker can't change what a program means" (`rattle/compiler/body/README.md:7`).
- VERIFIED (listing): several borrow checker files are links into `rattle/third_party/rust/compiler/borrowck/` (`specs/Loans.antt`, `src/loans/paths.rt`, `src/families/clauses.rt`).
- DOCUMENTED UPSTREAM: `#[may_dangle]` exists on type parameters with restrictions (`rattle/docs/REFERENCE.md:483-484`).
- DOCUMENTED UPSTREAM: interior mutability: contracts do not see inside a `Cell` (`skills/rattle/references/errors.md`, last table row).

### Pinning

- VERIFIED: an `Access` is a pair of flags, pinned and mutable, on references, bindings, receivers and fields (`Ast.antt:21-23`, `:68`, `:86`, `:148`, `:186-188`). After `&`, `pin` needs `const` or `mut` (`rattle/compiler/syntax/specs/Grammar/Words.antt:78-80`).
- DOCUMENTED UPSTREAM: a pinned place cannot be moved or lent as `&mut` unless its type is `Unpin`; a closure cannot pin a variable that it captures; `pin!`, `Box::pin`, `PinBox<T>` (`rattle/docs/REFERENCE.md:487-492`, `rattle/reference/RULES.md:26-27`).
- DOCUMENTED UPSTREAM: type checking enforces pinning (`rattle/compiler/body/README.md:31`); VERIFIED (listing) a `pins.rt` module exists in `rattle/compiler/typeck/src/checker/`.
- DOCUMENTED UPSTREAM: known hole in the dialect: it lends `&mut` to an unmarked field of a pinned value, so safe code can move a field that unsafe code pinned by hand (`rattle/docs/THREAT_MODEL_DETAILS.md:362`).

### Macros

- DOCUMENTED UPSTREAM: only `macro_rules!` and `cfg` are expanded; macros work on tokens; fragments end where the parser's grammar ends them (`rattle/compiler/syntax/expand/src/lib.rt:4-16`, `rattle/compiler/syntax/README.md:12`).
- VERIFIED (listing): built-in macro support is in `rattle/compiler/syntax/expand/src/built_in/` (`debug.rt`, `format.rt`, `stringify.rt`, `template.rt`); `stringify.rt` and `template.rt` are links to ported Rust code.
- DOCUMENTED UPSTREAM: macro-related known bugs: a fragment goes by Rattle's grammar, so `pin x` matches a `$p:pat`; any crate's macro may write `builtin # NAME`; a dependency's macro can replace a prelude macro or declare items in a crate, even `main` (`rattle/docs/THREAT_MODEL_DETAILS.md:97`, `:325-327`).
- DOCUMENTED UPSTREAM: macros do not record their edition or dialect; what a macro writes follows the calling module's settings (`rattle/tests/dialect/README.md:144-146`; `rattle/compiler/types/src/settings.rt:9-10`).
- DOCUMENTED UPSTREAM: `rattle expand` prints expansions (`rattle/docs/MACROS.md:44-46`).

### Errors and panics

- DOCUMENTED UPSTREAM: nothing unwinds, no destructor runs on a panic, the process dies by `SIGILL`; messages are printed only in an unconfined crate for `panic!` and `assert!` (`rattle/docs/REFERENCE.md:436-440`).
- DOCUMENTED UPSTREAM: `#[never_panics]`, `panics_only_if { .. }` and `#[total]` state the absence of panics as a contract (`rattle/docs/REFERENCE.md:128-135`, `:191`).
- VERIFIED: `?` is syntax (`Ast.antt:112`) and the type checker turns it into a `match` (`rattle/compiler/typeck/src/checker/control/question.rt:4`). The operand's type must be the lang item `Option`, `Result` or `ControlFlow` (`:200-214`), or a `Poll` whose content is a `Result`, possibly inside an `Option` (`:57-83`); anything else is `Error::CannotTry` (`:75`, `:168`). An error value is converted with `From::from` unless that is plainly the identity (`:340-357`).
- ABSENT: a `Try`, `FromResidual` or `Residual` trait in `rattle/library/core/src` (searched for `pub trait Try`, `pub trait FromResidual`, `pub trait Residual` and for the words `Residual` and `from_residual`; only `TryFrom` and `TryInto` were found). So a program cannot make its own type work with `?`.
- DOCUMENTED UPSTREAM: known bug: if nothing decides the type of `f()?`, it is `()` and not `!` (`rattle/docs/THREAT_MODEL_DETAILS.md:297`).
- DOCUMENTED UPSTREAM: `lock()` and `join()` need no `unwrap()` since there is no poisoning by unwinding (`rattle/docs/GUIDE.md:250`).

### Closures, iterators, patterns

- DOCUMENTED UPSTREAM: calling an `F: Fn(u8)` owes the closure's `requires` unless `F: Unconditional` (`rattle/docs/REFERENCE.md:481`). In the dialect that bound is implicit (`rattle/compiler/types/src/settings.rt:15-16`, VERIFIED).
- DOCUMENTED UPSTREAM: a closure captures only the fields that it uses, as in Rust 2021 and later (`rattle/tests/dialect/README.md:35`); several capture bugs are listed (`rattle/docs/THREAT_MODEL_DETAILS.md:332-336`, `:340`).
- DOCUMENTED UPSTREAM: iterator chains and closures that capture `&mut` are "hard to prove things about" and most iterator contracts do not say what is yielded (`skills/rattle/SKILL.md:216`, `rattle/docs/REFERENCE.md:522`).
- DOCUMENTED UPSTREAM: typed bodies have no form for `for`, `Index` or operator traits; they are rewritten earlier (`rattle/compiler/body/README.md:52`).
- DOCUMENTED UPSTREAM: pattern bugs: a `|` that binds a variable in a very long pattern is tested twice; an array pattern's variables are dropped from last to first (`rattle/docs/THREAT_MODEL_DETAILS.md:311`, `:319`).

### Constant evaluation

- DOCUMENTED UPSTREAM: the compiler computes a constant by running its MIR in the interpreter for x86-64; a fault or abort is a compile error; a computed constant owes no goals, so it may break a `const fn`'s `requires`, and proofs learn nothing from that function's `ensures` (`rattle/tests/language/README.md`, section "Constants"; `rattle/docs/REFERENCE.md:151`).
- DOCUMENTED UPSTREAM: the interpreter "isn't proved to agree with the semantics. The compiler trusts it to compute constants" (`rattle/compiler/interpreter/README.md:20`).
- DOCUMENTED UPSTREAM: a rule needs `const_eval = True` when a constant runs another crate's `const fn` or needs another crate's layout, and for `thread_local!` (`rattle/docs/REFERENCE.md:46`).
- DOCUMENTED UPSTREAM: borrowed constants can be temporaries and a raw pointer to them can dangle in several listed cases (`rattle/tests/language/README.md`, section "Constants").

### Modules, crates and files

- DOCUMENTED UPSTREAM: a crate keeps `src/` (`.rt` with contracts, `.rs` without), `specs/`, `proofs/`, `lemmas/` and a `BUILD.bazel` (`rattle/docs/REFERENCE.md:9-17`).
- DOCUMENTED UPSTREAM: there is no package manager; dependencies are Bazel labels. `rattle build --unproved` works without Bazel and takes crates and interface files (`.rti`) on the command line (`rattle/README.md:42-51`).
- VERIFIED: attributes accepted by name resolution include `derive`, `derive_where`, `inline`, `repr`, `macro_export`, `macro_use`, `linear`, `system_call`, `intrinsic`, `lang`, `test`, `should_panic`, `ignore`, `must_use`, `non_exhaustive`, `cold`, `track_caller`, `global_allocator`, `thread_local`, `may_dangle` and the contract marks (`rattle/compiler/resolve/src/attributes.rt:23-58`, `:130-146`, `:158`). `export_name` and `no_mangle` are an error outside `extern` (`:40-43`).
- DOCUMENTED UPSTREAM: there are no lints; `allow`, `deny`, `forbid` are erased (`rattle/tests/dialect/README.md:29`).

### Async

- VERIFIED: `async` is a function modifier, a block form and a closure form; `await` is a postfix expression (`Ast.antt:28`, `:113`, `:132-133`).
- VERIFIED: a coroutine is lowered "to a frame, and the functions that create, poll, finish and drop it" (`rattle/compiler/lower/src/coroutine.rt:4`). An `async` block's captures make a struct, as a closure's do, and its body is that of an `async fn` that takes the struct (`rattle/compiler/elaborate/src/closures/futures.rt:4-7`).
- DOCUMENTED UPSTREAM: rules that differ from Rust: `await` ends by calling `finish`; a linear value cannot live across an `await`; an `async fn` cannot await itself; a future holds those it awaits, so chains count toward type depth and can double sizes; `Send` and `Sync` of a future go by its real contents and ignore lifetimes; polling after ready panics (`rattle/reference/RULES.md:40`; `rattle/docs/REFERENCE.md:493-503`).
- DOCUMENTED UPSTREAM: `canceled { .. }` describes a future dropped before it is ready (`rattle/docs/REFERENCE.md:192`).
- DOCUMENTED UPSTREAM: in an `async` body, a call that needs a `dyn`'s hidden type boxes the future (`rattle/tests/language/README.md`, section "A `dyn`'s hidden type").
- DOCUMENTED UPSTREAM: whether a future is `Send` or `Sync` is decided by "a trusted test that reviews have broken several times" for some bounds (`rattle/docs/THREAT_MODEL_DETAILS.md:271`).

### Unsafe code, raw pointers and inline assembly

- DOCUMENTED UPSTREAM: `unsafe` marks where the borrow checker is not enough and safety is shown in the logic; such code is proved by hand in separation logic (`rattle/docs/REFERENCE.md:336`, `:483`).
- DOCUMENTED UPSTREAM: an `extern "Rattle"` block has to be `unsafe`; `#[unsafe(defines(f))]` gives a body to a declared function (`rattle/reference/RULES.md:46`).
- DOCUMENTED UPSTREAM: an `asm fn` holds machine code as an AnTT term with a Rattle reference body; an unproved build runs the reference; the code "can only compute on its arguments" (`rattle/logic/assembly/README.md`, opening section and "Big ideas").
- DOCUMENTED UPSTREAM: calling a foreign function takes its contract as an axiom and no theorem covers the executable; a program that foreign code calls needs `proved = False` (`rattle/docs/REFERENCE.md:523`).

### Differences from Rust in plain Rattle

This is the language without `#![dialect(Rust)]`. Every item is DOCUMENTED UPSTREAM unless marked otherwise.

- Types and type parameters are linear unless they implement `Drop`; generic code that drops a `T` needs `T: Drop` (`RULES.md:7`, `REFERENCE.md:415-417`).
- Arithmetic, shifts, division, indexing, slicing, integer casts and float arithmetic are proof obligations with no run-time check; in the rules a failure is undefined (`REFERENCE.md:399-411`, `RULES.md:52`).
- There is no `Sized` or `?Sized`; a blanket impl applies to `Self` even in a trait's default methods (`RULES.md:20`).
- `Fn`, `FnMut` and `FnOnce` are independent traits, each with its own `Output` (`RULES.md:38`).
- `Copy` does not need `Clone` in the rules, though the compiler refuses a program's `impl Copy` without it (`RULES.md:34`).
- A `dyn` implements none of its traits other than `Send`, `Sync` and `Unpin`; it may list up to 16 traits, which may have generic methods (`RULES.md:22`, `REFERENCE.md:507`).
- A tuple or a parameter list may have any length; over 16 fields it nests (`RULES.md:23`).
- A function's name has the type of a function pointer and size 0 (`RULES.md:24`).
- `main` may return its exit status as a `u8` (`RULES.md:45`, `REFERENCE.md:48`).
- A constant is evaluated at each use (`RULES.md:48`).
- Effects are part of the contract: a function with no contract does no IO of its own, and `println!` needs `#[unconfined]` (`REFERENCE.md:128-137`).
- A public item may not show a less visible type; the dialect relaxes this (`rattle/tests/dialect/README.md:65`).
- A handwritten `PartialEq` or `Ord` must prove that it is lawful (`REFERENCE.md:482`).
- `.rt` files cannot use `ghost`, `requires`, `ensures` or `gen` as names (`rattle/tests/dialect/README.md:14`; VERIFIED at `token.rt:133-144`), and `r#` raw names are restricted (`rattle/tests/dialect/README.md:191`).

### The Rust dialect and its documented differences

- VERIFIED: `Dialect::Rust` turns on `implicit_drop`, `implicit_unconditional`, `implicit_alias_bounds`, `implicit_twins`, `checked_operations`, `lossy_casts`, `constants_as_methods`, `unsized_syntax`, `loose_comparisons`, `private_in_interfaces`, `resetting_patterns` and `unconfined_by_default` (`rattle/compiler/resolve/src/collect/options.rt:77-89`). `late_temporaries` is set from the Rust edition (`:231-237`).
- DOCUMENTED UPSTREAM: the dialect is "sugar for ordinary Rattle. The borrow checker, MIR, the logic and the backends never see it" (`rattle/tests/dialect/README.md:5`).
- VERIFIED: checked operators, checked indices and lossy casts are written during elaboration, where "none has a precondition" and the operator's check is emitted in place (`rattle/compiler/elaborate/src/walk/operations.rt:4-8`).
- DOCUMENTED UPSTREAM: a `.rs` file cannot hold a contract or ghost code; as a crate root it makes the crate unconfined (`rattle/tests/dialect/README.md:11-17`).
- DOCUMENTED UPSTREAM: comparisons, hashing, maps, sets and sorting in the dialect are the "loose" ones without laws and are different types from the lawful ones (`rattle/tests/dialect/README.md:71-83`).
- DOCUMENTED UPSTREAM: `HashMap::new()` has a fixed seed, "so keys that an adversary picks can make them quadratic. A program that takes such keys, like a server, has to ask for `RandomState`" (`rattle/tests/dialect/README.md:77`).
- DOCUMENTED UPSTREAM: glob imports of some library modules bring unchecked functions that hide a program's own, "so an unproved build can read out of bounds" (`rattle/tests/dialect/README.md:140`).
- DOCUMENTED UPSTREAM: layout differences: an `Option<char>` takes 8 bytes; a `&P` under `P: ?Sized` is one word (`rattle/tests/dialect/README.md:89`, `:270`).

### The reference front end

- DOCUMENTED UPSTREAM: it is a second front end in AnTT from source to MIR, used by the bootstrap; "It doesn't define the language"; it has to accept the compiler and follows the rest "as a best effort" (`rattle/reference/README.md:3`).
- VERIFIED (listing): `rattle/reference/src/` holds 91 `.antt` files, about 10,000 lines, in `Names`, `Macros`, `Traits`, `Typing`, `Elaboration`, `Checks`, `Encoding`, `Program`, `Prelude`.
- DOCUMENTED UPSTREAM: it does not check contracts, levels, lifetimes, borrows, moves, mutability, linearity, `unsafe` or pinning (`rattle/reference/README.md:49-62`), and translates about 26 listed forms wrongly (`:64-93`), including "In the Rust dialect, an operator that overflows is undefined, where it should panic" (`:70`) and "`repr(packed)` is ignored, and so is `repr(C)` on an enum" (`:83`).
- DOCUMENTED UPSTREAM: many valid forms get no verdict from it, including an `async` block (`rattle/reference/README.md:95-97`).

### Tests of the front end

All VERIFIED by listing and counting files only; no test was run.

- `rattle/compiler/syntax/tests/src/` has 10 `.rt` files (`expressions.rt`, `items.rt`, `patterns.rt`, `literals.rt`, `errors.rt`, `deep.rt`, `long.rt` and others).
- `rattle/compiler/borrowck/tests/` has 88 files; upstream says each holds the errors that the compiler has to print, and `tests/faults` feeds ill-formed input (`rattle/compiler/borrowck/README.md:75-77`, DOCUMENTED UPSTREAM).
- `rattle/tests/errors/` has 286 `.stderr` files of expected compiler messages, including `syntax.stderr`, `patterns.stderr` and folders for `lifetimes`, `traits`, `dialect`, `expansion`, `modules`, `foreign`.
- `rattle/tests/language/` has 44 folders and 211 `.rt` files; upstream says most have `proved = False` (`rattle/tests/language/README.md:3`, DOCUMENTED UPSTREAM).
- `rattle/tests/dialect/` has 122 folders, 136 `.rs` files and 76 `.rt` files.
- `rattle/reference/tests/programs/` has 105 files in nine folders (`dialect`, `elaboration`, `impls`, `macros`, `names`, `operators`, `program`, `traits`, `typing`).

## Limitations and known holes relevant to this subsystem

1. **The front end is in the trusted base.** DOCUMENTED UPSTREAM (`rattle/docs/THREAT_MODEL.md:22`, `rattle/docs/THREAT_MODEL_DETAILS.md:7`, `:210-212`). A verdict is about the MIR; a wrong lowering or a misread contract verifies another program or statement.
2. **Known silent miscompilations.** DOCUMENTED UPSTREAM (`rattle/docs/THREAT_MODEL_DETAILS.md:285-348`): more than fifty listed cases of method lookup, coercion, derive, closure capture, macro and constant behavior that differ from Rust or from expectation with no error.
3. **Front end testing coverage is partial.** DOCUMENTED UPSTREAM (`rattle/docs/THREAT_MODEL_DETAILS.md:379`): compared with an independent compiler on about 26,000 generated programs and 14,000 inference tests; the generator "makes no floats, threads, linear types or lifetime parameters, and parts of the front end have had no full review".
4. **Proved versus tested inside the front end.** The parser is specified against the grammar, unification against `rattle/compiler/types/specs/Unify.antt`, and lowering against `rattle/compiler/body/specs/Lowering.antt`; the expander "has no spec"; the dialect desugaring "has no spec"; `elaborate` is trusted to keep some typed body rules that are "neither tested nor proved"; the built-in types' lowering spec "transcribes the code"; and it "isn't proved that elaboration gives only such bodies" as admission accepts, so that refusal "is still an open way to fail" (`rattle/compiler/syntax/expand/src/lib.rt:4-5`, `rattle/tests/dialect/README.md:5`, `rattle/compiler/body/README.md:39`, `rattle/compiler/lower/README.md:14`, `rattle/compiler/known/README.md:11`). DOCUMENTED UPSTREAM. ABSENT: a `README.md` in `resolve`, `typeck`, `traits`, `elaborate` and `driver` (searched `rattle/compiler/*/README.md`). VERIFIED by sampling only: the header comments of their spec files describe invariants over ids, scopes and contexts, not what a correct resolution or typing is (`rattle/compiler/traits/specs/Solving.antt:4`, `rattle/compiler/typeck/specs/Closed.antt:4`, `rattle/compiler/typeck/specs/Forms.antt:4`, `rattle/compiler/resolve/specs/Scopes.antt:4`, `rattle/compiler/elaborate/specs/Bodies.antt:4`).
5. **Documentation and code, both sides.**
   - `rattle/README.md:10` says the front end is trusted to be correct; `rattle/compiler/syntax/README.md:3` says the parser is proved to agree with its grammar. Both can hold: the proof covers parsing only, and was not checked here.
   - `rattle/docs/GUIDE.md:277` says there is no `static mut`; the grammar parses it (`rattle/compiler/syntax/specs/Grammar/Items.antt:208`) and name resolution refuses it (`rattle/compiler/resolve/src/error.rt:583`). Consistent in effect.
   - `rattle/docs/GUIDE.md:3` lists `async` among the features; `rattle/docs/REFERENCE.md:494-495` adds that there are no generators and no `AsyncFn`, and that async closures are limited.
   - The compiler refuses `repr(packed)` (`rattle/compiler/resolve/src/error.rt:561-562`), while the reference front end ignores it (`rattle/reference/README.md:83`). The two front ends disagree on such programs.
6. **Run-time aborts that the type checker does not prevent.** DOCUMENTED UPSTREAM (`rattle/docs/REFERENCE.md:446-448`, `:526`): a generic type that is too large, too deep or self-containing; filling the table space; deep `impl Trait` nesting.
7. **Compiler robustness.** DOCUMENTED UPSTREAM: the compiler can hang or exhaust stack or memory on a valid program (`rattle/docs/THREAT_MODEL_DETAILS.md:283`); some valid functions get "compiler bug: the proof generated .. doesn't check" (`rattle/docs/REFERENCE.md:525`); a crate of 3,000 generated functions takes over half of AnTT's step limit (`:528`).
8. **No side channel claims.** DOCUMENTED UPSTREAM (`rattle/docs/THREAT_MODEL.md:17`, `rattle/docs/THREAT_MODEL_DETAILS.md:260`): "We make no claims about time, memory usage or side channels".
9. **Contract syntax is unstable.** DOCUMENTED UPSTREAM (`rattle/docs/REFERENCE.md:98`, `rattle/docs/MACROS.md:3`).
10. **Hostile source is out of scope upstream.** DOCUMENTED UPSTREAM (`rattle/docs/THREAT_MODEL_DETAILS.md:97`): crafted text can look unlike how it parses, and a dependency's macros can declare items in a crate.

## Relevance to Aegis

Aegis needs UDP and TCP sockets, timers and monotonic clocks, randomness, threads or asynchronous I/O, cryptography, serialization, bounded parsers and state machines, and later virtual network devices. This section covers only what the language and front end give or deny; library and operating system support are in the library inventory.

### Usable today at the language level

- **State machines and bounded parsers.** Enums, exhaustive `match`, slices, arrays and const generics exist (VERIFIED syntax, `Ast.antt:83-96`, `:137`, `:172-175`). In plain Rattle each index, slice, cast and arithmetic operator is a proof obligation instead of a run-time check (DOCUMENTED UPSTREAM, `rattle/docs/REFERENCE.md:399-411`), which fits parsers that must never read out of bounds. In the dialect the same operators abort the process.
- **Protocol invariants as contracts.** `requires`, `ensures`, ghost fields and `Model` impls can state wire format and state invariants (DOCUMENTED UPSTREAM, `rattle/docs/REFERENCE.md:210-236`). Linear types can force a handshake or a session object to be consumed exactly once (DOCUMENTED UPSTREAM, `rattle/docs/GUIDE.md:213-232`).
- **No-panic and termination claims.** `#[never_panics]` and `#[total]` exist (DOCUMENTED UPSTREAM, `rattle/docs/GUIDE.md:88-97`). Total code does no IO, so these apply to pure cores such as packet codecs, not to the network loop.
- **Async syntax.** `async fn`, blocks and `await` exist and lower to coroutine frames (VERIFIED, `rattle/compiler/lower/src/coroutine.rt:4`). Folders named `net`, `task`, `time`, `thread` and `sync` exist under `rattle/library/std/src/` (VERIFIED by listing only); what they provide, and whether a reactor for sockets exists, is a library question that this file does not answer.
- **Cryptographic kernels.** `Simd<T, N>` and `asm fn` are the language-level routes to fast arithmetic (DOCUMENTED UPSTREAM, `rattle/docs/GUIDE.md:260-262`, `rattle/logic/assembly/README.md`). An `asm fn` is proved against its contract.
- **Porting existing Rust.** The dialect accepts `.rs` files and proves memory safety without contracts for the subset it supports (DOCUMENTED UPSTREAM, `rattle/docs/GUIDE.md:35-48`).

### What blocks or constrains Aegis

- **Trusted, buggy front end.** A privacy network's guarantees would rest on a front end with a published list of silent miscompilations and no formal source semantics (DOCUMENTED UPSTREAM, `rattle/docs/THREAT_MODEL_DETAILS.md:7`, `:285-348`). Method lookup differences from Rust are the largest class, so ported cryptographic or parsing code can run a different method than in Rust without warning.
- **No side channel guarantees.** Nothing in the language or its theorems speaks of timing (DOCUMENTED UPSTREAM, `rattle/docs/THREAT_MODEL.md:17`). Constant-time cryptography cannot be stated or proved with the existing contracts; whether the optimizer preserves constant-time code is UNKNOWN.
- **Panics kill the process.** A panic aborts by `SIGILL` with no unwinding and no destructors (DOCUMENTED UPSTREAM, `rattle/docs/REFERENCE.md:436-440`). In dialect code any overflow or bad index reachable from network input is a remote denial of service; avoiding it means plain Rattle with proofs or `#[never_panics]`.
- **Run-time aborts outside any contract.** Out of stack, out of heap, table space and type depth aborts are allowed even for verified programs (DOCUMENTED UPSTREAM, `rattle/README.md:27`, `rattle/docs/REFERENCE.md:446-448`). Deep `async` chains and nested `impl Trait` enlarge types and futures (`rattle/docs/REFERENCE.md:503-504`).
- **No ecosystem.** No package manager, build scripts or procedural macros (DOCUMENTED UPSTREAM, `rattle/docs/REFERENCE.md:520`). Serialization frameworks based on derive procedural macros cannot be used as they are; derives must be written as `macro_rules!` with `#[macro_derive]` (DOCUMENTED UPSTREAM, `rattle/docs/MACROS.md:48-50`). Every dependency has to be ported into the tree.
- **Low-level data layout gaps.** No `union`, no `repr(packed)`, no `repr(C)` on enums, no `static mut`, no `read_volatile` (VERIFIED for `union`, `static mut`, `repr`; `rattle/compiler/syntax/src/error.rt:41-50`, `rattle/compiler/resolve/src/error.rt:561-562`, `:583`). Kernel structures for sockets and virtual network devices that rely on unions or packed layout need another encoding.
- **FFI is narrow and unverified.** Only `"C"`, `"Rattle"` and `"Rust"` ABIs, no variadics, no foreign statics, no `#[link]` (VERIFIED and DOCUMENTED UPSTREAM, `rattle/compiler/resolve/src/error.rt:558`, `:581-582`; `rattle/docs/REFERENCE.md:520`). A foreign function's contract is an axiom and removes the executable from the theorem (`rattle/docs/REFERENCE.md:523`). Linking an existing C cryptographic or TUN library therefore gives up the verdict.
- **No `asm!` or `core::arch`.** Hardware intrinsics such as AES-NI or `RDRAND` are reachable only if an `asm fn` or the library exposes them; an `asm fn` "can only compute on its arguments" (DOCUMENTED UPSTREAM, `rattle/logic/assembly/README.md`). Whether the x86 model covers the needed instructions is outside this file: UNKNOWN here.
- **Async limits.** No generators, no `AsyncFn`, limited async closures, no linear value across an `await`, an `async fn` cannot await itself, and `Send`/`Sync` of futures rests on a trusted test (DOCUMENTED UPSTREAM, `rattle/docs/REFERENCE.md:493-498`, `rattle/docs/THREAT_MODEL_DETAILS.md:271`).
- **Hash flooding default in the dialect.** `HashMap::new()` has a fixed seed (DOCUMENTED UPSTREAM, `rattle/tests/dialect/README.md:77`); network-facing tables must ask for `RandomState`.
- **Single target.** Only x86-64 Linux (VERIFIED, `rattle/compiler/resolve/src/collect/options.rt:50-53`, `:174`; DOCUMENTED UPSTREAM, `rattle/README.md:25`).
- **Proof cost.** Raw pointer code, some safe code and anything about what iterators yield need handwritten proofs or cannot be proved yet (DOCUMENTED UPSTREAM, `rattle/docs/REFERENCE.md:336`, `:522-525`).

## Open questions (UNKNOWN items)

- UNKNOWN: the precise meaning and checking of `level` parameters and `logic` predicates beyond their syntax (`Ast.antt:176-179`).
- UNKNOWN: whether the proofs of the `syntax` crate check at this commit. Nothing was built.
- UNKNOWN: whether the trait solver, type checker, resolver and elaborator have any functional specification. Only the header comments of five of their spec files were sampled, and those describe invariants over ids and contexts.
- UNKNOWN: the complete list of built-in macros. Only the expander's `built_in/` folder and the prelude list at `rattle/compiler/resolve/src/names/rules.rt:330-345` were read.
- UNKNOWN: whether `asm fn` can express the instructions that cryptography and randomness need (AES-NI, carry-less multiply, `RDRAND`). This depends on the x86 model, outside this file.
- UNKNOWN: whether the optimizing backend preserves constant-time structure of source code. Upstream makes no claim about timing.
- UNKNOWN: how far the two front ends agree. Upstream says the reference's MIR "should behave like the compiler's, but isn't the same text" (`rattle/reference/README.md:3`) and lists faults, but no measured agreement rate was found in the files read.
