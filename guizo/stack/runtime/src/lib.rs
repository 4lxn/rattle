// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Open Rattle contributors
//
// From Open Rattle, https://github.com/openrattleorg/rattle,
// stack/runtime/src/lib.rs, commit a0582d826dd6f805ca2345c12ac156852eceab3c, under Apache-2.0.
// Modified by the Guizo project: this note was added, and it has the modules `branches` and `ready`, and says that there is UDP and what a panic does.

//! `runtime`: an async runtime on one thread. See issue #240 (part of #69).
//!
//! Owns: `executor` (`block_on`, `spawn`, join handles, abort and
//! `yield_now`), `future` (`join`, `join_all`, `select`, `select_all` and
//! `Either`), `time` (`sleep`, `sleep_until` and `timeout`), `reactor`
//! (waiting for the next timer, a readable or writable socket, or a wake
//! from another thread, in one `poll(2)`), `net` (non-blocking TCP
//! listeners and streams, and UDP sockets, on Unix and Windows) and
//! `branches` (the macro `select!`). Never absorbs: several worker threads
//! stealing tasks, files, or protocols on top of the sockets; those belong
//! to the crates that use it. No crates; `unsafe` only for the one
//! `poll(2)` call (`WSAPoll` on Windows), in `reactor`.
//!
//! The properties, tested in `tests/`: every spawned task runs to its end,
//! is cancelled by `abort` or when `block_on` returns, and its handle says
//! which; a panic in a task fails only that task if rustc built the
//! program, and ends the program if Rattle did; a waker from any thread,
//! a timer or a ready socket ends the wait, and nothing else polls a task;
//! timers fire in deadline order and a dropped one leaves nothing behind;
//! many sockets make progress at once on the one thread; `join` and
//! `join_all` wait for all futures without repolling finished ones, and
//! `select` and `select_all` return the first winner, alternate poll order,
//! and drop every loser.

mod branches;
pub mod executor;
pub mod future;
#[cfg(any(unix, windows))]
pub mod net;
mod reactor;
mod ready;
pub mod time;

pub use executor::{block_on, spawn, yield_now, JoinError, JoinHandle};
pub use future::{join, join_all, select, select_all, Either};
pub use time::{sleep, sleep_until, timeout, Elapsed};

#[cfg(test)]
mod tests;
