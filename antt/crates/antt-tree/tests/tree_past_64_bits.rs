// Copyright 2026 Anthropic PBC
// SPDX-License-Identifier: Apache-2.0

//! A number of a tree is read whole or refused, and none is cut to its low 64 bits.
use antt_tree::bytes::Bytes;

#[test]
fn a_number_of_a_tree_past_64_bits_is_refused() {
    let mut bytes = Vec::new();
    u64::MAX.put(&mut bytes);
    assert_eq!(u64::take(&mut &bytes[..]), Some(u64::MAX));
    // 2^64
    let mut bytes = vec![0x80; 9];
    bytes.push(0x02);
    assert_eq!(u64::take(&mut &bytes[..]), None);
}
