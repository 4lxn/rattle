// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0

//! A probe of the Guizo project. guizo/ci/upstream-tests.sh copies it into the tests of a copy of
//! antt-facade. It makes the four calls that upstream issue 193 shows and prints each answer. It
//! asserts nothing: the answers are the measurement.

#[test]
fn guizo_probe_193() {
    // The term, the name asked about, and the place where the name is said to belong.
    let calls = [
        ("193.1", "λ c q x y. t", "x", 1),
        ("193.2", "λ c. λ q x y. t", "x", 1),
        ("193.3", "λ c x y r. t", "y", 2),
        ("193.4", "λ c x. λ y r. t", "y", 2),
    ];
    for (id, term, name, place) in calls {
        let answer = antt_facade::binds_elsewhere(term, name, place);
        println!("GUIZO-ANSWER {id} {answer}");
    }
}
