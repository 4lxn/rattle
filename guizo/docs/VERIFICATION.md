# Verification

What "verified" means in this project, and what has been verified.

## State

| What | State |
|---|---|
| Proofs written by the fork | One: [a model of an anti-replay window](#the-first-proof), 47 declarations, no hole, no axiom. Beside it, the three facts of the smoke test: that mirroring a tree twice gives the tree back, that mirroring keeps its size, and that 2 + 2 is 4. Those test the checker. None of this proves anything about the language or about a program. |
| The first proof accepted by a checker built from source in the same run | Done on 2026-12-20. [Run 50681582448](https://github.com/cfigueiroa/guizo/actions/runs/50681582448) built the checker and then checked the proof with it: 47 declarations admitted, 0 rejected, 0 with holes, and the false twin refused. By the definition below, the statements about the model are FORMALLY PROVEN. See [the evidence](#the-evidence). |
| Proofs of the base re-checked by the fork | None. |
| The checker built from source in continuous integration | Done three times, on 2026-12-20, in 760, 759 and 749 seconds on free hosted machines ([BENCHMARKS.md](BENCHMARKS.md)). MEASURED. |
| The built checker shown to refuse a false statement | Done in the three runs: `2 + 2 ≡ 5` was refused with a type mismatch ([TESTING.md](TESTING.md)). MEASURED. |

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

A model of an anti-replay window: the memory with which a receiver of numbered messages refuses a number that it has already taken. It is small on purpose: a data structure with no input and no output, checked by AnTT alone in continuous integration, before any compiler exists. Its page, [proofs/replay-window/README.md](../proofs/replay-window/README.md), describes the model in full.

### What is stated and proved

The statements are in `guizo/proofs/replay-window/src/Lib.antt`. `W` is the largest distance below the top that the window tolerates.

| | Theorem | In words | Holds for |
|---|---|---|---|
| A | `once` | Right after a counter was offered, it is refused. | Every window |
| B | `stays`, `stays_all` | A counter that is refused stays refused after any other counters are offered. | Every window |
| A and B | `never_twice` | A counter that was offered is never accepted again, whatever arrives later. | Every window |
| C | `exact` | After any counters were offered to both, the window answers every counter as a receiver that keeps the list of every counter it accepted. | Windows reached from the empty one |
| D | `bounded` | Two windows with the same top and the same bits at the distances 0 to `W` give the same answers after any counters. | Every pair of such windows |

A and B alone also hold for a window that refuses everything. C excludes that, and D shows that the top and `W + 1` bits are all the memory the answers depend on.

### The evidence

| Fact | Value | Label |
|---|---|---|
| Commit | `f7477db1e2df0be13f437fe44d4ab34fdcffd9a9` | VERIFIED |
| Statement and proof | `guizo/proofs/replay-window/src/Lib.antt`, git blob `2d834ae315484823ec272686a685ba5abdfabd19` | VERIFIED |
| Command | `antt check --no-cache src`, run by `guizo/ci/antt-proofs.sh` | VERIFIED |
| Run with a checker restored from the cache | [50681585201](https://github.com/cfigueiroa/guizo/actions/runs/50681585201), of the pull request. The checker was built from tree `622e065c08bc3f4300aabff45c91902fb0d28b38` of `antt/` by an earlier run. Verdict: 47 declarations admitted, 0 rejected, 0 with holes, exit status 0. | MEASURED, 2026-12-20 |
| The false twin in that run | Refused, exit status 1, with ``TypeMismatch: in `replayed-counter-accepted` ``: the statement says `true` where the window computes `false`. | MEASURED, 2026-12-20 |
| Run with a checker built in the same run | [50681582448](https://github.com/cfigueiroa/guizo/actions/runs/50681582448), started by hand with `clean` set on the commit above. It skipped the search for a cached binary, built the checker in 749 seconds and checked the proof with that binary. Verdict: 47 declarations admitted, 0 rejected, 0 with holes, and the gate ended with `proofs: ok`. | MEASURED, 2026-12-20 |
| The checker of that run | `antt` of 56,484,992 bytes with SHA-256 `aa429237086d1497849e850b362d50de67608709ef7aa66f37411a7702e98e3f`, built from tree `622e065c08bc3f4300aabff45c91902fb0d28b38` of `antt/` with `rustc 1.99.0-nightly (d453bdd8f 2026-08-14)`. | MEASURED, 2026-12-20 |
| The false twin in that run | Refused, exit status 1, with the same type mismatch on `replayed-counter-accepted`. | MEASURED, 2026-12-20 |
| Raw record of that run | [measurements/antt-build-run-50681582448.json](../measurements/antt-build-run-50681582448.json) | |

By the definition above, the statements of [the table before this one](#what-is-stated-and-proved) are FORMALLY PROVEN: run 50681582448 built the checker from source and checked the proof with it, with no hole and no axiom. The label belongs to those statements, which are about the model, under the assumptions that follow. It says nothing about a program.

### What it assumes

- The AnTT checker and everything in its [trusted base](TRUSTED_COMPUTING_BASE.md).
- The native extension `nat`, which the project file enables. The checker reports that native code answered in the checks of 60 kernel items of the library or of what it reaches.
- The libraries of the base, as they are in the tree.
- No axiom. The project file declares none, and the gate refuses a project that declares one.

### What it does not say

It is a proof about a model. No program follows the model yet, in any language, and a proof about a model says nothing about code that was not shown to follow it. Outside the statements: the ring of blocks of RFC 6479, counters of a fixed width and their overflow, concurrency, authentication, and time and resources.

### Where it falls short of the rules above

- Rule 1 was not followed in its order: the model, the statements and the proofs were written in one sitting, and the review of the statements came after the checker accepted them.
- The statements were reviewed by their author only. A second, adversarial reader is still owed.
- Eight broken versions of the model were each refused by the checker, by hand, once. That is not in continuous integration (EXPERIMENTAL).
