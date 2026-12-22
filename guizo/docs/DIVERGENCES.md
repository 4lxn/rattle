# Divergences from upstream

Guizo keeps the history, the licence and every notice of Rattle. This page says how the fork differs and how a difference is made. It is an engineering record, not legal advice.

## The model

- **Base.** The fork is built on commit `3237c1496bb7566637d2bacf51c67d8c984d4e56` of `anthropics/rattle`, tagged `rattle-base-3237c149`.
- **Owned paths.** The fork's own material lives in `guizo/`, in `.github/` and in four community files at the root: `CHANGELOG.md`, `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md` and `SECURITY.md`. None of these paths existed upstream.
- **Everything else is upstream's.** A change there is a divergence. It needs an entry in [registry/policy.toml](../registry/policy.toml) with the reason.

The repository page shows `.github/README.md`, so the upstream `README.md` did not have to change.

## What the guard enforces

`python3 guizo/tools/run.py provenance-check` compares the tree with the base and fails when:

| Rule | Why |
|---|---|
| An upstream file changed, appeared or vanished without a declaration. | No silent divergence. |
| A declaration matches no change. | The list stays true. |
| An owned path existed upstream. | An upstream file cannot be relabelled as ours. |
| A modified file lost a copyright or licence line. | Notices are never removed. |
| A modified file lacks the words `Modified by the Guizo project`. | Section 4(b) of Apache-2.0 asks for a prominent notice in changed files. |
| A licence or notice file was deleted, or lost a line. | Such files may only grow. |

## Current divergences

| File | Kind | What changed | Why |
|---|---|---|---|
| `AGENTS.md` | modified | A section `Guizo` was added at the end. | Agents read this file first, so it has to point at the rules of the fork. |
| `rattle/compiler/syntax/expand/src/splice/eager.rt` | modified | `shown` takes the spelling of the token, so `concat!` keeps the digits of a number such as `0007f64` as written. From upstream pull request 21. | A correction of a defect of the base, taken by [record 0006](DECISIONS/0006-upstream-corrections.md) ([issue 54](https://github.com/cfigueiroa/guizo/issues/54)). It enters once its test has run without it and with it. |
| `rattle/tests/dialect/scopes/src/literals.rs` | modified | One assertion of `concat!` with numbers that have a float suffix. From upstream pull request 21. | The test of the correction above. |

## How to make one

1. Ask whether the change can live under an owned path instead. It usually can.
2. Change the file. Keep every copyright and licence line. Add a comment with `Modified by the Guizo project` and what changed.
3. Add a `[[divergence]]` entry to the policy file, and a row to the table above.
4. Record the decision as an [ADR](DECISIONS/README.md) when it changes the language, the compiler, a proof or the trusted base.
5. Run the guard with `--worktree`.

## Taking changes from upstream

`upstream-main` follows upstream's `main` and only moves forward. A new upstream commit reaches `main` through a pull request that merges `upstream-main`, moves the base tag and `base_commit`, and resolves every conflict with a declared divergence in the open. The fewer divergences, the cheaper this is.
