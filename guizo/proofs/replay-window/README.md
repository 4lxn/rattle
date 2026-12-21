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
| Broken versions of the model are refused | [Eight](#the-broken-versions), each for the reason its file names, in [run 50741560487](https://github.com/cfigueiroa/guizo/actions/runs/50741560487), which built the checker from source, and before it in [run 50740726708](https://github.com/cfigueiroa/guizo/actions/runs/50740726708) with a checker restored from the cache. Every run of `antt-build` tries them. | MEASURED, 2026-12-21 |
| Review of the statements | By their author, and on 2026-12-21 by [a second reader](#the-second-reading) that tried to refute them: an AI agent of the same kind as the author, which wrote none of them. It found no false statement. No person has read them, and no agent of another kind. | VERIFIED |

## The model

Counters are natural numbers. `W` is a natural number too: the largest distance below the top that the window tolerates. The window therefore covers `W + 1` counters.

| Name | Meaning |
|---|---|
| `Window` | The receiver's memory. `top` is the largest counter accepted so far, and 0 when none was. `seen d` says whether the counter `top - d` was accepted: the bits are indexed by the distance below `top`. |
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
- **Authentication.** A real receiver asks the window only about a message that it has authenticated, or tests first, authenticates, and updates after. The model has no messages and no keys. It accepts any counter above the top, however far above, and from then on it refuses every counter more than `W` below that one. So a caller that offers a counter it has not authenticated lets whoever sent it shut out every counter more than `W` below it. This is read from the definitions of `accepts` and `advance`, and it is not one of the statements.
- **A tolerance that changes.** `W` is an argument of `accepts` and is not part of the window. Every statement takes one `W` for the whole sequence of counters, so nothing here says what happens when a receiver uses one tolerance for one counter and another for the next. D is about the bits at the distances 0 to `W` for that one `W`: it says nothing for a receiver that keeps those bits and uses a larger tolerance later.
- **Time and resources.** Nothing is said about constant time, about memory beyond the count of bits in D, or about speed.
- **Any implementation.** No code implements this model yet, in any language.

## How it relates to RFC 6479

Read in [RFC 6479](https://www.rfc-editor.org/rfc/rfc6479.txt) on 2026-12-20 (VERIFIED, the whole text). The second reader read the whole text again on 2026-12-21, reworded the second and the fourth point, and added the last two:

- Section 1 describes a window of `W` counters, from `WT - W + 1` to `WT`, where `WT` is the largest authenticated sequence number.
- The example code of section 3 calls a sequence number too old only when `sequence_number + replaywin_size < replaywin_lastseq`, so it tolerates a distance of `replaywin_size` and covers one counter more than the prose. This model follows the code: `W` is the tolerated distance. The window of the prose is this model at `W - 1`.
- The example code refuses the sequence number 0 ("first == 0 or wrapped"). This model has no such rule: `fresh` accepts the counter 0.
- The example code keeps 1024 bits in 32 blocks of 32 bits and supports a window of 992. When the top advances, it clears each block after the block of the old top, up to and including the block of the new top, at most all 32, and shifts nothing.
- The example code takes the sequence number as a `uint32_t`, and the text does not show the structure that holds `replaywin_size` and `replaywin_lastseq`. So it does not say in what width the sum of the too-old test is computed, or what happens when that sum passes the largest value. In this model the sum is of natural numbers.
- The two masks of the example code are defined with names that the text defines nowhere, `IPSEC_BITMAP_LEN` and `IPSEC_REDUNDANT_BITS`. The points above read them as `BITMAP_LEN` and `REDUNDANT_BITS`, which the text does define.

Nothing here proves anything about that code, or about any program that follows it.

The model is not a port. It was written from the idea of the window, and no line of the example code was translated, so the [porting policy](../../docs/PORTING_POLICY.md) asks for no provenance record.

## How to check

With a built checker `antt`, from this folder:

```sh
antt check --no-cache src                      # must exit 0
(cd false-twin && antt check --no-cache src)   # must exit 1 and name the false statement
```

Continuous integration does both for every project of `guizo/proofs` with [guizo/ci/antt-proofs.sh](../../ci/antt-proofs.sh), in the workflow `antt-build`. The same workflow then tries [the broken versions](#the-broken-versions) with [guizo/ci/antt-broken.sh](../../ci/antt-broken.sh), which takes the path of the checker as its argument.

## The false twin

[false-twin](false-twin/src/Lib.antt) imports the definitions of this project and states that the window accepts the counter 3 a second time. The checker computes the answer, finds `false` where the statement says `true`, and refuses with a type mismatch that names the statement. The gate requires exactly that: exit status 1 and the line of [false-twin/EXPECT](false-twin/EXPECT) in the refusal.

## The broken versions

A statement that a wrong model also satisfies says little. So the folder [broken](broken) keeps eight wrong models, and the checker must refuse each one. A broken version is one change to [src/Lib.antt](src/Lib.antt): its file `find` holds a piece of text that stands exactly once in the file, and its file `replace` holds what takes that place. [guizo/ci/antt-broken.sh](../../ci/antt-broken.sh) writes the changed project beside the real one, runs the checker on it, and requires exit status 1 and every line of the file `EXPECT` in the refusal. It runs in the workflow `antt-build`, after the gate of the proofs. A broken version that the checker accepts fails the gate: it would mean that no statement here notices that defect.

What the checker said of each, in [run 50741560487](https://github.com/cfigueiroa/guizo/actions/runs/50741560487), which built the checker from source (MEASURED, 2026-12-21, [raw record](../../measurements/antt-build-run-50741560487.json)). [run 50740726708](https://github.com/cfigueiroa/guizo/actions/runs/50740726708), with a checker restored from the cache, had said the same of every one: the same declarations refused, for the same kind of reason, at the same place ([raw record](../../measurements/antt-broken-run-50740726708.json)). "Holds" means that the theorem was admitted for the broken model. A name is the first declaration that was refused on the way to the theorem.

| Broken version | The defect | A | B | C | D | Examples refused |
|---|---|---|---|---|---|---|
| `bit-never-set` | A counter at or below the top is accepted and its bit is not set. | `once` | Holds | `mark_seen` | Holds | `example_replay` |
| `bits-do-not-move` | The bits stay in place when the top advances. | Holds | `stays` | `advance_seen` | Holds | `example_moved` |
| `top-does-not-move` | The top stays in place when a counter above it is accepted. | `once` | `stays` | `advance_top` | Holds | `example_far`, `example_replay`, `example_left_behind` |
| `never-too-old` | No counter is called too old. | Holds | Holds | `agrees_accepts` | `alike_accepts` | `example_far`, `example_left_behind` |
| `tolerance-off-by-one` | A counter exactly `W` below the top is called too old. | Holds | Holds | `agrees_accepts` | Holds | `example_near`, `example_moved` |
| `skipped-marked-seen` | The counters that the top skips are marked as accepted. | Holds | Holds | `advance_seen` | Holds | `example_near`, `example_moved` |
| `refuses-everything` | No counter is accepted. | Holds | Holds | `agrees_accepts` | Holds | `example_near`, `example_moved` |
| `above-top-not-always-accepted` | A counter above the top is accepted only while the bit of the top is clear. | Holds | Holds | `agrees_accepts` | Holds | `example_moved` |

How to read it:

- Five of the eight keep A and B. Only C notices them, which is why C stands beside A and B.
- The checker refuses in three ways, and they do not weigh the same. For `once`, `stays` and `alike_accepts` it says that the goal does not follow, and it shows values (`NoProofFound`). For an example it computes the other value (`TypeMismatch`). For the lemmas on the way to C it says only that it finds no proof and that the goal may hold (`TacticRefused`): the proof of C no longer goes through, and that alone does not say that C is false of the broken model.
- So what shows that each of the eight answers differently from the real model is the first or the second way. Every row has an example that computes to the other value.
- The gate requires the refusals that the files `EXPECT` name. It does not require the theorems marked "Holds" to stay admitted, so that half of the table is a measurement and not a gate.
- These eight were written from the description of the eight that the author tried by hand, whose files were not kept. They need not be the same text, and the author's note below counts two that keep A and B where this table has five.

## How the statements were reviewed

The rule of the project is that a statement is reviewed before its proof ([VERIFICATION.md](../../docs/VERIFICATION.md), rule 1). Here the model, the statements and the proofs were written in one sitting, and the review came after the checker accepted them. What the review was:

- Each statement was read against the definitions for a hypothesis that nothing satisfies and for a conclusion that says less than it seems to. That reading is the reason for C and D beside A and B, and for the two lemmas about `maxl`.
- The five computed examples show that the model accepts and refuses concrete counters as described.
- Eight broken versions of the model were tried by hand with the same checker: a bit that is never set, bits that do not move, a window that never calls a counter too old, a tolerance that is off by one, skipped counters marked as seen, a window that refuses everything, a top that does not move, and a counter above the top that is not always accepted. Each one was refused. The two that pass A and B, the window that refuses everything and the one that never calls a counter too old, failed C, and the second failed D as well. That was one run by hand (EXPERIMENTAL), and its eight files were not kept. On 2026-12-21 the eight were written again from this description, and they are now [a gate](#the-broken-versions).

A person has not read the statements, and neither has an agent of another kind. That reading is still owed.

### The second reading

- Date: 2026-12-21
- Reader: a second AI agent, in a session of its own, that wrote none of the model, the statements or the proofs. It is the same kind of agent as the author, so it can share the author's blind spots, and it had read the author's notes on the state of the project.
- Read: [src/Lib.antt](src/Lib.antt) in full, this page, both project files, the false twin, the gate script, the definitions of `cond`, `not`, `&&`, `leb`, `ltb` and `eqb` in the library of the base, and the whole text of RFC 6479.
- Not done: it built nothing and ran no checker of its own. The eight broken versions were written and tried afterwards, in continuous integration. It did not open the runs on the forge again: of their records it read only the one kept under `guizo/measurements`.
- Method: for each statement, look for a hypothesis that nothing satisfies, for a conclusion that is weaker than its words here, and for a case of the definitions that the words leave out. Then work A, B, C and D out by hand from the definitions, case by case, without the checker. A proof by hand supports a statement and is not a checked proof.
- Claims of this page checked: 54. CONFIRMED 50, IMPRECISE 3, UNCHECKABLE 1. They are 1 about the state of the file, 12 about the model, 12 about what is proved, 10 statements and examples, 3 about what the proof rests on, 6 about what is left out, 7 about RFC 6479, and 3 about the false twin and the gate.

No statement is false, and none has a hypothesis that nothing satisfies. `stays` and `stays_all` ask for a refused counter, which A provides. `bounded` asks for two alike windows, and every window is alike to itself. `mem_le_maxl` asks for a counter of the list, which every list that is not empty has. `exact` has no hypothesis. The five statements printed above are those of the file, without the word `pub`, and the five examples compute as this page says.

Corrections:

| Claim | Was | Now | Evidence |
|---|---|---|---|
| `Window`, in the table of the model | `top` is the largest counter accepted so far | Adds "and 0 when none was" | `fresh` has `top = 0` and no bit set, `src/Lib.antt:20-21` |
| The too-old test of the example code of RFC 6479 | The code "refuses a sequence number only when" the sum is below the last sequence number | It "calls a sequence number too old only when" that holds | The code also refuses the sequence number 0 and a number whose bit is set, RFC 6479 section 3 |
| What the example code clears | "The blocks that the top passed" | Each block after the block of the old top, up to and including the block of the new top | The loop of `ipsec_update_replay_window` starts at `index_cur + 1` and runs `diff` times, RFC 6479 section 3 |
| C in one line, on four other pages | The window answers as "a receiver that keeps the list of all it accepted", or words to that effect | Adds that this receiver refuses a counter that is in the list or more than `W` below the largest in it | `ideal_accepts`, `src/Lib.antt:86-87` |

The claim that could not be checked is that no code implements the model in any language. Nothing in this tree does: only the false twin imports it.

What the reading adds to this page:

- `never_twice` gives the plain reading. In any sequence of offers, a counter that was offered at one place is refused at every later place, so no counter is accepted twice.
- C compares answers. That the two receivers accept the same counters at every step, so that the list of the ideal receiver is the list of what the window accepted, follows from C at each prefix of the sequence. It is not stated as a theorem.
- D compares two windows that both run the `update` of the model, which moves every bit. It does not build a window that stores `W + 1` bits. The step that such a window needs is `alike_offer`: one offer keeps two alike windows alike.
- Two limits were missing from [the list of what the model leaves out](#what-the-model-leaves-out) and are there now: a tolerance that changes, and what a caller gives away when it offers a counter that it has not authenticated.
- The points about RFC 6479 hold. Two were added: the width of the sum in the too-old test is not given, and two masks are defined with names that the text does not define.
- Every subtraction that an answer depends on has a left side at least as large as its right side. So no statement depends on the rule of the base that subtraction stops at 0.

Left as found in the proof file: two comments. The comment above the examples says that after 9 the counter "5 no longer is" near enough, and the example under it checks 6. The comment on `Window` calls `top` the largest counter accepted so far, with no word on `fresh`. This page is right in both places. The file is not changed here because the evidence is tied to its bytes: [VERIFICATION.md](../../docs/VERIFICATION.md#the-evidence) records its git blob, and a change to it, even of a comment, asks for a new run that builds the checker. The two comments are to be corrected with the next change to the file.

## Next

1. The ring of blocks of RFC 6479, proved to answer as this model does.
2. Counters of a fixed width, with what happens at the largest value.
3. A reader of another kind for the statements: a person, or an agent of another family.
