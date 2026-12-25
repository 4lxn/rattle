# An async runtime on one thread

The library `runtime` runs tasks that wait: for a clock, for a TCP or UDP socket, for each other, or for another thread. It is a port of the runtime of [Open Rattle](https://github.com/openrattleorg/rattle/tree/a0582d826dd6f805ca2345c12ac156852eceab3c/stack/runtime). This project added UDP sockets, the macro `select!` and the proof of one part.

It is EXPERIMENTAL. **The runtime is tested, and it is not proved.** Only its queue, and the counts that tell an old task from a new one, are proved, and [what the scheduler promises](#what-the-scheduler-promises) says what that leaves open.

```rust
use runtime::{block_on, select, sleep_until, spawn};

select! {
    _ = &mut stop => return,
    _ = sleep_until(next_ping) => next_ping = ping(&socket).await,
    received = socket.recv(&mut buffer) => handle(received),
}
```

[examples/reconnect](examples/reconnect/main.rs) is a whole program: a worker talks to a server over UDP, both on one thread. The server isn't there at first, comes, goes without a word, and comes back. While nobody answers, the worker waits twice as long before each new try.

## What is in it

| Module | What it has | Who wrote it |
|---|---|---|
| `executor` | `block_on`, `spawn`, `yield_now`, and handles that wait for a task or abort it | noler-projects |
| `future` | `join`, `join_all`, `select` and `select_all` | willchristophersander, AlxcBTW |
| `time` | `sleep`, `sleep_until` and `timeout` | noler-projects |
| `reactor` | One `poll` for the next clock, every socket and a wake from another thread | noler-projects, Alec Fritsch |
| `net` | `TcpListener` and `TcpStream` | noler-projects, AlxcBTW, Alec Fritsch |
| `net/udp` | `UdpSocket`: `bind`, `connect`, `send`, `send_to`, `recv`, `recv_from` | This project |
| `branches` | `select!`, for any number of futures of different kinds | This project |
| `ready` | The queue of the executor and the count of the tasks of each place, taken out of `executor` | This project, after noler-projects |

The names are those of the commits of the origin. Each file that comes from there says so, and [changes.patch](changes.patch) has all that differs. [take.py](take.py) writes the files again from the origin and that patch.

The library is in the Rust dialect, so rustc builds the same sources.

## What ran

| Compiler | Tests of the origin | Tests of UDP and `select!` | The example |
|---|---|---|---|
| Rattle, of the published version of this project | 26 of 27 pass | 14 of 14 pass | Prints what it should |
| rustc 1.100.1 | 27 of 27 pass | 14 of 14 pass | Prints what it should |

That was [run 51833456690](https://github.com/cfigueiroa/guizo/actions/runs/51833456690) on 2026-12-25, on x86-64 Linux, with v0.1.0-alpha.4 of the compiler ([record](../../measurements/async-run-51833456690.json), MEASURED).

One test fails with the compiler of this project. `a_panic_fails_only_its_task` wants a panic to end one task and no other. In a program that Rattle builds, a panic ends the whole process, so `catch_unwind` has nothing to catch. **A task that panics takes the program with it.** Give back an error where another program would rely on this.

[guizo/ci/async.sh](../../ci/async.sh) runs the tests, each in a process of its own, and the example. It asks rustc the same.

## What the scheduler promises

| Promise | What shows it |
|---|---|
| A task that is woken gets a turn. | Proved of the queue: `Turns::ask` keeps every turn that waits and puts the new one last, and `Turns::take` gives all of them in that order and leaves none. **Not proved:** that every waker ends in `ask`, and that the executor goes through all that `take` gave. |
| A task that has ended or was aborted never runs again, even if an old waker of it is still around. | Proved of the counts: once `Places::end` has ended a task, `Places::is_live` says `false` for its turns, whatever tasks come and end after it. **Not proved:** that the executor asks `is_live` before each turn, and calls `end` for each task that ends. `cancel`, `release` and `run` in `executor` are where to read it. |
| A wake that comes just before the executor goes to sleep isn't lost. | Proved of a model, [Wakes.antt](ready/specs/Wakes.antt): whatever the order in which wakers and executor act, if the executor sleeps, a turn waits and every waker is done, then a byte is in the pipe, so `poll` returns. **The model was written by hand, and nothing checks that the code does what it says.** It takes each act as one step that all threads see in the same order. |
| Many wakes before a turn count as one, and one that comes during the turn gives another. | **Not proved**, and no test is about it alone. The flag `queued` of `executor` does it, and the model leaves it out. |
| A task is polled only after something woke it. | **Not proved.** The test `only_the_woken_task_is_polled` counts the polls. |

What is not proved rests on the tests and on the reading of the code.

The proofs are in [ready](ready). `ready/src/ready.rt` has the contracts, and the executor uses [src/ready.rs](src/ready.rs), which is the same text without them. The CI compares the two. The runtime itself is built without proofs, so nothing checks that the executor keeps the conditions of these contracts: a place that it asks for or ends is there, and no place has had 2^64 - 1 tasks.

In the same run `guizo prove` accepted these proofs, and refused each of the seven changes in [ready/mistakes](ready/mistakes) for the reason that its file says. [guizo/ci/async-proof.sh](../../ci/async-proof.sh) does this.

Three things stand in the way of proving the rest. The futures are `dyn`, the wakers are shared between threads, and `poll` is a call of Linux whose contract nobody has written here.

## Limits

- **A task that never waits stops all others.** There is one thread. In a loop that always has work, call `yield_now`.
- **In `select!`, the first line that is ready wins at the first look.** Put the stop signal and the clock above a socket that may always have something.
- `TcpStream::connect` uses a thread of its own, since the standard library has no other way.
- `UdpSocket::bind` and `connect` block while they look up a name. Give them an address.
- Only Linux was tried here. The sources have code for Windows and for other Unix systems, and it was not built here.
- Its speed was not measured.
