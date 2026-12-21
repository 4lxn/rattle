# Status

Last update: 2026-12-21. Dates and times are UTC. Labels are those of the [charter](PROJECT_CHARTER.md#how-facts-are-labelled).

## Where the project stands

| Item | State | Label | Evidence |
|---|---|---|---|
| Fork of `anthropics/rattle` | Exists. `main` is the upstream base plus the project's own material. | VERIFIED | Tag `rattle-base-3237c149`, branch `upstream-main`, [registry/policy.toml](../registry/policy.toml) |
| Upstream state | One commit, no tag, no release. Published as a research preview that is not maintained and accepts no contributions. | VERIFIED, DOCUMENTED UPSTREAM | [registry/snapshots/latest.json](../registry/snapshots/latest.json), `README.md:3` |
| Changes to the language, compiler or proofs | None. | VERIFIED | `python3 guizo/tools/run.py provenance-check` |
| Divergences from upstream files | One: a section added to `AGENTS.md`. | VERIFIED | [DIVERGENCES.md](DIVERGENCES.md) |
| Tools of the fork | Registry validation, provenance guard, leak scan, commit identity check, link check, upstream watch. 48 unit tests pass, and six deliberately broken versions are caught. | MEASURED | `python3 -W error -m unittest discover -s guizo/tools/tests` |
| Upstream registry | 41 projects, all resolved on the forge on 2026-12-20. | VERIFIED | [registry/upstreams.toml](../registry/upstreams.toml) |
| Inventory of the base language | 8 of 8 topics written. 1 of 8 reviewed by a second, adversarial reader, who corrected 13 of 74 claims. | VERIFIED | [inventory/README.md](inventory/README.md) |
| The foundation | Merged into `main` on 2026-12-20 by pull request 1. The merge commit was `2638a3b61` and is `4c361a7ff` since the rewrite of that day, with the same tree. | VERIFIED on the forge | `git log main` |
| The history of `main` | Rewritten once, on 2026-12-20: four commits were recreated with the same trees, to correct the author field of one merge commit. The records of the runs name the commits as they were, and a table maps them. Since 2026-12-21 a check refuses a commit whose author or committer address is outside the allowed domains. | VERIFIED | [VERIFICATION.md](VERIFICATION.md#the-rewrite-of-2026-12-20) |
| Protection on the forge | Three rule sets are active. `main` cannot be deleted or force pushed, and changes only through a pull request on which the check `policy` passed. `upstream-main` cannot be deleted or force pushed. The tags `rattle-base-*` cannot be deleted, moved or force pushed. The administrator role may bypass each of them. Private reports of vulnerabilities, secret scanning and its push protection are on. | VERIFIED on the forge, 2026-12-20 | The repository's settings |
| Build of AnTT from source | Built three times on free hosted machines with 4 logical processors, in 760, 759 and 749 seconds. The largest process peaked at 6.0 GiB each time. The machines had two different processor models, so this is not yet a timing. | MEASURED | [BENCHMARKS.md](BENCHMARKS.md), raw data of [the first](../measurements/antt-build-run-50668799626.json), [the second](../measurements/antt-build-run-50671592443.json) and [the third](../measurements/antt-build-run-50681582448.json) |
| The checker tested | The checker built in each of those runs accepted a project of six declarations and refused a false statement, `2 + 2 ≡ 5`, with a type mismatch. | MEASURED | [TESTING.md](TESTING.md) |
| Proofs of the fork | One: a model of an anti-replay window, 47 declarations, no hole, no axiom. A run that built the checker from source accepted it and refused its false twin. It is a proof about a model, and no program follows the model. Its statements were reviewed by their author only. | FORMALLY PROVEN, about the model | [VERIFICATION.md](VERIFICATION.md#the-first-proof), [proofs/replay-window](../proofs/replay-window/README.md), [run 50681582448](https://github.com/cfigueiroa/guizo/actions/runs/50681582448) |
| Proofs of the base | None has been checked again by this project. | VERIFIED | |
| Bootstrap of the compiler | Completed once. One run of `bootstrap-probe` on a free hosted machine with 4 logical processors and 15.3 GiB of memory built the six stages from nothing, without interruption, in 14,682 seconds, which is 4 hours, 4 minutes and 42 seconds. Stages 4 and 5 came out equal. The result is a `rattle` of 111,869,920 bytes with SHA-256 `f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`. Upstream documents four to six hours on 12 cores with 32 GiB. | MEASURED, one run. DOCUMENTED UPSTREAM | [BENCHMARKS.md](BENCHMARKS.md#the-bootstrap-of-the-compiler), [raw data](../measurements/bootstrap-run-50671801586.json), [run 50671801586](https://github.com/cfigueiroa/guizo/actions/runs/50671801586), `rattle/README.md:55` |
| The built compiler | Not confirmed and not used. Nobody has run the binary outside the run that built it, no second build exists to compare its checksum with, and peak memory was not recorded. The script that built it says a compiler one intends to trust comes from one uninterrupted run compared with the checksum of a second one, and this is the first. A second run, started from nothing, was in progress when this page was written. No theorem covers the binary, as upstream says of its own. | UNKNOWN | `guizo/ci/bootstrap-resumable.sh`, [DECISIONS/0005](DECISIONS/0005-continuous-integration-without-cost.md), [run 50706143396](https://github.com/cfigueiroa/guizo/actions/runs/50706143396), `README.md:73` |
| Original test suites | Not run. Upstream documents about 90 and 45 minutes on 12 cores, 32 GiB of memory and 100 GB of disk. | DOCUMENTED UPSTREAM | `rattle/README.md:66` |
| Benchmarks | None run by this project. | UNKNOWN | |

## Blocked

| What | By what | Way out |
|---|---|---|
| Trust in the built compiler | One build only. The script that built it asks for the checksum of a second uninterrupted run before the compiler is trusted, and nobody has run the binary since it was built. | Read the second run, [50706143396](https://github.com/cfigueiroa/guizo/actions/runs/50706143396). If the two checksums agree, record it. If they differ, find the first file that differs: the record of the second run lists the checksum of every file the stages wrote. Then run the binary on a test program. |
| Tests of the compiler | Not run. Upstream documents 32 GiB of memory and 100 GB of disk for them, and the free machine that built the compiler has 15.3 GiB and about 90 GB free. Whether they fit is UNKNOWN. | Probe them as the bootstrap was probed, with the built compiler. A machine with 32 GiB removes the doubt. |
| Any Guizo program | Nothing has been compiled with the one compiler the project has built. It lives in the files of a run, which the forge deletes after 90 days. | The two lines above. |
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
| The bootstrap that upstream documents at four to six hours on 12 cores with 32 GiB finished in 4 hours and 5 minutes on 4 logical processors with 15.3 GiB of memory and 24 GiB of added swap. Stage 1 took 11,061 of the 14,682 seconds. It is one run, and how much swap it used was not recorded. | MEASURED, one run. DOCUMENTED UPSTREAM | [BENCHMARKS.md](BENCHMARKS.md#the-bootstrap-of-the-compiler), `rattle/README.md:55` |
| A run of `bootstrap-probe` takes the state that the last run of the same sources saved. After a complete run that state is every stage, so a run started without `clean` builds none of stages 1 to 5 again and reports the checksum of the compiler it was handed. The first run did not hit this, because no state existed. The input `clean` was added before the second run was started. | VERIFIED by reading the script. No such run was made. | `guizo/ci/bootstrap-resumable.sh`, `.github/workflows/bootstrap-probe.yml` |
| The first run of `bootstrap-probe` waited 29 minutes for a machine, and the second began within a minute. | MEASURED, cause UNKNOWN | [Run 50671801586](https://github.com/cfigueiroa/guizo/actions/runs/50671801586), [run 50706143396](https://github.com/cfigueiroa/guizo/actions/runs/50706143396) |

## Next

See [ROADMAP.md](ROADMAP.md) and, for the exact next commands, [SESSION_HANDOFF.md](SESSION_HANDOFF.md).
