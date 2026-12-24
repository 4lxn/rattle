# Verification

What "verified" means in this project, and what has been verified.

## State

| What | State |
|---|---|
| Proofs written by the fork | Of a model, one: [an anti-replay window](#the-first-proof), 47 declarations, no hole, no axiom. Of programs, two: `installments` and `check_windows_paths`, and [SECURITY_PROPERTIES.md](SECURITY_PROPERTIES.md#about-programs) says what is proved of each. By the words below the first is FORMALLY PROVEN and the programs are not, because the compiler that proved them was built by an earlier run. The three facts of the smoke test, that mirroring a tree twice gives the tree back, that mirroring keeps its size, and that 2 + 2 is 4, only test the checker. |
| Proofs taken from other projects | Those of the library `sha256` and of the program that uses it, which [martinshane/rattle-sha256](https://github.com/martinshane/rattle-sha256) wrote ([page](../programs/sha256/README.md)). The fork's run accepted them, compared the digests with those of Python and refused each planted mistake. MEASURED. And those of the libraries [`coilproto`](../programs/coilproto/README.md) and [`coilson`](../programs/coilson/README.md), which [iluebbe](https://github.com/iluebbe/coilproto) wrote: the fork's run accepted them, and their own tests passed. MEASURED. |
| The first proof accepted by a checker built from source in the same run | Done on 2026-12-20. [Run 50681582448](https://github.com/cfigueiroa/guizo/actions/runs/50681582448) built the checker and then checked the proof with it: 47 declarations admitted, 0 rejected, 0 with holes, and the false twin refused. By the definition below, the statements about the model are FORMALLY PROVEN. See [the evidence](#the-evidence). |
| Proofs of the base re-checked by the fork | AnTT's standard library, four times on 2026-12-21. Rattle's logic and seven of the nine crates of its library, on 2026-12-22, by the checker inside the compiler that the project had built ([SMALL_PROGRAM.md](SMALL_PROGRAM.md)), and again the same day by those inside two compilers built from the sources of `main` ([TESTING.md](TESTING.md#what-runs-when-the-script-of-a-correction-of-the-compiler-changes)). All nine on 2026-12-23 and on 2026-12-24, by the compilers that are published, when each was packed ([run 51411956814](https://github.com/cfigueiroa/guizo/actions/runs/51411956814), [run 51479917455](https://github.com/cfigueiroa/guizo/actions/runs/51479917455)), and with upstream's two test commands the proofs of the compiler's own programs too ([TESTING.md](TESTING.md#what-runs-when-someone-asks-for-the-original-tests)). MEASURED. |
| The checker built from source in continuous integration | Done seven times, on 2026-12-20 and 2026-12-21, on free hosted machines: five times on x86-64 and twice on ARM64, in the times that [BENCHMARKS.md](BENCHMARKS.md) gives. MEASURED. |
| The built checker shown to refuse a false statement | Done in four of those runs, the ones of `antt-build`: `2 + 2 ≡ 5` was refused with a type mismatch ([TESTING.md](TESTING.md)). MEASURED. |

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

A model of an anti-replay window: the memory with which a receiver of numbered messages refuses a number that it has already taken. It is small on purpose: a data structure with no input and no output, checked by AnTT alone in continuous integration, with no compiler involved. Its page, [proofs/replay-window/README.md](../proofs/replay-window/README.md), describes the model in full.

### What is stated and proved

The statements are in `guizo/proofs/replay-window/src/Lib.antt`. `W` is the largest distance below the top that the window tolerates.

| | Theorem | In words | Holds for |
|---|---|---|---|
| A | `once` | Right after a counter was offered, it is refused. | Every window |
| B | `stays`, `stays_all` | A counter that is refused stays refused after any other counters are offered. | Every window |
| A and B | `never_twice` | A counter that was offered is never accepted again, whatever arrives later. | Every window |
| C | `exact` | After any counters were offered to both, the window answers every counter as a receiver that keeps the list of every counter it accepted and refuses a counter that is in the list or more than `W` below the largest in it. | Windows reached from the empty one |
| D | `bounded` | Two windows with the same top and the same bits at the distances 0 to `W` give the same answers after any counters. | Every pair of such windows |

A and B alone also hold for a window that refuses everything. C excludes that, and D shows that the top and `W + 1` bits are all the memory the answers depend on.

### The evidence

| Fact | Value | Label |
|---|---|---|
| Commit | `f7477db1e2df0be13f437fe44d4ab34fdcffd9a9`, which is `59ae3ddd9fe0dd104ae9dbe93988313d08af654a` since [the rewrite of 2026-12-20](#the-rewrite-of-2026-12-20), with the same tree | VERIFIED |
| Statement and proof | `guizo/proofs/replay-window/src/Lib.antt`, git blob `2d834ae315484823ec272686a685ba5abdfabd19` | VERIFIED |
| Command | `antt check --no-cache src`, run by `guizo/ci/antt-proofs.sh` | VERIFIED |
| Run with a checker restored from the cache | [50681585201](https://github.com/cfigueiroa/guizo/actions/runs/50681585201), of the pull request. The checker was built from tree `622e065c08bc3f4300aabff45c91902fb0d28b38` of `antt/` by an earlier run. Verdict: 47 declarations admitted, 0 rejected, 0 with holes, exit status 0. | MEASURED, 2026-12-20 |
| The false twin in that run | Refused, exit status 1, with ``TypeMismatch: in `replayed-counter-accepted` ``: the statement says `true` where the window computes `false`. | MEASURED, 2026-12-20 |
| Run with a checker built in the same run | [50681582448](https://github.com/cfigueiroa/guizo/actions/runs/50681582448), started by hand with `clean` set on the commit above. It skipped the search for a cached binary, built the checker in 749 seconds and checked the proof with that binary. Verdict: 47 declarations admitted, 0 rejected, 0 with holes, and the gate ended with `proofs: ok`. | MEASURED, 2026-12-20 |
| The checker of that run | `antt` of 56,484,992 bytes with SHA-256 `aa429237086d1497849e850b362d50de67608709ef7aa66f37411a7702e98e3f`, built from tree `622e065c08bc3f4300aabff45c91902fb0d28b38` of `antt/` with `rustc 1.99.0-nightly (d453bdd8f 2026-08-14)`. | MEASURED, 2026-12-20 |
| The false twin in that run | Refused, exit status 1, with the same type mismatch on `replayed-counter-accepted`. | MEASURED, 2026-12-20 |
| Raw record of that run | [measurements/antt-build-run-50681582448.json](../measurements/antt-build-run-50681582448.json) | |
| A second run with a checker built in the same run | [50741560487](https://github.com/cfigueiroa/guizo/actions/runs/50741560487), started by hand with `clean` set on commit `a8360c1ed32838d1b942a75c012fc342df0137d9`, where the statement and the proof are the same blob. It skipped the search for a cached binary, built the checker in 939 seconds and checked the proof with that binary, an `antt` of the same size with SHA-256 `54c1b8eaf744870add87cb81374ccb96611491558653e618fb2626b8c261e81b`. Verdict: 47 declarations admitted, 0 rejected, 0 with holes, the gate ended with `proofs: ok`, and the false twin was refused with exit status 1 for the same type mismatch. The same binary then refused each of the eight broken versions. | MEASURED, 2026-12-21 |
| Raw record of that run | [measurements/antt-build-run-50741560487.json](../measurements/antt-build-run-50741560487.json) | |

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
- The statements were reviewed by their author, and on 2026-12-21 by a second reader that tried to refute them: an AI agent of the same kind as the author, which wrote none of them. It found no false statement, and it corrected sentences that said more or less than a statement, on the page of the proof and on four other pages ([what it did and found](../proofs/replay-window/README.md#the-second-reading)). No person has read the statements, and no agent of another kind. That reading is still owed.
- Eight broken versions of the model are tried in continuous integration since 2026-12-21, and each must be refused ([the table](../proofs/replay-window/README.md#the-broken-versions)). For four of them the only refusal at a theorem is that the proof of C no longer goes through, which does not say that C is false of them. What tells those four from the real model is an example that computes to the other value.

## The rewrite of 2026-12-20

Four commits of `main` were recreated on 2026-12-20, by a force push that the rules of the forge allow to the administrator role only, to correct the author field of the merge commit of pull request 1. Each new commit has the tree, the message, the author name and the author date of the commit it replaces. Its committer, its committer date and its parents differ, and the two merge commits no longer carry the signature that the forge had put on them (VERIFIED, 2026-12-21, by comparing each pair in a clone that has both).

| Before | After | Tree of both |
|---|---|---|
| `2638a3b6159cc5bd15488dbcab040915eb03ac52` | `4c361a7ffdb15166c20cfe9c23dcdc07cc82d92f` | `33719296ab670bf5c5f724656217db6ce74e6536` |
| `f7477db1e2df0be13f437fe44d4ab34fdcffd9a9` | `59ae3ddd9fe0dd104ae9dbe93988313d08af654a` | `891aae54e342b75fda9f504a8e082a0b807dc6b8` |
| `aed306d9237c34a0f9e49761d00165bf2700caa6` | `d2c73e4fbe50ff32f9e7efb39de90d2f66ebc333` | `94c058d45dd15ef0b34470b2e37e5d77c6ff7feb` |
| `c2c7a24fe39ceb684132746ddbcbc4af483849ff` | `58d36bec59e8ecaddde58b36e8f39aa6c64e67c2` | `94c058d45dd15ef0b34470b2e37e5d77c6ff7feb` |
| `faae56b83f0389263f8e084d68c26af36602be1f` | `a63633df12fadd851129d7ff9a9ebe631acee399` | `7f87521d0695b653da93b4ea5c84626dd6632f39` |

The fifth pair was never on `main` in its first form. It is the commit that gave `bootstrap-probe` its input `clean`, before and after the change it belongs to was moved onto the new history.

The runs recorded in this repository checked out commits of the first column, and their records keep those identifiers, because that is what the runs did. No commit of the first column is an ancestor of `main`. To relate a record to the history of `main`, find its commit in the table and compare the tree: `git rev-parse <after>^{tree}` prints the third column. The same tree means the same sources, so what a run built or checked is what `main` holds.

The rule stands: `main` is not rebased and not force pushed. This was a decision of the owner, taken once, and it is written here so that the records can still be followed. A clone or a branch made before that day has to be moved onto the new history before it is merged, or it brings the old commits back. Since 2026-12-21 the check of commit identities refuses that: `python3 guizo/tools/run.py identity-check --head c2c7a24fe39ceb684132746ddbcbc4af483849ff`, in a clone that still has the old history, fails and names `2638a3b6159c` (MEASURED, once).
