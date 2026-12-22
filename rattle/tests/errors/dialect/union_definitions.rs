// Copyright 2026 Open Rattle contributors
// SPDX-License-Identifier: Apache-2.0

union Empty {}

union Generic<T: Copy> {
    value: T,
    byte: u8,
}

#[derive(Debug)]
union Printed {
    whole: u16,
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
