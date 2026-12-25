# Benchmarks

## State

This project has measured five things: the build of the AnTT checker, five times on x86-64, on machines with four different processor models, and twice on ARM64; the bootstrap of the compiler, once to the end, once until the limit of the run stopped it, and once to the end from the state of that stopped run; the build of the compiler with one that is already built, once from each of three sources; the proofs of two small programs with the logic and the library below them, in three runs; and the speed of two programs that other people wrote, next to Rust and C, in two runs. Every other performance figure in its documents is DOCUMENTED UPSTREAM and cites where upstream states it. Dates and times on this page are UTC.

| Figure | Value | Label | Source |
|---|---|---|---|
| Build of AnTT on a free hosted machine | 760, 759, 749, 939 and 976 seconds, one run each | MEASURED | [The build of the checker](#the-build-of-the-checker) |
| Build of AnTT on a free hosted ARM64 machine | 563 and 603 seconds, one run each | MEASURED | [On ARM64](#on-arm64) |
| Bootstrap of the compiler on a free hosted machine | 14,682 seconds, one run | MEASURED | [The bootstrap of the compiler](#the-bootstrap-of-the-compiler) |
| The same bootstrap on another free hosted machine | Not finished in 19,200 seconds, one run: stage 1 alone took 16,432 | MEASURED | [The second run](#the-second-run-which-did-not-finish) |
| The same bootstrap, resumed from the stopped run on a third machine | Stages 2 to 5 in 3,132 seconds, one run, and a compiler with the same bytes as the first | MEASURED | [The resumed second build](#the-resumed-second-build) |
| Build of the compiler with one that is already built, on a free hosted machine | 2,436, 2,432 and 3,646 seconds, one run from each of three sources | MEASURED | [The builds with a compiler for stage 1](#the-builds-with-a-compiler-for-stage-1) |
| Two programs of other people, against Rust | Between 1.06 and 1.62 times Rust's time in two runs, and 6.4 and 6.7 times in a loop that Rust turns into vector instructions | MEASURED | [The programs that it makes](#the-programs-that-it-makes-next-to-those-of-rust-and-c) |
| Build of AnTT | About 15 minutes and 9 GiB of memory | DOCUMENTED UPSTREAM | `antt/README.md:59` |
| Bootstrap of the compiler | Four to six hours on 12 cores with 32 GiB | DOCUMENTED UPSTREAM | `rattle/README.md:55` |
| Build of the compiler with one that is already built | About 45 minutes | DOCUMENTED UPSTREAM | `rattle/README.md:62` |
| First build of the logic and standard library with an existing compiler | About 5 minutes on 12 cores | DOCUMENTED UPSTREAM | `rattle/README.md:38` |
| The same, as far as a small program needs it, on a free hosted machine | 645 and 509 seconds with upstream's `cat`, and 769 with the fork's `installments`, in three runs | MEASURED | [SMALL_PROGRAM.md](SMALL_PROGRAM.md#what-else-was-proved-on-the-way) |
| The compiler's tests | About 90 and 45 minutes on 12 cores | DOCUMENTED UPSTREAM | `rattle/README.md:66` |

The inventory found thin evidence for upstream's claims about the speed of compiled code: one suite with results labelled preliminary and no committed raw timings ([inventory/03-backend-bootstrap-tcb.md](inventory/03-backend-bootstrap-tcb.md), not reviewed yet).

## The build of the checker

Five runs on x86-64, three on 2026-12-20 and two on 2026-12-21, and two on ARM64, [below](#on-arm64). By rules 3 and 4 below they are anecdotes: they show that the build fits a free machine, and they are not a timing to compare against.

Common to the five runs on x86-64:

| Fact | Value |
|---|---|
| Command | `cargo build --release -p antt -p antt-core` |
| Sources | Tree `622e065c08bc3f4300aabff45c91902fb0d28b38` of `antt/`, unchanged from the upstream base |
| Toolchain | `rustc 1.99.0-nightly (d453bdd8f 2026-08-14)`, the one upstream pins |
| Kind of machine | Hosted runner, a virtual machine on shared hardware, 4 logical processors, 3.0 GiB of swap, Ubuntu 24.04.5 |
| Result | `antt` of 56,484,992 bytes and `antt-core` of 6,511,096 bytes |

Each run:

| Fact | First run | Second run | Third run | Fourth run | Fifth run |
|---|---|---|---|---|---|
| Processor | AMD EPYC 9V74 | Intel Xeon 6975P-C | Intel Xeon 6975P-C | AMD EPYC 7763 | Intel Xeon Platinum 8573C |
| Memory | 15.6 GiB | 15.3 GiB | 15.3 GiB | 15.6 GiB | 15.6 GiB |
| Kernel | Linux 7.0.0-1020-azure | Linux 7.0.0-1018-aws | Linux 7.0.0-1018-aws | Linux 7.0.0-1020-azure | Linux 7.0.0-1020-azure |
| Wall time | 760 seconds | 759 seconds | 749 seconds | 939 seconds | 976 seconds |
| Peak memory of the largest single process | 6,295,576 KiB, which is 6.0 GiB | 6,296,716 KiB, which is 6.0 GiB | 6,296,300 KiB, which is 6.0 GiB | 6,295,092 KiB, which is 6.0 GiB | 6,296,984 KiB, which is 6.0 GiB |
| SHA-256 of `antt` | `db6338550f00bbfe003f36f2dd62b6e70a6ee3c759cdd569335ab763299c853a` | `c3d0705cbf1d3504476573e2cfb597a61d7e4c96e93bf889bdcaf8a9cad948f5` | `aa429237086d1497849e850b362d50de67608709ef7aa66f37411a7702e98e3f` | `54c1b8eaf744870add87cb81374ccb96611491558653e618fb2626b8c261e81b` | `5976ea153c05bb41a5913120d658997d182f062ff9c6bb27410a043b4658e9d2` |
| Run | [50668799626](https://github.com/cfigueiroa/guizo/actions/runs/50668799626) | [50671592443](https://github.com/cfigueiroa/guizo/actions/runs/50671592443) | [50681582448](https://github.com/cfigueiroa/guizo/actions/runs/50681582448) | [50741560487](https://github.com/cfigueiroa/guizo/actions/runs/50741560487) | [50809303892](https://github.com/cfigueiroa/guizo/actions/runs/50809303892) |
| Raw data | [measurements/antt-build-run-50668799626.json](../measurements/antt-build-run-50668799626.json) | [measurements/antt-build-run-50671592443.json](../measurements/antt-build-run-50671592443.json) | [measurements/antt-build-run-50681582448.json](../measurements/antt-build-run-50681582448.json) | [measurements/antt-build-run-50741560487.json](../measurements/antt-build-run-50741560487.json) | [measurements/antt-recheck-run-50809303892.json](../measurements/antt-recheck-run-50809303892.json) |

The fifth run is the step Build of the workflow `antt-recheck`, which runs the same script, `guizo/ci/antt-build.sh`. Its record keeps what the script printed under `build.metrics`, and the machine's facts under `machine`.

What these numbers are not:

- They are not the total memory of the build. The script records the largest process, and several compile at once. Upstream's 9 GiB may count them together.
- They are not a comparison with upstream's 15 minutes. Upstream does not name the machine behind that figure.
- They are not a spread. The five samples come from four processor models, and two samples of one model are too few to be one. The fourth and the fifth, each on a model of its own, took 24 and 29 percent longer than the mean of the first three, and nothing here says why.

A finding beside the timing: the five binaries have the same size and five different SHA-256 (MEASURED). The same sources and the same toolchain did not give the same bytes, not even on the same processor model. The cause was found on 2026-12-25. Two of these binaries, compared byte for byte, differ in one text, the time at which the allocator, mimalloc, was compiled, and in the addresses that move with it. `guizo/ci/antt-build.sh` now fixes that date with `SOURCE_DATE_EPOCH`, and three builds on three machines then gave the same SHA-256. So did two builds for ARM64, among themselves (MEASURED, [raw data](../measurements/antt-build-equal-runs-51745453169.json)). All of them ran in the same folder. The paths of the sources and of the crates were in the binary too, so `guizo/ci/antt-build.sh` now gives the compilers fixed names for both. Two builds in two folders of one machine, each with its own home for Cargo, then gave the same bytes, in 769 and 772 seconds (MEASURED, one run, [raw data](../measurements/antt-build-two-folders-run-51756445209.json)). Nothing is claimed about another system or another C compiler.

### On ARM64

Two runs, on 2026-12-21: the step Build of the ARM64 lane of `antt-recheck`, for the pull request that added that lane and for the one that names the processor of an ARM64 machine. Same command, sources and toolchain as above, and in each run the cache had no binary for ARM64.

Common to the two runs:

| Fact | Value |
|---|---|
| Kind of machine | Hosted runner of the label `ubuntu-24.04-arm`, a virtual machine on shared hardware, 4 logical processors, 15.6 GiB of memory, 3.0 GiB of swap, Ubuntu 24.04.5, Linux 7.0.0-1020-azure |
| Result | `antt` of 50,444,176 bytes and `antt-core` of 6,051,256 bytes |

Each run:

| Fact | First run | Second run |
|---|---|---|
| Processor | Not recorded: `guizo/ci/machine-facts.sh` then read only the line `model name` of `/proc/cpuinfo`, which Linux on ARM64 does not print. It asks `lscpu` when that line is missing since 2026-12-21. | Neoverse-V3 |
| Wall time | 563 seconds | 603 seconds |
| Peak memory of the largest single process | 9,657,144 KiB, which is 9.2 GiB | 9,655,600 KiB, which is 9.2 GiB |
| SHA-256 of `antt` | `e54abf581ba23cbab1cf1cb0c25166b20412e4ab2a25e25c831eec376e2b8ec1` | `5c76926af7b0899806195da6c658c08ac52176d4715a1273c0abb560f7a306b6` |
| Run | [50809549345](https://github.com/cfigueiroa/guizo/actions/runs/50809549345), job `recheck (arm64)` | [50836164735](https://github.com/cfigueiroa/guizo/actions/runs/50836164735), job `recheck (arm64)` |
| Raw data | [measurements/antt-recheck-run-50809549345-arm64.json](../measurements/antt-recheck-run-50809549345-arm64.json) | [measurements/antt-recheck-run-50836164735-arm64.json](../measurements/antt-recheck-run-50836164735-arm64.json) |

In both runs the largest process took about half as much memory again as on x86-64, 9.2 GiB against 6.0, and the build took between three quarters and four fifths of the mean time of the first three runs on x86-64. Two runs, of which only the second names its processor: an anecdote, and nothing here says why the two architectures differ. The two binaries have the same size and different SHA-256, as on x86-64.

## The bootstrap of the compiler

One run, started on 2026-12-20 and finished on 2026-12-21 at 00:24. By rule 3 below it is an anecdote: it shows that the bootstrap fits a free machine, and it is not a timing to compare against.

| Fact | Value |
|---|---|
| Command | `guizo/ci/bootstrap-resumable.sh` with a budget of 17,400 seconds. It runs the schedule of `rattle/bootstrap.sh`, stage by stage |
| Commit | `2638a3b6159cc5bd15488dbcab040915eb03ac52`, the head of `main` when the run started. It is `4c361a7ffdb15166c20cfe9c23dcdc07cc82d92f` since [the rewrite of 2026-12-20](VERIFICATION.md#the-rewrite-of-2026-12-20), with the same tree |
| Sources | The trees of `rattle/`, `antt/` and `x86-model/`, unchanged from the upstream base |
| Toolchain | `rustc 1.99.0-nightly (d453bdd8f 2026-08-14)`, the one upstream pins, with the target `x86_64-unknown-linux-musl` |
| Kind of machine | Hosted runner, a virtual machine on shared hardware, Ubuntu 24.04.5, Linux 7.0.0-1018-aws |
| Processor | Intel Xeon 6975P-C, 4 logical processors |
| Memory | 15.3 GiB, and swap raised from 3.0 GiB by 24 GiB before the build |
| Started from | Nothing. No state of an earlier run existed |
| Interrupted | No. One run, one attempt |
| Time waiting for a machine | 1,735 seconds, which is 29 minutes |
| Run | [50671801586](https://github.com/cfigueiroa/guizo/actions/runs/50671801586) |
| Raw data | [measurements/bootstrap-run-50671801586.json](../measurements/bootstrap-run-50671801586.json) |

Each stage, as `rattle/bootstrap.sh` describes it (DOCUMENTED UPSTREAM) and as the run timed it (MEASURED):

| Stage | What upstream says it is | Seconds |
|---|---|---|
| 0 | AnTT, which Cargo builds | 793 |
| 1 | A slow compiler with no prover, which AnTT builds | 11,061 |
| 2 | The whole compiler, which stage 1 builds | 2,038 |
| 3 | A dev build of the same, which stage 2 builds | 406 |
| 4 | The same at O3, which stage 3 builds | 232 |
| 5 | That again, which stage 4 builds. The two have to be equal, byte for byte | 152 |
| All | | 14,682, which is 4 hours, 4 minutes and 42 seconds |

The result:

| Fact | Value |
|---|---|
| Stages 4 and 5 | Equal. The script compares the two folders and stops if they differ |
| `rattle` | 111,869,920 bytes |
| SHA-256 of `rattle` | `f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0` |
| Kind of file | An ELF executable for x86-64, static-pie linked and not stripped, as `file` reads its header without running it |

What these numbers are not:

- They are not a timing. One sample on shared hardware says that the bootstrap fits, not how long it takes.
- They are not a comparison with upstream's four to six hours. Upstream names 12 cores and 32 GiB and no processor, and this machine had 4 logical processors and 15.3 GiB.
- They are not the memory the bootstrap needs. Peak memory was not recorded, and neither was the use of swap. Upstream documents one step of stage 1 at 17 GB (`rattle/reference/stage0/README.md`), which is more than the memory of this machine.
- They are not evidence that the compiler is right. No theorem covers it. The tests that upstream has for it ran with it on 2026-12-23: 4,392 passed, none failed, and three did not build, for a reason that is known ([TESTING.md](TESTING.md#what-runs-when-someone-asks-for-the-original-tests)). It has proved two small programs and refused a mistake in each ([SMALL_PROGRAM.md](SMALL_PROGRAM.md)).
- They said nothing about whether the build can be reproduced. A second build, resumed from a stopped run, later gave the same bytes: see [the resumed second build](#the-resumed-second-build).

### The second run, which did not finish

A second run was started from nothing on 2026-12-21 at 01:14, to build the compiler again and compare the two. Its budget of 320 minutes ran out in stage 2, and it built no compiler (MEASURED, one run).

| Fact | First run | Second run |
|---|---|---|
| Sources, toolchain and script | As in the table above | The same three trees, the same toolchain and the same blob of the script |
| Processor | Intel Xeon 6975P-C, 4 logical processors | Intel Xeon Platinum 8370C at 2.80 GHz, 4 logical processors |
| Memory | 15.3 GiB, and 24 GiB of added swap | 15.6 GiB, and 24 GiB of added swap |
| Kernel | Linux 7.0.0-1018-aws | Linux 7.0.0-1020-azure |
| Budget | 290 minutes | 320 minutes, the most the workflow accepts |
| Started from | Nothing | Nothing. It was started with `clean` set, and the step that restores a state did not run |
| Stage 0 | 793 seconds | 918 seconds |
| Stage 1 | 11,061 seconds | 16,432 seconds |
| Stage 2 | 2,038 seconds | Stopped after 1,849 seconds. It began with 1,850 seconds of the budget left |
| Stages 3 to 5 | 790 seconds | Not started |
| Compiler | Built | Not built |
| Time waiting for a machine | 1,735 seconds | 4 seconds |
| Run | [50671801586](https://github.com/cfigueiroa/guizo/actions/runs/50671801586) | [50706143396](https://github.com/cfigueiroa/guizo/actions/runs/50706143396) |
| Raw data | [measurements/bootstrap-run-50671801586.json](../measurements/bootstrap-run-50671801586.json) | [measurements/bootstrap-run-50706143396.json](../measurements/bootstrap-run-50706143396.json) |

What it shows, and what it does not:

- The first run is not a size to plan with. With the same sources, the same toolchain and the same kind of machine, stage 1 took 49 percent more time.
- A run at the speed of the second cannot finish inside 320 minutes. Stages 0 and 1 took 17,350 of the 19,200 seconds, and stages 2 to 5 took 2,828 seconds even on the faster machine. The workflow accepts no larger budget and stops the job at 350 minutes (VERIFIED by reading `.github/workflows/bootstrap-probe.yml`).
- The cause is not known, and it is not one step. Stage 1 printed the same 280 steps in the same order in both runs, and each kind of step took between 1.36 and 1.56 times as long in the second, the steps that run in batches and the ones that run alone (MEASURED, [the comparison, step by step](../measurements/bootstrap-stage1-steps.json)). The processor models differ and the hosts differ, and neither run recorded its peak memory or its use of swap.
- The script started a stage that it could not finish. Before one of stages 2 to 5 it asks for a reserve of 1,800 seconds, and stage 2 took 2,038 seconds on the faster machine. A larger reserve would have stopped the run before stage 2, with the same answer about the compiler: none.
- It said nothing about whether a second build gives the same bytes. The second run wrote no compiler. Its list of checksums holds the AnTT of stage 0, the three files of stage 1 and what stage 2 had written, and the first run has no list to compare them with.

### The resumed second build

The state of the second run was saved with stage 1 whole. [Run 50745791588](https://github.com/cfigueiroa/guizo/actions/runs/50745791588) went on from it on 2026-12-21: it kept that stage 1, built stage 0 again, and built stages 2 to 5 again from empty folders, on a third processor model. Its compiler has the size and the SHA-256 of the first, `f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0` (MEASURED). Then [run 50748933656](https://github.com/cfigueiroa/guizo/actions/runs/50748933656) restored the state of the first run, built none of stages 1 to 5, and wrote the list of checksums that the first run had not written.

| Fact | First build | Second build |
|---|---|---|
| Runs | One, [50671801586](https://github.com/cfigueiroa/guizo/actions/runs/50671801586) | Two: [50706143396](https://github.com/cfigueiroa/guizo/actions/runs/50706143396) built stages 0 and 1, and [50745791588](https://github.com/cfigueiroa/guizo/actions/runs/50745791588) built stages 0, 2, 3, 4 and 5 |
| Processor of stage 1 | Intel Xeon 6975P-C | Intel Xeon Platinum 8370C at 2.80 GHz |
| Processor of stages 2 to 5 | Intel Xeon 6975P-C | AMD EPYC 9V74, 4 logical processors, 15.6 GiB of memory |
| Stage 2 | 2,038 seconds | 2,238 seconds |
| Stage 3 | 406 seconds | 480 seconds |
| Stage 4 | 232 seconds | 254 seconds |
| Stage 5 | 152 seconds | 160 seconds |
| Compiler | 111,869,920 bytes | The same size and the same SHA-256 |
| List of checksums | 3,147 files | The same 3,147 files, each with the same checksum |
| Raw data | [measurements/bootstrap-run-50748933656.json](../measurements/bootstrap-run-50748933656.json), which holds the list | [measurements/bootstrap-run-50745791588.json](../measurements/bootstrap-run-50745791588.json) |

What it shows, and what it does not:

- The build gave the same bytes on these machines. Stage 1, built from nothing on two processor models, gave the same three files. Stages 2 to 5, built on two processor models, gave the same 3,141 files, the compiler among them.
- What this page expected was a HYPOTHESIS: that the checksum might differ because of what Cargo builds, since the four builds of the checker by the workflow `antt-build` differ in their bytes. It did not happen. The AnTT that stage 0 builds came out the same in the three runs that built it, on three processor models, and so did the image that the compilers of stage 2 and later are linked with. Why those builds repeat and the ones of `antt-build` do not is not known.
- It is not the uninterrupted second build. The compiler took two runs, and the header of `guizo/ci/bootstrap-resumable.sh` says to use a resumed run to measure, and to take a compiler one intends to trust from one uninterrupted run, compared with the checksum of a second one.
- It is not evidence that the compiler is right: two equal builds can share a mistake. What it has done since is on [SMALL_PROGRAM.md](SMALL_PROGRAM.md).
- Stages 2 to 5 took between 1.05 and 1.18 times the seconds of the first run, on another processor model. One sample each: an anecdote.

### The builds with a compiler for stage 1

On 2026-12-22 [run 51145470851](https://github.com/cfigueiroa/guizo/actions/runs/51145470851) of the workflow `compiler-correction` built the compiler three times, each time from other sources, with the compiler of the first build for stage 1 ([raw data](../measurements/compiler-correction-run-51145470851.json)). Upstream documents that way of building, in which the given compiler takes the place of AnTT in stage 1 and AnTT is built with fewer optimizations (`rattle/bootstrap.sh`). What the three compilers were built for, and what they said of the test, is in [TESTING.md](TESTING.md#what-runs-when-the-script-of-a-correction-of-the-compiler-changes).

| Fact | `control` | `without` | `with` |
|---|---|---|---|
| Sources | The base's | Those of `main`, with the correction of item 1440, and the test of item 21 | The same, and the correction of item 21 |
| Processor | AMD EPYC 9V74 | AMD EPYC 9V74 | AMD EPYC 7763 |
| Stage 0 | 389 seconds | 375 seconds | 462 seconds |
| Stage 1 | 8 seconds | 8 seconds | 10 seconds |
| Stage 2 | 1,147 seconds | 1,139 seconds | 1,649 seconds |
| Stage 3 | 478 seconds | 476 seconds | 1,001 seconds |
| Stage 4 | 253 seconds | 266 seconds | 325 seconds |
| Stage 5 | 160 seconds | 165 seconds | 197 seconds |
| All | 2,436 seconds | 2,432 seconds | 3,646 seconds |
| Least memory available, in stage 2 each time | 8.5 GiB | 9.0 GiB | 7.9 GiB |
| Swap in use | None | None | None |
| Compiler | 111,869,920 bytes, the given one byte for byte | 111,870,208 bytes | 111,874,304 bytes |

On 2026-12-23 [run 51238764848](https://github.com/cfigueiroa/guizo/actions/runs/51238764848) did the same again, with the corrections of items 376 and 193 in `main` too ([raw data](../measurements/compiler-correction-run-51238764848.json)).

| Fact | `control` | `without` | `with` |
|---|---|---|---|
| Sources | The base's | Those of `main`, with the corrections of items 1440, 376 and 193, and the test of item 21 | The same, and the correction of item 21 |
| Processor | Intel Xeon Platinum 8573C | AMD EPYC 9V74 | AMD EPYC 9V45 |
| Stage 0 | 485 seconds | 373 seconds | 324 seconds |
| Stage 1 | 10 seconds | 8 seconds | 7 seconds |
| Stage 2 | 1,385 seconds | 1,116 seconds | 959 seconds |
| Stage 3 | 531 seconds | 477 seconds | 342 seconds |
| Stage 4 | 315 seconds | 257 seconds | 202 seconds |
| Stage 5 | 208 seconds | 160 seconds | 137 seconds |
| All | 2,935 seconds | 2,391 seconds | 1,971 seconds |
| Least memory available, in stage 2 each time | 7.2 GiB | 7.3 GiB | 8.5 GiB |
| Swap in use | None | None | None |
| Compiler | 111,869,920 bytes, the given one byte for byte | 111,878,560 bytes | 111,882,656 bytes |

On the same day [run 51362889221](https://github.com/cfigueiroa/guizo/actions/runs/51362889221) built the compiler with the eight corrections of [record 0007](DECISIONS/0007-corrections-in-a-lot.md) too, on an Intel Xeon 6973P-C ([raw data](../measurements/compiler-correction-run-51362889221.json)). Stages 0 to 5 took 349, 7, 1,039, 387, 221 and 148 seconds, 2,152 in all, with 6.5 GiB of memory available at the least, in stage 2, and no swap in use. That compiler has 111,887,856 bytes. [Run 51406009938](https://github.com/cfigueiroa/guizo/actions/runs/51406009938) built it again on an Intel Xeon Platinum 8573C, in 2,461 seconds, and it came out the same, byte for byte ([raw data](../measurements/compiler-correction-run-51406009938.json)). It is the one of `v0.1.0-alpha.1`. [Run 51413503744](https://github.com/cfigueiroa/guizo/actions/runs/51413503744) built the compiler with the nineteen corrections on an AMD EPYC 9V74, in 2,476 seconds: 405, 8, 1,159, 477, 261 and 166 for stages 0 to 5, with 8.8 GiB of memory available at the least, in stage 2 ([raw data](../measurements/compiler-correction-run-51413503744.json)). [Run 51471456184](https://github.com/cfigueiroa/guizo/actions/runs/51471456184) built it again on an Intel Xeon 6973P-C, in 2,504 seconds, and it came out the same, byte for byte ([raw data](../measurements/compiler-correction-run-51471456184.json)). It is the one of `v0.1.0-alpha.2`. [Run 51615918986](https://github.com/cfigueiroa/guizo/actions/runs/51615918986) built the compiler with all 49 corrections on an AMD EPYC 9V74, in 2,410 seconds: 379, 8, 1,131, 473, 258 and 161 for stages 0 to 5, with 7.2 GiB of memory available at the least, in stage 2 ([raw data](../measurements/compiler-correction-run-51615918986.json)). It has 112,013,872 bytes. [Run 51659409108](https://github.com/cfigueiroa/guizo/actions/runs/51659409108) built it again on an AMD EPYC 9V45, in 2,000 seconds, and it came out the same, byte for byte ([raw data](../measurements/compiler-correction-run-51659409108.json)). It is the one of `v0.1.0-alpha.3`. On 2026-12-25 [run 51751805484](https://github.com/cfigueiroa/guizo/actions/runs/51751805484) built the compiler with five corrections more on an AMD EPYC 9V74, in 2,485 seconds: 395, 9, 1,168, 484, 263 and 166 for stages 0 to 5, with 8.4 GiB of memory available at the least, in stage 2 ([raw data](../measurements/compiler-correction-run-51751805484.json)). It has 112,026,256 bytes. On the same day [run 51763445580](https://github.com/cfigueiroa/guizo/actions/runs/51763445580) built the compiler with the first 61 corrections on an AMD EPYC 9V74, in 2,429 seconds: 385, 8, 1,138, 481, 256 and 161 for stages 0 to 5, with 7.4 GiB of memory available at the least, in stage 2 ([raw data](../measurements/compiler-correction-run-51763445580.json)). It has 112,044,176 bytes. [Run 51813720475](https://github.com/cfigueiroa/guizo/actions/runs/51813720475) built it again on the same model of processor, in 3,050 seconds, and it came out the same, byte for byte ([raw data](../measurements/compiler-correction-run-51813720475.json)). It is the one of `v0.1.0-alpha.4`.

Each machine was a hosted runner with 4 logical processors and 15.6 GiB of memory, and got 24 GiB of swap more before the build.

What it shows, and what it does not:

- With a compiler at hand, a build of changed sources fits a free hosted machine: twenty-three builds took between 32 and 61 minutes, on six models of processor. Upstream documents about 45 minutes (`rattle/README.md:62`).
- It does not show what a correction costs. The models of processor differ, and one sample of each is an anecdote.
- Its stages 0 to 2 are not those of a bootstrap from nothing. Stage 0 is less optimized, and AnTT builds no stage 1. Stage 2 took about half of the 2,238 seconds of [the resumed second build](#the-resumed-second-build) on the same model of processor. That the compiler of stage 1 is a faster one, because the given compiler built it, is a HYPOTHESIS.
- It says nothing about the memory of stage 1 from nothing, which is where upstream documents 17 GB.
- It does not make the compilers right. The given compiler is trusted, and no stage has a theorem (DOCUMENTED UPSTREAM, `rattle/bootstrap.sh:15`).

## The compiler to download

Each pre-release was packed on a hosted machine with 4 logical processors, and tried there and in three containers on others (MEASURED, one run of each): `v0.1.0-alpha.1` on 2026-12-23 by [run 51411956814](https://github.com/cfigueiroa/guizo/actions/runs/51411956814) ([raw data](../measurements/toolchain-run-51411956814.json)), `v0.1.0-alpha.2` on 2026-12-24 by [run 51479917455](https://github.com/cfigueiroa/guizo/actions/runs/51479917455) ([raw data](../measurements/toolchain-run-51479917455.json)), `v0.1.0-alpha.3` on the same day by [run 51671002521](https://github.com/cfigueiroa/guizo/actions/runs/51671002521) ([raw data](../measurements/toolchain-run-51671002521.json)), and `v0.1.0-alpha.4` on 2026-12-25 by [run 51823316823](https://github.com/cfigueiroa/guizo/actions/runs/51823316823) ([raw data](../measurements/toolchain-run-51823316823.json)). One sample of each does not show that one is faster than another.

| What | `v0.1.0-alpha.1` | `v0.1.0-alpha.2` | `v0.1.0-alpha.3` | `v0.1.0-alpha.4` |
|---|---|---|---|---|
| The archive, packed with zstd | 313,741,705 bytes | 313,746,548 bytes | 313,731,988 bytes | 313,731,994 bytes |
| The same, packed with gzip | 633,022,305 bytes | 633,010,796 bytes | 632,985,894 bytes | 632,988,497 bytes |
| The recorded proofs, which only a checkout needs | 573,777,953 bytes | 573,764,292 bytes | 573,692,672 bytes | 573,680,639 bytes |
| Installed | 3,275,348 KiB | 3,275,380 KiB | 3,275,128 KiB | 3,275,148 KiB |
| Proving the logic, the nine crates of the library and one small program | 657 seconds | 604 seconds | 568 seconds | 799 seconds |
| Compiling the library | 25 seconds | 23 seconds | 19 seconds | 27 seconds |
| `guizo prove` of the example that splits a price, on Ubuntu 24.04, Debian 12, Fedora 43 and Ubuntu 22.04 | 7, 4, 6 and 6 seconds | 6, 5, 4 and 5 seconds | 4, 5, 5 and 5 seconds | 6, 4, 5 and 5 seconds |
| `guizo check` of it, in the same order | There was none | 2, 1, 1 and 1 seconds | 1, 1, 2 and 1 seconds | 2, 2, 1 and 1 seconds |
| The first proof in a new checkout, with Bazel and the recorded proofs | 32 seconds | 29 seconds | 24 seconds | 29 seconds |

On 2026-12-23 [run 51421872861](https://github.com/cfigueiroa/guizo/actions/runs/51421872861) installed the first one from the release: on Debian 12 it took 15 seconds from the first byte of the script to a compiler that runs, on a machine of the forge, which is near the files. A home connection is slower.

## The programs that it makes, next to those of Rust and C

On 2026-12-25 [run 51784090132](https://github.com/cfigueiroa/guizo/actions/runs/51784090132) built the programs of [rattle-bench](https://github.com/CS21B043/rattle-bench/tree/c7b12ae7dd47), which other people wrote to compare Rattle, with the compiler that Guizo publishes, and ran them beside those that they wrote in Rust and C ([raw data](../measurements/outside-tests-run-51784090132.json)). The compiler proved each program safe before it wrote it.

| Fact | Value |
|---|---|
| Command | `guizo/ci/outside-tests.sh speed OUTPUT_FOLDER` |
| Commit | `6d796550e793265b870f45adeb3b57d4729c5ac4`, joined with `main` for the test as `8417bcbc26f34bc8705baecd8cc2d577aad4e132` |
| Machine | A hosted runner on shared hardware, AMD EPYC 9V74 80-Core Processor, 4 logical processors |
| Compilers | Guizo `v0.1.0-alpha.3`, `rustc 1.100.1 (20ddd0171 2026-11-25)`, `gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0` |
| Samples | 5 processes of each, in turns, with 5 repetitions in each. A process gives the time of its fastest one |

In milliseconds, the median of the processes, with the least and the most:

| Program and size | How it is written | Cores | Guizo | Guizo, with arithmetic that wraps | Rust | Rust, with checks for overflow | C |
|---|---|---|---|---|---|---|---|
| Distances between strings, 50 | Plain | 1 | 244.07 (243.54 to 244.12) | 164.45 (164.39 to 164.66) | 166.93 (166.79 to 166.99) | 162.45 (162.42 to 162.78) | 98.31 (98.22 to 98.32) |
| Distances between strings, 50 | Two rows | 1 | 153.87 (153.77 to 155.54) | 145.09 (144.99 to 147.09) | 137.94 (137.90 to 139.35) | 139.80 (139.73 to 141.15) | 94.55 (94.52 to 94.55) |
| Distances between strings, 200 | For speed | 1 | 85.22 (85.13 to 85.31) | Not there | 73.48 (73.39 to 73.50) | Not there | 73.31 (73.28 to 73.79) |
| Distances between strings, 200 | For speed | 4 | 37.26 (37.00 to 37.60) | Not there | 30.73 (30.66 to 31.09) | Not there | 30.53 (30.39 to 30.86) |
| Product of matrices, 256 | Plain | 1 | 15.34 (15.04 to 15.87) | 10.21 (10.00 to 10.99) | 12.88 (12.36 to 15.09) | 16.34 (16.31 to 16.78) | 12.49 (11.28 to 12.96) |
| Product of matrices, 256 | Plain, loops in a better order | 1 | 16.92 (16.89 to 17.28) | 1.58 (1.58 to 1.70) | 2.65 (2.65 to 2.66) | 13.44 (13.13 to 13.56) | 2.61 (2.45 to 2.61) |
| Product of matrices, 1024 | For speed | 1 | 29.28 (28.89 to 30.29) | Not there | 27.25 (26.92 to 27.67) | Not there | 438.73 (438.39 to 439.60) |
| Product of matrices, 1024 | For speed | 4 | 15.86 (14.93 to 16.01) | Not there | 14.77 (14.34 to 14.83) | Not there | 209.08 (208.88 to 209.09) |

What it shows, and what it does not:

- Guizo's programs were slower than Rust's in every row where both are written in the same way. Written for speed, the product of matrices took 7 percent more, and the distances between strings 16 percent more on one core and 21 on four.
- The plain product with its loops in a better order took 6.4 times as long as Rust's. The cause is the check for overflow, which an optimized build of Rust leaves out: with it, Rust took 5.1 times as long too. With arithmetic that wraps, Guizo took 1.58 ms, and Rust 2.65. A proof that a sum can't overflow does not take the check away, and nobody has shown here what that would give.
- A program of Guizo has 227,448 and 254,920 bytes, one of Rust with its library about 4.6 million, and one of C, which finds its library on the system, about 21,000. These are not the same kind of file.
- Written for speed, the product of matrices uses vector instructions by hand in Guizo and in Rust. The one in C does so only when it is told that the processor has them, and here it was not, so that row says nothing about C.
- Two programs that others chose are no picture of a language. There is nothing here about memory, input and output, or a program of any size.
- On another machine it is not the same, but alike. [Run 51796735420](https://github.com/cfigueiroa/guizo/actions/runs/51796735420), of the same day, had an AMD EPYC 7763 ([raw data](../measurements/outside-tests-run-51796735420.json)). Written for speed, Guizo took 6 to 25 percent more than Rust there, and written plainly 1.10 to 1.62 times as long, and 6.7 times with the loops in the better order.
- The machines are shared. The workflow `outside-tests` measures again each week, and a slow result fails nothing.

## What other people measured

Three projects of other people measured the compiler of the base, `3237c1496`, each on its own machine, and published their programs and raw data. The numbers are theirs, and here they are HYPOTHESIS. This project has repeated only the comparison of CS21B043, with a later version of its programs and [in the section above](#the-programs-that-it-makes-next-to-those-of-rust-and-c). They were read on 2026-12-23, and each answers something that upstream aims for (`README.md:11`) or that a reader wants to know before a port.

| Question | What they found | Who |
|---|---|---|
| Is a debug build ten times as fast as Rust's? | Not on one core: `rustc` took 6.5 to 7.3 times as long, for files of 131 to 110,316 lines. On 8 cores it took 24 times as long for the largest | [doxa-labs](https://github.com/doxa-labs/rattle-coffee-bench/tree/96ae894abc97) |
| The same | Cargo took 7.24 times as long for 100,000 lines: 4,086.4 ms against 564.7 | [weklund](https://github.com/weklund/rattle-bench/tree/43e22aeb2533) |
| Is it less than 100 ms from an edit to a program? | Yes: 1.3 to 15 ms, where `cargo build` took 58 to 1,592 | doxa-labs |
| The same | Yes: 49.0 ms, where Cargo took 1,353.0 | weklund |
| How long does a proof take? | 27 seconds for 110,316 lines, about 7,900 functions whose memory safety was proved, on 96 cores. After an edit it took as long again | doxa-labs |
| Is the program as fast as Rust's? | A simple loop over `i32` can be much slower: 8.4 times Rust's time for a product of matrices. The dialect checks each addition for overflow, which an optimized build of Rust does not, and the checked loop has no vector instruction. With wrapping arithmetic it was faster than Rust's default build | [CS21B043](https://github.com/CS21B043/rattle-bench/tree/54d74d4a19c0) |
| And when it is written for speed? | Within 1 to 6% of Rust with AVX2 intrinsics, from 256 to 2,048 rows, on one core and on four, without `unsafe` | CS21B043 |
| Is the allocator as fast? | 4 million small vectors took 22.44 ms against 0.66. That is less than a nanosecond for each, so Rust's compiler probably left the allocations out | weklund |
| The same | Faster with 1,000,000 blocks alive in each of 1 to 96 threads: 0.36 to 0.66 of the time of Rust with glibc's `malloc` | doxa-labs |

## What the workflows measure

`antt-build` records wall time and peak memory of the build and uploads them as `metrics.json` with the machine's facts. It builds only when the sources of the checker or the build script change, and reuses the binary otherwise, so most of its runs measure nothing new. `antt-recheck` runs the same script when it has no binary of the same sources: always on the schedule, by hand with `clean`, and on ARM64, for which no cache holds a binary. `bootstrap-probe` records the time of every stage it completes, the checksum of the compiler and, since the second run, the checksum of every file the stages wrote. Since 2026-12-21 its script also records, for each stage, the memory available at the start and at the least, the most swap in use, the pages read from and written to swap, and the time the processes waited for memory, in `memory.tsv`. It does not begin one of stages 2 to 5 without 1.5 times the seconds that stage took in the first run, and with the input `stage0_limit_seconds` a run that builds from nothing gives up after a slow stage 0, saves no state, and with `retry_runs` starts the same run again, on whatever machine the forge hands out next. No run has used these two inputs yet. The memory of each stage was recorded for the first time on 2026-12-22, by the workflow `compiler-correction`, which runs the same script with a compiler for stage 1 ([the builds with a compiler for stage 1](#the-builds-with-a-compiler-for-stage-1)). `bootstrap-probe` takes the state of the last run of the same sources unless it is started with `clean`, and only a run that started from nothing measures a build. A figure enters this page with a link to its run and with its raw data committed under `guizo/measurements`, because the forge deletes a run's files after 90 days. The fields of a record of `bootstrap-probe` that come from the run, and not its prose, are drafted by `python3 guizo/tools/run.py bootstrap-record` from the log of the run, its artifact and the JSON the forge gives for it, and `--compare` checks a written record against the draft. The record of a job of `antt-recheck` is drafted the same way by `python3 guizo/tools/run.py recheck-record`, which also reads in the log where the binaries came from. `small-program` records the seconds, the exit status and the least memory available of each of its steps, and keeps Bazel's profiles.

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
- Bootstrap: the checksum of an uninterrupted second build, against the first two, with the memory and the swap of each stage, which the script records since 2026-12-21.
- The first ported primitive against its original, on the same machine and inputs.
