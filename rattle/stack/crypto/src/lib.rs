//! SHA-2 (256/512), HMAC-SHA-256, and constant-time compare.
//!
//! Rung 1: compiles, proved safe, not yet proved correct. The properties
//! worth proving (FIPS 180-4 agreement, HMAC = K⊕op(K⊕ip) construction)
//! land at rung 2.

pub mod sha2;
pub mod hmac;
pub mod ct;

pub use sha2::{sha256, sha512};
pub use hmac::hmac_sha256;
pub use ct::eq;