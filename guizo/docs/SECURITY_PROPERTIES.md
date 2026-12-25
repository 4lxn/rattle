# Security properties

What Guizo claims, what it only inherits as a claim of its base, and what it does not claim. [GUARANTEES.md](GUARANTEES.md) is the short form. A property is listed as demonstrated only when this project has the proof or the measurement.

## Demonstrated by this project

### About a model

One property. No program follows the model yet, so it says nothing about any code.

| Property | Of what | Statement and proof | Checked from source by | Assumes |
|---|---|---|---|---|
| A counter that was offered is never accepted again, whatever arrives later. A window that started empty answers every counter as a receiver that keeps the list of all it accepted and refuses a counter that is in the list or more than `W` below the largest in it. The answers depend only on the top and on `W + 1` bits. | A model of an anti-replay window over natural numbers, with no input and no output | `once`, `stays`, `stays_all`, `never_twice`, `exact` and `bounded` in [src/Lib.antt](../proofs/replay-window/src/Lib.antt), described in [proofs/replay-window](../proofs/replay-window/README.md) | [Run 50681582448](https://github.com/cfigueiroa/guizo/actions/runs/50681582448). FORMALLY PROVEN by the definition of [VERIFICATION.md](VERIFICATION.md#the-evidence). | The checker and its trusted base, the native extension `nat`, and the libraries of the base. No axiom. The statements were read by their author and by a second AI agent of the same kind, which tried to refute them and found none false. No person has read them. |

### About programs

Twelve programs have a proof. The compiler proves each one before it writes it, and it refused each one with the mistakes that were planted in it. By the words of [VERIFICATION.md](VERIFICATION.md#words-and-what-they-require) this is MEASURED and not FORMALLY PROVEN, because the compiler that did it was built by an earlier run.

| Program | What is proved | What is not | Evidence |
|---|---|---|---|
| [`installments`](../examples/installments/README.md) splits a price | The parts add up to the price, there are as many as were asked for, and none is more than a cent above another. The function that splits ends without a panic. | Anything about `main`. | [run 51109164552](https://github.com/cfigueiroa/guizo/actions/runs/51109164552), [record](../measurements/installments-run-51109164552.json) |
| [`check_windows_paths`](../programs/README.md) names the paths that Windows cannot check out | What the program prints, and the status that it ends with, are those that the rules give for what it read, unless a read or a write fails. | That the rules are those of Windows. | [run 51227814308](https://github.com/cfigueiroa/guizo/actions/runs/51227814308), [record](../measurements/programs-run-51227814308.json) |
| [`print_sha256`](../programs/sha256/README.md), which another project wrote and proved with its library `sha256` | The program prints the digest that a transcription of FIPS 180-4 gives for what it read, unless that has 2^61 bytes or more, or a read or a write fails. | That the transcription is right, which no person has reviewed, and that the time does not depend on the message. | [run 51246766775](https://github.com/cfigueiroa/guizo/actions/runs/51246766775), [run 51248747422](https://github.com/cfigueiroa/guizo/actions/runs/51248747422), [record](../measurements/programs-run-51248747422.json) |
| [`report_host`](../programs/host_facts/README.md) prints what Linux says of a machine, as one line of JSON | At every moment it has opened nothing but four files of `/proc` and the folder itself, each only to read. What it has written, to standard output, is the start of such a line, made by the rules from some machine. | That the machine is this one, that the line is written to its end, and what status it ends with. A comparison with another program looks at these. | [run 51483042736](https://github.com/cfigueiroa/guizo/actions/runs/51483042736), [record](../measurements/programs-run-51483042736.json) |
| [`report_usage`](../programs/host_facts/README.md) prints how busy the processors were between readings of `/proc/stat` | What the program prints is the use that the rules give for what it read, and it ends with 0, unless a read or a write fails. | That the rules are those of Linux, which the same comparison looks at. | The same run |
| [`read_to_agent` and `read_from_agent`](../programs/messages/README.md) turn a stream of messages into lines of JSON, and `write_to_agent` and `write_from_agent` turn lines into a stream | What each one prints, and its exit status, are those that the rules give for what it read, unless a read or a write fails. A piece that is no message changes nothing for the ones after it, and no input makes a program panic. What is written for a message is read back as the same message. | That the bytes are those of the crate `postcard`, and the lines those of `serde_json`. A comparison of 3,248 inputs looks at that. | [run 51492140452](https://github.com/cfigueiroa/guizo/actions/runs/51492140452), [record](../measurements/programs-run-51492140452.json) |
| [`run_with_limit`](../programs/time_limit/README.md) runs a command with a time limit | A signal goes out only while the last answer of `waitpid` that the program noted was that the child runs. `SIGTERM` goes out only once the limit is up, and `SIGKILL` only after that and after the time in between. Once it has a child, the program ends only after it has waited for it. What it asks of Linux itself is to open the file of its lock and no other, to take that lock, to read the clock, to watch its child, to wait, and to write to standard error. | What the three functions of C that it calls do: its verdict names each as an axiom. That it notes what `waitpid` answered, and that it ends with the status that the rules give. A comparison with `timeout` looks at these. | [run 51495346905](https://github.com/cfigueiroa/guizo/actions/runs/51495346905), [record](../measurements/programs-run-51495346905.json) |
| [`keep_registry`](../programs/machines/README.md) keeps what a server knows of its machines in a file | It makes a new file only after it has read all that the agent sent and the whole registry, and gives that file the name of the old one only after Linux said that the disk has all of it. A registry with a line that is no machine is never written over. What is written is read back as the same machines, and a message changes nothing of any machine but its own. With the status 0 or 2 the new registry is in place. | What Linux does with the calls, why it ends with 1, and what comes of two copies at once. A comparison with a program in Rust looks at the first two. | [run 51512270662](https://github.com/cfigueiroa/guizo/actions/runs/51512270662) |
| [`print_matching_lines`](../programs/print_matching_lines/README.md) prints the lines that match a pattern, with a library that another project wrote and proved | Each line that has a match is printed once and in order, and nothing else is. A text that is no pattern is refused. The status is 0 or 1 only when no read and no write failed. | That a pattern means what it means to `grep`, which a comparison with 3,017 pairs of a pattern and a text looks at, and what is said on standard error. | [run 51729082800](https://github.com/cfigueiroa/guizo/actions/runs/51729082800), [record](../measurements/programs-run-51729082800.json) |

Each of them also takes the whole [trusted base](TRUSTED_COMPUTING_BASE.md#for-a-claim-about-a-verified-program) for granted, the compiler first.

## Inherited claims, not re-checked here

Upstream states these for a verified executable, assuming the whole [trusted base](TRUSTED_COMPUTING_BASE.md) is correct (DOCUMENTED UPSTREAM, `rattle/docs/THREAT_MODEL.md:9-17`). They are about every program, which no number of tests shows, so for this project each is a documented claim and not a result. What the fork has done is to run upstream's two test commands with the compiler that it publishes. Every proof that they ask for was accepted, those of the logic, of the library and of the compiler's own programs, and of 4,490 tests none failed ([TESTING.md](TESTING.md#what-runs-when-someone-asks-for-the-original-tests)). The compiler itself accepted those proofs. A second checker has read here only those of AnTT's library.

| Property | Condition |
|---|---|
| No undefined behaviour, for any input and any thread schedule. | The program is built with proofs and has no foreign code. |
| `main` meets its contract, including never panicking when the contract says so. | Same. |
| Termination. | `main` is total, no thread is starved, and Linux answers the runtime's calls. A total program does no input or output. |
| The executable behaves as its MIR does. | For runs on the model of x86-64 and Linux. Excludes foreign code. Allows a stack overflow at any call. |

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
| Parsers of untrusted input never panic, never read or write out of bounds, and always terminate. | Proved for the readers of messages and of the texts of `/proc`, in the table above, by [decision 0009](DECISIONS/0009-input-that-cannot-stop-a-program.md). Each reader that comes needs its own proof. |
| A protocol state machine only makes the transitions of its specification. | Needs a specification style for state machines in AnTT. |
| A replay window in code accepts each packet number at most once. | The model is in the first table. Still wanted: the ring of blocks of RFC 6479 proved to answer as the model does, counters of a fixed width, and only then code that is shown to follow the model. |
| Secret dependent control flow and memory access are absent from cryptographic code. | Needs a model of leakage that the base does not have. Research. |
| Bounded memory per peer. | Needs resource bounds in contracts, an open question upstream (`README.md:83`). |

## Rules for this page

1. A row moves to "Demonstrated" only with a link to the statement, to the proof, and to the run that checked it from source.
2. The statement is reviewed as carefully as the proof, because a statement can say less than it seems to (`rattle/docs/THREAT_MODEL.md:56`).
3. Absolute words are not used: no "unbreakable", no "anonymous" without a model of the adversary, no "secure" without saying against what.
