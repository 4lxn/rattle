# messages

This library has the messages between a server and the agents of its machines. It writes and reads them in two forms: as bytes, in the format of the Rust crate `postcard`, and as a line of JSON, as `serde_json` writes the same enum. This project wrote it, on top of [postcard](../postcard/README.md) and of [coilson](../coilson/README.md).

It is EXPERIMENTAL, as everything here is. The messages are this project's own, and few on purpose: they are there to show how such a protocol is written and proved.

| To an agent | From an agent |
|---|---|
| `Ping { nonce }` | `Hello { version, name }` |
| `Facts` | `Pong { nonce }` |
| `Run { task, program, arguments, milliseconds }` | `Facts { processors, memory_total, memory_available, processes, up }` |
| `Stop { task }` | `Output { task, stream, text }` |
| | `Ended { task, how }` |

`stream` is `Out` or `Error`. `how` is `Exited { code }`, `Killed { signal }`, `TimedOut` or `NotStarted { reason }`, where the reason may be missing.

## The four programs

A stream has each message in a frame: its length in 4 bytes, the lowest first, and then as many bytes, at most 1,048,576. A line has one message as JSON.

| Program | It reads | It writes |
|---|---|---|
| [`read_to_agent`](../read_to_agent/src/main.rt) and [`read_from_agent`](../read_from_agent/src/main.rt) | frames | a line for each frame. For a frame that is no message the line is `{"Malformed":{"frame":N,"bytes":LENGTH}}`, and the next frame is read all the same. If the input can't be cut, the last line is `{"Broken":{"at":OFFSET}}`. |
| [`write_to_agent`](../write_to_agent/src/main.rt) and [`write_from_agent`](../write_from_agent/src/main.rt) | lines | a frame for each line that is a message. A line that is none gives no frame, and the next one is read all the same. |

They exit with 0 if everything in the input was a message, with 2 if something was not, and with 1 if a read or a write failed.

```console
$ printf '{"Ping":{"nonce":300}}\n"Facts"\n' | write_to_agent | read_to_agent
{"Ping":{"nonce":300}}
"Facts"
```

## The formats

