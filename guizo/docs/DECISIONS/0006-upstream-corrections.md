# 0006. Which upstream corrections the fork takes, and with what proof

- Status: Accepted. [0007](0007-corrections-in-a-lot.md) changes the words "one correction in each pull request" of item 1.
- Date: 2026-12-22

## Context

- Upstream is "Not maintained and not accepting contributions." (`README.md:3`). On 2026-12-22 its `main` was still the base of the fork (VERIFIED). A defect of the base stays in the fork until the fork corrects it.
- [Note 04](../research/04-upstream-defects-in-the-fork.md#what-follows-for-the-fork) looked for upstream's reported defects in the fork's code and left the choice of corrections to a decision record. Each correction changes files of upstream, which [0002](0002-owned-paths-and-declared-divergences.md) allows only as a declared divergence.
- A contributor offered to bring one of them, item 21, and waits for this decision ([issue 54](https://github.com/cfigueiroa/guizo/issues/54)).
- Four items were tested on 2026-12-21 in [run 50800908227](https://github.com/cfigueiroa/guizo/actions/runs/50800908227) ([record](../../measurements/upstream-tests-run-50800908227.json)). Item 21 was not: its test is a Rattle program and needs a compiler.

| Item | What is wrong on the base | Its test on the base | Its test with the correction |
|---|---|---|---|
| 1440, pull request | For a host, which is a program that uses AnTT's interface, a check goes on over old parts that it could not remove. Upstream's record counts this as a false statement accepted, and open (C125, `antt/docs/soundness-record.md:422`). | Both new tests fail, the end-to-end one because the check is not refused (MEASURED). | All 10 tests pass (MEASURED). |
| 376, issue | The facade accepts a macro's `$name` in the tuple pattern of a `let` or of a λ. By the report, the contract then loses the argument without a warning. | Both patterns are accepted (MEASURED, by a probe that asserts nothing). | Not run. The report carries a patch. |
| 193, issue | `binds_elsewhere` answers by how a λ is spelled. | Two of its four answers are not those that the report expects (MEASURED, by a probe that asserts nothing). | Not run. The report gives the correction in words. |
| 174, pull request | Conversions to 32 bits wrap instead of refusing. | It does not compile, because it calls functions that the pull request adds (MEASURED). The wrap was not reproduced. | All 22 tests pass (MEASURED). |
| 21, pull request | `concat!` refuses a number such as `0007f64`. The code gives its reason (`rattle/compiler/syntax/expand/src/splice/eager.rt:264`). | Not run. It needs the compiler of the base. | Not run. It needs a compiler built from the changed sources. |

- None of the tests that ran goes through Rattle's driver, and none shows a false statement accepted.
- The compiler was built twice in continuous integration, the second time by going on from an interrupted run. The two builds gave the same bytes, and nobody has run the result since. One build from nothing took 14,682 seconds on a free machine, and another attempt ran out of its 320 minutes ([STATUS.md](../STATUS.md#found-on-the-way)).
- The licence puts a contribution that was submitted to upstream, on its issue tracker too, under the same licence unless its author stated otherwise (`LICENSE:48-60`, `LICENSE:130-136`). The five items above, with their comments, reviews and commit messages, state nothing of the kind (VERIFIED by a search on 2026-12-22). That is a reading of the texts, not legal advice.

## Decision

1. The fork takes a correction of a defect of the base as a declared divergence, one correction in each pull request. The correction enters after its test has run in continuous integration without it, where the test fails because of the defect, and with it, where the test passes.
2. A wrong result is such a failure, and so is a refusal that is itself the defect. A test that does not compile because it calls what the correction adds is not.
3. The order, and what each item still needs:

| Order | Item | Decision | What it still needs |
|---|---|---|---|
| 1 | 1440 | Take its code and its tests. | Its pull request, which measures both halves again. |
| 2 | 376 | Take. | The report's patch, a test that asserts both refusals, and a run of each half. |
| 3 | 193 | Take. | The correction, written from the report, a test that asserts the four answers, and a run of each half. |
| 4 | 21 | Take once a compiler runs in continuous integration. Its pull request may open before that, with the two files that upstream's pull request changes and what item 4 below asks. | The test `//tests/dialect/scopes:scopes_test` run without the correction and with it, and the proof `//compiler/syntax/expand:expansion_test` run with it, each by a compiler built from the sources under test. |
| | 174 | Not now. | A test that fails on the base because of the wrap. |
| | 149 | Not now. | A use that the advisories reach. The report finds none. |
| | 9, 152, 301, 363, 364 and the scripts of 151 | Not now. The fork runs no guest yet. | The first run of upstream's test suites, which they come with. |

4. The pull request of a correction brings its code and its test and, in the same change: the words `Modified by the Guizo project` in each changed file; an entry for each file in `guizo/registry/policy.toml`, whose reason names the item, its author and, for a pull request, its commit and patch id; a row in [DIVERGENCES.md](../DIVERGENCES.md); and, where the workflow `upstream-tests` has a case for the item, that case turned into a check of the correction, with a new record that the workflow compares.
5. Upstream's documents stay as they are, its record of faults included. The fork's own pages say which rows no longer hold in the fork.
6. When the base moves, each correction is looked at in the pull request that moves it. If upstream has the same correction, the fork takes upstream's file back, and the entry, the words and the row go. If upstream corrected the defect in another way, that way is taken once the fork's test passes on it. If the defect is still there, the correction is put on the new file and both halves of its test run again.
7. For a correction that keeps items 1 and 2, whether or not the table names it, this is the record that [DIVERGENCES.md](../DIVERGENCES.md#how-to-make-one) asks for. What goes beyond the correction of a reported defect needs a record of its own. Steps 2 and 3 of issue 54, which change a specification and add a contract, are not decided here.

## Consequences

- Phase 4 of the [roadmap](../ROADMAP.md) starts before phase 1 is done. Phase 1 asks for the compiler as published, so the last commit of `main` before the first correction gets a tag of its own, from which a workflow can still build and test it.
- Once a correction is in, the compiler of `main` is one that nobody has built from nothing. The one with item 1440 was built on 2026-12-22 with the compiler of the base for stage 1 ([TESTING.md](../TESTING.md#what-runs-when-the-script-of-a-correction-of-the-compiler-changes)). Item 1440 changes the checker that the bootstrap starts from (`rattle/bootstrap.sh:7`) and that the compiler links, and items 376 and 193 change the facade, which the compiler is built with (`rattle/compiler/antt/BUILD.bazel:12`). Whether the changed facade refuses a contract of the library or of the compiler itself is UNKNOWN until a bootstrap of the changed sources. That bootstrap is due before a release, and before any claim that rests on that compiler.
- A change to the checker also starts `antt-build` and `antt-recheck`, so the pull request of item 1440 checks AnTT's standard library again with the corrected checker.
- Item 21 waited for a job that builds the compiler from the changed sources and runs a test with it. Upstream documents a rebuild from an existing compiler at about 45 minutes (`rattle/README.md:62`). Since 2026-12-22 the fork's script has such a mode, and the workflow `compiler-correction` is that job ([TESTING.md](../TESTING.md#what-runs-when-the-script-of-a-correction-of-the-compiler-changes)). Its first run, on 2026-12-22, gave what the table asks for item 21 ([record](../../measurements/compiler-correction-run-51145470851.json)).
- Each correction makes the next move of the base dearer.

## Alternatives

- Wait for upstream to merge them. Rejected: it accepts no contributions, and the defects would stay meanwhile.
- Take every open correction at once. Rejected: most have no test that ran here, and a failure could not be traced to one of them.
- Take item 21 now, labelled HYPOTHESIS. Rejected: it would be a change to the compiler that no test has shown to be right ([TESTING.md](../TESTING.md#rules), rule 1).
- Finish phase 1 first. Rejected: whether the tests of the compiler fit a free machine is UNKNOWN, and Cargo can already test items 1440, 376 and 193.
- Take the corrections of Open Rattle, a community fork on the same base, as a block. Rejected: each would still need its own test here.
