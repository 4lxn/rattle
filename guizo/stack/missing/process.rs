// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0
//
// Guizo says: `Command`
//
// A program that starts another one. The library of the base has no std::process::Command, Child or Stdio.

use std::process::Command;

fn main() {
    let ended = Command::new("true").status().expect("it starts");
    assert!(ended.success());
}
