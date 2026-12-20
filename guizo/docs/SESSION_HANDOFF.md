# Session handoff

For whoever picks the work up next, person or agent. It says where things stand and what to do first. [STATUS.md](STATUS.md) is the source of truth for the state. This page is the short path into it.

Last update: 2026-12-20.

## Where things stand

- The fork exists and is identical to its base except for the fork's own paths and one declared change to `AGENTS.md`.
- The foundation is merged: pull request 1 went into `main` on 2026-12-20 as commit `2638a3b61`. `main`, `upstream-main` and the tags `rattle-base-*` are protected by rules on the forge.
- The checker was built from source in continuous integration three times. No compiler has been built.
- The first proof is written: a model of an anti-replay window, in [guizo/proofs/replay-window](../proofs/replay-window/README.md). A run that built the checker from source accepted it, so its statements are FORMALLY PROVEN by the project's definition ([VERIFICATION.md](VERIFICATION.md#the-evidence)). They are statements about a model: no program follows it.
- Nothing in the language has changed.

## In flight

| Item | State | Next action |
|---|---|---|
| Run 50671801586 of `bootstrap-probe` | Started by hand on `main` on 2026-12-20. It waited 29 minutes for a machine. Its limit is 290 minutes. | Read it. Record how far it got and the time of each stage in [STATUS.md](STATUS.md) and [BENCHMARKS.md](BENCHMARKS.md), with the raw data under `guizo/measurements`. It is experimental: read [DECISIONS/0005](DECISIONS/0005-continuous-integration-without-cost.md) before trusting anything it produces. |
| The statements of the first proof | Reviewed by their author only. | A second, adversarial reader for `guizo/proofs/replay-window/src/Lib.antt`: does each statement say what its page claims? |
| The broken versions of the model | Eight were refused by the checker, by hand, once. | Make them a gate in continuous integration. |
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
python3 guizo/tools/run.py docs-check --worktree
guizo/ci/antt-smoke-selftest.sh
guizo/ci/antt-proofs-selftest.sh
```

To check the proofs themselves, take the checker from the artifact of a run of `antt-build` and run `guizo/ci/antt-proofs.sh PATH_TO_ANTT` on Linux. A proof under work is checked the same way, from its folder, with `antt check src`.

## Things that will bite you

- The tree does not check out on Windows: four paths are invalid there, and 1,281 symbolic links become text files without symlink support. Use Linux for anything that builds or checks a proof.
- A partial checkout that is meant to check a proof needs `antt/lib` and the five folders `antt/third_party/*/lib` that its symbolic links point into: `batteries`, `cubical`, `lean4`, `mathlib` and `redtt`.
- On Windows, a work tree made from a partial checkout can start with the four invalid paths staged as deleted. Take them out of the index before the first commit. The provenance guard reports them.
- On a fork, the forge's command line tool defaults to the parent repository. Always name this repository explicitly when opening a pull request, and never open one upstream.
- `upstream-main` never receives a commit of the fork. Do not rebase or force push `main` or `upstream-main`.
- A cached build result is not evidence. Rebuild from source before recording a number or a proof.
- A run of `antt-build` that found a cached binary did not build the checker, and its summary says so. To record a proof as FORMALLY PROVEN, start the workflow by hand with `clean` set and cite that run.
- In a run started by a pull request, the commit printed in the summary is the forge's trial merge of the branch, not the head of the branch.
- A workflow started by hand can wait long for a machine. On 2026-12-20 two of them waited 29 and 35 minutes, while runs started by a push or by a pull request began within seconds (MEASURED, cause UNKNOWN).
- A definition in AnTT is closed. A proof that computes through one names it in an `unfolding` clause, and outside the module of the definition that works only if it was declared `unfoldable pub` or `abbrev pub` (DOCUMENTED UPSTREAM, `skills/antt/SKILL.md`).
- The compiler binary must exist at `rattle/build/rattle` before any Bazel command works, and building it takes hours. Check before you start.

## Decisions waiting for the owner

| Decision | Why it waits |
|---|---|
| A machine for the baseline build | It needs 32 GiB and 12 cores for four to six hours, which may cost money. |
| The copyright holder line of the fork's files | See [DECISIONS/0003](DECISIONS/0003-licence-and-notices.md). |

## What not to do

Everything in [the rules of the fork](../AGENTS.md), and in particular: do not weaken a check to get a green build, do not call anything verified or proven that this project has not verified or proven, and do not publish a secret or a person's data.
