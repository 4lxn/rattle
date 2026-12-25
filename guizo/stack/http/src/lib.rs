// SPDX-License-Identifier: Apache-2.0
//
// From Open Rattle (https://github.com/openrattleorg/rattle), stack/http/src/lib.rs, commit
// a0582d826dd6f805ca2345c12ac156852eceab3c, under Apache-2.0.
// Modified by the Guizo project: this note was added, and nothing else changed.

//! `http`: HTTP/1.1 for the Rattle back end. See issue #69 (B2, B4).
//!
//! Owns: reading a request head and a chunked body from bytes, writing a response to bytes,
//! routing a method and path to a handler, and choosing what to send from
//! the `Accept` fields (`negotiate`). All of it is pure: no socket, no
//! clock, no thread. The `server` crate does the I/O and calls
//! this crate, so everything here can be proved.
//!
//! Like `ui`, these files are Rattle's Rust dialect (`.rs`), so rustc builds
//! them today; contracts come when a file is renamed to `.rt`.

pub mod chunked;
pub mod negotiate;
mod read_head;
pub mod request;
pub mod response;
pub mod router;
pub mod sfv;

#[cfg(test)]
mod negotiate_tests;
#[cfg(test)]
mod sfv_tests;
#[cfg(test)]
mod tests;
