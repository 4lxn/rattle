# Session handoff

For whoever picks the work up next, person or agent. It says where things stand and what to do first. [STATUS.md](STATUS.md) is the source of truth for the state. This page is the short path into it.

Last update: 2026-12-22. Dates and times are UTC.

## Where things stand

- The fork exists and is identical to its base except for the fork's own paths and one declared change to `AGENTS.md`.
- The foundation is merged: pull request 1 went into `main` on 2026-12-20. Its merge commit was `2638a3b61` and is `4c361a7ff` since the history of `main` was rewritten that day ([VERIFICATION.md](VERIFICATION.md#the-rewrite-of-2026-12-20)). `main`, `upstream-main` and the tags `rattle-base-*` are protected by rules on the forge.
- The checker was built from source in continuous integration seven times: four times by `antt-build` and three times by `antt-recheck`, twice on Linux on ARM64.
- The compiler was built once. [Run 50671801586](https://github.com/cfigueiroa/guizo/actions/runs/50671801586) of `bootstrap-probe` went through the six stages from nothing, without interruption, in 4 hours and 5 minutes on a free hosted machine, and stages 4 and 5 came out equal (MEASURED, one run). The record is [measurements/bootstrap-run-50671801586.json](../measurements/bootstrap-run-50671801586.json) and the page is [BENCHMARKS.md](BENCHMARKS.md#the-bootstrap-of-the-compiler).
- A second build gave the same bytes. [Run 50745791588](https://github.com/cfigueiroa/guizo/actions/runs/50745791588) went on from the interrupted second run: it kept the stage 1 that run had built from nothing, and built stages 2 to 5 again on a third processor model. Its compiler has the SHA-256 of the first, and the lists of checksums of the two builds agree on all 3,147 files (MEASURED, [record](../measurements/bootstrap-run-50745791588.json)). The list of the first build was written afterwards by [run 50748933656](https://github.com/cfigueiroa/guizo/actions/runs/50748933656), which built none of stages 1 to 5 ([record](../measurements/bootstrap-run-50748933656.json)). The second build is a resumed one, and peak memory was not recorded.
- The compiler has proved a small program. On 2026-12-22 [run 51049929291](https://github.com/cfigueiroa/guizo/actions/runs/51049929291) proved and ran upstream's `cat`, with Rattle's logic and seven of the nine crates of the library below it, and refused the same program with one mistake (MEASURED, one run, [page](SMALL_PROGRAM.md), [record](../measurements/small-program-run-51049929291.json)).
- The first proof is written: a model of an anti-replay window, in [guizo/proofs/replay-window](../proofs/replay-window/README.md). A run that built the checker from source accepted it, so its statements are FORMALLY PROVEN by the project's definition ([VERIFICATION.md](VERIFICATION.md#the-evidence)). They are statements about a model: no program follows it.
- The tests that four upstream items give ran in continuous integration on a copy of the base's sources ([run 50800908227](https://github.com/cfigueiroa/guizo/actions/runs/50800908227), [record](../measurements/upstream-tests-run-50800908227.json)): the reports of items 193, 376 and 1440 were reproduced, and the test of pull request 174 cannot fail on the base ([note 04](research/04-upstream-defects-in-the-fork.md#four-items-tested)).
- Nothing in the language has changed.

## In flight

| Item | State | Next action |
|---|---|---|
| An uninterrupted second build | Not done. The one attempt, [run 50706143396](https://github.com/cfigueiroa/guizo/actions/runs/50706143396), needed more than its 320 minutes: stages 0 and 1 took 17,350 seconds on its machine. The script now records memory and swap for each stage, reserves 1.5 times the measured seconds before each of stages 2 to 5, and can give up after a slow stage 0 (`stage0_limit_seconds`) and start again (`retry_runs`). | Start `bootstrap-probe` on `main` with `clean`, `budget_minutes` 320, `stage0_limit_seconds` 850 and `retry_runs` 6. The limit of 850 is a HYPOTHESIS: stage 0 took 793 seconds on the machine that finished and 918 on the one that did not, and 805 and 799 on two machines that built only part of the stages. Read each run once, when it has ended, and record it whatever it gives. |
| The built compiler | It proved a small program of upstream and refused a mistake in it on 2026-12-22 ([SMALL_PROGRAM.md](SMALL_PROGRAM.md)). The tests that upstream has for it have not run. The binary is among the files of runs 50671801586, 50745791588 and 50748933656, which the forge keeps for 90 days from 2026-12-21. | Keep the binary where it does not expire. Write a program of the fork's own in a folder of the fork, as `rattle/tests/outside` shows. Then try the two documented test commands. |
| The statements of the first proof | Read by their author and, on 2026-12-21, by a second AI agent of the same kind, which tried to refute them. It found no false statement and corrected the wording of five pages ([its record](../proofs/replay-window/README.md#the-second-reading)). | A reader of another kind: a person, or an agent of another family. Two comments in `guizo/proofs/replay-window/src/Lib.antt` are loose, and the record says which. Correct them with the next change to that file, which asks for a new run that builds the checker. |
| The broken versions of the model | Eight are a gate in `antt-build` since 2026-12-21: `guizo/ci/antt-broken.sh` applies each to a copy of the project, and the checker must refuse it for the reason its file names. | A new proof project needs at least one broken version, or the gate fails. The table of [the page](../proofs/replay-window/README.md#the-broken-versions) also says which theorems each broken version keeps, and nothing enforces that half: a second file for each version could. |
| The proofs of the base | AnTT's standard library was checked again by the proved kernel with a checker built in the same run three times: in [run 50809303892](https://github.com/cfigueiroa/guizo/actions/runs/50809303892), on `main` on x86-64, and in the ARM64 lanes of [run 50809549345](https://github.com/cfigueiroa/guizo/actions/runs/50809549345) and [run 50836164735](https://github.com/cfigueiroa/guizo/actions/runs/50836164735). All three passed, with their controls refused, and are recorded under `guizo/measurements`. Rattle's logic and seven of the nine crates of its library were checked once, on 2026-12-22, by the checker inside the built compiler ([SMALL_PROGRAM.md](SMALL_PROGRAM.md)). | A workflow that proves the whole library when it changes, with the crates `arena` and `bump`, which no run has reached. Each weekly run of `antt-recheck` builds the checker again: record its two jobs with `recheck-record`, as below. |
| The next proofs | Not started. | The ring of blocks of RFC 6479, proved to answer as the model does. Then counters of a fixed width. |
| The bytes of the checker | Seven builds of the same sources gave seven different binaries: the five on x86-64 have one size, and the two on ARM64 another. | Find the cause before anything is said about reproducible builds. |
| Inventory | All eight topics are written. Five have been reviewed in full by a second reader: topic 02, where 13 of 74 claims were corrected, and topics 03, 04, 05 and 06, on 2026-12-21, where a reader of another model family was asked by ranges of lines. For topic 04 it returned 351 claims and called 75 of them wrong or imprecise; each was checked at its source, and 68 led to 51 corrections. For topic 03 it returned 380 claims and called 81 wrong or imprecise; 66 led to 46 corrections. For topic 06 it returned 493 claims and called 133 wrong or imprecise; 132 led to 105 corrections. For topic 05 it returned 456 claims and called 87 wrong or imprecise; 86 led to 70 corrections. Topic 08 has been reviewed in part: its reader returned 31 claims, and the 12 it did not confirm were checked at their source and corrected. | Review topics 01 and 07, and the rest of topic 08, the same way: one adversarial reader per file, read-only and asked by ranges of lines so that every bullet and table row comes back. The review of topic 01 was offered to a contributor in [issue 54](https://github.com/cfigueiroa/guizo/issues/54) on 2026-12-21, so ask there before you start it. Open each claim that it does not confirm at its source, then correct the file in place and end it with a `Review` section. Compare the new wording with the sources once more before the commit: for topic 05, 18 of the 96 changed lines needed another correction. Then update [inventory/README.md](inventory/README.md) and every page that cites the inventory. Every citation of the inventory now names a file of the tree and lines inside it, which `guizo-checks` enforces. Start each review with `python3 guizo/tools/run.py citation-check --out findings.jsonl`: its candidates are the quoted texts that are not where they are cited, 98 on 2026-12-21. |
| Research notes | Notes 01 and 02 are skeletons. Note 03, the read of the upstream tracker, is done: one line per item, each a HYPOTHESIS. Note 04 looked in the fork's tree for all 34 defects of the first four kinds, by reading only: 22 reports have their cause or their claim there, at the lines the note gives. The tests that four of them give ran in continuous integration on 2026-12-21, by the workflow `upstream-tests`. | [DECISIONS/0006](DECISIONS/0006-upstream-corrections.md) says which corrections the fork takes, in what order and with what proof. Start with item 1440 in a pull request of its own, which turns its case in `upstream-tests` into a check and makes the workflow compare each run with the record. Redo notes 01 and 02 under the rules of [RESEARCH.md](RESEARCH.md). |

## First commands

```sh
git fetch --all --prune
git status
python3 -W error -m unittest discover -s guizo/tools/tests
python3 guizo/tools/run.py registry-check
python3 guizo/tools/run.py provenance-check --worktree
python3 guizo/tools/run.py leak-scan --worktree
python3 guizo/tools/run.py leak-scan --commits
python3 guizo/tools/run.py identity-check
python3 guizo/tools/run.py docs-check --worktree
python3 guizo/tools/run.py windows-paths --worktree
python3 guizo/tools/run.py citation-check --worktree
guizo/ci/antt-smoke-selftest.sh
guizo/ci/antt-proofs-selftest.sh
guizo/ci/antt-broken-selftest.sh
guizo/ci/small-program-selftest.sh
```

To check the proofs themselves, take the checker from the artifact of a run of `antt-build` and run `guizo/ci/antt-proofs.sh PATH_TO_ANTT` and `guizo/ci/antt-broken.sh PATH_TO_ANTT` on Linux. A proof under work is checked the same way, from its folder, with `antt check src`.

To draft the record of a run of `bootstrap-probe`, take its log with `gh run view RUN --log`, its artifact with `gh run download RUN`, and its JSON with `gh run view RUN --json url,event,attempt,headBranch,headSha,createdAt,conclusion,jobs`, then run `python3 guizo/tools/run.py bootstrap-record --log LOG --artifact FOLDER --run-json JSON`, where `FOLDER` is the one that holds `guizo-bootstrap`. The prose of the record is written by hand, and `--compare RECORD` checks the record against the draft.

To record a run of `upstream-tests`, take its three artifacts with `gh run download RUN` and its JSON with `gh run view RUN --json databaseId,url,headSha,headBranch,event,createdAt,conclusion,workflowName`, then run `python3 guizo/tools/run.py upstream-tests FOLDER... --run-json JSON --out guizo/measurements/upstream-tests-run-RUN.json`, where each `FOLDER` holds the `facts.tsv` of one case.

To record a job of `antt-recheck`, take its log with `gh run view --job JOB_ID --log`, its artifact with `gh run download RUN -n ARTIFACT`, and the JSON of the run with `gh run view RUN --json databaseId,url,headSha,headBranch,event,createdAt,conclusion,workflowName,jobs`, then run `python3 guizo/tools/run.py recheck-record --log LOG --artifact FOLDER --run-json JSON --job "JOB_NAME" --lane LANE --out guizo/measurements/antt-recheck-run-RUN.json`, with `-arm64` before `.json` for the ARM64 lane. `--compare RECORD` checks a written record against the draft.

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
