# 0009. What comes from outside can't stop a program

- Status: Accepted
- Date: 2026-12-24

## Context

- A panic aborts the process. Nothing unwinds and no destructor runs, and a stack overflow kills it too (DOCUMENTED UPSTREAM, `rattle/docs/REFERENCE.md`, "A panic aborts"). So `catch_unwind` never gives an `Err`.
- Services in Rust often lean on the opposite. A task that panics over one bad message ends, and the others go on. Ported as it stands, such a service is stopped by whoever sends it that message.
- The language has another way. A function that is marked `#[total]` neither panics nor runs forever, and the compiler refuses the program unless that is proved.
- The first programs that read messages from outside are here: [`read_to_agent`, `read_from_agent`, `write_to_agent` and `write_from_agent`](../../programs/messages/README.md). A malformed message becomes one line of their output, or none, and the next message is read all the same. That is proved, and both builds agreed on 3,248 inputs, many of them damaged on purpose (MEASURED, [run 51474044894](https://github.com/cfigueiroa/guizo/actions/runs/51474044894)).

## Decision

1. The fork adds no unwinding to the runtime. A panic stays the end of the process.
2. In a program of this project, whatever comes from outside is read by functions that are `#[total]`: bytes from a file, a pipe or a socket, arguments, and what the kernel says in `/proc`. What is wrong with the input comes back as a value, and the caller has to look at it.
3. The proof of the program says what it does with malformed input. "It does not crash" is not enough: the specification gives the output and the exit status for every input, the malformed ones too.
4. Where a program can't be `#[total]`, because it runs until it is told to stop, it is `#[never_panics]`, and its page says why.
5. What this does not cover is named on the page of the program.

## Consequences

- A malformed message can't stop such a program, whoever sends it. For the programs above that is a theorem about the code, and it rests on the [trusted base](../TRUSTED_COMPUTING_BASE.md#for-a-claim-about-a-verified-program).
- It costs a proof for every reader. For the messages above, one more variant costs two lines of it ([table](../../programs/messages/README.md#what-one-more-variant-costs)).
- **Memory is not covered.** An allocation that fails aborts, and no contract speaks of it. So a reader of a stream has a limit for the size of a message, and reserves nothing for a length before the bytes are there.
- **The depth of the stack is not covered** either. A reader that recurses needs a limit, as the 128 levels of [coilson](../../programs/coilson/README.md).
- A supervisor is still wanted for what is left: a full memory, a stack that runs out, a mistake in the trusted base. The process that starts the program again is the usual answer, and it needs nothing from the language.

## Alternatives

- **Unwinding in the runtime.** Rejected. It changes what every proof about a panic means, it needs tables that the compiler doesn't write, and destructors would run in states that no contract describes. What it would buy is to go on after a mistake that the proof already excludes.
- **One process for each task.** Not now. It holds against a full memory too, but it costs a protocol between the processes and a second program to prove.
- **Reading with checks and no proof.** Rejected. It is what most programs do, and the case that nobody thought of is the one that stops them.
