# Project charter

This is the constitution of Guizo. A change to it is a decision of the project owner and is recorded as an [ADR](DECISIONS/README.md).

## What Guizo is

Guizo is a systems programming language for high performance software whose safety and security properties are formally verifiable. It is a fork of Rattle and may evolve independently of it. It is the official implementation language of Aegis, a decentralized privacy network, and a limit of Rattle is never a reason to lower a requirement of Aegis: the limit becomes work for Guizo.

## Decisions of the owner

These are fixed. They may not be dropped or replaced silently.

1. The language is named Guizo and is a fork of Rattle, whose original upstream is `github.com/anthropics/rattle`.
2. Rattle and Rust are permanent references: Guizo follows both for as long as it exists.
3. Open source work is reused as much as licences allow. Implementations are ported to Guizo, and nothing is reinvented without a written reason.
4. Formal verification is the distinguishing feature. A security property is demonstrated, never just announced.
5. The project is open and auditable.

## Order of priorities

When two goals conflict, the earlier one wins:

1. Human safety
2. Correctness
3. Cryptographic security
4. Privacy
5. Integrity of the formal guarantees
6. Availability
7. Resistance to censorship
8. Decentralization
9. Performance
10. Efficiency
11. Operating cost
12. Convenience of development
13. Convenience of maintenance

## Principles

| Principle | What it means here |
|---|---|
| Upstream first | Look at what Rattle and Rust did before designing anything. |
| Reuse first | Prefer a port of existing open source code to a new design. |
| Guizo native | What ships in the end is written in Guizo, not wrapped foreign code. |
| Specification first | Write what a component must do before writing the component. |
| Formal verification when possible | Prove what can be proved, and say exactly what the proof covers. |
| Empirical validation always | A proof does not replace tests against the original and against reality. |
| Security, privacy and decentralization by design | They are requirements, not later features. |
| Performance by measurement | A performance claim comes with the command that measured it. |
| No undocumented assumptions | An assumption is written down and labelled. |
| No silent security downgrades | A weaker guarantee is announced, recorded and justified. |
| No unnecessary reinvention | And never a new cryptographic primitive. |

## How facts are labelled

Every claim in this repository's own documents carries one label.

| Label | Meaning |
|---|---|
| VERIFIED | Someone read the code, proof or output that shows it, and says where. |
| MEASURED | A number produced by a run that is named, with machine and command. |
| FORMALLY PROVEN | A machine checked proof exists, and the statement and its assumptions are cited. |
| DOCUMENTED UPSTREAM | An upstream document says so. Not checked independently. |
| ASSUMPTION | Taken as true without evidence. To be replaced. |
| HYPOTHESIS | A belief that an experiment or proof could refute. |
| EXPERIMENTAL | It exists and runs, and may be wrong or change. |
| UNKNOWN | Not determined. The text says what was tried. |
| REJECTED | Considered and turned down, with the reason. |
| DEPRECATED | Was true or in use, and no longer is. |

## What Guizo will not claim

- Absolute security, absolute anonymity or invulnerability, of the language or of anything written in it.
- A proof that does not exist. An axiom is called an axiom, and an unproved statement is called unproved.
- A build, test, benchmark or audit that was not run.
- Authorship of code written by others. Copyright notices and licences stay where they are.

## Rules that protect the guarantees

- The verifier is never weakened to make code pass.
- A valid test is never removed to make a build green, and an acceptance criterion is never changed because an implementation missed it.
- An unsafe escape is delimited, documented and justified, or it does not exist.
- A placeholder is never presented as an implementation.

## Governance

The project has one owner, who decides. There is no organization of maintainers, and none is to be invented. Contributions are welcome under the terms of [CONTRIBUTING.md](../../CONTRIBUTING.md). Security reports follow [SECURITY.md](../../SECURITY.md).
