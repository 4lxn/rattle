# The anti-replay window

A receiver of numbered messages must refuse a message that it has already taken, and it cannot remember every number for ever. So it keeps the largest counter that it accepted and a few bits for the counters just below it. This folder says what such a window guarantees and proves it in AnTT.

It is a model. It has no input, no output and no code that runs. Nothing in the fork, or anywhere else, uses it yet.

## State

| What | State | Label |
|---|---|---|
| Statement and proof | [src/Lib.antt](src/Lib.antt), 47 declarations, no hole, no axiom | VERIFIED |
| Accepted by a checker restored from the cache | [Run 50681585201](https://github.com/cfigueiroa/guizo/actions/runs/50681585201): 47 declarations admitted, 0 rejected, 0 with holes. The checker had been built from the same sources by an earlier run. | MEASURED, 2026-12-20 |
| Accepted by a checker built from source in the same run | [Run 50681582448](https://github.com/cfigueiroa/guizo/actions/runs/50681582448) built the checker and then checked the proof with it: 47 declarations admitted, 0 rejected, 0 with holes. By the project's definition the statements are FORMALLY PROVEN, about the model. [VERIFICATION.md](../../docs/VERIFICATION.md#the-evidence) keeps the record. | MEASURED, 2026-12-20 |
| A false twin is refused for the right reason | [false-twin](false-twin/src/Lib.antt), refused in the same step of both runs above, with a type mismatch that names its statement | MEASURED, 2026-12-20 |
| Review of the statements | By the author of the proofs only. No second reader yet. | VERIFIED |

## The model

Counters are natural numbers. `W` is a natural number too: the largest distance below the top that the window tolerates. The window therefore covers `W + 1` counters.

| Name | Meaning |
|---|---|
| `Window` | The receiver's memory. `top` is the largest counter accepted so far. `seen d` says whether the counter `top - d` was accepted: the bits are indexed by the distance below `top`. |
| `fresh` | Nothing accepted yet: `top` is 0 and no bit is set. |
| `accepts W w s` | Would the counter `s` be accepted? Yes if `s` is above `top`. No if `s + W` is below `top`. Otherwise, yes exactly when its bit is clear. |
| `update w s` | The memory after `s` was accepted. If `s` is above `top`, it becomes the top and every bit moves down by the difference. If not, one more bit is set. |
| `offer W w s` | A counter arrives. The memory changes only if the counter is accepted. |
| `offer_all W w ts` | The counters of the list `ts` arrive one after the other. |

The ideal receiver is the specification. It keeps the list of every counter that it accepted and forgets nothing.

| Name | Meaning |
|---|---|
| `mem x acc` | The counter `x` is in the list `acc`. |
| `maxl acc` | The largest counter of the list, and 0 for the empty list. |
| `ideal_accepts W acc s` | True if and only if `s` is not in `acc` and `maxl acc ≤ s + W` (`ideal_accepts_iff`). |
| `ideal_all W acc ts` | The list after the counters of `ts` arrive: each accepted one is added. |

## What is proved

| | Name | In words | Holds for |
|---|---|---|---|
| A | `once` | Right after a counter was offered, it is refused, whether it had been accepted or not. | Every window, also one that no sequence of counters reaches. |
| B | `stays`, `stays_all` | A counter that is refused stays refused after any other counters are offered. | Every window. |
| A and B | `never_twice` | A counter that was offered is never accepted again, whatever arrives later. | Every window. |
| C | `exact` | After any counters were offered to both, the window answers every counter as the ideal receiver does. | Windows reached from `fresh`. |
| D | `bounded` | Two windows with the same `top` and the same bits at the distances 0 to `W` give the same answers after any counters. | Every pair of such windows. |

The four are needed together. A and B alone also hold for a window that refuses every counter, and for a window that never forgets a counter. C rules out the first: the ideal receiver accepts a new counter that is near enough. D rules out the need for the second: `top` and `W + 1` bits are all the memory that the answers depend on.

`maxl` is the largest counter of its list by `mem_le_maxl` (no counter of the list is above it) and `maxl_mem` (it is one of them, when the list is not empty). For the empty list it is 0, and then `maxl acc ≤ s + W` holds for every counter: a receiver that accepted nothing accepts anything.

The exact statements, as the checker reads them:

```antt
once : (W : ℕ) (w : Window) (s : ℕ) → accepts W (offer W w s) s ≡ false

stays : (W : ℕ) (w : Window) (s t : ℕ) → accepts W w s ≡ false → accepts W (offer W w t) s ≡ false

never_twice :
    (W : ℕ) (w : Window) (s : ℕ) (ts : List ℕ) →
    accepts W (offer_all W (offer W w s) ts) s ≡ false

exact :
    (W : ℕ) (ts : List ℕ) (s : ℕ) →
    accepts W (offer_all W fresh ts) s ≡ ideal_accepts W (ideal_all W [] ts) s

bounded :
    (W : ℕ) (ts : List ℕ) (v w : Window) (s : ℕ) → Alike W v w →
    accepts W (offer_all W v ts) s ≡ accepts W (offer_all W w ts) s
```

Five examples are computed by the checker for a tolerance of 2 (`example_near` and the four after it). After 5 was accepted, 3 is accepted and 2 is not. After 3 was accepted too, it is refused. After 9, the counter 7 is accepted and 6 is not.

## What the proof rests on

- The AnTT checker and everything in its [trusted base](../../docs/TRUSTED_COMPUTING_BASE.md).
- The native extension `nat`, which the project file enables. The tactic `grind_qf` and the native numbers need it, and the checker reports that native code answered in some of its checks. [What "accepted" says](../../../antt/docs/what-accepted-says.md) is upstream's account of what a verdict covers.
- The libraries of the base, mounted as `std` and `native`, as they are in the tree.
- No axiom. The project file declares none, and the gate refuses a project that declares one.

## What the model leaves out

Each of these is outside the statements above. None of them is proved, tested or claimed here.

- **The ring of words of RFC 6479.** The model moves every bit when the top advances. The RFC's point is to avoid that: it keeps the bits in a ring of blocks and only clears blocks. Showing that the ring behaves as this model is the next step, and it is not done.
- **Counter overflow.** A counter here is a natural number with no largest value. A real counter has a fixed width and wraps or is exhausted.
- **Concurrency.** `offer` is one indivisible step. A receiver with several threads must make the test and the update one step, and nothing here says how.
- **Authentication.** A real receiver asks the window only about a message that it has authenticated, or tests first, authenticates, and updates after. The model has no messages and no keys.
- **Time and resources.** Nothing is said about constant time, about memory beyond the count of bits in D, or about speed.
- **Any implementation.** No code implements this model yet, in any language.

## How it relates to RFC 6479

Read in [RFC 6479](https://www.rfc-editor.org/rfc/rfc6479.txt) on 2026-12-20 (VERIFIED, the whole text):

- Section 1 describes a window of `W` counters, from `WT - W + 1` to `WT`, where `WT` is the largest authenticated sequence number.
- The example code of section 3 refuses a sequence number only when `sequence_number + replaywin_size < replaywin_lastseq`, so it tolerates a distance of `replaywin_size` and covers one counter more than the prose. This model follows the code: `W` is the tolerated distance. The window of the prose is this model at `W - 1`.
- The example code refuses the sequence number 0 ("first == 0 or wrapped"). This model has no such rule: `fresh` accepts the counter 0.
- The example code keeps 1024 bits in 32 blocks of 32 bits and supports a window of 992. When the top advances, it clears the blocks that the top passed, at most all of them, and shifts nothing.

Nothing here proves anything about that code, or about any program that follows it.

The model is not a port. It was written from the idea of the window, and no line of the example code was translated, so the [porting policy](../../docs/PORTING_POLICY.md) asks for no provenance record.

## How to check

With a built checker `antt`, from this folder:

```sh
antt check --no-cache src                      # must exit 0
(cd false-twin && antt check --no-cache src)   # must exit 1 and name the false statement
```

Continuous integration does both for every project of `guizo/proofs` with [guizo/ci/antt-proofs.sh](../../ci/antt-proofs.sh), in the workflow `antt-build`.

## The false twin

[false-twin](false-twin/src/Lib.antt) imports the definitions of this project and states that the window accepts the counter 3 a second time. The checker computes the answer, finds `false` where the statement says `true`, and refuses with a type mismatch that names the statement. The gate requires exactly that: exit status 1 and the line of [false-twin/EXPECT](false-twin/EXPECT) in the refusal.

## How the statements were reviewed

The rule of the project is that a statement is reviewed before its proof ([VERIFICATION.md](../../docs/VERIFICATION.md), rule 1). Here the model, the statements and the proofs were written in one sitting, and the review came after the checker accepted them. What the review was:

- Each statement was read against the definitions for a hypothesis that nothing satisfies and for a conclusion that says less than it seems to. That reading is the reason for C and D beside A and B, and for the two lemmas about `maxl`.
- The five computed examples show that the model accepts and refuses concrete counters as described.
- Eight broken versions of the model were tried by hand with the same checker: a bit that is never set, bits that do not move, a window that never calls a counter too old, a tolerance that is off by one, skipped counters marked as seen, a window that refuses everything, a top that does not move, and a counter above the top that is not always accepted. Each one was refused. The two that pass A and B, the window that refuses everything and the one that never calls a counter too old, failed C, and the second failed D as well. This was one run by hand and is not in continuous integration (EXPERIMENTAL).

Nobody but the author has read the statements. A second, adversarial reader is still owed.

## Next

1. The ring of blocks of RFC 6479, proved to answer as this model does.
2. Counters of a fixed width, with what happens at the largest value.
3. The broken versions of the model as a gate in continuous integration.
