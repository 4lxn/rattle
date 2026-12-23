# Security properties

What Guizo claims, what it only inherits as a claim of its base, and what it does not claim. A property is listed as demonstrated only when this project has the proof or the measurement.

## Demonstrated by this project

One property, and it is a property of a model. No program follows the model yet, so nothing is demonstrated about any code.

| Property | Of what | Statement and proof | Checked from source by | Assumes |
|---|---|---|---|---|
| A counter that was offered is never accepted again, whatever arrives later. A window that started empty answers every counter as a receiver that keeps the list of all it accepted and refuses a counter that is in the list or more than `W` below the largest in it. The answers depend only on the top and on `W + 1` bits. | A model of an anti-replay window over natural numbers, with no input and no output | `once`, `stays`, `stays_all`, `never_twice`, `exact` and `bounded` in [src/Lib.antt](../proofs/replay-window/src/Lib.antt), described in [proofs/replay-window](../proofs/replay-window/README.md) | [Run 50681582448](https://github.com/cfigueiroa/guizo/actions/runs/50681582448). FORMALLY PROVEN by the definition of [VERIFICATION.md](VERIFICATION.md#the-evidence). | The checker and its trusted base, the native extension `nat`, and the libraries of the base. No axiom. The statements were read by their author and by a second AI agent of the same kind, which tried to refute them and found none false. No person has read them. |

## Inherited claims, not re-checked here

Upstream states these for a verified executable, assuming the whole [trusted base](TRUSTED_COMPUTING_BASE.md) is correct (DOCUMENTED UPSTREAM, `rattle/docs/THREAT_MODEL.md:9-17`). The fork has built the compiler twice, has proved two small programs with it ([SMALL_PROGRAM.md](SMALL_PROGRAM.md)) and has run two of the many tests that upstream has for it ([STATUS.md](STATUS.md)), so for this project each is a documented claim, not a result.

| Property | Condition | State here |
|---|---|---|
| No undefined behaviour, for any input and any thread schedule. | The program is built with proofs and has no foreign code. | Not re-checked |
| `main` meets its contract, including never panicking when the contract says so. | Same. | Not re-checked |
| Termination. | `main` is total, no thread is starved, and Linux answers the runtime's calls. A total program does no input or output. | Not re-checked |
| The executable behaves as its MIR does. | For runs on the model of x86-64 and Linux. Excludes foreign code. Allows a stack overflow at any call. | Not re-checked |

## Not claimed by anyone

Upstream says it makes no claim here, and neither does the fork (`rattle/docs/THREAT_MODEL.md:15-17`, `README.md:81-84`).

| Property | Why it matters for a privacy network |
|---|---|
| Constant time and absence of side channels | Without it, a correct cipher can still leak its key. |
| Bounds on time, memory and stack | Without them, availability cannot be proved, and a peer may be able to exhaust a node. |
| Liveness beyond termination | A server is meant to run forever and to answer. |
| What ends up on disk or on the wire | A contract about input and output describes system calls, not their effect. |
| Anything about a program built without proofs | Even safe code can corrupt memory there. |
| Anything about the network | It is not modelled. |

## Wanted

Targets of the project. Each is a HYPOTHESIS until it has a statement, a proof and a place in the first table.

| Property | First step |
|---|---|
| Parsers of untrusted input never read or write out of bounds and always terminate. | Inherited in principle from memory safety and totality. Needs a first verified parser as evidence. |
| A protocol state machine only makes the transitions of its specification. | Needs a specification style for state machines in AnTT. |
| A replay window in code accepts each packet number at most once. | The model is in the first table. Still wanted: the ring of blocks of RFC 6479 proved to answer as the model does, counters of a fixed width, and only then code that is shown to follow the model. |
| Secret dependent control flow and memory access are absent from cryptographic code. | Needs a model of leakage that the base does not have. Research. |
| Bounded memory per peer. | Needs resource bounds in contracts, an open question upstream (`README.md:83`). |

## Rules for this page

1. A row moves to "Demonstrated" only with a link to the statement, to the proof, and to the run that checked it from source.
2. The statement is reviewed as carefully as the proof, because a statement can say less than it seems to (`rattle/docs/THREAT_MODEL.md:56`).
3. Absolute words are not used: no "unbreakable", no "anonymous" without a model of the adversary, no "secure" without saying against what.
