// Copyright 2026 Anthropic PBC
// SPDX-License-Identifier: Apache-2.0

//! A number that is carried is read whole or refused, and none is cut to its low 64 bits.
use antt_text::wire::{bytes_of, value_of};

#[test]
fn a_carried_number_past_64_bits_is_refused() {
    let most = bytes_of(&u64::MAX).expect("carried");
    assert_eq!(value_of::<u64>(&most), Some(u64::MAX));
    // 1 + 2^64
    let mut more = [0x80; 10];
    (more[0], more[9]) = (0x81, 2);
    assert_eq!(value_of::<u64>(&more), None);
}
