# Inventory of the base

What Rattle really is at the commit the fork started from, `3237c1496bb7566637d2bacf51c67d8c984d4e56`, read from its documents and source. Nothing was built or run for these files: they say what the repository contains, not what a machine did.

## State

| File | Topic | State |
|---|---|---|
| [01-language-surface.md](01-language-surface.md) | Surface language and front end | Skeleton. One finding. |
| [02-mir-logic-proofs.md](02-mir-logic-proofs.md) | MIR semantics, program logic and proofs | Written, first pass. |
| [03-backend-bootstrap-tcb.md](03-backend-bootstrap-tcb.md) | Backends, bootstrap and trusted base | Full first draft. Its second pass over line references is pending. |
| [04-library-runtime-os.md](04-library-runtime-os.md) | Standard library, runtime and system interface | Working notes only. |
| [05-antt.md](05-antt.md) | AnTT, the proof assistant | Interim summary only. |
| [06-x86-model.md](06-x86-model.md) | The model of x86 and Linux | Written, first pass. |
| [07-build-test-tooling.md](07-build-test-tooling.md) | Build, tests, tools and dependencies | Written, first pass. |
| [08-licensing-provenance.md](08-licensing-provenance.md) | Licences and provenance | Interim findings only. |

The unfinished files are kept because what they already hold cites file and line. Each says at its top that it is unfinished.

## How to read a finding

Every finding carries a label and a place.

| Label | Meaning here |
|---|---|
| VERIFIED | One reader read the code, proof statement, script or test at the cited place. On a theorem it means the statement was read. Whether the checker accepts the proof was not tested. |
| DOCUMENTED UPSTREAM | Upstream's text says so. Not independently checked. |
| UNKNOWN | Could not be determined from the repository. |
| ABSENT | Searched for and not found. The search is named. |

## Not reviewed yet

No finding has had a second, adversarial reader. Until that review is recorded here, treat every VERIFIED as "verified by one reader", and go to the cited line before you build on it. One known imprecision: a summary line in file 02 says "known soundness holes" where upstream's words are "known holes" (`README.md:72`).

## What is missing

- Topics 01, 04, 05 and 08 in full.
- A registry of the third-party components inside the tree, generated from topic 08.
- The adversarial review of all eight, and the corrections it brings.
