//! `http2`: HTTP/2 for the Rattle back end. See issue #272.
//!
//! Owns (currently): pure RFC 7541 HPACK header compression (`hpack`): the
//! primitives and whole header blocks, encoded and decoded, with no I/O and no
//! `unsafe`; and frames (RFC 9113): reading and writing each of the ten
//! types with section 6's rules checked (`frame`); and the server's stream
//! states and flow-control windows (`stream`). The connection driver and
//! `server` integration follow in later PRs.
//!
//! Like the rest of `stack/`, these files use Rattle's Rust dialect (`.rs`),
//! so `rustc` builds them today; contracts come when moved to `.rt`.

pub mod frame;
pub mod hpack;
pub mod stream;

#[cfg(test)]
mod tests;
