# Verification

What "verified" means in this project, and what has been verified.

## State

| What | State |
|---|---|
| Proofs written by the fork | Only those of the smoke test: that mirroring a tree twice gives the tree back, that mirroring keeps its size, and that 2 + 2 is 4. They test the checker and prove nothing about the language. |
| Proofs of the base re-checked by the fork | None. |
| The checker built from source in continuous integration | Done once, on 2026-12-20, in 760 seconds on a free hosted machine ([BENCHMARKS.md](BENCHMARKS.md)). MEASURED. |
| The built checker shown to refuse a false statement | Done in the same run: `2 + 2 ≡ 5` was refused with a type mismatch ([TESTING.md](TESTING.md)). MEASURED. |

## Words and what they require

| Word | Requires |
|---|---|
| FORMALLY PROVEN | A statement and a proof in AnTT, accepted by a checker that was built from source in the same run, with no hole and no axiom beyond those the statement declares and prints. |
| MEASURED | A number produced by a recorded command on a named machine, with the raw output kept. |
| VERIFIED | A fact read in the code, proof statement, script or test at a cited place. It says nothing about whether a proof checks. |
| DOCUMENTED UPSTREAM | Upstream's text says so. |

A proof of a thing ported from another project is a new proof. The original's proof does not carry over.

## Rules

1. **The statement comes first.** A specification is written and reviewed before the code and before the proof. A proof of the wrong statement is worth nothing, and upstream warns that a contract can say less than it seems to (`rattle/docs/THREAT_MODEL.md:56`).
2. **No weakening to make something pass.** A statement, a specification or a checker option is never relaxed because an implementation could not meet it. If the requirement was wrong, it changes through a [decision record](DECISIONS/README.md).
3. **No hidden assumption.** An axiom is declared, justified and listed. An admitted lemma is not a proof. A foreign function's contract is an axiom and is listed as one.
4. **Clean evidence.** A result counts when it comes from a clean build, without a reused cache, as upstream advises after any change to a library (`rattle/docs/THREAT_MODEL.md:53`).
5. **What is not proved is tested, and said to be tested.** Tests, fuzzing and differential checks support a claim. They never turn it into a proof.
6. **The limits are stated with the result.** Every proved property is listed with what it assumes, in [SECURITY_PROPERTIES.md](SECURITY_PROPERTIES.md).

## What cannot be verified today

See [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md). The short list: constant time, bounds on resources, liveness, the network, and anything that crosses into foreign code.

## The first proof

The roadmap's candidate is small on purpose: a property of a data structure with no input or output, checked by AnTT alone in continuous integration, before any compiler exists. It will be recorded here with its statement and the run that checked it.
