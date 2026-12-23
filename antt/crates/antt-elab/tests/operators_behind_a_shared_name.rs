// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0

//! An operator behind a name that is a module's and an item's too (fault E269 of `docs/soundness-record.md`).
//!
//! `Q.◌⊕◌` is the member of the item `Q`, if it has one of that name. `a Q.⊕ b` meant the operator of the module `Q` all the same, so the two forms of one name were two things.

use antt_elab::session::{CheckOptions, Checked, MemoryModules, Status, check_with};

const X: &str = "pub data ℕ : Type 0 where\n  zero : ℕ\n  suc : ℕ → ℕ\n";

/// The type has a constructor `◌⊕◌`.
const T: &str =
    "from lib.X use ℕ\n\npub data Q : Type 0 where\n  infixl 6 ◌⊕◌\n  ◌⊕◌ : ℕ → ℕ → Q\n";

/// The module has a function of that name, which takes its arguments the other way round, and an operator that the type does not have.
const Q: &str = "\
from lib.X use ℕ
from lib.T use Q

infixl 6 ◌⊕◌
abbrev pub ◌⊕◌ : ℕ → ℕ → Q
a ⊕ b = Q.◌⊕◌ b a

infixl 6 ◌⊗◌
abbrev pub ◌⊗◌ : ℕ → ℕ → Q
a ⊗ b = Q.◌⊕◌ b a
";

/// The record has a field `◌⊕◌`.
const S: &str =
    "from lib.X use ℕ\n\npub record R : Type 0 where\n  infixl 6 ◌⊕◌\n  pub ◌⊕◌ : ℕ → ℕ\n";

const R: &str =
    "from lib.X use ℕ\nfrom lib.S use R\n\ninfixl 6 ◌⊕◌\npub ◌⊕◌ : R → ℕ → ℕ\nr ⊕ n = n\n";

const LIST: &str = "pub data List (A : Type 0) : Type 0 where\n  infixr 5 ◌∷◌\n  [] : List A\n  ◌∷◌ : A → List A → List A\n";

const FILES: [(&str, &str); 8] = [
    (
        "lib",
        "pub mod X\npub mod T\npub mod Q\npub mod S\npub mod R\npub mod List\npub mod Both\npub mod Use\n",
    ),
    ("lib.X", X),
    ("lib.T", T),
    ("lib.Q", Q),
    ("lib.S", S),
    ("lib.R", R),
    ("lib.List", LIST),
    ("lib.Both", "pub use lib.Q\npub from lib.T use Q\n"),
];

/// Checks `text` as the module `lib.Use`. What it is made of is accepted.
fn run(text: &str) -> Checked {
    let map = FILES
        .iter()
        .map(|(k, v)| ((*k).to_string(), (*v).to_string()))
        .collect();
    let mut modules = MemoryModules(map);
    let text = format!("from lib.X use ℕ, zero, suc\n{text}");
    let c = antt_terms::with_large_stack(move |stack| {
        check_with(&text, "lib.Use", &mut modules, CheckOptions::on(stack))
    });
    for m in &c.modules {
        assert!(m.stopped.is_none(), "{}: {:?}", m.name, m.stopped);
        for d in &m.decls {
            assert_eq!(d.status, Status::Admitted, "{}: {:?}", m.name, d.errors);
        }
    }
    c
}

/// The text is read to its end, and its one declaration is refused in words that name the member.
fn refused_for_the_member(text: &str, member: &str, item: &str) {
    let c = run(text);
    assert!(c.stopped.is_none(), "{text}\n{:?}", c.stopped);
    let [bad] = &c.decls[..] else {
        panic!("{text}\n{} declarations", c.decls.len());
    };
    assert_ne!(bad.status, Status::Admitted, "{text}");
    let said = bad.errors.first().map(|e| e.message.to_string());
    let said = said.unwrap_or_default();
    let words = format!("`{member}` is a member of `{item}` here");
    assert!(said.contains(&words), "{text}\n{said}");
}

