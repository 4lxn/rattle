# Working on Guizo

Guizo is a fork of [Rattle](../README.md). Read this page before changing anything, then the page that matches your task.

| To do | Read |
|---|---|
| Understand what the project is and what it may never do | [docs/PROJECT_CHARTER.md](docs/PROJECT_CHARTER.md) |
| See what exists, what was measured and what is blocked | [docs/STATUS.md](docs/STATUS.md) |
| Continue the work of the last session | [docs/SESSION_HANDOFF.md](docs/SESSION_HANDOFF.md) |
| Write Rattle or AnTT | The two skills named in [the root instructions](../AGENTS.md) |
| Change an upstream file | [docs/DIVERGENCES.md](docs/DIVERGENCES.md) |
| Take code from another project | [docs/PORTING_POLICY.md](docs/PORTING_POLICY.md) and [docs/LICENSE_POLICY.md](docs/LICENSE_POLICY.md) |

## Rules

1. **Upstream files stay as they are.** Everything outside `guizo/`, `.github/` and the community files at the root came from Rattle. Change one only when there is no other way, declare it in [registry/policy.toml](registry/policy.toml), keep every copyright and licence line, and add a line that says `Modified by the Guizo project` with what changed. `python3 guizo/tools/run.py provenance-check --worktree` tells you if you got it right.
2. **Never weaken a check to make something pass.** Do not relax the verifier, delete a valid test, turn an unproved statement into an axiom, or silence a failure. If a proof or test cannot be made to pass, say so in [docs/STATUS.md](docs/STATUS.md).
3. **Label every fact.** Use the labels of the charter: VERIFIED, MEASURED, FORMALLY PROVEN, DOCUMENTED UPSTREAM, ASSUMPTION, HYPOTHESIS, EXPERIMENTAL, UNKNOWN, REJECTED, DEPRECATED. A number without a source is not a fact. Never report a build, test, proof or benchmark that you did not run.
4. **Nothing private goes in.** No credentials, no personal data, no paths or names of anybody's machine. `python3 guizo/tools/run.py leak-scan --worktree` checks the files the fork owns, the same command with `--commits` what each commit changed and says, and `python3 guizo/tools/run.py identity-check` checks the author and committer addresses of the commits.
5. **Nothing goes to the upstream repository from here.** Do not open issues or pull requests on `anthropics/rattle` on the project's behalf. Pull requests of this repository target this repository.
6. **Leave the state behind.** When you stop, update [docs/STATUS.md](docs/STATUS.md) and [docs/SESSION_HANDOFF.md](docs/SESSION_HANDOFF.md), and record a decision that others must respect as an [ADR](docs/DECISIONS/README.md).
7. **Look before you write.** Before you build a tool, a library or a test, look for one in the base, in the forks and in other projects, in any language. If there is a good one, take it, review it and make it better, with its notice kept. To write from nothing, say in the pull request what you looked at and why it did not serve. [PORTING_POLICY.md](docs/PORTING_POLICY.md) says how.

## Checks to run before you push

```sh
python3 -W error -m unittest discover -s guizo/tools/tests
python3 guizo/tools/run.py registry-check
python3 guizo/tools/run.py provenance-check --worktree
python3 guizo/tools/run.py leak-scan --worktree
python3 guizo/tools/run.py leak-scan --commits
python3 guizo/tools/run.py identity-check
python3 guizo/tools/run.py docs-check --worktree
python3 guizo/tools/run.py windows-paths --worktree
python3 guizo/tools/run.py citation-check --worktree
```

A page that repeats a number, a table or a picture of a registry or a record is written by `python3 guizo/tools/run.py refresh`. Run it after you change one of those, and commit what it wrote: `docs-check` fails when a page is behind.

Building AnTT takes about 15 minutes and 9 GiB according to upstream, and the compiler takes hours. Continuous integration builds AnTT for you (`antt-build`), so prefer to download its artifact over building on a small machine.
