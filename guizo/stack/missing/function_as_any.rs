// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0
//
// Guizo says: doesn't implement `Any`
//
// The type of a function, or of a closure, is `Any` in Rust, so a map can have it as a key.

use std::any::{Any, TypeId};

fn page() -> u32 {
    1
}

fn key<F: Fn() -> u32 + Any>(_: F) -> TypeId {
    TypeId::of::<F>()
}

fn main() {
    assert!(key(page) == key(page));
    assert!(key(page) != key(|| 2));
}