The bytes of a message are the number of its variant and then its fields, as [postcard](../postcard/README.md#the-format) says for each type. `Ping { nonce: 300 }` is `00 ac 02`. Nothing may follow a message in its frame.

In JSON a variant with fields is an object with one member, and a variant without fields is its name: `{"Stop":{"task":7}}`, `"Facts"`, `{"Ended":{"task":7,"how":"TimedOut"}}`. A missing reason is `null`.

A line may have its members in any order, spaces, and any character as an escape. In four things `read_line` is stricter than `serde_json` with the plain derive. In the comparison below it was never looser. These lines are messages for `serde_json` and none here:

- a line with a member that the variant doesn't have,
- a `NotStarted` without its reason,
- the fields as an array, as in `{"Ping":[300]}`,
- a variant without fields as an object, as in `{"Facts":null}`.

So a line that is taken says all that the message says, and nothing else.

## What is proved

| Function, for each direction | What the proof says |
|---|---|
| `write` | The bytes are the ones of [specs/Format.antt](specs/Format.antt), and `read` gives the same message back from them. |
| `read` | It gives the message that the bytes are by [specs/Reading.antt](specs/Reading.antt), and `None` if they are none. |
| `line` | The text is the one of the tree in [specs/Shape.antt](specs/Shape.antt), and `read_line` gives the same message back from it. |
| `read_line` | It gives the message that the line is by [specs/Taking.antt](specs/Taking.antt), and `None` if it is none. |

Every function is `#[total]`: it does not panic, and it ends. So a malformed message can't stop a program through this library. Only running out of memory can.

For the programs the proof says that the output is the report that a function in [read_messages](../read_messages/specs/Lines.antt) or [write_messages](../write_messages/specs/Frames.antt) gives for the input, and that the exit status is the one above. These functions cut the input first and look at each piece on its own. So a piece that is no message changes nothing for the ones after it.

[Run 51492140452](https://github.com/cfigueiroa/guizo/actions/runs/51492140452) checked the proofs of the library, of `postcard`, of both libraries for streams and of the four programs on 2026-12-24, with the compiler of the base. All were accepted (MEASURED, [record](../../measurements/programs-run-51492140452.json)). The published compiler of this project had accepted them too, in [run 51474044894](https://github.com/cfigueiroa/guizo/actions/runs/51474044894).

## How it was compared with Rust

[read_messages/original](../read_messages/original/src/main.rs) does the same in Rust, with `postcard` 1.1.1, `serde` 1.0.228 and `serde_json` 1.0.157. Bazel does not build it. One command gives the same inputs to both builds, and compares every byte of the output and the exit status:

```bash
cd guizo/programs && bazel build //... && bash read_messages/compare.sh
```

The same run did this: 3,248 inputs, and no difference (MEASURED). The workflow `programs` does it again at every change. First the comparison is asked about itself. It gets the programs for the other direction, and has to see that they are not the right ones.

| Direction | Inputs |
|---|---|
| From frames to lines | 1,618: ten streams, each with every variant at its limits, 20,000 random messages and 20,000 damaged ones. Then streams that begin or end anywhere, and frames at the limit and one byte over it. |
| From lines to frames | 1,630: ten files with 411,889 lines together, of which 270,165 are messages. Members change places, characters come as escapes, and many lines are damaged. Then all the lines that the first direction printed, files that begin or end anywhere, and a message at the limit and one byte over it. |
| There and back | Six streams of messages only. The frames that come back are the ones that went in, and every exit status is 0. |

In the 411,889 lines there are 5,765 that `serde_json` alone takes, for the reasons above. The program in Rust compares the JSON tree of the message with the one of the line, so it refuses them too. `--looser` counts them.

That the bytes are the ones of `postcard`, and the lines the ones of `serde_json`, is only compared. It is not proved: what those crates do is not written down in AnTT. That a whole stream comes back the same is only compared too. The proof says it for each message. A read or a write that fails was not tried.

`src/tests.rt` has one message for each variant, with the bytes and the line that the original printed for it (`read_messages to-agent --vectors`). The tests of the library write and read each of them.

## What is not proved

- **That a message means what it says.** The proof is about the form of the messages. Nothing here starts or stops a program.
- **That the specification is the right one.** A language model wrote it, and no person has reviewed it. The comparison above is what speaks for it.
- **What happens when memory runs out.** The programs keep their whole input and output in memory, and may abort.
- **Speed.** It was not measured.
- **The tools under the proof.** The compiler, the checker of proofs, Linux and the machine are trusted, as for [the other programs](../README.md#what-is-not-proved).

## What one more variant costs

Nothing here is derived, so each variant is written by hand. [decision 0010](../../docs/DECISIONS/0010-messages-by-hand.md) says why. For one with a single number, like `Stop`, that is:

| Where | Lines | Of these, to take it back from JSON |
|---|---|---|
| The type | 1 | |
| Code | 28 | 12 |
| Specification | 12 | 7 |
| Proof | 2 | 2 |

Each further field costs four lines of code: one to write it, one to read it, and the same for JSON. For the bytes there is nothing to prove by hand. For JSON one line says that the text of each field is read back.

## The mistakes

Each file in the folders `mistakes` of these crates, and of [postcard](../postcard/README.md#the-mistakes), changes one place of the code: two variants change places, a frame has no limit, `-0` is taken as a number, the program stops at the first malformed frame. The proof has to refuse every one of them, for the reason that the file names. [Run 51492140452](https://github.com/cfigueiroa/guizo/actions/runs/51492140452) refused all 22 (MEASURED, [record](../../measurements/programs-run-51492140452.json)).

## Using it

```python
deps = ["//messages"],  # in the BUILD.bazel of the program
```

```rust
use messages::{ToAgent, to_agent};

let bytes = to_agent::write(&ToAgent::Ping { nonce: 300 });
let message = to_agent::read(&bytes)?;
let line = to_agent::line(&message);
```
