# Benchmarks

## State

This project has run no benchmark. Every performance figure in its documents is DOCUMENTED UPSTREAM and cites where upstream states it.

| Figure | Value | Label | Source |
|---|---|---|---|
| Bootstrap of the compiler | Four to six hours on 12 cores with 32 GiB | DOCUMENTED UPSTREAM | `rattle/README.md:55` |
| First build of the logic and standard library with an existing compiler | About 5 minutes on 12 cores | DOCUMENTED UPSTREAM | `rattle/README.md:38` |
| The compiler's tests | About 90 and 45 minutes on 12 cores | DOCUMENTED UPSTREAM | `rattle/README.md:66` |
| Build of AnTT on a hosted machine | Pending the first run of `antt-build` | UNKNOWN | |

The inventory found thin evidence for upstream's claims about the speed of compiled code: one suite with results labelled preliminary and no committed raw timings ([inventory/03-backend-bootstrap-tcb.md](inventory/03-backend-bootstrap-tcb.md), not reviewed yet).

## What the workflows measure

`antt-build` records wall time and peak memory of the build and uploads them as `metrics.json` with the machine's facts. `bootstrap-probe` records the time of every stage it completes. These become MEASURED figures here once a run exists, each with a link to its run.

## Rules for a number

1. **Performance by measurement.** No figure enters a document without the command, the commit, the machine and the raw output.
2. **Name the machine.** Processor model, core count, memory, kernel and whether it was shared.
3. **Report the spread.** At least five runs for a timing, with minimum, median and maximum. One run is an anecdote and is labelled as one.
4. **Compare like with like.** Same source, same inputs, same flags, and the baseline measured in the same session.
5. **Keep the raw data.** Committed or attached to the run, so the number can be recomputed.
6. **A regression is a finding.** It is recorded, not explained away.
7. **Speed never buys back safety.** A faster result that weakens a proof, a check or a constant time property is not an improvement. See the order of priorities in the [charter](PROJECT_CHARTER.md).

## What will be measured first

- Build of the checker: time and memory, per commit.
- Bootstrap: time per stage, once a machine can finish it.
- The first ported primitive against its original, on the same machine and inputs.
