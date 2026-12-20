# Session handoff

For whoever picks the work up next, person or agent. It says where things stand and what to do first. [STATUS.md](STATUS.md) is the source of truth for the state. This page is the short path into it.

Last update: 2026-12-20.

## Where things stand

- The fork exists and is identical to its base except for the fork's own paths and one declared change to `AGENTS.md`.
- The foundation is in a pull request from the branch `foundation`: documents, registries, tools and four workflows.
- Nothing in the language has changed. No compiler has been built. No proof has been checked by this project.

## In flight

| Item | State | Next action |
|---|---|---|
| Pull request `foundation` | Open or just merged. | Read the result of `guizo-checks` and `antt-build`. Fix what they report. Record the measured build of AnTT in [STATUS.md](STATUS.md) and [BENCHMARKS.md](BENCHMARKS.md). |
| Smoke projects for AnTT in `guizo/ci/smoke` | Never checked by a real AnTT. | If `antt-build` fails in the smoke step, read the checker's message and fix the project, not the checker. |
| Inventory | All eight topics are written. Only topic 02 has been reviewed by a second reader, who corrected 13 of 74 claims. | Review topics 01 and 03 to 08 the same way: one adversarial reader per file, who fixes the file in place and ends it with a `Review` section. Then update [inventory/README.md](inventory/README.md) and every page that cites the inventory. |
| Research notes | Skeletons. | Redo the two surveys under the rules of [RESEARCH.md](RESEARCH.md). |
| Baseline of the compiler | Blocked on a machine. | Run the workflow `bootstrap-probe` by hand once the pull request is merged. It is experimental: read [DECISIONS/0005](DECISIONS/0005-continuous-integration-without-cost.md) before trusting anything it produces. |

## First commands

```sh
git fetch --all --prune
git status
python3 -W error -m unittest discover -s guizo/tools/tests
python3 guizo/tools/run.py registry-check
python3 guizo/tools/run.py provenance-check --worktree
python3 guizo/tools/run.py leak-scan --worktree
python3 guizo/tools/run.py docs-check --worktree
```

## Things that will bite you

- The tree does not check out on Windows: four paths are invalid there, and 1,281 symbolic links become text files without symlink support. Use Linux for anything that builds.
- On a fork, the forge's command line tool defaults to the parent repository. Always name this repository explicitly when opening a pull request, and never open one upstream.
- `upstream-main` never receives a commit of the fork. Do not rebase or force push `main` or `upstream-main`.
- A cached build result is not evidence. Rebuild from source before recording a number or a proof.
- The compiler binary must exist at `rattle/build/rattle` before any Bazel command works, and building it takes hours. Check before you start.

## Decisions waiting for the owner

| Decision | Why it waits |
|---|---|
| A machine for the baseline build | It needs 32 GiB and 12 cores for four to six hours, which may cost money. |
| The copyright holder line of the fork's files | See [DECISIONS/0003](DECISIONS/0003-licence-and-notices.md). |
| Protection rules for `main` | They must not lock the owner out. |

## What not to do

Everything in [the rules of the fork](../AGENTS.md), and in particular: do not weaken a check to get a green build, do not call anything verified that this project has not verified, and do not publish a secret or a person's data.
