# Licensing and provenance

- Baseline commit: `3237c1496bb7566637d2bacf51c67d8c984d4e56` (fork of `anthropics/rattle`; the fork is called Guizo)
- Inventory date: 2026-12-20
- Scope: licences, notices and provenance of every part of the repository: the root `LICENSE` and `NOTICE`, the per-area licence and notice files, every folder named `third_party`, and the header pattern of source files.
- Status of this file: WORK IN PROGRESS (interim findings; the final tables and the TOML registry are still being written).
- This is an engineering inventory, not legal advice.

Classification labels: VERIFIED (read in this repository), DOCUMENTED UPSTREAM (stated by upstream documents, not independently checked), UNKNOWN (could not determine), ABSENT (searched for and not found).

## Interim findings (to be reorganised)

- VERIFIED: `LICENSE:1-201` is the Apache License 2.0 text; `rattle/LICENSE`, `antt/LICENSE`, `antt/mathlib/LICENSE` are byte-identical to it (same SHA-256). There is no `x86-model/LICENSE`.
- VERIFIED: `NOTICE:1-9` says "Rattle / Copyright 2026 Anthropic PBC" and points to `rattle/NOTICE`, `antt/NOTICE.md`, `antt/mathlib/NOTICE.md`, `x86-model/x86/NOTICE`, `x86-model/x86-user/NOTICE`, `x86-model/x86-run/NOTICE`.
- VERIFIED: `README.md:107-111` says the code is Apache-2.0 "except where a folder's NOTICE or license file says otherwise".
- VERIFIED: folders named `third_party` exist at: `rattle/third_party` (171 components), `rattle/library/third_party` (27), `rattle/library/core/src/third_party` (3), `rattle/library/std/src/third_party` (4), `rattle/compiler/backend/abi/layout/src/third_party` (1), `rattle/compiler/base/walk/src/third_party` (1), `rattle/compiler/lower/order/src/third_party` (1), `rattle/examples/zlib/blocks/src/third_party` (1), `antt/third_party` (31), `antt/mathlib/third_party` (22), `x86-model/third_party` (4).
- VERIFIED: third-party-derived files are stored under `third_party/PROJECT/<mirrored path>` and the build path holds a symlink into it (more than 1,000 symlinks, almost all pointing into a `third_party` folder), e.g. `rattle/library/alloc/src/alloc.rt -> ../../third_party/rust/alloc/src/alloc.rt`.
- VERIFIED: SPDX header counts (first 20 lines): 43,656 files `Apache-2.0`, 99 `Apache-2.0 WITH LLVM-exception`, 5 `MIT`, 1 `MIT OR Apache-2.0`, 1 `0BSD`. No GPL/LGPL/AGPL/MPL SPDX identifier in any file header.
- VERIFIED: no licence file in any `third_party` folder contains the GPL, LGPL, AGPL or MPL licence text. Non-Apache/MIT/BSD texts present: Unicode-3.0, PSF-2.0 (CPython), PostgreSQL, Zlib, BSL-1.0, 0BSD, Unlicense, CC-BY (Comprehensive Rust docs licence), Sun fdlibm notice, BSD-3-Clause-LBNL (QD), Cephes readme (no formal licence), public-domain dedication (SplitMix64).
- DOCUMENTED UPSTREAM: copyleft or restricted works are cited only as sources of ideas, facts, names or numbers (Linux GPL-2.0, VirtualBox GPL-3.0, illumos CDDL, glibc LGPL-2.1, GMP LGPL/GPL, Creusot LGPL-2.1, 1Lab AGPL-3.0, Gappa CeCILL/GPL, CoLoR CeCILL, HoTT book CC BY-SA 3.0); see `rattle/NOTICE:1531-1615`, `antt/NOTICE.md:58-75`, `antt/mathlib/NOTICE.md:41-62`, `x86-model/x86/NOTICE:16-18`, `x86-model/x86-user/NOTICE:1-4`.

## Remaining sections

(to be written: Summary, Inventory table, Details, Limitations, Relevance to Aegis, Open questions, Third-party registry)
