// SPDX-License-Identifier: Apache-2.0
//
// From Open Rattle (https://github.com/openrattleorg/rattle), stack/ui-primitives/src/tests/week.rs, commit
// a0582d826dd6f805ca2345c12ac156852eceab3c, under Apache-2.0.
// Modified by the Guizo project: this note was added, and nothing else changed.

use crate::week::first_day;
use datetime::calendar::Weekday::{Friday, Monday, Saturday, Sunday};

#[test]
fn the_place_decides_then_the_language() {
    for (locale, day) in [
        ("de-DE", Monday),
        ("en-GB", Monday),
        ("en-US", Sunday),
        ("en", Sunday),
        ("pt-BR", Sunday),
        ("ar", Saturday),
        ("ar-MA", Monday),
        ("fa_IR", Saturday),
        ("DV-mv", Friday),
        ("dv", Friday),
        ("fil", Sunday),
        ("zh", Monday),
        ("zh-Hant", Sunday),
        ("zh-Hans-SG", Sunday),
        ("zh-Hant-TW", Sunday),
        ("sr-Latn", Monday),
        ("en-001", Monday),
        ("ja-u-ca-japanese", Sunday),
        ("", Monday),
        ("xx", Monday),
    ] {
        assert_eq!(first_day(locale), day, "{locale:?}");
    }
}
