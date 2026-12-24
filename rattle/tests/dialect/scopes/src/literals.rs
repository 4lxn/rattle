// Copyright 2026 Anthropic PBC
// SPDX-License-Identifier: Apache-2.0

macro_rules! labeled {
    ($name:ident) => { concat!(stringify!($name), " is {}") };
}

macro_rules! here {
    () => { line!() };
}

fn whereabouts() {
    assert!(line!() == 13);
    assert!(
        here!() == 15
    );
    assert!(file!().ends_with("src/literals.rs") && module_path!().ends_with("::literals"));
    assert!(include_str!("greeting.txt") == "say \"hello\"\n");
    assert!(include_str![r"greeting.txt"] == include_str!("greeting\x2etxt"));
}

// Modified by the Guizo project: from upstream pull request 21 (commit e1228fad8c36), `check`
// asserts that `concat!` keeps the digits of a number with a float suffix as written. `wide_floats` is of
// correction float-suffix of guizo/registry/corrections.toml.
pub fn check() {
    whereabouts();
    wide_floats();
    assert!(concat!("a", 'b', 0x10, -1_0, 2.50, true) == "ab16-102.50true");
    assert!(concat!(0007f64, " ", -0_1_f32, " ", 007u8, " ", 0xff32) == "0007 -01 7 65330");
    assert!(stringify!(f ( a , b+1 )) == "f(a, b+1)");
    assert!(format!(labeled!(width), 3).as_str() == "width is 3");
}

/// A decimal number with a float suffix is a float, so it may be 2^128 or more.
fn wide_floats() {
    assert!(
        concat!(340282366920938463463374607431768211455f64)
            == "340282366920938463463374607431768211455"
    );
    assert!(
        concat!(340282366920938463463374607431768211456f64)
            == "340282366920938463463374607431768211456"
    );
    assert!(
        concat!(1_0000000000000000000000000000000000000000_f64)
            == "10000000000000000000000000000000000000000"
    );
    assert!(340282366920938463463374607431768211456f64.to_bits() == 0x47f0_0000_0000_0000);
    assert!(0_1_f32.to_bits() == 1.0f32.to_bits());
}
