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
| Build of AnTT from source | Built on a free hosted machine with 4 logical processors and 15.6 GiB of memory in 760 seconds. The largest process peaked at 6.0 GiB. One run. | MEASURED | [BENCHMARKS.md](BENCHMARKS.md), [raw data](../measurements/antt-build-run-50668799626.json) |
| Proofs checked by the project | The checker built in that run accepted a project of six declarations and refused a false statement, `2 + 2 ≡ 5`, with a type mismatch. No proof of the base has been checked again. | MEASURED | [TESTING.md](TESTING.md), [VERIFICATION.md](VERIFICATION.md) |
| Bootstrap of the compiler | Not run. Upstream documents four to six hours on 12 cores with 32 GiB. | DOCUMENTED UPSTREAM | `rattle/README.md:55` |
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

## Next

See [ROADMAP.md](ROADMAP.md) and, for the exact next commands, [SESSION_HANDOFF.md](SESSION_HANDOFF.md).
