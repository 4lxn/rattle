# Porting policy

Guizo prefers to bring good, reviewed work from other projects over writing it again. This page says how a port is done so that it can be trusted: port, prove, validate.

## Before porting

| Question | Where the answer goes |
|---|---|
| Does something reviewed already exist? Writing from scratch needs a reason. | The decision record of the port. |
| What does the licence allow? Read the licence files, not a summary. | [LICENSE_POLICY.md](LICENSE_POLICY.md) and the provenance record. |
| Which exact version? A commit hash, never a branch name. | The provenance record. |
| What was verified in the original, with which tool, under which assumptions? | The decision record. |
| What does the base lack that the component needs? | [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md). |

## The steps

1. **Specify.** Write what the component must do, independently of any code, citing the standard when there is one. The specification is reviewed before the port starts.
2. **Port.** Translate into Guizo. Keep the structure of the original recognisable so that a reviewer can read the two side by side. Keep every notice. Start each file with where it came from: project, path, commit, licence, and that it was translated and by which project.
3. **Prove.** Prove the port against the specification, in AnTT. Say exactly what is proved and what is not.
4. **Validate.** Run the port against the original on the standard's test vectors and on generated inputs, and record the result. Measure its speed against the original under the rules of [BENCHMARKS.md](BENCHMARKS.md).
5. **Record.** Add the provenance record and the component's licence and notice.
6. **Follow.** Add the origin to [the registry](../registry/upstreams.toml) so that its fixes are seen.

## What a port may be called

| Level | Requires |
|---|---|
| PORTED | It builds and its own tests pass. |
| VALIDATED | PORTED, and it agrees with the original on the standard's vectors and on differential tests. |
| PROVEN | VALIDATED, and a proof against the reviewed specification, checked from source. The level names the property. A port is never "proven" in general. |

A port inherits no level from its origin. A proof made for the original, with another tool and another semantics, is evidence that the design is sound. It says nothing about the translation.

## Cryptography

- No new primitive and no new construction. Only ports of published, reviewed designs.
- Primitives are not combined except as a published protocol specifies.
- Constant time cannot be proved in the base today, and the compiler does not emit the processor's AES and SHA instructions ([KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md)). A cryptographic port therefore states what it does about timing, and a statistical test of timing is reported as a test, never as a proof.
- Until those gaps close, a cryptographic port is EXPERIMENTAL however well its functional proof goes.

## The provenance record

One entry per ported component, in a registry file that tools can read:

| Field | Content |
|---|---|
| name | Name of the component here. |
| origin | Project and repository. |
| commit | Full hash of the version ported. |
| licence | SPDX identifier, as read in the origin's licence files. |
| paths | Where it lives here. |
| changes | What differs from the original and why. |
| level | PORTED, VALIDATED or PROVEN, with the property and the evidence. |
| date | When it was ported and when the origin was last compared. |

No component has been ported yet, so the registry does not exist. The first port creates it.

## What is never done

- Remove or shorten a notice.
- Present ported code as original work.
- Port from a source without a licence.
- Call a port verified because its origin is.
- Weaken a specification so that a port passes.
