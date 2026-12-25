// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0
//
// Guizo says: whose ABI isn't "C"
//
// On Linux, "system" is another name for "C".

extern "system" fn twice(number: i32) -> i32 {
    number * 2
}

fn main() {
    let call: extern "system" fn(i32) -> i32 = twice;
    assert!(call(21) == 42);
}
