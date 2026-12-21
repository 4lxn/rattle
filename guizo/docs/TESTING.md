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
| Leaks in each commit | `python3 guizo/tools/run.py leak-scan --commits` | The same leaks in any line that a commit after the upstream base added to the fork's paths, even when a later commit took it out: a merge keeps every commit of a branch in the public history. A finding that the published history already holds is known by its commit, file and line, and a known finding that is gone fails the check until it leaves the list. The idea is that of Open Rattle's scan of each commit. |
| Commit identities | `python3 guizo/tools/run.py identity-check` | An author or committer address outside the allowed domains in a commit made after the upstream base. |
| Links | `python3 guizo/tools/run.py docs-check` | A relative link in the fork's documents that points nowhere. |
| Windows paths | `python3 guizo/tools/run.py windows-paths` | A tracked path that Git for Windows cannot check out: a reserved device name, a character that Windows refuses, a name that ends in a dot or a space, two paths that differ only in case, or a file that is also needed as a folder. The four such paths of the base are known, and a known path that is fixed fails the check until it leaves the list. The rules are translated from the check of Open Rattle. |
| Shell | `bash -n` and `shellcheck` on `guizo/ci/*.sh` | Syntax errors and common mistakes in the scripts. |
| The smoke test's own test | `guizo/ci/antt-smoke-selftest.sh` | A smoke test that would pass a checker that accepts everything, refuses everything, or refuses for the wrong reason. |
| The proof gate's own test | `guizo/ci/antt-proofs-selftest.sh` | A gate that would count a proof checked by a checker that accepts everything, refuses everything, refuses the false twin for another reason, meets a limit or is called wrongly, or a proof that has no false twin, no expected refusal, or an axiom. |
| The test of the gate of the broken versions | `guizo/ci/antt-broken-selftest.sh` | A gate that would pass a broken version that the checker accepts, refuses for another reason, meets a limit on or is called wrongly for, or a project that has no broken version, no expected refusal, no replacement, or a change that fits its file no times or twice. |
| The test of the script of the bootstrap | `guizo/ci/bootstrap-resumable-selftest.sh` | A script that would start a stage without its reserve, build a finished stage again, keep a stage after its sources changed, go on after a stage failed or after stages 4 and 5 came out different, lose the record of the memory, or give up on a machine for a stage 0 that was not built from nothing. It builds nothing: a stand-in takes the place of the upstream schedule. |

Add `--worktree` to the three repository checks and to `windows-paths` to test uncommitted work.

## How the guards themselves were tested

