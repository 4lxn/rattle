// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0

//! A name that a project file gives may come from somebody else's library. A message that refuses it quotes it, and no
//! character that a terminal obeys, or draws as nothing, stands in the quote as it is.

use antt_elab::project::{Project, check_module_name, check_module_segment};

/// Whether a terminal takes `c` for an order, or a reader does not see it.
fn is_unseen(c: char) -> bool {
    c.is_control() || matches!(c, '\u{200b}' | '\u{202e}' | '\u{2066}')
}

#[track_caller]
fn is_quoted(why: &str, words: &str) {
    assert!(!why.chars().any(is_unseen), "{why:?}");
    assert!(why.contains(words), "{why:?}");
}

#[test]
fn a_refused_name_is_quoted_with_its_control_characters_written_out() {
    for (name, words) in [
        ("a\u{1b}[31mb", "`a\\u{1b}[31mb` is not a module name"),
        ("m.a\u{7}", "`m.a\\u{7}` is not a module name"),
        ("m.\nantt: accepted", "`m.\\u{a}antt: accepted` is not"),
        ("m\u{202e}n", "`m\\u{202e}n` is not a module name"),
        ("m.\u{1b}[2J..n", "`m.\\u{1b}[2J..n` is not"),
        ("..\u{1b}[2J", "`..\\u{1b}[2J` has an empty segment"),
        ("*.\u{200b}", "`*.\\u{200b}`: `*` cannot be"),
        ("◌.\u{9b}", "`◌.\\u{9b}`: `◌` cannot stand"),
        ("deriving.\r", "`deriving.\\u{d}`: `deriving` cannot be"),
    ] {
        is_quoted(&check_module_name(name).expect_err(name), words);
    }
    let two = check_module_segment("a.\u{1b}[2J").expect_err("it has a dot");
    is_quoted(&two, "`a.\\u{1b}[2J` is not one segment");
}

/// What a reader sees as it is stays so, and a tab only moves what follows it.
#[test]
fn a_quote_a_backslash_and_a_tab_are_quoted_as_they_are() {
    for name in ["a\"b", "a\\b", "a\tb"] {
        let why = check_module_name(name).expect_err(name);
        assert!(why.starts_with(&format!("`{name}` is not")), "{why:?}");
    }
}

#[test]
fn a_project_file_with_a_forged_name_or_mount_is_refused_in_plain_characters() {
    let room = std::env::temp_dir().join(format!("antt-forged-names-{}", std::process::id()));
    let _ = std::fs::remove_dir_all(&room);
    let write = |library: &str, text: &str| {
        let file = room.join(library).join("antt-project.json");
        std::fs::create_dir_all(room.join(library)).expect("made");
        std::fs::write(&file, text).expect("written");
        file
    };
    write("base", r#"{"name": "base"}"#);
    let refused = |text: &str| Project::read(&write("top", text)).expect_err(text);
    is_quoted(
        &refused(r#"{"name": "a\u001b[1A\u001b[2K"}"#),
        "\"name\" is no name for a library: `a\\u{1b}[1A\\u{1b}[2K` is not a module name",
    );
    is_quoted(
        &refused(r#"{"name": "top", "mounts": {"x\u001b[2J": "../base"}}"#),
        "library `base` cannot be mounted at `x\\u{1b}[2J` for library `top`",
    );
    std::fs::remove_dir_all(&room).expect("removed");
}
