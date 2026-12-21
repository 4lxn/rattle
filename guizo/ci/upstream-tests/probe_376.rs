
// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0

// A probe of the Guizo project. guizo/ci/upstream-tests.sh lays it after the last line of a copy
// of antt-facade's tests/terms.rs, whose helpers it uses. It checks the four terms in the table of
// upstream issue 376, each with `$n` bound to 1 around it as a macro's argument is, and prints
// whether the facade accepts the term or what it says when it refuses. It asserts nothing: the
// answers are the measurement.
#[test]
fn guizo_probe_376() {
    let checked = |text: &str| {
        let mut module = Module::default();
        module.use_module(path("Prim.Native.Nat"));
        let body = let_number("$n", 1, snippet(text));
        module.define("it", natural(), body, false, 0);
        check(module, "")
    };

    let terms = [
        ("376.1", "elim $n [ Nat.suc $n ↦ 0 | _ ↦ 1 ]"),
        ("376.2", "let ($n , rest) : ℕ × ℕ = (2 , 3) in $n"),
        ("376.3", "let first : ℕ × ℕ → ℕ = λ ($n , rest). $n in first (2 , 3)"),
        ("376.4", "let $n : ℕ = 2 in $n"),
    ];
    for (id, text) in terms {
        match checked(text) {
            Ok(()) => println!("GUIZO-ANSWER {id} accepted"),
            Err(error) => println!("GUIZO-ANSWER {id} refused: {:?}", error.message()),
        }
    }
}