/// `0 q.⊕ 1 = q.◌⊕◌ 1 0`, for a path `q` to both, which is false of the constructor that `q.◌⊕◌` names.
fn refused_behind(lines: &str, q: &str) {
    refused_for_the_member(
        &format!(
            "{lines}\nbad : Path {q} (zero {q}.⊕ suc zero) ({q}.◌⊕◌ (suc zero) zero)\nbad = λ i. {q}.◌⊕◌ (suc zero) zero\n"
        ),
        &format!("{q}.◌⊕◌"),
        q,
    );
}

fn admitted(text: &str) {
    let c = run(text);
    assert!(c.stopped.is_none(), "{text}\n{:?}", c.stopped);
    assert!(!c.decls.is_empty(), "{text}");
    for d in &c.decls {
        assert_eq!(
            d.status,
            Status::Admitted,
            "{text}\n{}: {:?}",
            d.name,
            d.errors
        );
    }
}

#[test]
fn an_operator_that_a_member_covers_is_refused() {
    refused_behind("use lib.Q\nfrom lib.T use Q\n", "Q");
    refused_behind("from lib.T use Q\nuse lib.Q\n", "Q");
    // two lines give the two one name
    refused_behind("use lib.Q as N\nfrom lib.T use Q as N\n", "N");
}

/// The same, where another module passes the module and the type on.
#[test]
fn so_it_is_at_the_end_of_a_longer_path() {
    for q in ["Both.Q", "lib.Both.Q", "package.lib.Both.Q"] {
        refused_behind("use lib.Both\n", q);
    }
}

/// The same, where the lines stand in a block.
#[test]
fn so_it_is_in_a_block() {
    refused_for_the_member(
        "\nmod Block where\n  use lib.Q\n  from lib.T use Q\n\n  bad : Path Q (zero Q.⊕ suc zero) (Q.◌⊕◌ (suc zero) zero)\n  bad = λ i. Q.◌⊕◌ (suc zero) zero\n",
        "Q.◌⊕◌",
        "Q",
    );
}

/// These were refused before too, in words that did not say that the name has two meanings.
#[test]
fn so_it_is_in_a_pattern_and_for_a_field() {
    refused_for_the_member(
        "use lib.Q\nfrom lib.T use Q\n\nfirst : Q → ℕ\nfirst (a Q.⊕ b) = a\n",
        "Q.◌⊕◌",
        "Q",
    );
    refused_for_the_member(
        "use lib.R\nfrom lib.S use R\n\nbad : (r : R) → Path ℕ (r R.⊕ zero) (R.◌⊕◌ r zero)\nbad r = λ i. R.◌⊕◌ r zero\n",
        "R.◌⊕◌",
        "R",
    );
}

#[test]
fn an_operator_that_no_member_covers_is_read_as_it_was() {
    let last = "(Q.◌⊕◌ (suc zero) zero)\nok = λ i. Q.◌⊕◌ (suc zero) zero\n";
    // the type has none of that name
    admitted(&format!(
        "use lib.Q\nfrom lib.T use Q\n\nok : Path Q (zero Q.⊗ suc zero) {last}"
    ));
    // the module has another name
    admitted(&format!(
        "use lib.Q as M\nfrom lib.T use Q\n\nok : Path Q (zero M.⊕ suc zero) {last}"
    ));
    // a line brings the member by itself
    admitted(
        "use lib.Q\nfrom lib.T use Q\nfrom lib.T.Q use ◌⊕◌\n\nok : Path Q (zero ⊕ suc zero) (Q.◌⊕◌ zero (suc zero))\nok = λ i. zero ⊕ suc zero\n",
    );
    // the module is the type's own, so its operator and the member are one thing
    admitted(
        "use lib.List\nfrom lib.List use List\n\none : List ℕ\none = zero List.∷ List.[]\n\nhead : List ℕ → ℕ\nhead List.[] = zero\nhead (x List.∷ xs) = x\n",
    );
}
