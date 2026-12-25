// Copyright 2026 Anthropic PBC
// SPDX-License-Identifier: Apache-2.0

//! A number is read whole or refused, and none is cut to its low 64 bits.
use antt_bytes::bytes::{Reader, put_uint};

fn uint(bytes: &[u8]) -> Result<u64, String> {
    Reader { bytes, pos: 0 }.uint()
}

#[test]
fn a_number_of_64_bits_is_read_whole() {
    let mut bytes = Vec::new();
    put_uint(&mut bytes, u64::MAX);
    assert_eq!(bytes.len(), 10);
    assert_eq!(uint(&bytes), Ok(u64::MAX));
    assert_eq!(uint(&[0x80, 0x01]), Ok(128));
}

#[test]
fn a_number_past_64_bits_is_refused() {
    // 2^64: the bit of the tenth byte that is left over
    let mut bytes = vec![0x80; 9];
    bytes.push(0x02);
    assert!(uint(&bytes).is_err());
    // 2^70 and a long run of zero groups
    *bytes.last_mut().unwrap() = 0x40;
    assert!(uint(&bytes).is_err());
    bytes.splice(0..0, [0x80; 2]);
    assert!(uint(&bytes).is_err());
}
