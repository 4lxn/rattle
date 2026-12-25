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
5. **Record.** Add the provenance record, the component's licence and notice, and its lines in [guizo/NOTICE](../NOTICE).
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

One entry per ported component, in [registry/ports.toml](../registry/ports.toml), which people and tools both read:

| Field | Content |
|---|---|
| name | Name of the component here. |
| origin | The `id` of the project in [the registry of upstreams](../registry/upstreams.toml), which has its repository. |
| commit | Full hash of the version ported. |
| licence | SPDX identifier, as read in the origin's licence files. |
| licence_file | Where the text of that licence is here. |
| paths | Where it lives here. |
| changes | What differs from the original and why. |
| level | PORTED, VALIDATED or PROVEN. |
| property | What the proof is about, and what is not in it. |
| classification | The label of the whole component, one of those of the [charter](PROJECT_CHARTER.md#how-facts-are-labelled). |
| cryptographic | Whether [the rules for cryptography](#cryptography) apply to it. |
| ported, compared | When it was ported, and when the origin was last compared. |
| evidence | The pages and the records of measurements that show the level. |
| used_by | The other programs of this project that use it. |

`python3 guizo/tools/run.py registry-check` compares each entry with the files that it is about. It fails when a field is missing or unknown, when the origin is not in the registry of upstreams or has another licence there, when a path is not in the repository, when a path is neither a crate of `guizo/programs`, a library of `guizo/stack` nor the command in `guizo/cargo`, when a source file of the port does not name the origin and the commit, when `guizo/NOTICE` does not name the origin and the folder, when `used_by` and the `BUILD.bazel` files do not agree, and when a cryptographic port is called anything but EXPERIMENTAL. A library has no `BUILD.bazel`, so there the check finds a declared user that does not use it, and not a user that nobody declared. It reads no proof, so it cannot tell whether the level is right. That is what the evidence is for.

The first port is a SHA-256 that another project wrote and proved in Rattle. Nothing had to be translated, so the program that it is compared with is another one, Python's `hashlib`. The answers to the questions before it are on [its page](../programs/sha256/README.md).

## What is never done

- Remove or shorten a notice.
- Present ported code as original work.
- Port from a source without a licence.
- Call a port verified because its origin is.
- Weaken a specification so that a port passes.
