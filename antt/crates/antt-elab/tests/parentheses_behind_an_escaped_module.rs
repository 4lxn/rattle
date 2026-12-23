// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0

//! The formatter keeps the parentheses of a name behind what may begin an operator, also where the operator's module is written in `«»`.

use antt_elab::fmt;
use antt_elab::session::NoModules;
use antt_elab::session::operators::{Operator, brought};
use antt_terms::StackBudget;

/// `text` as the formatter lays it out among these operators.
fn laid_out(text: &str, among: &[Operator]) -> String {
    fmt::format_among(text, StackBudget::UNLIMITED, &Default::default(), among, fmt::WIDTH)
        .unwrap_or_else(|e| panic!("{}", e.render(text)))
}

#[test]
fn a_name_stays_in_parentheses_behind_an_escaped_module() {
    for module in ["Ops", "«package»", "«data»"] {
        let text = format!("x = a {module}.+ (b)\n");
        let found = brought("U", &text, &mut NoModules, Default::default(), StackBudget::UNLIMITED);
        let found = found.expect("the text is read");
        assert_eq!(laid_out(&text, &found), text, "{module}: {found:?}");
        // Without the operators, nothing in the text holds the parentheses.
        assert_eq!(laid_out(&text, &[]), format!("x = a {module}.+ b\n"), "{module}");
    }
}
