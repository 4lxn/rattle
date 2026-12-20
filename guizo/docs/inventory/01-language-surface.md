# Rattle surface language and front end

- Baseline commit: `3237c1496bb7566637d2bacf51c67d8c984d4e56` (fork of anthropics/rattle, called Guizo)
- Inventory date: 2026-12-20
- Scope: the surface language (grammar, lexer, parser, AST, contracts, type system, generics, traits, ownership, borrowing, pinning, macros, panics, closures, iterators, patterns, const evaluation, modules, async) and the compiler front end (`rattle/compiler` crates from `syntax` to `lower`, plus the reference front end under `rattle/reference`). Backend, logic, standard library and AnTT are covered only where the front end touches them.
- Method: read-only audit of documentation, specifications and source. Nothing was built or run.
- Status of this file: INCOMPLETE. Only the working notes below are written; Summary, Inventory table, Details, Limitations, Relevance to Aegis and Open questions are not yet in final form.

Classification labels used below: VERIFIED (read in code, spec or test), DOCUMENTED UPSTREAM (stated by upstream docs, not independently checked), UNKNOWN (could not determine), ABSENT (searched and not found).

## Working notes (to be turned into the final sections)

- Keyword set: 56 entries, perfect hash. VERIFIED `rattle/compiler/syntax/src/keyword.rt:12-69`. Contract keywords `ensures`, `requires`, `ghost`; extra `do`, `final`; reserved `abstract become box gen macro override priv try typeof unsized virtual yield`.
- `TokenKind` enum, incl. macro fragment brackets. VERIFIED `rattle/compiler/syntax/src/token.rt:7-128`. `ensures`/`ghost`/`requires`/`gen` are names in `.rs` files: `token.rt:133-144`.
- Syntax crate claims: grammar is a function, no backtracking, bodies parsed separately, packed-array tree, no recursion, macros on tokens. DOCUMENTED UPSTREAM `rattle/compiler/syntax/README.md:5-12`; proved vs only tested list at `:28-30`.
- Two syntax files are ports: `src/operator.rt`, `src/parser/expressions.rt` link to `rattle/third_party/rust-analyzer/...`; `src/raw.rt`, `specs/Tokens.antt`, `specs/Grammar/Expressions.antt` link to `rattle/third_party/rust/...`. VERIFIED (link files read).
- Front end crates under `rattle/compiler`: syntax (+ syntax/expand), resolve, types, traits, typeck, elaborate, body, borrowck, known, lower, mir, driver, interpreter (const eval), cli. VERIFIED by listing.
- Borrow checker: not trusted, specs not proved to be followed by code. DOCUMENTED UPSTREAM `rattle/compiler/borrowck/README.md:3`.
- Front end trusted, no formal semantics of the source language. DOCUMENTED UPSTREAM `rattle/docs/THREAT_MODEL_DETAILS.md:7`; known bugs `:285-348`.
- Missing: `static mut`, `union`, `repr(packed)`, `repr(C)` on enums, `asm!`, `core::arch`, `include_bytes!`, proc macros, build scripts, package manager. DOCUMENTED UPSTREAM `rattle/docs/GUIDE.md:277`, `rattle/docs/REFERENCE.md:520`.
- Reference front end in AnTT: checks no contracts, lifetimes, borrows, moves, mutability, unsafe, pinning. DOCUMENTED UPSTREAM `rattle/reference/README.md:49-62`; known faults `:64-93`.
