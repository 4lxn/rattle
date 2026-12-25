// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0
//
// Guizo ends with: 132
//
// A panic ends the whole program, so nothing can catch it. Rustc does the same when it is told to abort.

fn main() {
    let caught = std::panic::catch_unwind(|| panic!("nobody catches this one"));
    assert!(caught.is_err());
}
