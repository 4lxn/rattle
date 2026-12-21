//! `http3`: HTTP/3 for the Rattle back end. See issue #273.
//!
//! Owns (currently): the packets of QUIC version 1 (`quic`), which HTTP/3 runs
//! on: their headers, frames, transport parameters and protection (RFC 9000
//! and RFC 9001). Not here yet: a connection (streams, loss recovery, the TLS
//! handshake), QPACK and the frames of HTTP/3.
//!
//! All of it is pure: no sockets, no clocks, no threads and no `unsafe`. Like
//! the rest of `stack/`, these files use Rattle's Rust dialect (`.rs`), so
//! `rustc` builds them today; contracts come when moved to `.rt`.

pub mod quic;

#[cfg(test)]
mod rfc9001_vectors;
#[cfg(test)]
mod tests;
