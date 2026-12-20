# Benchmarks

## State

This project has measured one thing: the build of the AnTT checker, three times, on machines with two different processor models. Every other performance figure in its documents is DOCUMENTED UPSTREAM and cites where upstream states it.

| Figure | Value | Label | Source |
|---|---|---|---|
| Build of AnTT on a free hosted machine | 760, 759 and 749 seconds, one run each | MEASURED | [The build of the checker](#the-build-of-the-checker) |
| Build of AnTT | About 15 minutes and 9 GiB of memory | DOCUMENTED UPSTREAM | `antt/README.md:59` |
| Bootstrap of the compiler | Four to six hours on 12 cores with 32 GiB | DOCUMENTED UPSTREAM | `rattle/README.md:55` |
| First build of the logic and standard library with an existing compiler | About 5 minutes on 12 cores | DOCUMENTED UPSTREAM | `rattle/README.md:38` |
| The compiler's tests | About 90 and 45 minutes on 12 cores | DOCUMENTED UPSTREAM | `rattle/README.md:66` |

The inventory found thin evidence for upstream's claims about the speed of compiled code: one suite with results labelled preliminary and no committed raw timings ([inventory/03-backend-bootstrap-tcb.md](inventory/03-backend-bootstrap-tcb.md), not reviewed yet).

## The build of the checker

Three runs, on 2026-12-20. By rules 3 and 4 below they are three anecdotes: they show that the build fits a free machine, and they are not a timing to compare against.

Common to the three runs:

| Fact | Value |
|---|---|
| Command | `cargo build --release -p antt -p antt-core` |
| Sources | Tree `622e065c08bc3f4300aabff45c91902fb0d28b38` of `antt/`, unchanged from the upstream base |
| Toolchain | `rustc 1.99.0-nightly (d453bdd8f 2026-08-14)`, the one upstream pins |
| Kind of machine | Hosted runner, a virtual machine on shared hardware, 4 logical processors, 3.0 GiB of swap, Ubuntu 24.04.5 |
| Result | `antt` of 56,484,992 bytes and `antt-core` of 6,511,096 bytes |

Each run:

| Fact | First run | Second run | Third run |
|---|---|---|---|
| Processor | AMD EPYC 9V74 | Intel Xeon 6975P-C | Intel Xeon 6975P-C |
| Memory | 15.6 GiB | 15.3 GiB | 15.3 GiB |
| Kernel | Linux 7.0.0-1020-azure | Linux 7.0.0-1018-aws | Linux 7.0.0-1018-aws |
| Wall time | 760 seconds | 759 seconds | 749 seconds |
| Peak memory of the largest single process | 6,295,576 KiB, which is 6.0 GiB | 6,296,716 KiB, which is 6.0 GiB | 6,296,300 KiB, which is 6.0 GiB |
| SHA-256 of `antt` | `db6338550f00bbfe003f36f2dd62b6e70a6ee3c759cdd569335ab763299c853a` | `c3d0705cbf1d3504476573e2cfb597a61d7e4c96e93bf889bdcaf8a9cad948f5` | `aa429237086d1497849e850b362d50de67608709ef7aa66f37411a7702e98e3f` |
| Run | [50668799626](https://github.com/cfigueiroa/guizo/actions/runs/50668799626) | [50671592443](https://github.com/cfigueiroa/guizo/actions/runs/50671592443) | [50681582448](https://github.com/cfigueiroa/guizo/actions/runs/50681582448) |
| Raw data | [measurements/antt-build-run-50668799626.json](../measurements/antt-build-run-50668799626.json) | [measurements/antt-build-run-50671592443.json](../measurements/antt-build-run-50671592443.json) | [measurements/antt-build-run-50681582448.json](../measurements/antt-build-run-50681582448.json) |

What these numbers are not:

- They are not the total memory of the build. The script records the largest process, and several compile at once. Upstream's 9 GiB may count them together.
- They are not a comparison with upstream's 15 minutes. Upstream does not name the machine behind that figure.
- They are not a spread. The three samples come from two processor models, and two samples of one model are too few to be one.

A finding beside the timing: the three binaries have the same size and three different SHA-256 (MEASURED). The same sources and the same toolchain did not give the same bytes, not even on the same processor model. The cause has not been looked for, so nothing is claimed about whether the build can be reproduced bit for bit.

## What the workflows measure

`antt-build` records wall time and peak memory of the build and uploads them as `metrics.json` with the machine's facts. It builds only when the sources of the checker or the build script change, and reuses the binary otherwise, so most of its runs measure nothing new. `bootstrap-probe` records the time of every stage it completes. A figure enters this page with a link to its run and with its raw data committed under `guizo/measurements`, because the forge deletes a run's files after 90 days.

## Rules for a number

1. **Performance by measurement.** No figure enters a document without the command, the commit, the machine and the raw output.
2. **Name the machine.** Processor model, core count, memory, kernel and whether it was shared.
3. **Report the spread.** At least five runs for a timing, with minimum, median and maximum. One run is an anecdote and is labelled as one.
4. **Compare like with like.** Same source, same inputs, same flags, and the baseline measured in the same session.
5. **Keep the raw data.** Committed or attached to the run, so the number can be recomputed.
6. **A regression is a finding.** It is recorded, not explained away.
7. **Speed never buys back safety.** A faster result that weakens a proof, a check or a constant time property is not an improvement. See the order of priorities in the [charter](PROJECT_CHARTER.md).

## What will be measured next

- Build of the checker: five runs on one kind of machine, to turn the anecdotes into a spread. A hosted runner does not let the project choose the processor, so the record of each run names it.
- Why two builds of the same sources differ in their bytes.
- Bootstrap: time per stage, once a machine can finish it.
- The first ported primitive against its original, on the same machine and inputs.
