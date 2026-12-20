# AnTT: the type theory and proof assistant

- Baseline commit: `3237c1496bb7566637d2bacf51c67d8c984d4e56` (fork of anthropics/rattle, called Guizo)
- Inventory date: 2026-12-20
- Scope: everything under `antt/` (crates, kernels, docs, standard library, ports, third-party material, fixtures, tools, editors, benchmarks, the Mathlib translation folder).
- Method: read-only audit. Nothing was built, run or tested. Every fact carries one label:
  VERIFIED (the code, proof or test that shows it was read), DOCUMENTED UPSTREAM (stated by upstream docs, not independently checked),
  UNKNOWN (could not be determined), ABSENT (searched and not found; the search is stated).
- Status of this file: INCOMPLETE. Only the notes below are written; Summary, Inventory table, Details per topic, Limitations, Relevance to Aegis and Open questions are not yet in their final form.

## Notes gathered so far (to be restructured)

- VERIFIED: workspace members are `crates/*`, `kernels/*`, `tools/agda2antt`; edition 2024; third-party allowlist is `libc`, `mimalloc`, `serde_json`, `num-bigint` (`antt/Cargo.toml:13-45`).
- VERIFIED: toolchain pin `nightly-2026-08-15`, profile minimal, components clippy and rustfmt (`antt/rust-toolchain.toml:6-9`).
- VERIFIED: `antt/Cargo.lock` has 47 packages: 26 workspace members and 21 from the registry (autocfg, cc, find-msvc-tools, itoa, libc, libmimalloc-sys, memchr, mimalloc, num-bigint, num-integer, num-traits, proc-macro2, quote, serde, serde_core, serde_derive, serde_json, shlex, syn, unicode-ident, zmij).
- VERIFIED: release profile `lto = "fat"`, `codegen-units = 1`, `overflow-checks = true`; dev profile `opt-level = 1`, `debug = 0` (`antt/Cargo.toml:125-147`).
- VERIFIED: 20 crates under `antt/crates`, 2 kernel folders under `antt/kernels` (`judge`, `proved` with sub-crates `kernel`, `store`, `wide`).
- DOCUMENTED UPSTREAM: trusted base, two kernels, proof unpublished (`antt/README.md:67-87`, `antt/docs/overview.md:12`, `antt/docs/kernel/proved.md:1-32`).
- DOCUMENTED UPSTREAM: eight open ways to a false statement: E291, C116, C93, E280, E273, C104, C117, C125 (`antt/docs/soundness-record.md:16-25`).
- DOCUMENTED UPSTREAM: exit status 0 accepted, 1 refused, 2 wrong call, 3 limit or bug (`antt/docs/primer.md:287-292`).
- DOCUMENTED UPSTREAM: scratch project is `{"name": "scratch", "src": "."}` beside `Lib.antt`; `omega`, `grind`, `grind_qf` need `"native-extensions": ["nat"]` (`antt/docs/primer.md:118-121`).
- VERIFIED: project files of the shipped libraries (`antt/lib/antt-project.json:1`, `antt/lib/native/antt-project.json:1-5`, `antt/mathlib/antt-project.json:1-19`).
