# 0007. Corrections may come together, each in a commit of its own

- Status: Accepted. It changes the words "one correction in each pull request" of [0006](0006-upstream-corrections.md), item 1, and nothing else of that record.
- Date: 2026-12-23

## Context

- By record 0006 a correction of a defect of the base enters alone, in its own pull request. Nine entered so on 2026-12-22 and 2026-12-23. For each one a case had to be written by hand in `guizo/ci/upstream-tests.sh` or in a selftest, and each pull request that changes AnTT starts its whole suite, which takes about two hours and ten minutes on a free machine.
- The other forks of the base hold more corrections that come with a test. On 2026-12-23 eight of them, all of the checker or of its tactics, had been read in the fork's own review and found fit to be taken.
- Record 0006 did not want every correction at once, because "a failure could not be traced to one of them". A tool can now take one correction out of the sources and leave the others in. So a failure is traced, however many came together.

## Decision

1. Corrections may come together in one pull request. Each is one commit, with the correction and its tests and nothing else, whose message says what was wrong, who wrote the correction and from which commit it was taken. The words that the licence asks for in a changed file, the entries of the policy file and the pages come in commits of their own.
2. Each has an entry in [corrections.toml](../../registry/corrections.toml), which names its commit, its tests, and those of the tests that must fail without it. The workflow `corrections` runs the tests of each on the sources as they are, where all must pass, and with that correction alone taken out, where the named tests must fail and no other. That is the proof that item 1 of record 0006 asks for.
3. Corrections of AnTT enter once `corrections`, the whole suite of AnTT (`antt-suite`) and the two commands of upstream's own tests (`original-tests`) have passed with all of them in the sources.
4. A correction that is not shown, or that breaks another test, leaves the pull request. The others do not wait for it.
5. The commit of a correction stays in the history, because the registry names it. Such a pull request is merged with a merge commit, and its commits are not rewritten after the registry names them.

## Consequences

- What a correction is stands in one place. The policy file says for each changed file which corrections changed it, and `registry-check` holds both against the commits.
- A later change of the same lines makes the workflow fail, because the correction cannot be taken out any more. Whoever makes that change has to say what becomes of the correction and of its entry.
- When the base moves, the workflow says which corrections the new base still needs: the tests of a correction that upstream has made too no longer fail without the fork's.
- The nine corrections before this record keep their cases in `guizo/ci/upstream-tests.sh` and their selftests.
- A correction of the compiler's own sources needs a compiler built from them, which this tool does not do. It stays with the workflow `compiler-correction`.
- Since 2026-12-24 the registry holds the corrections of the compiler too. `compiler-correction` builds the compiler with them and without them, and takes from the registry which test has to fail without each one, and with which words.

## Alternatives

- One pull request for each, as before. Rejected: the proof is the same, and the suite of AnTT would run once for each of them.
- Take Open Rattle, the community's fork, as a block. Rejected again, for the reason in record 0006: most of what it adds is no correction, and each part would still need its own test here.
- Keep what a correction is in the policy file. Rejected: that file has one entry for each changed file, so a correction of four files would be told four times.
