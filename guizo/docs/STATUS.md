# Status

Last update: 2026-12-20. Labels are those of the [charter](PROJECT_CHARTER.md#how-facts-are-labelled).

## Where the project stands

| Item | State | Label | Evidence |
|---|---|---|---|
| Fork of `anthropics/rattle` | Exists. `main` is the upstream base plus the project's own material. | VERIFIED | Tag `rattle-base-3237c149`, branch `upstream-main`, [registry/policy.toml](../registry/policy.toml) |
| Upstream state | One commit, no tag, no release. Published as a research preview that is not maintained and accepts no contributions. | VERIFIED, DOCUMENTED UPSTREAM | [registry/snapshots/latest.json](../registry/snapshots/latest.json), `README.md:3` |
| Changes to the language, compiler or proofs | None. | VERIFIED | `python3 guizo/tools/run.py provenance-check` |
| Divergences from upstream files | One: a section added to `AGENTS.md`. | VERIFIED | [DIVERGENCES.md](DIVERGENCES.md) |
| Tools of the fork | Registry validation, provenance guard, leak scan, link check, upstream watch. 35 unit tests pass, and five deliberately broken versions are caught. | MEASURED | `python3 -W error -m unittest discover -s guizo/tools/tests` |
| Upstream registry | 41 projects, all resolved on the forge on 2026-12-20. | VERIFIED | [registry/upstreams.toml](../registry/upstreams.toml) |
| Inventory of the base language | 8 of 8 topics written. 1 of 8 reviewed by a second, adversarial reader, who corrected 13 of 74 claims. | VERIFIED | [inventory/README.md](inventory/README.md) |
| The foundation | Merged into `main` on 2026-12-20 by pull request 1, as commit `2638a3b61`. | VERIFIED on the forge | `git log main` |
| Protection on the forge | Three rule sets are active. `main` cannot be deleted or force pushed, and changes only through a pull request on which the check `policy` passed. `upstream-main` cannot be deleted or force pushed. The tags `rattle-base-*` cannot be deleted, moved or force pushed. The administrator role may bypass each of them. Private reports of vulnerabilities, secret scanning and its push protection are on. | VERIFIED on the forge, 2026-12-20 | The repository's settings |
| Build of AnTT from source | Built three times on free hosted machines with 4 logical processors, in 760, 759 and 749 seconds. The largest process peaked at 6.0 GiB each time. The machines had two different processor models, so this is not yet a timing. | MEASURED | [BENCHMARKS.md](BENCHMARKS.md), raw data of [the first](../measurements/antt-build-run-50668799626.json), [the second](../measurements/antt-build-run-50671592443.json) and [the third](../measurements/antt-build-run-50681582448.json) |
| The checker tested | The checker built in each of those runs accepted a project of six declarations and refused a false statement, `2 + 2 ≡ 5`, with a type mismatch. | MEASURED | [TESTING.md](TESTING.md) |
| Proofs of the fork | One: a model of an anti-replay window, 47 declarations, no hole, no axiom. A run that built the checker from source accepted it and refused its false twin. It is a proof about a model, and no program follows the model. Its statements were reviewed by their author only. | FORMALLY PROVEN, about the model | [VERIFICATION.md](VERIFICATION.md#the-first-proof), [proofs/replay-window](../proofs/replay-window/README.md), [run 50681582448](https://github.com/cfigueiroa/guizo/actions/runs/50681582448) |
| Proofs of the base | None has been checked again by this project. | VERIFIED | |
| Bootstrap of the compiler | Not completed. A first run of `bootstrap-probe` on a free hosted machine was started by hand on 2026-12-20. It waited 29 minutes for a machine and was in its bootstrap step when this page was written. Upstream documents four to six hours on 12 cores with 32 GiB. | EXPERIMENTAL, DOCUMENTED UPSTREAM | [Run 50671801586](https://github.com/cfigueiroa/guizo/actions/runs/50671801586), `rattle/README.md:55` |
| Original test suites | Not run. Upstream documents about 90 and 45 minutes on 12 cores, 32 GiB of memory and 100 GB of disk. | DOCUMENTED UPSTREAM | `rattle/README.md:66` |
| Benchmarks | None run by this project. | UNKNOWN | |

## Blocked

| What | By what | Way out |
|---|---|---|
| Baseline build and tests of the compiler | No machine that meets the documented requirements has been assigned. | The workflow `bootstrap-probe` measures how far a small hosted machine gets and can go on across runs (EXPERIMENTAL). A machine with 32 GiB gives an uninterrupted run. |
| Any Guizo program | There is no compiler binary: upstream publishes none, and the bootstrap has not run. | Same as above. |
| Review of inventory topics 01 and 03 to 08 | The reviewers were stopped to stay inside a usage limit. | Run the seven reviews, then correct every page that cites those topics. |

## Found on the way

| Finding | Label | Evidence |
|---|---|---|
| The tree does not check out on Windows: four paths are invalid there (a reserved device name twice, and an asterisk in two file names). | VERIFIED | `antt/crates/antt-refiner/src/con.rs`, `antt/mathlib/third_party/mathlib/src/Names/Con.antt`, two `pushout_iso*.antt` files under the cubical overrides |
| The tree has 1,281 symbolic links, which a checkout without symlink support turns into text files. | VERIFIED | `git ls-files -s`, mode 120000 |
| The repository has no continuous integration of its own. | VERIFIED | [inventory/07-build-test-tooling.md](inventory/07-build-test-tooling.md) |
| Stage 1 of the bootstrap is documented to go on from an existing work folder, and has one step documented at 17 GB. | DOCUMENTED UPSTREAM | `rattle/reference/stage0/README.md` |
| The standard library has sockets, threads, clocks and randomness, but the network itself is not modelled, and contracts about input and output are a placeholder design. | VERIFIED by the inventory readers. Topic 06 is not reviewed yet. | [inventory/06-x86-model.md](inventory/06-x86-model.md), [inventory/02-mir-logic-proofs.md](inventory/02-mir-logic-proofs.md) |
| The library has no cryptography, and the system calls a program may make are a closed list that leaves out virtual network devices, raw sockets, batched packet calls and `io_uring`. | VERIFIED by the inventory reader, not yet reviewed | [inventory/04-library-runtime-os.md](inventory/04-library-runtime-os.md) |
| The tree carries the licence text of 255 third party components. For 161 of them only the licence is present, with no ported code. No copyleft licence text was found. | VERIFIED by the inventory reader, not yet reviewed | [inventory/08-licensing-provenance.md](inventory/08-licensing-provenance.md) |
| Upstream documents about 15 minutes and 9 GiB for the build of AnTT. The run above took 12 minutes and 40 seconds on 4 logical processors. | DOCUMENTED UPSTREAM, MEASURED | `antt/README.md:59`, [BENCHMARKS.md](BENCHMARKS.md) |
| Constant time cannot be proved, and the compiler has no AES, SHA or ADX instructions outside hand written assembly. | VERIFIED by the inventory readers, not yet reviewed | [inventory/03-backend-bootstrap-tcb.md](inventory/03-backend-bootstrap-tcb.md) |
| Three builds of the checker, from the same sources with the same toolchain, gave binaries of the same size and with three different SHA-256. Two of the three ran on the same processor model. The cause has not been looked for, so nothing is known yet about whether the build can be reproduced bit for bit. | MEASURED | The field `antt_sha256` of [the first](../measurements/antt-build-run-50668799626.json), [the second](../measurements/antt-build-run-50671592443.json) and [the third](../measurements/antt-build-run-50681582448.json) raw record |
| In RFC 6479 the prose and the example code differ by one counter in the size of the window, and the example code refuses the sequence number 0. | VERIFIED, read on 2026-12-20 | [proofs/replay-window/README.md](../proofs/replay-window/README.md#how-it-relates-to-rfc-6479) |
| The library of AnTT has 71 symbolic links into `antt/third_party`. A partial checkout that leaves those folders out cannot check a proof that uses the standard library. | VERIFIED | `git ls-files -s antt/lib`, mode 120000 |

## Next

See [ROADMAP.md](ROADMAP.md) and, for the exact next commands, [SESSION_HANDOFF.md](SESSION_HANDOFF.md).
