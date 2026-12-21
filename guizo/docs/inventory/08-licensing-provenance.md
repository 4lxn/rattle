# Licensing and provenance

- Baseline commit: `3237c1496bb7566637d2bacf51c67d8c984d4e56` (fork of `anthropics/rattle`; the fork is called Guizo)
- Inventory date: 2026-12-20
- Scope: licences, notices and provenance of every part of the repository: the root `LICENSE` and `NOTICE`, the per-area licence and notice files, every folder named `third_party`, the header pattern of source files, statements on names and trademarks, and the works that upstream says it used only as sources of ideas or facts. Fork-owned folders are not part of the subject and are not cited.
- Method: reading only. No repository code was built or executed. Counts come from the list of files tracked at the baseline commit (59,151 files) and from plain text scans (the first 20 lines of each file for headers; files with licence-like names for licence texts). Absence searches were run over the file names and contents of the baseline tree. Symbolic links were followed by hand through their recorded targets.
- This is an engineering inventory, not legal advice.
- A per-component registry is out of scope here: a tool generates it. This file gives one row per `third_party` root and lists only the components that need attention.

Classification labels:

- VERIFIED: read in this repository (the file, script or listing that shows it).
- DOCUMENTED UPSTREAM: stated by upstream documents, not independently checked.
- UNKNOWN: could not be determined.
- ABSENT: searched for and not found (the search is stated).

## Summary

1. VERIFIED: the whole tree is offered under Apache-2.0. `LICENSE:1-201` is the Apache License 2.0, and `rattle/LICENSE`, `antt/LICENSE` and `antt/mathlib/LICENSE` are byte-identical copies. `x86-model/` has no licence file of its own. `README.md:107-111` says the code is Apache-2.0 "except where a folder's `NOTICE` or license file says otherwise".
2. VERIFIED: the root `NOTICE:1-9` is the Apache section 4(d) notice ("Rattle / Copyright 2026 Anthropic PBC") and delegates to six more notice files. Four further `NOTICE` files exist that the root one does not name directly: the optimizing backend's and three upstream notices kept under `third_party`, those of redtt, iris-lean and grh-lean. Item 4 of the engineering note gives their paths.
3. VERIFIED: there are exactly eleven folders named `third_party`, holding 12,993 tracked files. An earlier draft of this file gave 171 components for `rattle/third_party`; the correct count is 160. The other ten counts (27, 3, 4, 1, 1, 1, 1, 31, 22, 4) are confirmed.
4. VERIFIED: every component folder under every `third_party` root contains at least one licence-like file. 161 of the 255 component folders hold only top-level licence, copyright or author files (no ported file): they exist to carry the licence of a project that is followed or cited.
5. VERIFIED: no file in the tree contains the text of the GPL, LGPL, AGPL, MPL, CDDL or EPL. The only hit of a case-insensitive search for those licence titles is one governing-law sentence inside the CNRI part of `rattle/third_party/cpython/LICENSE:225`.
6. VERIFIED: non-Apache/MIT/BSD licence texts present are Zlib, BSL-1.0, 0BSD, Unlicense, Unicode-3.0, PSF-2.0, PostgreSQL, CC-BY-4.0, NCSA (legacy LLVM), the Sun fdlibm notice, the LBNL modified BSD of QD, the Haskell Report licence, the LLVM and Swift exceptions, and one readme with no formal licence (Cephes).
7. VERIFIED: source files of the project carry a two-line header, `Copyright 2026 Anthropic PBC` and `SPDX-License-Identifier: Apache-2.0` (43,658 files carry that SPDX line). Ported files keep the upstream header where one exists and add `Modified by Anthropic, <date>` (9,694 files under `third_party` roots).
8. ABSENT: there is no trademark policy, no statement on the use of the names "Rattle" or "AnTT", no contributor agreement and no `license` field in any Cargo manifest. Outside the third-party texts, the only trademark language is that of the Apache licence: section 6 on names (`LICENSE:138`) and the trademark notices that section 4(c) keeps (`LICENSE:101`), both repeated in `rattle/bootstrap/LICENSE-LIBUNWIND:105` and `rattle/bootstrap/LICENSE-LIBUNWIND:142-143`. Some third-party texts have clauses of their own, listed in section (e).
9. DOCUMENTED UPSTREAM: copyleft or restricted works (Linux, KVM, Xen, VirtualBox, illumos, glibc, GMP, Creusot, 1Lab, Gappa, CoLoR, the HoTT book) are named only as sources of ideas, facts, names or numbers. Upstream also says that its lists are not known to be complete (`rattle/NOTICE:1620-1621`, `rattle/NOTICE:374-376`, `antt/mathlib/NOTICE.md:62`).
10. VERIFIED: a distributed compiler executable needs more notices than the source tree holds. `rattle/bootstrap/notices.sh` gathers them at build time, needs a network, and covers only the compiler executable and the checked archive. No equivalent was found for programs compiled by Rattle.

## Inventory table

