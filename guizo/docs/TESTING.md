# Testing

What is tested, how to run it, and what has never been run.

## What runs on every change

The workflow `guizo-checks` runs these. Each also runs locally with Python 3.11 or later and nothing else installed.

| Check | Command | What it catches |
|---|---|---|
| Unit tests of the tools | `python3 -W error -m unittest discover -s guizo/tools/tests` | A guard that stopped guarding. |
| Registry | `python3 guizo/tools/run.py registry-check` | A malformed or incomplete upstream entry. |
| Provenance guard | `python3 guizo/tools/run.py provenance-check` | An undeclared change to an upstream file, a lost notice, a stale declaration. |
| Leak scan | `python3 guizo/tools/run.py leak-scan` | Keys, tokens, home directory paths, private addresses and stray e-mail addresses in the fork's files. |
| Links | `python3 guizo/tools/run.py docs-check` | A relative link in the fork's documents that points nowhere. |
| Shell | `bash -n` and `shellcheck` on `guizo/ci/*.sh` | Syntax errors and common mistakes in the scripts. |
| The smoke test's own test | `guizo/ci/antt-smoke-selftest.sh` | A smoke test that would pass a checker that accepts everything, refuses everything, or refuses for the wrong reason. |

Add `--worktree` to the three repository checks to test uncommitted work.

## How the guards themselves were tested

| Evidence | Label |
|---|---|
| 35 unit tests pass with warnings as errors. | MEASURED, 2026-12-20 |
| Five deliberately broken versions of the tools were each caught by at least one test. This was done by hand once. It is not automated. | MEASURED, 2026-12-20 |
| The smoke test is run against six stand-ins for the checker, five of which misbehave, on every change. A version of the smoke test that accepted any refusal was caught by it. | MEASURED, 2026-12-20 |

## What runs when AnTT changes

The workflow `antt-build` builds the checker from source with the documented command, records time and peak memory, and then runs a smoke test: one small project that must be accepted and one that states something false and must be refused. A checker that accepts everything fails the second. The refusal must be exit status 1 and must name the false statement, so a project refused for a broken import does not pass. Both projects are checked with `--no-cache`, because the checker trusts its cache.

State: the first run is recorded ([run 50668799626](https://github.com/cfigueiroa/guizo/actions/runs/50668799626), MEASURED, 2026-12-20). The checker it built admitted the six declarations of the first project and refused the second with a type mismatch on `2 + 2 ≡ 5`. That run predates `--no-cache` and the check of the reason: in it, the second project loaded its one dependency from the cache the first had just written. The raw record is [measurements/antt-build-run-50668799626.json](../measurements/antt-build-run-50668799626.json).

## What has never been run by this project

| Suite | Upstream's figures | Source |
|---|---|---|
| The bootstrap of the compiler | Four to six hours on 12 cores with 32 GiB | `rattle/README.md:55` |
| The compiler's two test commands | About 90 and 45 minutes on 12 cores, 32 GiB of memory, 100 GB of disk | `rattle/README.md:66` |
| The checker's own tests and fixtures | No figure found | |
| The proofs of the base | A translation of nearly all of Mathlib in about six minutes on 16 cores, marked preliminary. The logic and the standard library in about 5 minutes on 12 cores with an existing compiler. | `antt/README.md:14`, `rattle/README.md:38` |
| The model's tests | Their suites are not in the repository, according to the inventory | [inventory/06-x86-model.md](inventory/06-x86-model.md) |

Upstream warns that its tests run unverified programs and recommends a sandbox (`rattle/README.md:66`).

## Rules

1. A fix comes with a test that fails without it.
2. A test is never removed, skipped or loosened to get a green build. A wrong test is fixed in the open, with the reason in the pull request.
3. A flaky test is a defect with an owner, not noise.
4. A result is reported as it came out: failures with their output, skipped steps as skipped.
5. A new guard is shown to fail on a broken input before it is trusted.
