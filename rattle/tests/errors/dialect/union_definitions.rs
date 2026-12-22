// Copyright 2026 Open Rattle contributors
// SPDX-License-Identifier: Apache-2.0

use std::mem::ManuallyDrop;

union Empty {}

union Generic<T: Copy> {
    value: T,
    byte: u8,
}

union Text {
    text: ManuallyDrop<String>,
    word: u64,
}

#[derive(Clone)]
union Cloned {
    whole: u16,
}

union Twice {
    whole: u16,
    whole: u8,
}

fn main() {}