| Capability | Status (exists / partial / missing) | Classification | Evidence | Notes |
|---|---|---|---|---|
| Project licence text | exists | VERIFIED | `LICENSE:1-201`; identical copies at `rattle/LICENSE`, `antt/LICENSE`, `antt/mathlib/LICENSE` | Same SHA-256 for all four. No `x86-model/LICENSE`. |
| Licence statement in the README | exists | VERIFIED | `README.md:107-111` | Apache-2.0 "except where a folder's `NOTICE` or license file says otherwise". |
| Root attribution notice | exists | VERIFIED | `NOTICE:1-9` | Names `rattle/NOTICE`, `antt/NOTICE.md`, `antt/mathlib/NOTICE.md` and the three x86 notices. |
| Rattle notice | exists | VERIFIED | `rattle/NOTICE:1-1725` | Sections: ported or copied (8-75), followed (77-390), compared side by side (392-1529), designs and ideas (1531-1615), recalled (1618-1631), linked into the compiler (1634-1647), own earlier work (1650-1674), also read or run (1677-1698), one MIT text (1701-1725). |
| AnTT notice | exists | VERIFIED | `antt/NOTICE.md:1-133` | Tables of upstreams, of files that follow upstream code, of other works, and a SHA-256 table for each licence file (84-126). |
| Mathlib translation notice | exists | VERIFIED | `antt/mathlib/NOTICE.md:1-81` | Upstream versions, what Mathlib's own files credit (41-62), provenance of licence files (64-81). |
| x86 model notices | exists | VERIFIED | `x86-model/x86/NOTICE:1-20`, `x86-model/x86-user/NOTICE:1-7`, `x86-model/x86-run/NOTICE:1-3` | Intel XED, Lean 4, Cephes, Linux facts, SplitMix64. |
| Nested notice for the optimizing backend | exists | VERIFIED | `rattle/compiler/backend/codegen/optimizing/NOTICE:1-11` | Says the folder is a modified copy of an unreleased earlier compiler; not named by the root `NOTICE`. |
| Folders named `third_party` | exists | VERIFIED | git index listing; see table (a) | 11 roots, 255 component folders, 12,993 files. |
| Licence text for every third-party component | exists | VERIFIED | per-root scan; see table (a) | No component folder lacks a licence-like file. `x86-model/third_party/cephes` has only a `readme`. |
| SPDX headers on project files | exists | VERIFIED | e.g. `rattle/compiler/driver/src/back.rt:1-2`, `antt/crates/antt-terms/src/level.rs:1-2`, `x86-model/x86/lean/X86/Arith/Convert.lean:1-2` | 43,658 files with `Apache-2.0`. Test expectations, JSON and Markdown have none. |
| Modification marker on ported files | exists | VERIFIED | e.g. `rattle/library/third_party/rust/alloc/src/alloc.rt:1`, `x86-model/third_party/xed/x86/antt/X86/Decode/Map/Map0F.antt:20` | `Modified by Anthropic, <date>`: 517 files (rattle roots), 9,079 (antt roots), 98 (x86-model root). |
| Provenance of licence files (hashes, sources) | partial | VERIFIED | `antt/NOTICE.md:80-133`, `antt/mathlib/NOTICE.md:64-81` | Present for AnTT and the Mathlib translation. `rattle/NOTICE` gives versions and commits but no hashes. |
| Notices for a distributed compiler binary | partial | VERIFIED | `rattle/bootstrap/notices.sh:5-6`, `rattle/bootstrap/notices.md:1-20`, `rattle/bootstrap/LICENSE-MUSL`, `rattle/bootstrap/LICENSE-LIBUNWIND` | Generated at build time; the crate table in `notices.md` is empty in the repository and is filled by the script, which needs a network. |
| Notices for programs compiled by Rattle | missing | ABSENT | searched tracked file names for `notice` (case-insensitive) | Only `rattle/bootstrap/notices.sh` and `notices.md` gather notices, and they cover the compiler executable. |
| Machine-readable licence registry (REUSE, cargo-deny, cargo-about) | missing | ABSENT | searched file names for `REUSE.toml`, `.reuse/`, `LICENSES/`, `deny.toml`, `about.toml` | None outside `third_party`. |
| `license` field in Cargo manifests | missing | ABSENT | searched every `*.toml` for a line starting with `license` or `license-file` | 0 matches. The two skill files state `license: Apache-2.0` (`skills/antt/SKILL.md:4`, `skills/rattle/SKILL.md:4`). |
| Trademark or name-use policy | missing | ABSENT | searched all files outside `third_party` for "trademark" and "service mark"; searched file names for `TRADEMARK` | Only hits: the four Apache texts and `rattle/bootstrap/LICENSE-LIBUNWIND`. |
| Contribution terms (CLA, DCO, CONTRIBUTING) | missing | ABSENT | searched baseline file names for `CONTRIBUTING`, `CLA`, `DCO`, `CODEOWNERS`, `CODE_OF_CONDUCT`, `SECURITY` | `README.md:3` and `antt/README.md:3` say "Not maintained and not accepting contributions". |
| Copyleft licence text anywhere in the tree | missing | ABSENT | case-insensitive search of the whole tree for the titles of the GPL, LGPL, AGPL, MPL, CDDL and EPL | One hit, a sentence in `rattle/third_party/cpython/LICENSE:225`, which is not a licence grant. |
| List of works used only for ideas or facts | exists | DOCUMENTED UPSTREAM | `rattle/NOTICE:1531-1631`, `rattle/NOTICE:1677-1698`, `antt/NOTICE.md:54-78`, `antt/mathlib/NOTICE.md:41-62`, `x86-model/x86/NOTICE:16-18`, `x86-model/x86-user/NOTICE:1-4` | Upstream says these lists are not complete. |

## Details per topic

### Top-level licence and notice files

- VERIFIED: `LICENSE` is the unmodified Apache License 2.0 including the appendix (`LICENSE:178`). Section 4 (redistribution) is at `LICENSE:89-128` with clauses (a) to (d) at lines 94, 97, 100 and 106. Section 6 (trademarks) is at `LICENSE:138`.
- VERIFIED: `NOTICE:1-4` reads "Rattle / Copyright 2026 Anthropic PBC / This product includes software developed at Anthropic PBC." `NOTICE:6-9` points to the six per-area notices and says that ported code "lies in the folders named third_party, with its licenses".
- VERIFIED: `rattle/NOTICE:10` says of the ported files: "These files stay under their projects' licenses, and each says that we modified it."
- VERIFIED: `antt/NOTICE.md:5` and `antt/mathlib/NOTICE.md:4` say that each licence file under `third_party/` "is kept as we received it: do not edit it".
- VERIFIED: `rattle/NOTICE:5` says: "The earlier Rattle" is a toolchain of ours that isn't released. Large parts of the tree are said to come from it (`rattle/NOTICE:1650-1674`, `rattle/compiler/backend/codegen/optimizing/NOTICE:1-5`). Its history cannot be inspected from this repository.
- VERIFIED: the baseline is a single commit with no parent ("Initial release"), so git history gives no per-file provenance.

### (a) The eleven `third_party` roots

Counts are of tracked files. "Component" means an immediate subfolder of the root. Licences are those whose text is present in the root, identified by text signature.

| Path | Components (files) | Licences that appear | Layout | Where the licence texts are |
|---|---|---|---|---|
| `rattle/third_party` | 160 (622) | Apache-2.0, MIT, Apache-2.0 WITH LLVM-exception, BSD-2-Clause, BSD-3-Clause, Zlib, BSL-1.0, 0BSD, Unlicense, PSF-2.0, PostgreSQL, CC-BY-4.0, NCSA, Sun fdlibm notice, LBNL modified BSD, Swift runtime exception | `PROJECT/` folder per upstream. 40 folders also hold ported files at a mirrored path (largest: `rust` 88, `lean-zip` 85, `llvm` 60, `cranelift` 15); 120 folders hold licence files only. Ported files are built through symbolic links at the build path. | Top of each `PROJECT/` folder (`LICENSE`, `LICENSE-MIT`, `LICENSE-APACHE`, `COPYING`, `COPYRIGHT` and similar). |
| `rattle/library/third_party` | 27 (298) | Apache-2.0, MIT, Apache-2.0 WITH LLVM-exception, BSD-3-Clause, BSL-1.0, Zlib, PostgreSQL, NCSA, Sun fdlibm notice | Same scheme for the standard library. 20 folders hold ported files (largest: `rust` 171, `llvm-libc` 23, `core-math` 12, `hashbrown` 8); 7 hold licence files only. Linked from `rattle/library/<crate>/...`, e.g. `rattle/library/alloc/src/alloc.rt` is a link to `../../third_party/rust/alloc/src/alloc.rt`. | Top of each `PROJECT/` folder. |
| `rattle/library/core/src/third_party` | 3 (15) | MIT and Apache-2.0 (Rust), Unlicense and MIT (memchr), Unicode-3.0 | Crate-local: a module file `NAME.rt` with the project header, plus `NAME/` holding the adapted files and the licence files (`bisection`, `memchr`, `unicode`). No links: compiled in place. | Inside each `NAME/` folder, e.g. `rattle/library/core/src/third_party/unicode/LICENSE`. |
| `rattle/library/std/src/third_party` | 4 (17) | MIT and Apache-2.0 (Rust, equivalent), Apache-2.0 WITH LLVM-exception with the NCSA legacy text (LLVM libc) | Crate-local, same scheme (`digits`, `equivalent`, `llvm_libc`, `parker`). | Inside each `NAME/` folder. |
| `rattle/compiler/backend/abi/layout/src/third_party` | 1 (7) | MIT and Apache-2.0 (rustc), with Rust's `COPYRIGHT` | Crate-local (`enum_layout`). | `enum_layout/LICENSE-MIT`, `LICENSE-APACHE`, `COPYRIGHT`. |
| `rattle/compiler/base/walk/src/third_party` | 1 (5) | MIT and Apache-2.0 (rustc) | Crate-local (`delayed_set`). | `delayed_set/`. |
| `rattle/compiler/lower/order/src/third_party` | 1 (5) | MIT and Apache-2.0 (rustc) | Crate-local (`field_order`). | `field_order/`. |
| `rattle/examples/zlib/blocks/src/third_party` | 1 (3) | Apache-2.0 (zopfli) | Crate-local (`zopfli`). | `zopfli/COPYING`. |
| `antt/third_party` | 31 (701) | Apache-2.0, MIT, BSD-3-Clause, BSD-2-Clause, Apache-2.0 WITH LLVM-exception, 0BSD, Unicode-3.0 | `PROJECT/<mirrored path>` with links from the build path, e.g. `antt/crates/antt-terms/src/interval.rs` is a link to `../../../third_party/cctt/crates/antt-terms/src/interval.rs`. 18 folders hold ported files (largest: `cubical` 440, `lean4` 56, `iris-lean` 44, `agda` 43, `mathlib` 30); 13 hold licence files only. Some project-owned files lie among them (`antt/NOTICE.md:4`). | Top of each `PROJECT/` folder; hashes and sources in `antt/NOTICE.md:84-126`. |
| `antt/mathlib/third_party` | 22 (11,218) | Apache-2.0, MIT, BSD-3-Clause, BSD-2-Clause, Haskell Report licence | Two folders hold content: `mathlib` (11,185 nested files; `antt/mathlib/src` is a link to `third_party/mathlib/src`) and `lean4` (kernel ports and overrides). 20 folders hold licence files only. | Top of each `PROJECT/` folder; copies of `LICENSE` also in `mathlib/src/Core`, `src/Algebra/Arithmetic`, `src/Batteries`, `src/Aesop` (`antt/mathlib/NOTICE.md:22`). |
| `x86-model/third_party` | 4 (102) | Apache-2.0 (Intel XED, Lean 4), public-domain dedication with a 0BSD-style grant (SplitMix64), informal readme terms (Cephes) | `PROJECT/<mirrored path>` with links, e.g. `x86-model/x86/antt/X86/Init.antt` is a link to `../../../third_party/lean4/x86/antt/X86/Init.antt`. `xed` 86 files, `lean4` 11, `splitmix64` 1, `cephes` none. | `xed/LICENSE`, `lean4/LICENSE`, `splitmix64/LICENSE`, `cephes/readme`. |

