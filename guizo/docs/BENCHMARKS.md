# Benchmarks

## State

This project has measured one thing: the build of the AnTT checker, once. Every other performance figure in its documents is DOCUMENTED UPSTREAM and cites where upstream states it.

| Figure | Value | Label | Source |
|---|---|---|---|
| Build of AnTT on a free hosted machine | 760 seconds, one run | MEASURED | [The build of the checker](#the-build-of-the-checker) |
| Build of AnTT | About 15 minutes and 9 GiB of memory | DOCUMENTED UPSTREAM | `antt/README.md:59` |
| Bootstrap of the compiler | Four to six hours on 12 cores with 32 GiB | DOCUMENTED UPSTREAM | `rattle/README.md:55` |
| First build of the logic and standard library with an existing compiler | About 5 minutes on 12 cores | DOCUMENTED UPSTREAM | `rattle/README.md:38` |
| The compiler's tests | About 90 and 45 minutes on 12 cores | DOCUMENTED UPSTREAM | `rattle/README.md:66` |

The inventory found thin evidence for upstream's claims about the speed of compiled code: one suite with results labelled preliminary and no committed raw timings ([inventory/03-backend-bootstrap-tcb.md](inventory/03-backend-bootstrap-tcb.md), not reviewed yet).

## The build of the checker

One run, on 2026-12-20. By rule 3 below, one run is an anecdote: it shows that the build fits a free machine, and it is not a timing to compare against.

| Fact | Value |
|---|---|
| Command | `cargo build --release -p antt -p antt-core` |
| Sources | Tree `622e065c08bc3f4300aabff45c91902fb0d28b38` of `antt/`, unchanged from the upstream base |
| Toolchain | `rustc 1.99.0-nightly (d453bdd8f 2026-08-14)`, the one upstream pins |
| Machine | Hosted runner, a virtual machine on shared hardware. AMD EPYC 9V74, 4 logical processors, 15.6 GiB of memory, 3.0 GiB of swap, Ubuntu 24.04.5, Linux 7.0.0-1020-azure |
| Wall time | 760 seconds |
| Peak memory of the largest single process | 6,295,576 KiB, which is 6.0 GiB |
| Result | `antt` of 56,484,992 bytes and `antt-core` of 6,511,096 bytes |
| Run | [50668799626](https://github.com/cfigueiroa/guizo/actions/runs/50668799626) |
| Raw data | [measurements/antt-build-run-50668799626.json](../measurements/antt-build-run-50668799626.json) |

What this number is not:

- It is not the total memory of the build. The script records the largest process, and several compile at once. Upstream's 9 GiB may count them together.
- It is not a comparison with upstream's 15 minutes. Upstream does not name the machine behind that figure.
- It is not a spread. There is one sample.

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

- Build of the checker: four more runs, to turn the anecdote into a spread.
- Bootstrap: time per stage, once a machine can finish it.
- The first ported primitive against its original, on the same machine and inputs.
