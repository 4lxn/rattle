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
| Inventory of the base language | 4 of 8 topics written. None has had an adversarial review yet. | VERIFIED | [inventory/README.md](inventory/README.md) |
| Build of AnTT from source | Not measured yet. The workflow `antt-build` measures it on every change. | UNKNOWN | `.github/workflows/antt-build.yml` |
| Bootstrap of the compiler | Not run. Upstream documents four to six hours on 12 cores with 32 GiB. | DOCUMENTED UPSTREAM | `rattle/README.md:55` |
| Original test suites | Not run. Upstream documents about 90 and 45 minutes on 12 cores, 32 GiB of memory and 100 GB of disk. | DOCUMENTED UPSTREAM | `rattle/README.md:66` |
| Benchmarks | None run by this project. | UNKNOWN | |

## Blocked

| What | By what | Way out |
|---|---|---|
| Baseline build and tests of the compiler | No machine that meets the documented requirements has been assigned. | The workflow `bootstrap-probe` measures how far a small hosted machine gets and can go on across runs (EXPERIMENTAL). A machine with 32 GiB gives an uninterrupted run. |
| Any Guizo program | There is no compiler binary: upstream publishes none, and the bootstrap has not run. | Same as above. |
| Inventory topics 01, 04, 05 and 08 | The readers that were writing them were interrupted. | Run them again, then review all eight adversarially. |

## Found on the way

| Finding | Label | Evidence |
|---|---|---|
| The tree does not check out on Windows: four paths are invalid there (a reserved device name twice, and an asterisk in two file names). | VERIFIED | `antt/crates/antt-refiner/src/con.rs`, `antt/mathlib/third_party/mathlib/src/Names/Con.antt`, two `pushout_iso*.antt` files under the cubical overrides |
| The tree has 1,281 symbolic links, which a checkout without symlink support turns into text files. | VERIFIED | `git ls-files -s`, mode 120000 |
| The repository has no continuous integration of its own. | VERIFIED | [inventory/07-build-test-tooling.md](inventory/07-build-test-tooling.md) |
| Stage 1 of the bootstrap is documented to go on from an existing work folder, and has one step documented at 17 GB. | DOCUMENTED UPSTREAM | `rattle/reference/stage0/README.md` |
| The standard library has sockets, threads, clocks and randomness, but the network itself is not modelled, and contracts about input and output are a placeholder design. | VERIFIED by the inventory readers, not yet reviewed | [inventory/06-x86-model.md](inventory/06-x86-model.md), [inventory/02-mir-logic-proofs.md](inventory/02-mir-logic-proofs.md) |
| Constant time cannot be proved, and the compiler has no AES, SHA or ADX instructions outside hand written assembly. | VERIFIED by the inventory readers, not yet reviewed | [inventory/03-backend-bootstrap-tcb.md](inventory/03-backend-bootstrap-tcb.md) |

## Next

See [ROADMAP.md](ROADMAP.md) and, for the exact next commands, [SESSION_HANDOFF.md](SESSION_HANDOFF.md).
