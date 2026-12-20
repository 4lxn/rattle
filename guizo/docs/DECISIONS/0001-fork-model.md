# 0001. Guizo is a real fork with a mirror branch and a base tag

- Status: Accepted
- Date: 2026-12-20

## Context

- Guizo starts from Rattle and may evolve on its own (owner's decision, see the [charter](../PROJECT_CHARTER.md)).
- Rattle is published as one commit with no tag and no release, as a research preview that is not maintained and accepts no contributions (VERIFIED on the forge on 2026-12-20; `README.md:3`).
- The licence is Apache-2.0, which allows a fork and asks that the licence, the notices and a record of changes be kept.

## Decision

Guizo is a fork on the forge, with the full upstream history, and three references:

| Reference | Role |
|---|---|
| `main` | Guizo. The base plus the fork's work. |
| `upstream-main` | A mirror of upstream's `main`. It only moves forward and never receives a commit of the fork. |
| tag `rattle-base-<first eight digits of the commit>` | The upstream commit the fork is built on. A new base gets a new tag, and the old tag stays. |

The upstream remote is read only. The fork never pushes to upstream and opens no pull request or issue there, because upstream has said it accepts none.

## Consequences

- Anyone can compare Guizo with its base with one command, and the [provenance guard](../DIVERGENCES.md#what-the-guard-enforces) does so on every change.
- A new upstream commit enters through a pull request that merges `upstream-main` into `main`.
- If upstream is rewritten or removed, the base tag still holds the history the fork depends on.

## Alternatives

- A fresh repository with the files copied in. Rejected: it would drop history and make provenance a claim instead of something the tool can check.
- Rebasing the fork's commits on each new upstream. Rejected: it rewrites published history.
