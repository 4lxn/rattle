# Research

What the project has read, what it concluded and what it still has to read. A note in `research/` is a source for decisions, never a decision: decisions are [ADRs](DECISIONS/README.md).

## State

| Note | Question | State |
|---|---|---|
| [research/01-verified-upstreams.md](research/01-verified-upstreams.md) | Which verified components exist elsewhere (HACL*, libcrux, Verus, Kani, Aeneas, Creusot and others), under which licences, and which are worth porting? | Skeleton. The survey was interrupted. |
| [research/02-rust-and-rattle-upstream-signals.md](research/02-rust-and-rattle-upstream-signals.md) | What is moving in Rust and around Rattle that Guizo should adopt, adapt or decline? | Skeleton. The survey was interrupted. |
| [research/03-upstream-tracker.md](research/03-upstream-tracker.md) | What does each issue and pull request of the upstream tracker say, and what does the fork do with it? | Done on 2026-12-21: all 516 items read by language models against [written criteria](research/03-upstream-tracker-criteria.md), with [one line per item](research/03-upstream-tracker-items.md). Each line is a HYPOTHESIS. |
| [research/04-upstream-defects-in-the-fork.md](research/04-upstream-defects-in-the-fork.md) | Which of the defects that note 03 lists does the fork's tree have? | All 34 looked for on 2026-12-21, by reading the code and upstream's own documents. Of the 12 of kind `soundness`, 11 have their cause or their claim in the fork, at the lines the note gives, and one names nothing to look for. Of the other 22, 11 reports have their cause at a line of the fork's code, 8 are upstream fixes that were never merged, one was not located, one says nothing of what it fixes, and one repeats another. The tests that four of them give ran in continuous integration the same day, on a copy of the base's sources: the reports of items 193, 376 and 1440 were reproduced, and the test of pull request 174 cannot fail on the base. The corrections of items 1440, 376 and 193, taken since, each have a section with their own run. |
| [research/05-an-outside-reading.md](research/05-an-outside-reading.md) | What does a severe reader from outside find missing, and is it so? | Done on 2026-12-25: ten criticisms and ten proposals, each with a verdict and its evidence. |

Notes 01 and 02 do not support a decision yet. Note 03 says where to look in the fork's tree; it decides nothing. Note 04 says what is there; [DECISIONS/0006](DECISIONS/0006-upstream-corrections.md) says which upstream fixes the fork takes.

## What was checked on the forge

On 2026-12-20 every repository in [registry/upstreams.toml](../registry/upstreams.toml) was resolved on the forge and its head, latest release, licence and archive state were recorded in [registry/snapshots/latest.json](../registry/snapshots/latest.json). Findings:

| Finding | Label |
|---|---|
| All 41 repositories resolved. None was archived or missing. | VERIFIED |
| `cryspen/libcrux` now answers as `celabshq/libcrux`. The registry uses the new name. | VERIFIED |
| Rattle has one commit and no release. | VERIFIED |
| Rattle pins Lean 4.33.1, Bazel 9.3.1 and rules_rust 0.74.0. The newest releases seen were Lean 4.37.1, Bazel 9.4.0 and rules_rust 0.76.1. | VERIFIED |

## Rules for a research note

1. Say when it was written and what was read. Cite the source of each claim.
2. Label each claim with the labels of the [charter](PROJECT_CHARTER.md#how-facts-are-labelled).
3. Read the licence file before recommending a port, and record what it says. See [LICENSE_POLICY.md](LICENSE_POLICY.md).
4. Separate what the source claims from what was reproduced here.
5. End with what the note could not determine.

## Open questions

- Which of the verified cryptography projects can be ported with their proofs, and which only as tested code?
- Can a proof written for another tool be translated into AnTT, or must it be redone?
- What would a model of the network have to say for a property of a protocol to be stated at all?
