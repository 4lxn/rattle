//! Recovery codes for a lost second factor: single-use codes made from
//! random bytes, shown to the person once, with only their hashes kept.
//!
//! Owns: `generate`, which makes `count` codes from the operating system's
//! random source and gives back the codes and the texts to store; `seal`, the
//! stored text of one code; and `verify`, which checks a typed code against
//! the stored texts and says which entry matched.
//!
//! A code is `CODE_BYTES` random bytes (80 bits), written as base32 without
//! padding (RFC 4648 section 6), so `CODE_CHARS` characters of the alphabet
//! `base32` writes: `A` to `Z` and `2` to `7`. No `0`, `1`, `8` or `9` is in
//! the alphabet, so no digit can be read as a letter, and `decode` reads
//! small letters too, so a code typed in small letters is the same code. A
//! screen that groups a code with dashes or spaces takes them off before
//! `seal` or `verify`, as with the secret of `base32`.
//!
//! The stored text is `$recovery-sha256$HASH`, where HASH is the unpadded
//! base64url of SHA-256 of the bytes the code spells. One fast SHA-256 fits
//! because each code carries 80 bits (2^80 is about 10^24 values): after a
//! store leak, guessing one code offline costs 2^80 hashes, and online tries
//! are rate-limited and single-use. A slow KDF such as PBKDF2 is for
//! low-entropy secrets like passwords, not for these. There is no salt: the
//! codes are unique random values, so a salt would add nothing, and `seal`
//! and `verify` stay pure: `generate` is the only function here that reads
//! the random source, as `otp::generate_secret` does. The prefix names the
//! algorithm, so another hash can be added beside it later.
//!
//! Using a code up: `verify` returns the position of the matching entry, and
//! the caller must delete that entry (or mark it used) in the same atomic
//! step that accepts the sign-in: a database `DELETE ... WHERE` that affects
//! one row, or an `UPDATE ... SET used = true WHERE hash = ? AND used =
//! false`. Until that step wins, two requests can both pass `verify`; after
//! it, the code matches nothing and is `None` for good. It is the same rule
//! `otp::Totp::verify` needs for its `last_step`.
//!
//! Nothing here panics on any input. A code that is the wrong length or has a
//! character outside the alphabet is `Ok(None)`, like any wrong code; a stored
//! text that `seal` did not write is `Err(Refused::Malformed)`: the store is
//! broken. Every entry is parsed and compared with `crypto::ct::eq`, whether
//! or not one matched, so the time of a call says nothing about which code was
//! right. Never absorbs: where the codes and their hashes are stored, and who
//! a user is.

use crate::base32;
use crypto::{ct, random, sha256};
use session::base64url;

/// The random bytes of one code: 80 bits.
pub const CODE_BYTES: usize = 10;
/// The characters `generate` writes for a code: `CODE_BYTES` as base32
/// without padding, five bits to a character, no bits left over.
pub const CODE_CHARS: usize = 16;
/// The most codes one `generate` makes, so the work and the store stay bounded.
pub const MAX_CODES: usize = 100;
/// The bytes of the hash in a stored text: SHA-256.
pub const HASH_LEN: usize = 32;

const PREFIX: &str = "$recovery-sha256$";

/// Why a call was refused. A wrong code is never one of these.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Refused {
    /// `generate` was asked for no codes or more than `MAX_CODES`.
    Count,
    /// The operating system gave no random bytes.
    Random(random::Error),
    /// A code that does not spell exactly `CODE_BYTES` bytes in the base32
    /// alphabet (`seal`).
    Code,
    /// A stored text that `seal` did not write: the store is broken (`verify`).
    Malformed,
}

/// A batch of codes from `generate`. It has no readable `Debug`, so a log
/// line cannot print the codes.
pub struct Batch {
    /// The codes to show to the person, once each. Never stored.
    pub codes: Vec<String>,
    /// The texts to store, one per code in the same order. Only these are kept.
    pub stored: Vec<String>,
}

/// `count` codes from the operating system's random source: each `CODE_CHARS`
/// base32 characters spelling `CODE_BYTES` random bytes, with the stored text
/// of each beside it. Show `codes` to the person once and store only `stored`.
/// `Refused::Count` for no codes or more than `MAX_CODES`.
pub fn generate(count: usize) -> Result<Batch, Refused> {
    if count == 0 || count > MAX_CODES {
        return Err(Refused::Count);
    }
    let mut batch = Batch { codes: Vec::with_capacity(count), stored: Vec::with_capacity(count) };
    for _ in 0..count {
        let mut bytes = [0u8; CODE_BYTES];
        random::fill(&mut bytes).map_err(Refused::Random)?;
        let code = base32::encode(&bytes);
        batch.stored.push(stored_of(&bytes));
        batch.codes.push(code);
    }
    Ok(batch)
}

/// The stored text of `code`: the prefix and the unpadded base64url of
/// SHA-256 of the bytes it spells. `code` must be a code: `CODE_CHARS`
/// characters of the base32 alphabet spelling exactly `CODE_BYTES` bytes, in
/// either case; anything else is `Refused::Code`.
pub fn seal(code: &str) -> Result<String, Refused> {
    let bytes = decode(code).ok_or(Refused::Code)?;
    Ok(stored_of(&bytes))
}

/// Whether `code` is one of the codes whose stored texts are in `stored`, and
/// the position of the matching entry (the last one, if the same text is
/// stored twice).
///
/// A code that does not spell `CODE_BYTES` bytes is `Ok(None)`, like any
/// wrong code. A stored text `seal` did not write is `Err(Refused::Malformed)`
/// even when another entry matches: the store is broken. To use the code up,
/// delete the entry at the returned position in the same atomic step that
/// accepts the sign-in; see the module doc.
pub fn verify(code: &str, stored: &[String]) -> Result<Option<usize>, Refused> {
    let bytes = match decode(code) {
        Some(bytes) => bytes,
        None => return Ok(None),
    };
    let want = sha256(&bytes);
    let mut hashes = Vec::with_capacity(stored.len());
    for text in stored {
        hashes.push(parse(text)?);
    }
    let mut found = None;
    for (i, hash) in hashes.iter().enumerate() {
        if ct::eq(&want, hash) {
            found = Some(i);
        }
    }
    Ok(found)
}

/// The bytes a code spells, when it is one: exactly `CODE_BYTES` of them.
fn decode(code: &str) -> Option<Vec<u8>> {
    match base32::decode(code) {
        Ok(bytes) if bytes.len() == CODE_BYTES => Some(bytes),
        _ => None,
    }
}

/// The stored text of the bytes of a code.
fn stored_of(bytes: &[u8]) -> String {
    format!("{PREFIX}{}", base64url::encode(&sha256(bytes)))
}

/// Exactly the text `seal` writes: the prefix and the unpadded base64url of
/// `HASH_LEN` bytes.
fn parse(stored: &str) -> Result<[u8; HASH_LEN], Refused> {
    let rest = stored.strip_prefix(PREFIX).ok_or(Refused::Malformed)?;
    let hash = base64url::decode(rest).map_err(|_| Refused::Malformed)?;
    let hash: [u8; HASH_LEN] = hash.try_into().map_err(|_| Refused::Malformed)?;
    Ok(hash)
}
