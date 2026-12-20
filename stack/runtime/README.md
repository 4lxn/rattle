# runtime

An async runtime in plain Rust: a single-thread executor with spawned tasks, timers, and non-blocking TCP sockets waited on with `poll(2)`. Tracking: [#240](https://github.com/openrattleorg/rattle/issues/240).

| Module | What | Notes |
|---|---|---|
| `executor` | `block_on`, `spawn`, `yield_now`, `JoinHandle`, `JoinError` | `block_on(future)` runs it and every task it spawns on this thread; `handle.await`, `abort()`, `is_finished()` |
| `time` | `sleep`, `sleep_until`, `timeout`, `Elapsed` | `timeout(d, future).await` gives `Err(Elapsed)` and drops the future where it waits |
| `net` (Unix) | `TcpListener`, `TcpStream` | `bind`, `accept`, `connect`, `read`, `read_exact`, `read_to_end`, `write`, `write_all`, `shutdown` |

```rust
use runtime::{block_on, spawn, timeout, net::TcpListener};
use std::time::Duration;

block_on(async {
    let listener = TcpListener::bind("127.0.0.1:8080")?;
    loop {
        let (stream, _) = listener.accept().await?;
        spawn(async move {
            let mut line = [0; 64];
            if let Ok(Ok(n)) = timeout(Duration::from_secs(5), stream.read(&mut line)).await {
                stream.write_all(&line[..n]).await.ok();
            }
        });
    }
})
```

## Tasks

`block_on` owns the runtime for its thread; calling it inside itself panics. `spawn` (only inside `block_on`) starts a task beside the main future. A task runs only when its waker is called, and a waker kept after its task ended wakes nothing, even when a new task takes its place. A panic fails only its own task: its handle gives `Err(JoinError::Panicked(message))`. When `block_on` returns, tasks still running are dropped where they wait and their handles give `Err(JoinError::Cancelled)`, as `abort` does.

A waker may be called from any thread: it writes a byte to a socket pair the runtime waits on, but only while the runtime is waiting.

## Timers and sockets

Timers wait together: three sleeps of 200, 400 and 600 ms end at those times, in that order, in 600 ms in all. A dropped sleep or socket wait leaves nothing registered. Sockets are non-blocking; a read or write that would block waits for `poll(2)` to report the socket ready. `connect` runs on a short-lived helper thread, since a blocking connect has no portable non-blocking form in the standard library.

`poll(2)` is the crate's only `unsafe` code, declared with `unsafe extern "C"`. Not yet: more than one worker thread, UDP, Unix sockets, files, or Windows sockets.

On Windows the crate builds with `net` left out: `block_on`, tasks and timers work, and the reactor waits by parking the thread until the next timer or a wake. A task that waits for a socket needs `net`, which Windows does not have yet.
