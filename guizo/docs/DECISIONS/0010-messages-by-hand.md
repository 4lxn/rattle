# 0010. Messages and arguments are written by hand, and no macro system is added

- Status: Accepted
- Date: 2026-12-24

## Context

- Rust programs derive the code that writes and reads their messages (`serde`) and their arguments (`clap`). Both are procedural macros, and the language has none (DOCUMENTED UPSTREAM, `rattle/docs/REFERENCE.md:520`).
- It does have derives made of rules: a `macro_rules!` with rules for `derive()`, and attributes that these rules read (DOCUMENTED UPSTREAM, [`rattle/docs/MACROS.md`](../../../rattle/docs/MACROS.md)). They are enough for the code. [Ravel](https://github.com/KiwiPopLLC/ravel), under Apache-2.0, derives both directions with them. Its page says that its proof "allows panics and does not establish complete format correctness" (VERIFIED, read on 2026-12-23).
- The format is the part that matters here, and a derive doesn't reach it. A macro can't write a contract in another crate, the text of a contract can't have a repetition (both DOCUMENTED UPSTREAM, on the same page), and no macro writes the files of `specs`. So what each variant means would still be written by hand, in the longer half of the work.
- Written by hand, one more variant with a single number costs this (MEASURED, on [`messages`](../../programs/messages/README.md#what-one-more-variant-costs)):

| | Lines | Of these, to take it back from JSON |
|---|---|---|
| The type | 1 | |
| Code | 28 | 12 |
| Specification | 12 | 7 |
| Proof | 2 | 2 |

- For arguments there is [clasp](https://github.com/clasp-rt/clasp), under Apache-2.0, a library written in the language. It was not tried here.

## Decision

1. The fork adds no procedural macros and no macro system of its own.
2. The messages of a protocol are written by hand, on top of [`postcard`](../../programs/postcard/README.md) for bytes and [`coilson`](../../programs/coilson/README.md) for JSON. [`messages`](../../programs/messages/README.md) is the pattern to copy.
3. What each message is in bytes and in JSON is written once, in the specification. The code has to agree with it, and it is compared with what the Rust crates give for the same enum.
4. The arguments of a program are read by hand too, as long as they are few. A program with many options takes a library that exists, and `clasp` is the first to look at.

## Consequences

- By this table an enum of forty such variants costs some 1,700 lines by hand, of which 80 are proof. That is slow to write and quick to check, because the proof finds two variants that changed places, and a reader that disagrees with its writer.
- A change to a message shows in the specification, where a reader of the pull request sees it. With a derive it would show only as a changed type.
- Whoever ports a protocol has to know its format, and not only its types.

## What would change this

- Contracts that a macro can write in another crate, or text of a contract that can repeat. Then the code and most of the specification of a plain enum could come from its type.
- A protocol of the port with so many messages that the lines above are its largest part. Then a program that writes the files from a list of messages is the next thing to try. The proof would check what it wrote, so nobody would have to trust it.

## Alternatives

- **Procedural macros in the language.** Rejected. The compiler would run code of other people while it builds, and a reader would have to know what that code wrote before knowing what was proved.
- **A derive for the code alone.** Not now. It would save 28 lines for a variant, and leave the specification and the proof as they are.
- **Trusting the Rust crates through a foreign interface.** Rejected. Their contracts would be axioms, and what they say about malformed input is the very thing that has to be shown ([0009](0009-input-that-cannot-stop-a-program.md)).