- VERIFIED: the tree has 1,281 symbolic links; 1,237 point into a `third_party` folder. The rest are internal mounts (for example `rattle/antt/lib` to `../../antt/lib`).
- VERIFIED: the sum of component folders is 255 (160 + 27 + 3 + 4 + 1 + 1 + 1 + 1 + 31 + 22 + 4). The same upstream can appear in more than one root (for example `rust`, `lean4`, `mathlib`, `rustc-hash`, `iris`).

### (b) Distinct licences found

Totals are for the 430 regular files with licence-like names under the `third_party` roots (`LICENSE*`, `LICENCE`, `COPYING*`, `COPYRIGHT*`, `NOTICE*`, `UNLICENSE`, `AUTHORS`, `readme`), classified by characteristic text. One more such name is a symbolic link (`antt/third_party/cubical/src/Agda/LICENSE`, to `../../../agda/LICENSE`). A file can hold more than one licence. "Folders" means component folders.

| Licence | Total established | Example paths |
|---|---|---|
| Apache-2.0 (full terms) | 166 files in 159 folders, plus the 4 project copies | `rattle/third_party/fast-float2/LICENSE-APACHE`, `x86-model/third_party/xed/LICENSE`, `antt/mathlib/third_party/aesop/LICENSE` |
| MIT | 171 files in 169 folders; also `rattle/bootstrap/LICENSE-MUSL` and the text at `rattle/NOTICE:1701-1725` | `rattle/third_party/zig/LICENSE`, `rattle/third_party/fst/LICENSE-MIT`, `antt/mathlib/third_party/degski/LICENSE` |
| BSD-3-Clause | 31 files in 30 folders | `rattle/third_party/go/LICENSE`, `rattle/third_party/zstd/LICENSE`, `antt/third_party/stdpp/LICENSE`, `antt/mathlib/third_party/afp/LICENSE` |
| BSD-2-Clause | 8 files in 8 folders | `rattle/third_party/xxhash/LICENSE`, `rattle/third_party/jemalloc/COPYING`, `antt/third_party/vst/LICENSE`, `antt/mathlib/third_party/hol-light/LICENSE` |
| Apache-2.0 WITH LLVM-exception | 13 files in 13 folders; also `rattle/bootstrap/LICENSE-LIBUNWIND` | `rattle/third_party/llvm/LICENSE.TXT`, `rattle/third_party/cranelift/LICENSE`, `antt/third_party/kado/LICENSE` |
| Zlib | 11 files in 11 folders | `rattle/third_party/zlib/LICENSE`, `rattle/third_party/foldhash/LICENSE`, `rattle/library/third_party/wide/LICENSE-ZLIB.txt` |
| BSL-1.0 | 7 files in 7 folders | `rattle/third_party/boost/LICENSE_1_0.txt`, `rattle/library/third_party/sleef/LICENSE.txt`, `rattle/third_party/ryu/LICENSE-BOOST` |
| 0BSD | 4 files in 4 folders | `rattle/third_party/adler2/LICENSE-0BSD`, `rattle/third_party/smoltcp/LICENSE-0BSD.txt`, `antt/third_party/xz/LICENSE-0BSD` |
| NCSA (legacy LLVM licence, inside LLVM's file) | 4 files in 4 folders; also `rattle/bootstrap/LICENSE-LIBUNWIND` | `rattle/third_party/llvm/LICENSE.TXT:237-249`, `rattle/library/std/src/third_party/llvm_libc/LICENSE.TXT` |
| Sun fdlibm notice | 5 files in 4 folders | `rattle/third_party/fdlibm/LICENSE`, `rattle/third_party/fdlibm/LICENSE-2004`, `rattle/library/third_party/libm/LICENSE.txt` |
| Unlicense | 2 files | `rattle/library/core/src/third_party/memchr/UNLICENSE`, `rattle/third_party/fst/UNLICENSE` |
| Unicode-3.0 | 2 files | `rattle/library/core/src/third_party/unicode/LICENSE`, `antt/third_party/unicode/LICENSE-UNICODE` |
| PostgreSQL License | 2 files | `rattle/third_party/postgresql/COPYRIGHT`, `rattle/library/third_party/postgresql/COPYRIGHT` |
| Haskell Report licence (inside Haskell files) | 2 files | `antt/mathlib/third_party/haskell-base/LICENSE:54-70`, `antt/mathlib/third_party/haskell-random/LICENSE` |
| LBNL modified BSD (QD) | 2 files in 1 folder | `rattle/third_party/qd/LICENSE`, `rattle/third_party/qd/COPYING` |
| PSF-2.0 with the BeOpen and CNRI agreements | 1 file | `rattle/third_party/cpython/LICENSE` |
| CC-BY-4.0 | 1 file | `rattle/third_party/comprehensive-rust/LICENSE-CC-BY` |
| Swift runtime library exception | 1 file | `rattle/third_party/swift/LICENSE.txt` (last section) |
| Public-domain dedication | 1 file (besides the two Unlicense files) | `x86-model/third_party/splitmix64/LICENSE:1-8`; repeated as the header of `x86-model/third_party/splitmix64/x86-run/X86Run/Fast/SplitMix64.lean` |
| Informal terms, no formal licence | 1 file | `x86-model/third_party/cephes/readme:1-6` |

- VERIFIED: 21 of the 430 files match no licence signature. They are gathered copyright lists (`COPYRIGHT` in `core-math`, `batteries`, `lean4`, `mathlib`, `iris-lean`), `AUTHORS` files, two-line upstream notices (`antt/third_party/redtt/NOTICE`, `antt/third_party/iris-lean/NOTICE`), pointer files (`rattle/third_party/iris/LICENSE`, `rattle/third_party/refinedrust/LICENSE`, `rattle/third_party/fastdivide/LICENSE.txt`, `rattle/third_party/fst/COPYING`, `rattle/library/core/src/third_party/memchr/COPYING`) and the Cephes readme.
- VERIFIED: 20 more files only point to Apache-2.0 without its full text (for example the Rust `COPYRIGHT` files and `rattle/third_party/siphasher/COPYING`).
- VERIFIED: SPDX identifiers in file headers (first 20 lines, whole tree): `Apache-2.0` 43,658 files; `Apache-2.0 WITH LLVM-exception` 102 files; `MIT` 10 files; `MIT OR Apache-2.0` 1 file (`rattle/library/third_party/libm/core/src/num/remainder.rt:1`); `0BSD` 1 file (`antt/third_party/xz/crates/antt-bytes/src/hash.rs:1`). A file can carry two identifiers (`rattle/library/third_party/arm-optimized-routines/core/specs/Numbers/Elementary/Models/Exp.antt:4,10`). No GPL, LGPL, AGPL or MPL identifier appears in any header.

### (c) Components outside the common permissive set, or with unclear or missing terms

The common set is Apache-2.0, MIT, BSD, ISC, Zlib, Unicode and public-domain dedications. Everything below is VERIFIED as to what the file says; the use made of each work is DOCUMENTED UPSTREAM.

| Path | What the file says | Use stated upstream |
|---|---|---|
| `x86-model/third_party/cephes/readme` | No formal licence. "it is copyrighted by the author. What you see here may be used freely but it comes with no support or guarantee." It also calls Cephes "a commercial product" (`readme:1-6`). | "Some formula shapes in X86/Chip/AmdFunctions follow the Cephes Mathematical Library"; constants were fitted to chips (`x86-model/x86/NOTICE:12-14`). No ported file lies in the folder. |
| `rattle/third_party/qd/LICENSE`, `rattle/third_party/qd/COPYING` | `LICENSE` is in Debian copyright format, labelled `BSD-4-Clause`, but its text has three BSD conditions plus a clause granting a licence on enhancements that are made public (`LICENSE:8-48`). `COPYING:10-14` refers to a file `BSD-LBNL-License.doc` that is not in the repository and says: "If you wish to use the software for commercial purposes please contact the Technology Transfer Department". | "A modified BSD license, whose text in third_party/qd is from Ubuntu's package"; follows in `library/core/src/num/elementary/double.rt` (`rattle/NOTICE:1352-1356`). Licence-only folder. |
| `rattle/third_party/cpython/LICENSE` | PSF-2.0 with the older BeOpen and CNRI agreements. Asks for "a brief summary of the changes" in derivative works (`LICENSE:92`, `LICENSE:200`). Mentions the GPL only in a governing-law sentence (`LICENSE:225`) and withholds trademark use (`LICENSE:230-232`). | Follows in `library/core/src/num/unsigned/roots.rt` (`rattle/NOTICE:779-781`); the dict's probing as an idea (`rattle/NOTICE:1541`). Licence-only folder. |
| `rattle/third_party/postgresql/COPYRIGHT`, `rattle/library/third_party/postgresql/COPYRIGHT` | PostgreSQL License: permission granted "provided that the above copyright notice and this paragraph and the following two paragraphs appear in all copies" (`COPYRIGHT:8-11`). | "Close: library/core/src/str/utf8/automaton.rt" (`rattle/NOTICE:1343-1346`). The library root holds one ported file. |
| `rattle/third_party/boost/LICENSE_1_0.txt`, `rattle/library/third_party/boost/LICENSE_1_0.txt`, `rattle/third_party/sleef/LICENSE.txt`, `rattle/library/third_party/sleef/LICENSE.txt`, `rattle/third_party/fast_float/LICENSE-BOOST`, `rattle/third_party/ryu/LICENSE-BOOST`, `rattle/third_party/libdivide/LICENSE.txt` | Boost Software License 1.0 (alone, or as one choice among several). | Hash-table ideas from Boost's `unordered_flat_map` (`rattle/NOTICE:1539-1540`); libdivide "Zlib or BSL-1.0" (`rattle/NOTICE:176-180`). |
| `rattle/third_party/comprehensive-rust/LICENSE-CC-BY` | Creative Commons Attribution 4.0 International, beside an Apache-2.0 `LICENSE`. | The entry is stated as Apache-2.0; two test files are "Close" (`rattle/NOTICE:754-757`). |
| `rattle/third_party/fdlibm/LICENSE`, `rattle/third_party/fdlibm/LICENSE-2004` | Sun notice: "Permission to use, copy, modify, and distribute this software is freely granted, provided that this notice is preserved." The files are source comment headers from FreeBSD's msun, not licence documents. | Three steps of `logf` as musl 1.1.22 has it (`rattle/NOTICE:1587-1589`). |
| `rattle/third_party/llvm/LICENSE.TXT`, `rattle/third_party/llvm-libc/LICENSE.TXT`, `rattle/library/third_party/llvm-libc/LICENSE.TXT`, `rattle/library/std/src/third_party/llvm_libc/LICENSE.TXT` | Apache-2.0 with LLVM exceptions, followed by the legacy University of Illinois/NCSA licence (`LICENSE.TXT:237-249`). | Ported and followed code (`rattle/NOTICE:71-74`, `rattle/NOTICE:151-168`). |
| `rattle/third_party/swift/LICENSE.txt` | Apache-2.0 with the Swift Runtime Library Exception. | Generics design (`rattle/NOTICE:1565-1566`). |
| `antt/mathlib/third_party/haskell-base/LICENSE`, `antt/mathlib/third_party/haskell-random/LICENSE` | GHC's BSD-style licence plus the Haskell 98 Report licence, which requires the whole Report notice to be kept on copies (`haskell-base/LICENSE:54-63`). | Credited by Mathlib's own files (`antt/mathlib/NOTICE.md:49-50`). Licence-only folders. |
| `rattle/third_party/refinedrust/LICENSE` | "We re-use code from a number of projects with different licenses: MIT, BSD 3-clause, and MPL 2.0." It points to `LICENSE-frontend` and `LICENSE-rocq`. Only `LICENSE-rocq` is present. | Upstream follows RefinedRust's `theories/` (`rattle/NOTICE:252-258`, `rattle/NOTICE:1362-1368`). `LICENSE-frontend` is ABSENT (searched file names). |
| `rattle/third_party/iris/LICENSE`, `antt/third_party/iris/LICENSE` | Code under BSD (`LICENSE-CODE`, present); documentation under CC-BY 4.0 (`LICENSE-DOCS`, not present). | Design of the program logic (`rattle/NOTICE:252-260`); four files of the separation logic port (`antt/NOTICE.md:15`). `LICENSE-DOCS` is ABSENT (searched file names). |
| `antt/third_party/vst/LICENSE` | BSD-2-Clause for the distributed parts; says that the `compcert` subfolders of the VST repository are under CompCert's dual licence, which includes a proprietary one (`LICENSE:12-22`). | "BSD-2-Clause, for the folder that we follow"; tree shares (`antt/NOTICE.md:68`). Licence-only folder. |
| `antt/third_party/pytudes/LICENSE` | MIT text with no copyright holder. | "MIT, by its README" (`antt/NOTICE.md:50`); "we lack the file of pytudes, and the header is from a stored page" (`antt/NOTICE.md:117`). |
| `antt/mathlib/third_party/degski/LICENSE` | MIT header as source comments, "Copyright (c) 2018 degski". | One multiplier; the file is "that file's head as the page showed it" (`antt/mathlib/NOTICE.md:18`). |
| `antt/mathlib/third_party/grh-lean/NOTICE` | Apache-2.0 notice, "Copyright 2026 Anthropic, PBC", ending "See ATTRIBUTION.md" (`NOTICE:1-18`). | Translated on the user's machine (`antt/mathlib/NOTICE.md:14`). `ATTRIBUTION.md` is ABSENT from the repository (searched file names). |
| `rattle/third_party/regalloc2/LICENSE` | Apache-2.0 with LLVM exceptions. | Upstream adds: "Its src/ion says that it was first derived from code under MPL-2.0, and later relicensed" (`rattle/NOTICE:1370-1372`). |

Works named with a licence whose text or provenance is missing or unclear in the repository (all DOCUMENTED UPSTREAM). A file-name search for each name found no licence file, except for the two entries that say where their text is:

- hg_sdf: "MIT or CC-BY-NC-4.0; used under MIT" (`rattle/NOTICE:215-218`).
- The Little Book of Rust Macros: "CC BY-SA 4.0 and MIT; used under MIT" (`rattle/NOTICE:380-381`).
- Inigo Quilez's snippets: the MIT text is carried inside the notice itself (`rattle/NOTICE:386-389`, `rattle/NOTICE:1701-1725`).
- fxhash 0.2.1: "Its crate has no license file" (`rattle/NOTICE:900-901`). la-arena: "no license file of its own" (`rattle/NOTICE:1022-1024`).
- Tony Finch's article of 2022 "states no license", and BIND 9; "We haven't compared them" (`rattle/NOTICE:1542-1543`).
- Metamath's set.mm (CC0) and three Apache-2.0 Lean projects: file "none" (`antt/mathlib/NOTICE.md:55-56`).
- Licence "not found" for the Liquid Tensor Experiment, the Sphere Eversion project, Flypitch, b-mehta/topos, lean-scheme, kbb, ModelTheoryInLean8 and the Coq code of Clément and Martin (`antt/mathlib/NOTICE.md:57-58`, `antt/mathlib/NOTICE.md:60`). These credits come from comments in Mathlib's own files.
- CoLoR (CeCILL), "inspired by" (`antt/mathlib/NOTICE.md:59`).
- A Rocq artifact that is a fork of Iris: BSD-3-Clause "by those who used it; its file was not at hand" (`antt/NOTICE.md:67`). Escardó's notes: "other terms were not at hand" (`antt/NOTICE.md:74`).
- lean4lean: its licence file is `antt/mathlib/third_party/lean4lean/LICENSE`, that of "a copy for Lean v4.29.0, whose commit isn't recorded" (`antt/mathlib/NOTICE.md:13`).

### (d) Header pattern of source files, by top-level area

| Area | Regular files | With an SPDX line in the first 20 lines | Pattern | Evidence |
|---|---|---|---|---|
| repository root | 5 | 0 | Markdown, `LICENSE`, `NOTICE`: no header. | file listing |
| `rattle/` outside `third_party` | 32,210 | 30,162 | `// Copyright 2026 Anthropic PBC` then `// SPDX-License-Identifier: Apache-2.0` (`--` in `.antt`, `#` in scripts and build files). | `rattle/compiler/driver/src/back.rt:1-2`, `rattle/logic/sep/src/Adequate.antt:1-2`, `rattle/bootstrap/notices.sh:2-3` |
| `antt/` outside `third_party` | 11,474 | 9,565 | Same two lines. | `antt/crates/antt-terms/src/level.rs:1-2` |
| `x86-model/` outside `third_party` | 1,184 | 1,112 | Same two lines. | `x86-model/x86/lean/X86/Arith/Convert.lean:1-2` |
| `skills/` | 5 | 0 | Markdown; the two `SKILL.md` files declare `license: Apache-2.0` in their front matter. | `skills/antt/SKILL.md:4`, `skills/rattle/SKILL.md:4` |
| `third_party` roots under `rattle/` | 972 | 192 | Upstream header where one exists, then `// Modified by Anthropic, <date>` (517 files). Project-owned files among them carry the project header (79 files have the `Copyright 2026 Anthropic PBC` line; 87 have an `Apache-2.0` SPDX line). | see below |
| `third_party` roots under `antt/` | 11,918 | 2,733 | Lean-style upstream header, then `-- Modified by Anthropic, <date>` (9,079 files). Project-owned files carry the project header (2,732 files). | see below |
| `x86-model/third_party` | 102 | 0 | Intel, Lean or public-domain header, then `-- Modified by Anthropic, <date>` (98 files). | see below |

Files without a header outside `third_party` are mostly test expectations (`.stdout` 754 and `.stderr` 445 in `rattle/`), JSON (992 in `antt/`), Markdown, text fixtures, and 124 `.rt` or `.antt` test inputs in `rattle/` (for example `rattle/compiler/backend/codegen/tests/theorem/lemmas/Seven.antt`).

Variants of the ported-file header, all VERIFIED:

- Only the modification line, where the original has no header: `rattle/library/third_party/rust/alloc/src/alloc.rt:1`, `rattle/library/core/src/third_party/memchr/two_way.rt:1`. `rattle/NOTICE:22-23` says that the originals of memchr, lean-zip, adler2, equivalent, Rust's standard library and rustc have no header.
- Upstream SPDX line plus the modification line: `rattle/library/third_party/libm/core/src/num/remainder.rt:1-2`.
- LLVM banner plus the modification line: `rattle/library/std/src/third_party/llvm_libc/error_texts.rt:1-8`.
- Lean style ("Copyright (c) ... All rights reserved. Released under Apache 2.0 license as described in the file LICENSE. Authors: ...") plus the modification line: `antt/mathlib/third_party/mathlib/src/Algebra/Algebra/Subalgebra/Lattice.antt:1-4`, `x86-model/third_party/lean4/x86/antt/X86/Init.antt:1-5`.
- Several stacked upstream headers on one file: `antt/mathlib/third_party/lean4/kernel/port/kernel.rs:1-16`.
- Intel's Apache header with seven copyright years, plus the modification line: `x86-model/third_party/xed/x86/antt/X86/Decode/Map/Map0F.antt:1-20`.
- Full public-domain and permission text as the header: `x86-model/third_party/splitmix64/x86-run/X86Run/Fast/SplitMix64.lean:1-14`.
- A crate-local module list with the project header in front of ported files: `rattle/compiler/backend/abi/layout/src/third_party/enum_layout.rt:1-2` beside `enum_layout/arrange.rt:1`.

The modification dates seen are 2026-12-13, 2026-12-14 and 2026-12-15. The marker states that a change was made, not what was changed.

### (e) Trademarks and the use of names

- ABSENT: no trademark policy and no rule on the use of the names "Rattle", "AnTT" or "Anthropic". Searched every tracked file outside `third_party` folders for "trademark" and "service mark" (case-insensitive) and file names for `TRADEMARK`. The only hits are the four copies of the Apache licence and `rattle/bootstrap/LICENSE-LIBUNWIND`.
- VERIFIED: the governing text is therefore section 6 of the licence: "This License does not grant permission to use the trade names, trademarks, service marks, or product names of the Licensor, except as required for reasonable and customary use in describing the origin of the Work and reproducing the content of the NOTICE file" (`LICENSE:138`).
- VERIFIED: the product name in the attribution notice is "Rattle" (`NOTICE:1-2`). `README.md:3` and `antt/README.md:3` describe the release as "Research preview. Not maintained and not accepting contributions."
- VERIFIED: third-party texts carry their own name clauses: BSD-3-Clause non-endorsement clauses (for example `rattle/third_party/go/LICENSE:13`), the CNRI trademark sentence in `rattle/third_party/cpython/LICENSE:230-232`, and the Zlib rule against misrepresenting origin (`rattle/third_party/zlib/LICENSE:13-18`).

### (f) Works used only as sources of ideas or facts

All DOCUMENTED UPSTREAM. The statements are at these paths:

- `rattle/NOTICE:1531-1615`, "Designs, ideas and standards". Opening line: "We take these designs and ideas from others. Where a project's license is given, it is for reference." Includes Creusot (LGPL-2.1, line 1554), Gappa (CeCILL-2.1 or GPL, line 1589), glibc (LGPL-2.1, lines 1601-1607), Carbon, Swift, GHC, Go, rayon, crossbeam, TCMalloc, jemalloc, snmalloc, Abseil, Folly, Boost, CPython, PostgreSQL, Embree, and standards (x86-64, ELF, System V ABI, Linux system calls, IEEE 754, FIPS 180-4, RFCs 1035, 1950, 1951).
- `rattle/NOTICE:1618-1631`, "Recalled, and not compared": likenesses that models recalled and nobody compared with the originals (mio-signals, the Chess Programming Wiki, Linux's `SetOnce` name, Knuth, a book by Bos, three Rust issues).
- `rattle/NOTICE:1677-1698`, "Also read or run": papers and documentation; sources read for a benchmark (miniz_oxide, zlib-rs, zlib-ng, ISA-L); runtimes studied (Embassy, Hermit, Tock, Theseus, Redox, Atmosphere, Demikernel, ixy.rs); tools run to check output, including GNU objdump, readelf and strip.
- `rattle/RELATED_WORK.md:1-318`: papers and the idea taken from each (`rattle/RELATED_WORK.md:3`).
- `README.md:92-105`: acknowledgments by theme.
- `antt/NOTICE.md:54-78`, "Other works": the HoTT book (CC BY-SA 3.0), GMP 6.3.0 (LGPL-3.0-or-later or GPL-2.0-or-later), the 1Lab (AGPL-3.0), cubicaltt, yacctt, RedPRL, Agda's standard library, VST, Aesop, Isabelle's simplifier, rustc-hash, Escardó's notes, Intel's SHA paper. `antt/docs/sources.md` lists the papers read.
- `antt/mathlib/NOTICE.md:41-62`: what Mathlib's and Lean's own files credit, including CoLoR (CeCILL) and projects whose licence was not found.
- `x86-model/x86/NOTICE:16-18`: facts about chips, errata and hypervisor assumptions from Linux with KVM, Xen and kvm-unit-tests (GPL-2.0), VirtualBox (GPL-3.0), illumos (CDDL), FreeBSD, NetBSD and OpenBSD.
- `x86-model/x86-user/NOTICE:1-4`: names and numbers of the Linux system-call interface (headers under GPL-2.0 WITH Linux-syscall-note) and about 25 other Linux constants; "No file of Linux is included."

### How similarity was assessed, as upstream states it

- DOCUMENTED UPSTREAM: "Models read these files beside each project's source, or for a few projects beside a third party's copy of it" (`rattle/NOTICE:394`). The scale is "Nearly its code", "close" and "follows" (`rattle/NOTICE:396-397`).
- DOCUMENTED UPSTREAM: "no list in this file is known to be complete" (`rattle/NOTICE:1620-1621`); "We haven't compared every test, so there may be more" (`rattle/NOTICE:374-376`); "The table isn't complete" (`antt/mathlib/NOTICE.md:62`).
- DOCUMENTED UPSTREAM: some licence headers were taken "from stored copies, so their spacing may differ" (`rattle/NOTICE:17-19`).

### Notices for binaries

- VERIFIED: `rattle/bootstrap/notices.sh:5-6` says it "Copies the licenses and notices of everything in build/rattle and build/checked.tar.gz to build/notices, which has to go wherever those go. It needs a network, but no build."
- VERIFIED: the script copies the files whose names begin with `LICENSE`, `LICENCE`, `UNLICENSE`, `NOTICE`, `COPYING`, `COPYRIGHT` or `AUTHORS` under `rattle/` and `x86-model/`, AnTT's own `LICENSE` and `NOTICE.md` and the files of those names under `antt/third_party`, the toolchain's `COPYRIGHT-library.html` and six licence texts, and one folder per linked crate (`rattle/bootstrap/notices.sh:76-94`). It copies nothing from `antt/mathlib`, whose `LICENSE`, `NOTICE.md` and `third_party` are left out, and its names do not take the Cephes `readme`. `rattle/bootstrap/notices.md:8` says that AnTT's part also covers "AnTT's libraries, which aren't linked"; whether the archive it serves holds files of `antt/mathlib` was not checked. It fails if a crate's manifest licence is outside MIT, Apache-2.0, LLVM-exception, Unlicense, 0BSD and Zlib, or if a crate has no licence file (`rattle/bootstrap/notices.sh:59-74`).
- DOCUMENTED UPSTREAM: the compiler executable statically links musl 1.2.5, Rust's standard library (nightly of 2026-08-15, with Unicode-3.0 data), `compiler_builtins`, LLVM's unwinder and start files, and outside crates (`rattle/NOTICE:1634-1647`). `rattle/bootstrap/LICENSE-MUSL` is the notice of musl 1.2.6, which "differs only in one contributor's name" (`rattle/bootstrap/notices.md:13`).
- VERIFIED: `antt/Cargo.lock` names 21 packages from the registry (among them `mimalloc`, `libmimalloc-sys`, `memchr`, `unicode-ident`, `serde`, `num-bigint`, `zmij`). `antt/NOTICE.md:56` gives their manifest licences. None is vendored in the repository.
- VERIFIED: `rattle/MODULE.bazel:9-16` declares Bazel modules fetched at build time (`rules_cc`, `rules_rust`, `bazel_skylib`, `platforms`, `rules_shell`). Their licences are not recorded in the repository.
- DOCUMENTED UPSTREAM: the text that `antt/mathlib/tools/run.sh` writes "carries no notices. If you distribute it, add the input's license, copyright lines and notices" (`antt/mathlib/NOTICE.md:24`).

### Engineering note: what a public fork that keeps Apache-2.0 has to do

This is an engineering reading of `LICENSE:89-128`, not legal advice.

1. Section 4(a), give recipients a copy of the licence (`LICENSE:94-95`). The clause asks for a copy, not for these paths: keeping `LICENSE`, `rattle/LICENSE`, `antt/LICENSE` and `antt/mathlib/LICENSE` unchanged meets it and is the simplest practice.
2. Section 4(b), mark modified files (`LICENSE:97`): every upstream file that the fork changes needs a prominent notice that the fork changed it. Upstream's own practice is one line, `Modified by Anthropic, <date>`. A fork can add its own line of the same kind below the existing ones. The existing `Modified by Anthropic` lines stay. New files of the fork are not "modified files" and can carry the fork's own header.
3. Section 4(c), keep notices in source (`LICENSE:100-104`): the source form of what the fork distributes keeps the copyright, patent, trademark and attribution notices of the Work's source form, except those that pertain to no part of it. A fork that keeps the whole tree therefore keeps every `Copyright 2026 Anthropic PBC` line and every upstream header in the ported files (Intel, Microsoft, Lean FRO, Mathlib authors, LLVM, Arm, Sun, and the rest), and keeping the SPDX lines with them is the simplest practice.
4. Section 4(d), carry the attribution notices (`LICENSE:106-115`): what the fork distributes includes a readable copy of the attribution notices of the Work's `NOTICE` file, except those that pertain to no part of it, in one of the places the clause lists, such as a `NOTICE` file shipped with it. For a fork of the whole tree the notices to carry are `NOTICE`, `rattle/NOTICE`, `antt/NOTICE.md`, `antt/mathlib/NOTICE.md`, `x86-model/x86/NOTICE`, `x86-model/x86-user/NOTICE`, `x86-model/x86-run/NOTICE`, `rattle/compiler/backend/codegen/optimizing/NOTICE`, and the upstream notices `antt/third_party/redtt/NOTICE`, `antt/third_party/iris-lean/NOTICE` and `antt/mathlib/third_party/grh-lean/NOTICE`. The fork may add its own attribution beside them, as an addendum, but may not present it as changing the licence.
5. Keep every licence file under every `third_party` root unedited (`antt/NOTICE.md:5`, `antt/mathlib/NOTICE.md:4`). If a ported file moves, its licence folder and the link scheme have to move with it, or the file loses the licence text it relies on.
6. Section 6 (`LICENSE:138`): the licence gives no right to the upstream names beyond describing origin. A fork should use its own name for its product and say plainly that it derives from Rattle.
7. Binaries: anything distributed in compiled form has to ship the output of `rattle/bootstrap/notices.sh` (or an equivalent), because the executable holds musl, Rust's standard library, LLVM runtime parts and outside crates.

Components with obligations beyond "keep the licence file and the copyright line":

- Zlib-licensed sources (`rattle/third_party/zlib/LICENSE:13-18` and the other ten Zlib files): altered versions must be plainly marked and not misrepresented as the original.
- BSD-3-Clause components (31 files): no use of the holders' names for endorsement.
- PostgreSQL (`rattle/third_party/postgresql/COPYRIGHT:8-11`): the notice and two disclaimer paragraphs in all copies.
- Sun fdlibm (`rattle/third_party/fdlibm/LICENSE:6-13`): the notice must be preserved.
- Unicode-3.0 (`rattle/library/core/src/third_party/unicode/LICENSE`, `antt/third_party/unicode/LICENSE-UNICODE`): the notice goes with the data files or their documentation.
- PSF-2.0 (`rattle/third_party/cpython/LICENSE:87-92`): keep the notice and include a brief summary of changes in a derivative work.
- QD (`rattle/third_party/qd/LICENSE:39-48`, `rattle/third_party/qd/COPYING:10-14`): a grant-back on enhancements that are made public, and a request that commercial users contact the laboratory.
- Cephes (`x86-model/third_party/cephes/readme:1-6`): the readme says that the material "may be used freely" and "comes with no support or guarantee", and gives no formal licence.
- CC-BY-4.0 (`rattle/third_party/comprehensive-rust/LICENSE-CC-BY`): attribution, if documentation text of that project is reused.
- iris-lean and redtt (`antt/third_party/iris-lean/NOTICE`, `antt/third_party/redtt/NOTICE`): Apache-2.0 projects with their own NOTICE, which section 4(d) carries forward.
- The LLVM and Swift exceptions reduce obligations for compiled output; they add none.

## Limitations and known holes relevant to this subsystem

- VERIFIED: the licence classification in this file is by text signature over files with licence-like names. A licence text stored under another name, or inside a source comment, is not counted. Header statistics read only the first 20 lines of each file.
- VERIFIED: four tracked paths were read from the git object store instead of the working tree, and their headers were added to the counts by hand: `antt/crates/antt-refiner/src/con.rs` and `antt/mathlib/third_party/mathlib/src/Names/Con.antt` (project header), `antt/third_party/cubical/overrides/Cubical.Hits.Pushout.Properties/pushout_iso*.antt` (modification line) and the link to it under `antt/port/cubical/overrides/`.
- UNKNOWN: whether the lists of ported, close and followed files are complete. Upstream says they are not known to be (`rattle/NOTICE:1620-1621`). This inventory did not compare any file with its claimed original.
- UNKNOWN: whether every licence file is a faithful copy of the upstream file. Hashes exist only for AnTT and the Mathlib translation (`antt/NOTICE.md:84-126`, `antt/mathlib/NOTICE.md:70-79`), and they were not recomputed here against the upstream sources. Upstream itself says some texts came from stored copies (`rattle/NOTICE:17-19`) or from a distribution package (`rattle/NOTICE:1353`).
- VERIFIED: referenced files are missing: `LICENSE-frontend` (RefinedRust), `LICENSE-DOCS` (Iris), `BSD-LBNL-License.doc` (QD) and `ATTRIBUTION.md` (grh-lean).
- VERIFIED: the provenance of the code that came from "the earlier Rattle" cannot be checked: that toolchain is unreleased (`rattle/NOTICE:5`) and the baseline has one commit.
- VERIFIED: there is no machine-readable licence metadata (no REUSE files, no manifest `license` fields, no dependency licence policy file), so any registry has to be rebuilt from the folder layout and the notices.
- VERIFIED: the notice bundle for binaries is not in the repository; it has to be generated, and generation needs a network and the pinned toolchain.
- DOCUMENTED UPSTREAM: much of the similarity assessment, and some of the code and proofs, were produced by models (`rattle/NOTICE:394`, `rattle/NOTICE:1620`; `antt/mathlib/NOTICE.md:20` quotes "The Lean text in this repository was written by Claude (AI)"). How copyright applies to such text is a legal question that this inventory does not answer.

## Relevance to Aegis

Aegis is a privacy network to be written in this language. It needs UDP and TCP sockets, timers and monotonic clocks, randomness, threads or asynchronous I/O, cryptography, serialization, bounded parsers and state machines, and later virtual network devices. This section covers only the licensing side; the capability itself is in the other inventory files.

Usable today:

- VERIFIED: the toolchain, the standard library and the proof assistant are Apache-2.0, with an express patent grant (`LICENSE:73`). Code written for Aegis in Rattle can take any licence; nothing in the tree is copyleft.
- VERIFIED: the standard library parts that Aegis would link (collections, sync, net, io, time) are ported from or follow Rust's library under MIT or Apache-2.0 (`rattle/NOTICE:81-103`), with smaller parts under Zlib, BSL-1.0, BSD, PostgreSQL, Unicode-3.0 and the Sun notice. All of these allow redistribution in source and binary form with notices.
- VERIFIED: the layout makes the third-party share auditable: a file ported or copied from another project has its real path under a `third_party` folder, which holds its licence. The converse does not hold: some project-owned files lie in those folders too, with the project's header (`antt/NOTICE.md:4`, `antt/mathlib/NOTICE.md:22`).
- DOCUMENTED UPSTREAM: the model uses as facts the names and numbers of the Linux system-call interface, whose headers are under GPL-2.0 WITH Linux-syscall-note, and about 25 other Linux constants, under GPL-2.0; "No file of Linux is included" (`x86-model/x86-user/NOTICE:1-4`). Which of the two groups holds the constants that sockets, timers and clocks need was not checked.

What blocks or costs:

- VERIFIED: no cryptography library is licensed into Rattle's part of the tree. The crypto crates named in its notice (`cipher`, `crypto-common`, `primeorder`, `hybrid-array`, `sha2`) are licence-only folders cited for the shape of tests or for a SHA-256 specification (`rattle/NOTICE:240-244`, `rattle/NOTICE:324-329`, `rattle/NOTICE:359-360`). AnTT holds one cryptographic routine, SHA-256's compression function with the processor's SHA instructions, which follows sha2 0.11.0 (`antt/NOTICE.md:46`, `antt/third_party/sha2/crates/antt-appendvec/src/sha_ni.rs:1-11`). It is part of the checker, written in Rust, and not of Rattle's standard library. Aegis has to write or port its primitives, and each port brings its own licence folder and notice entry.
- VERIFIED: the same holds for networking stacks and serialization: `smoltcp`, `serde`, `serde_json`, `bincode`, `hickory-resolver` and `tokio` are licence-only folders, not usable code (see table (a); `rattle/NOTICE:363-369`).
- VERIFIED: there is no notice generator for a program compiled by Rattle. An Aegis binary would embed standard-library code with third-party parts, so Aegis needs its own bundle of notices, built from the `third_party` folders of the library crates it links.
- VERIFIED: section 4(b) puts a recurring cost on the fork: every upstream file changed to add what Aegis needs (new system calls, device support, async I/O) must carry a modification notice.
- VERIFIED: no trademark grant. Aegis and the fork cannot present themselves under the upstream names.
- DOCUMENTED UPSTREAM: the provenance lists are admittedly incomplete, and upstream is "Not maintained and not accepting contributions" (`README.md:3`). A public fork inherits that uncertainty and cannot expect upstream to resolve it.
- VERIFIED: two components have terms a careful distributor would review before shipping products: QD (commercial-use request) and Cephes (no formal licence). Neither is on the path of a network stack: one is in the elementary floating-point functions and the other in the x86 model.

## Open questions

- UNKNOWN: are the "ported", "close" and "follows" lists complete, and are the files they name correctly attributed? No comparison with originals was done here.
- UNKNOWN: which standard-library files a typical Aegis binary would link, and therefore which third-party notices its binary distribution needs.
- UNKNOWN: the licences of the Bazel modules fetched at build time (`rattle/MODULE.bazel:9-16`); they are named but their texts are not in the tree. Of the toolchain's parts that the compiler links, the tree carries the texts for musl and for LLVM's unwinder and start files (`rattle/bootstrap/notices.md:10-11`), and `notices.sh` takes those of Rust's standard library from the toolchain at build time (`rattle/bootstrap/notices.sh:88-89`).
- UNKNOWN: whether `rattle/third_party/qd/LICENSE` (from a distribution package, labelled `BSD-4-Clause`) matches the licence that QD's authors publish, since the file it points to is not in the repository.
- UNKNOWN: what terms cover the Cephes-derived formula shapes in `X86/Chip/AmdFunctions`, beyond the readme's "may be used freely".
- UNKNOWN: the licences of the Mathlib-credited projects that upstream marks "not found" (`antt/mathlib/NOTICE.md:57-58`, `antt/mathlib/NOTICE.md:60`).
- UNKNOWN: whether the licence files match their upstream originals byte for byte; the recorded hashes were not recomputed.
- UNKNOWN: whether upstream intends any policy on the names "Rattle" and "AnTT"; the repository is silent beyond section 6 of the licence.

## Review

- Date: 2026-12-21
- Reviewer: second reader, adversarial, a model of another family than the one that wrote this file. Read-only: nothing was built or executed. The reader opened the baseline commit's files by repo-relative path and line, and counted with `git ls-files` and `git grep`.
- Scope: partial. The reader was asked to go through the whole file and returned 31 claims. What it did not check is listed under "Not reviewed".
- Claims checked: 31
- Verdicts: CONFIRMED 19, WRONG 6, IMPRECISE 6
- Each of the 12 claims that were not confirmed was opened again at its source before this file was changed, and each correction held. The new wording is this file's own and says no more than the source.

Corrections made in this file:

| Claim | Was | Now | Evidence |
|---|---|---|---|
| `NOTICE` files the root notice does not name (Summary 2) | Two further files | Four: the optimizing backend's and the notices of redtt, iris-lean and grh-lean | `NOTICE:6-9`; `git ls-files` of the four paths |
| Trademark language (Summary 8) | Only section 6 of the Apache licence | Outside third-party texts, section 6 and the trademark notices that section 4(c) keeps, both repeated in the libunwind licence; the third-party clauses are in section (e) | `LICENSE:101`, `LICENSE:138`, `rattle/bootstrap/LICENSE-LIBUNWIND:105`, `rattle/bootstrap/LICENSE-LIBUNWIND:142-143` |
| Works without a licence text (section (c)) | No listed work has its licence text in the repository | Text or provenance missing or unclear; the two entries whose text is in the tree say where | `antt/mathlib/NOTICE.md:13`, `antt/mathlib/third_party/lean4lean/LICENSE`, `rattle/NOTICE:1701-1725` |
| What `notices.sh` copies (Notices for binaries) | Every licence and notice file of `rattle/`, `antt/` and `x86-model/` | Files with licence-like names under `rattle/` and `x86-model/`, AnTT's own licence and notice, and AnTT's `third_party`; nothing from `antt/mathlib`, and not the Cephes `readme` | `rattle/bootstrap/notices.sh:76-94` |
| Section 4(a) (Engineering note) | Keep the four licence files unchanged | Give recipients a copy of the licence; keeping the four files meets it | `LICENSE:94-95` |
| Section 4(c) (Engineering note) | Keep every notice and SPDX line | Keep the notices that pertain to some part of what is distributed; for the whole tree that is every copyright line and upstream header, and the SPDX lines go with them by practice | `LICENSE:100-104` |
| Section 4(d) (Engineering note) | Preserve the content of every listed notice | A readable copy of the attribution notices that pertain to what is distributed, in one of the places the clause lists | `LICENSE:106-115` |
| Cephes (Engineering note) | No formal grant to rely on | The readme says the material "may be used freely", with no formal licence | `x86-model/third_party/cephes/readme:1-6` |
| Third-party layout (Relevance) | A file is third-party exactly when its real path is under `third_party` | Ported and copied files are under `third_party`, but some project-owned files lie there too | `antt/NOTICE.md:4`, `antt/mathlib/NOTICE.md:22` |
| Linux constants (Relevance) | All used under the syscall note | The interface headers under GPL-2.0 WITH Linux-syscall-note and about 25 other constants under GPL-2.0; which group the network constants are in was not checked | `x86-model/x86-user/NOTICE:1-4` |
| Cryptography (Relevance) | No cryptography library in the tree | None in Rattle's part; the AnTT checker has a SHA-256 compression function that follows sha2 0.11.0 and is not part of Rattle's library | `antt/NOTICE.md:46`, `antt/third_party/sha2/crates/antt-appendvec/src/sha_ni.rs:1-11` |
| Toolchain licences (Open questions) | The licences of every fetched toolchain part are UNKNOWN | The tree has the texts of musl and of LLVM's runtime parts, and the script takes those of the standard library from the toolchain; the Bazel modules stay UNKNOWN | `rattle/bootstrap/notices.md:10-11`, `rattle/bootstrap/notices.sh:88-89`, `rattle/MODULE.bazel:9-16` |

Confirmed by the reader and not opened again here: the six area notices the root notice names (`NOTICE:1-9`); the optimizing backend's notice (`rattle/compiler/backend/codegen/optimizing/NOTICE:1-11`); the SPDX headers of the three files the inventory table cites; the notice script's need of a network, its empty crate table and what it says it copies (`rattle/bootstrap/notices.sh:5-6`, `rattle/bootstrap/notices.md:1-20`); the two AnTT rules on keeping `third_party` licence files as received (`antt/NOTICE.md:5`, `antt/mathlib/NOTICE.md:4`); the baseline commit, without a parent, and its subject line; the words of the Cephes readme (`x86-model/third_party/cephes/readme:1-6`, `x86-model/x86/NOTICE:12-14`); the Iris licences, BSD for source and CC-BY 4.0 for documentation; the grh-lean notice and its pointer to `ATTRIBUTION.md`; the attribution notice, and the two READMEs' statement that the release is not maintained and accepts no contributions; the Mathlib credits and the projects marked "not found" (`antt/mathlib/NOTICE.md:41-62`); the x86 notice's attributions (`x86-model/x86/NOTICE:16-18`); how upstream says similarity was assessed (`rattle/NOTICE:394-397`); the 21 registry packages of AnTT's lockfile and their manifest licences (`antt/NOTICE.md:56`); and the Mathlib notice's lines on who wrote the Lean text and on generated text (`antt/mathlib/NOTICE.md:20`, `antt/mathlib/NOTICE.md:24`).

Not reviewed:

- Most of the file. The claims the reader did not list, including many table cells and citations, were not checked against their sources.
- The totals: files, components, SPDX headers and licence signatures were not recounted. Only the count of registry packages was.
- The broad absence searches, the licence classifications and obligations, the link targets, whether each licence file matches its original, and the full coverage of `notices.sh`.
- In a row with several statements, only the one the reader listed was checked.
