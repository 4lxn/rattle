# Decisions

Architecture decision records. One file per decision, numbered in order, never renumbered. A decision that changes is superseded by a new record, and the old one stays with a pointer to the new.

| Number | Decision | Status |
|---|---|---|
| [0001](0001-fork-model.md) | Guizo is a real fork with a mirror branch and a base tag. | Accepted |
| [0002](0002-owned-paths-and-declared-divergences.md) | The fork's material lives in owned paths. Any other change is a declared divergence. | Accepted |
| [0003](0003-licence-and-notices.md) | Guizo stays under Apache-2.0 and keeps every notice. | Accepted. The copyright holder line awaits the owner's confirmation. |
| [0004](0004-tools-in-python-for-now.md) | Repository tools are written in Python until a Guizo compiler is available in continuous integration. | Accepted, temporary |
| [0005](0005-continuous-integration-without-cost.md) | Continuous integration runs on free hosted machines, with pinned actions and least permissions. | Accepted. 0008 limits one point. |
| [0006](0006-upstream-corrections.md) | The fork takes a correction of an upstream defect once its test has failed without it and passed with it in continuous integration. | Accepted. 0007 changes one point. |
| [0007](0007-corrections-in-a-lot.md) | Corrections may come together in one pull request, each in a commit of its own, when each is shown by taking it out alone. | Accepted |
| [0008](0008-a-compiler-to-download.md) | The compiler can be downloaded, as a pre-release that says that it was not built from nothing. | Accepted |
| [0009](0009-input-that-cannot-stop-a-program.md) | What comes from outside is read by functions that are proved not to panic, and the fork adds no unwinding. | Accepted |
| [0010](0010-messages-by-hand.md) | Messages and arguments are written by hand, and the fork adds no macro system. | Accepted |
| [0011](0011-float-suffixes.md) | A decimal number with a float's suffix is read as a float. | Accepted |

## When a record is needed

- A change to the language, the compiler, a proof, a specification or the trusted base.
- A divergence from upstream outside the owned paths.
- A new dependency, a licence choice, or a port from another project.
- A change to a rule in [AGENTS.md](../../AGENTS.md), the [charter](../PROJECT_CHARTER.md) or a policy.

## Template

```markdown
# NNNN. Title

- Status: Proposed, Accepted, Rejected or Superseded by NNNN
- Date: YYYY-MM-DD

## Context
What forces the decision. Facts carry labels and sources.

## Decision
What is decided, in one or two sentences.

## Consequences
What becomes easier, what becomes harder, what must now be kept true.

## Alternatives
What else was considered and why it lost.
```