| Evidence | Label |
|---|---|
| 109 unit tests pass with warnings as errors. | MEASURED, 2026-12-21 |
| Four deliberately broken versions of the leak scan of each commit were each caught by its tests: one that takes an added line for a header, one that does not count lines, one that skips added lines that begin with a plus sign, and one that reads files that are not text. Run on the fork's history, it found one address of a reserved test domain that a commit added and the next took out, and nothing else. Done by hand once. | MEASURED, 2026-12-21 |
| Four deliberately broken versions of the check of Windows paths were each caught by its tests: one without the rule of characters, one without the rule of case, one without the rule of a file needed as a folder, and one that knows a device name only without an extension. On the fork's tree the check finds the four paths of the base and nothing else. With its list of known paths emptied it reports those four, and a path `guizo/docs/nul.md` added to the tree's list is refused. Done by hand once. | MEASURED, 2026-12-21 |
| Five deliberately broken versions of the tools were each caught by at least one test. This was done by hand once. It is not automated. | MEASURED, 2026-12-20 |
| A version of the identity check that accepts every address fails 7 of its 13 tests. The real one, run on the history of `main` as it was before the rewrite of 2026-12-20, fails and names the one commit that caused the rewrite. Both were done by hand once. | MEASURED, 2026-12-21 |
| Five deliberately broken versions of the tool that drafts the record of a run of `bootstrap-probe` were each caught by at least one test. On the first try one of them got through, a comparison that called two lists equal when only a checksum differed, and a test was added for that case. On the logs and artifacts of the four runs recorded so far, each draft agrees with its record in every field the tool measures, once the field `conclusion` was added to the first record, which lacked it, and the sentence in that of the second was moved to `conclusion_is`. Both were done by hand once. | MEASURED, 2026-12-21 |
| The smoke test is run against six stand-ins for the checker, five of which misbehave, on every change. A version of the smoke test that accepted any refusal was caught by it. | MEASURED, 2026-12-20 |
| The gate of the proofs is run on every change against six stand-ins for the checker, five of which misbehave, and against six folders of proofs, five of which are wrong: eleven cases, and the gate must fail in ten of them. | MEASURED, 2026-12-20 |
| The gate of the broken versions is run on every change against five stand-ins for the checker, four of which misbehave, and against eight folders of proofs, seven of which are wrong: twelve cases, and the gate must fail in eleven of them. It must also leave the project as it found it. | MEASURED, 2026-12-21 |
| The script of the bootstrap is run on every change against a stand-in for the upstream schedule: 20 runs in 7 small repositories, which cover a run from nothing, a state that is kept, the reserve of each of stages 2 to 5, changed sources, a stage that the budget stops, a slow machine, a failed stage, stages 4 and 5 that differ, and a kernel that publishes no counters. Three deliberately broken versions of the script were each caught by it: one with a smaller reserve, one that gives up on a slow stage 0 whatever it was built from, and one that records the most memory available in place of the least. That was done by hand once. | MEASURED, 2026-12-21 |
| Eight deliberately broken versions of the model of the first proof are each refused by the real checker, for the reason its file names. The workflow `antt-build` tries them in every run since 2026-12-21. The eight that were tried by hand on 2026-12-20 were not kept, and these were written again from their description. | MEASURED, 2026-12-21, [run 50741560487](https://github.com/cfigueiroa/guizo/actions/runs/50741560487) with a checker built in the same run, and before it [run 50740726708](https://github.com/cfigueiroa/guizo/actions/runs/50740726708) with a checker from the cache, [proofs/replay-window/README.md](../proofs/replay-window/README.md#the-broken-versions) |

## What runs when AnTT or a proof changes

The workflow `antt-build` builds the checker from source with the documented command, records time and peak memory, and then runs a smoke test: one small project that must be accepted and one that states something false and must be refused. A checker that accepts everything fails the second. The refusal must be exit status 1 and must name the false statement, so a project refused for a broken import does not pass. Both projects are checked with `--no-cache`, because the checker trusts its cache.

After the smoke test, the same workflow runs the gate of the proofs, `guizo/ci/antt-proofs.sh`, over every project of [guizo/proofs](../proofs/README.md). A project counts only if all of this holds: it declares no axiom, the checker accepts it with `--no-cache`, and it carries a false twin, a second project that states something false about the same definitions, which the checker refuses with exit status 1 and with the line that names the false statement. A folder with no project fails the gate.

Then it runs `guizo/ci/antt-broken.sh`. Each project keeps broken versions of its model, the script applies each one to a copy of the project, and the checker must refuse the copy with exit status 1 and with the lines that the broken version expects. A broken version that is accepted fails the gate, and so does a project that has none.

The workflow `antt-recheck`, `guizo/ci/antt-recheck.sh`, checks AnTT's standard library into an empty cache and then has `antt-core` check every item of that cache again with the proved kernel, as `antt/README.md` recommends. It passes only if the last line of the recheck is `passed` and if a control fails: the same recheck over a copy of the cache without the files that hold the name of the theorem it shows. Its steps are translated from the workflow `slow-kernel.yml` of Open Rattle. It runs on Linux on x86-64 and, as Open Rattle's workflow `platforms.yml` does, on Linux on ARM64, where it builds the checker too. It runs when the kernels, the library or the crates they rest on change, every Monday, and by hand. Its first run, [run 50807141488](https://github.com/cfigueiroa/guizo/actions/runs/50807141488) on 2026-12-21, took the binaries that `antt-build` had built from the same sources: `antt check lib` admitted the 2,178 declarations of the 85 modules of `std` in 1.18 seconds, the proved kernel checked the 6,343 items of the cache again and passed in less than a second, and the control was refused because the module `std.Nat` was missing ([raw data](../measurements/antt-recheck-run-50807141488.json)). The control shows that the recheck does not pass over a cache that lacks the theorem's module. It does not show that the proved kernel refuses a wrong proof. A run that builds the checker itself, on the schedule or by hand with `clean`, is what may be cited for the proofs of the base.

The workflow reuses a binary of the same sources when it has one, so a run of it is not by itself a check by a checker built in that run. The summary of each run says which of the two happened. Started by hand with `clean` set, it always builds.

State of the smoke test: the first run is recorded ([run 50668799626](https://github.com/cfigueiroa/guizo/actions/runs/50668799626), MEASURED, 2026-12-20). The checker it built admitted the six declarations of the first project and refused the second with a type mismatch on `2 + 2 ≡ 5`. That run predates `--no-cache` and the check of the reason: in it, the second project loaded its one dependency from the cache the first had just written. The raw record is [measurements/antt-build-run-50668799626.json](../measurements/antt-build-run-50668799626.json). The second run built the checker again and is the first with `--no-cache` and the check of the reason ([run 50671592443](https://github.com/cfigueiroa/guizo/actions/runs/50671592443), MEASURED, 2026-12-20): six declarations admitted, and the false project refused with a type mismatch that names `two-plus-two`. Its raw record is [measurements/antt-build-run-50671592443.json](../measurements/antt-build-run-50671592443.json). The third run was started by hand with `clean` set and built the checker again ([run 50681582448](https://github.com/cfigueiroa/guizo/actions/runs/50681582448), MEASURED, 2026-12-20): the smoke test gave the same two answers, and the gate of the proofs passed for the first time with a checker built in the same run. Its raw record is [measurements/antt-build-run-50681582448.json](../measurements/antt-build-run-50681582448.json). The fourth run was also started by hand with `clean` set, on the branch that adds the gate of the broken versions ([run 50741560487](https://github.com/cfigueiroa/guizo/actions/runs/50741560487), MEASURED, 2026-12-21): the smoke test gave the same two answers, the gate of the proofs passed, and the checker built in that run refused each of the eight broken versions. Its raw record is [measurements/antt-build-run-50741560487.json](../measurements/antt-build-run-50741560487.json).

## What runs when AnTT or the facade changes

The workflow `upstream-tests` runs the tests that four upstream items give, on a copy of the base's sources that `guizo/ci/upstream-tests.sh` takes out of the commit: two probes of the fork that print the answers of items 193 and 376 and assert nothing, and the tests of pull requests 174 and 1440, alone and with the whole pull request. A pull request is fetched by its commit, checked by its patch id and applied to the copy, never to the tree. A test that fails is a measurement, not a failed job: the job fails when a step of the script fails or a run meets its time limit. `python3 guizo/tools/run.py upstream-tests` reads the folders it leaves into one record, and the first, of [run 50800908227](https://github.com/cfigueiroa/guizo/actions/runs/50800908227), is [measurements/upstream-tests-run-50800908227.json](../measurements/upstream-tests-run-50800908227.json). What each test did is in [research/04-upstream-defects-in-the-fork.md](research/04-upstream-defects-in-the-fork.md#four-items-tested). Nothing yet compares a run with the record.

## What has never been run by this project

| Suite | Upstream's figures | Source |
|---|---|---|
| The compiler's two test commands | About 90 and 45 minutes on 12 cores, 32 GiB of memory, 100 GB of disk | `rattle/README.md:66` |
| The checker's own tests and fixtures, as a whole | No figure found. Two parts ran in the workflow `upstream-tests` on 2026-12-21: the 21 tests of the crate `antt-proved`, and 8 of the tests of the library of `antt-elab`, which has 6,379 | [research/04-upstream-defects-in-the-fork.md](research/04-upstream-defects-in-the-fork.md#four-items-tested) |
| The proofs of the base | A translation of nearly all of Mathlib in about six minutes on 16 cores, marked preliminary. The logic and the standard library in about 5 minutes on 12 cores with an existing compiler. | `antt/README.md:14`, `rattle/README.md:38` |
| The model's tests | Their suites are not in the repository, according to the inventory | [inventory/06-x86-model.md](inventory/06-x86-model.md) |

Upstream warns that its tests run unverified programs and recommends a sandbox (`rattle/README.md:66`).

## Rules

1. A fix comes with a test that fails without it.
2. A test is never removed, skipped or loosened to get a green build. A wrong test is fixed in the open, with the reason in the pull request.
3. A flaky test is a defect with an owner, not noise.
4. A result is reported as it came out: failures with their output, skipped steps as skipped.
5. A new guard is shown to fail on a broken input before it is trusted.
