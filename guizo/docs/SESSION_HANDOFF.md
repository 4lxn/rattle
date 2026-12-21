# Session handoff

For whoever picks the work up next, person or agent. It says where things stand and what to do first. [STATUS.md](STATUS.md) is the source of truth for the state. This page is the short path into it.

Last update: 2026-12-21. Dates and times are UTC.

## Where things stand

- The fork exists and is identical to its base except for the fork's own paths and one declared change to `AGENTS.md`.
- The foundation is merged: pull request 1 went into `main` on 2026-12-20. Its merge commit was `2638a3b61` and is `4c361a7ff` since the history of `main` was rewritten that day ([VERIFICATION.md](VERIFICATION.md#the-rewrite-of-2026-12-20)). `main`, `upstream-main` and the tags `rattle-base-*` are protected by rules on the forge.
- The checker was built from source in continuous integration three times.
- The compiler was built once. [Run 50671801586](https://github.com/cfigueiroa/guizo/actions/runs/50671801586) of `bootstrap-probe` went through the six stages from nothing, without interruption, in 4 hours and 5 minutes on a free hosted machine, and stages 4 and 5 came out equal (MEASURED, one run). The record is [measurements/bootstrap-run-50671801586.json](../measurements/bootstrap-run-50671801586.json) and the page is [BENCHMARKS.md](BENCHMARKS.md#the-bootstrap-of-the-compiler).
- That compiler is not confirmed. Nobody has run the binary outside the run that built it, the second build that would confirm its checksum had not finished when this page was written, and peak memory was not recorded.
- The first proof is written: a model of an anti-replay window, in [guizo/proofs/replay-window](../proofs/replay-window/README.md). A run that built the checker from source accepted it, so its statements are FORMALLY PROVEN by the project's definition ([VERIFICATION.md](VERIFICATION.md#the-evidence)). They are statements about a model: no program follows it.
- Nothing in the language has changed.

## In flight

| Item | State | Next action |
|---|---|---|
| [Run 50706143396](https://github.com/cfigueiroa/guizo/actions/runs/50706143396) of `bootstrap-probe`, the second build | Started by hand on 2026-12-21 at 01:14 with `clean` set, on commit `faae56b83`, which is `a63633df1` since the rewrite of history, with the same tree. It began within seconds. Its limit is 320 minutes, against 290 in the first run: the first reached stage 5 with 2,870 seconds left, and the script wants 1,800 before it starts a stage. The first run took 4 hours and 7 minutes as a job. | Read it once, when it has ended. It is a second build only if its record opens with `stage1-work fresh` and `starting at stage 1` and it was not interrupted. Compare its `rattle.sha256` with `f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`, and record the run under `guizo/measurements`, in [STATUS.md](STATUS.md) and in [BENCHMARKS.md](BENCHMARKS.md), whatever the answer. Read [DECISIONS/0005](DECISIONS/0005-continuous-integration-without-cost.md) before trusting anything it produces. |
| If the two checksums differ | Not known yet. | The record of the second run has `files.sha256`, the checksum of every file the stages wrote. The first run has no such list. Its state is saved on the forge as a cache with the key `bootstrap-26714e60ec36d293313168bbd0eb48db-50671801586`, and a run on `main` without `clean` should restore it and write the list for it (HYPOTHESIS, not tried). Look first at what Cargo built: [BENCHMARKS.md](BENCHMARKS.md#the-bootstrap-of-the-compiler) says why. |
| The built compiler | Never run outside the run that built it. The binary of the first run is among that run's files, which the forge keeps for 90 days from 2026-12-21. | Run it in continuous integration on a small program, first without proofs as `rattle/README.md` shows under "Building without proofs". Record what it does. Then try the two documented test commands. |
| The statements of the first proof | Read by their author and, on 2026-12-21, by a second AI agent of the same kind, which tried to refute them. It found no false statement and corrected the wording of five pages ([its record](../proofs/replay-window/README.md#the-second-reading)). | A reader of another kind: a person, or an agent of another family. Two comments in `guizo/proofs/replay-window/src/Lib.antt` are loose, and the record says which. Correct them with the next change to that file, which asks for a new run that builds the checker. |
| The broken versions of the model | Eight are a gate in `antt-build` since 2026-12-21: `guizo/ci/antt-broken.sh` applies each to a copy of the project, and the checker must refuse it for the reason its file names. | A new proof project needs at least one broken version, or the gate fails. The table of [the page](../proofs/replay-window/README.md#the-broken-versions) also says which theorems each broken version keeps, and nothing enforces that half: a second file for each version could. |
| The next proofs | Not started. | The ring of blocks of RFC 6479, proved to answer as the model does. Then counters of a fixed width. |
| The bytes of the checker | Three builds of the same sources gave three different binaries of the same size. | Find the cause before anything is said about reproducible builds. |
| Inventory | All eight topics are written. Only topic 02 has been reviewed by a second reader, who corrected 13 of 74 claims. | Review topics 01 and 03 to 08 the same way: one adversarial reader per file, who fixes the file in place and ends it with a `Review` section. Then update [inventory/README.md](inventory/README.md) and every page that cites the inventory. |
| Research notes | Skeletons. | Redo the two surveys under the rules of [RESEARCH.md](RESEARCH.md). |

## First commands

```sh
git fetch --all --prune
git status
python3 -W error -m unittest discover -s guizo/tools/tests
python3 guizo/tools/run.py registry-check
python3 guizo/tools/run.py provenance-check --worktree
python3 guizo/tools/run.py leak-scan --worktree
python3 guizo/tools/run.py identity-check
python3 guizo/tools/run.py docs-check --worktree
guizo/ci/antt-smoke-selftest.sh
guizo/ci/antt-proofs-selftest.sh
guizo/ci/antt-broken-selftest.sh
```

To check the proofs themselves, take the checker from the artifact of a run of `antt-build` and run `guizo/ci/antt-proofs.sh PATH_TO_ANTT` and `guizo/ci/antt-broken.sh PATH_TO_ANTT` on Linux. A proof under work is checked the same way, from its folder, with `antt check src`.

## Things that will bite you

- The tree does not check out on Windows: four paths are invalid there, and 1,281 symbolic links become text files without symlink support. Use Linux for anything that builds or checks a proof.
- A partial checkout that is meant to check a proof needs `antt/lib` and the five folders `antt/third_party/*/lib` that its symbolic links point into: `batteries`, `cubical`, `lean4`, `mathlib` and `redtt`.
- On Windows, a work tree made from a partial checkout can start with the four invalid paths staged as deleted. Take them out of the index before the first commit. The provenance guard reports them.
- On a fork, the forge's command line tool defaults to the parent repository. Always name this repository explicitly when opening a pull request, and never open one upstream.
- `upstream-main` never receives a commit of the fork. Do not rebase or force push `main` or `upstream-main`.
- The history of `main` was rewritten once, on 2026-12-20, by the owner's decision. The records and the pages of the runs name commits that are no longer ancestors of `main`: the table in [VERIFICATION.md](VERIFICATION.md#the-rewrite-of-2026-12-20) maps them. A clone or a branch made before that day has to be moved onto the new history before it is merged, or it brings the old commits back. `identity-check` refuses such a branch: it fails on any commit after the upstream base whose author or committer address is outside the domains of the policy. Merge a pull request with `gh pr merge --author-email` and an address the policy allows: a merge commit that the forge writes with another address fails the check only on the push, when it is already public.
- A cached build result is not evidence. Rebuild from source before recording a number or a proof.
- A run of `antt-build` that found a cached binary did not build the checker, and its summary says so. To record a proof as FORMALLY PROVEN, start the workflow by hand with `clean` set and cite that run.
- In a run started by a pull request, the commit printed in the summary is the forge's trial merge of the branch, not the head of the branch.
- A workflow started by hand can wait long for a machine. On 2026-12-20 two of them waited 29 and 35 minutes, while runs started by a push or by a pull request began within seconds. A third, started by hand on 2026-12-21, began within seconds too (MEASURED, cause UNKNOWN).
- `bootstrap-probe` takes the state that the last run of the same sources saved. After a complete run that is every stage: started without `clean`, it builds none of stages 1 to 5 and reports the checksum of the compiler it was handed (VERIFIED by reading `guizo/ci/bootstrap-resumable.sh`, no such run was made). To compare two builds, start the second with `clean` set.
- A definition in AnTT is closed. A proof that computes through one names it in an `unfolding` clause, and outside the module of the definition that works only if it was declared `unfoldable pub` or `abbrev pub` (DOCUMENTED UPSTREAM, `skills/antt/SKILL.md`).
- The compiler binary must exist at `rattle/build/rattle` before any Bazel command works, and building it takes hours. Check before you start. Continuous integration built one, which is among the files of run 50671801586 and is not confirmed yet.

## Decisions waiting for the owner

| Decision | Why it waits |
|---|---|
| A machine for the compiler's tests | The bootstrap no longer waits for one: a free machine finished it. The two test commands are documented at 32 GiB of memory and 100 GB of disk, which is more than the free machine has, and a bigger machine may cost money. The free machine has not been tried on them. |
| The copyright holder line of the fork's files | See [DECISIONS/0003](DECISIONS/0003-licence-and-notices.md). |

## What not to do

Everything in [the rules of the fork](../AGENTS.md), and in particular: do not weaken a check to get a green build, do not call anything verified or proven that this project has not verified or proven, and do not publish a secret or a person's data.
