//! `no_panic`: finds the places in a Rust source file where the code can
//! panic, so that a handler can be kept free of them.
//!
//! Owns: one pure function, `sites`. A program built with Rattle aborts on a
//! panic (nothing unwinds, `catch_unwind` catches nothing), so a request
//! handler that panics ends the whole server. A handler that returns an error
//! instead (`server::fallible`) behaves the same under rustc and Rattle.
//! This crate is the check that a file keeps to that.
//!
//! The properties it keeps, tested in `tests.rs`: it reports `unwrap`,
//! `expect`, `unwrap_err`, `expect_err`, the macros `panic!`, `unreachable!`,
//! `todo!`, `unimplemented!`, `assert!`, `assert_eq!`, `assert_ne!` and
//! their `debug_` forms, and each indexing or slicing (`x[i]`, `&x[a..b]`),
//! with the line, and nothing else (`unwrap_or`, `get`, `vec![]`, types such
//! as `&[u8]`, patterns such as `[a, b]`); text inside comments, strings and
//! characters never counts; an item with `#[cfg(test)]` on it is not scanned
//! (up to its `;`, or to its closing brace if it has a body), but the code
//! after it is, and `#![cfg(test)]` skips the whole file; and a line that
//! ends with `// no-panic-ok: WHY` is allowed, with its reason.
//!
//! What it does not find, and a proof would: integer overflow, a division by
//! zero, a cast, a `RefCell` that is borrowed twice, running out of memory,
//! a stack overflow, and a panic inside a function that the code calls. It
//! is a lint, not a proof. Under Rattle, a function in plain Rattle can be
//! marked `#[never_panics]` and proved (see `rattle/docs/REFERENCE.md`).

/// What can panic.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Kind {
    /// `.unwrap()`, `.expect(..)` and their `_err` forms.
    Unwrap,
    /// A macro that panics.
    Macro,
    /// `x[i]` or `&x[a..b]`.
    Index,
}

/// One place that can panic.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Site {
    /// Counted from 1.
    pub line: usize,
    pub kind: Kind,
    /// The text that was found, such as `.unwrap(` or `panic!`.
    pub text: String,
}

const METHODS: [&str; 4] = ["unwrap", "expect", "unwrap_err", "expect_err"];
const MACROS: [&str; 10] = [
    "panic", "unreachable", "todo", "unimplemented", "assert", "assert_eq", "assert_ne", "debug_assert",
    "debug_assert_eq", "debug_assert_ne",
];

/// The places in the code of `source` that can panic, in order. Items that
/// have `#[cfg(test)]` on them are left out.
pub fn sites(source: &str) -> Vec<Site> {
    let lines = blanked(source);
    let joined: Vec<char> = lines.iter().flat_map(|(code, _)| code.chars().chain(std::iter::once('\n'))).collect();
    let kept: String = without_test_items(&joined).into_iter().collect();
    let mut found = Vec::new();
    for (index, (code, (_, comment))) in kept.split('\n').zip(lines.iter().map(|line| (&line.0, &line.1))).enumerate() {
        let allowed = comment.trim_start().strip_prefix("no-panic-ok:").is_some_and(|why| !why.trim().is_empty());
        if !allowed {
            scan(index + 1, code, &mut found);
        }
    }
    found
}

/// `code` with each item that has `#[cfg(test)]` on it blanked out (newlines
/// stay, so lines keep their numbers). The item ends at the `;` that is not
/// inside any bracket, or at the `}` that closes its body, whichever is first.
/// `#![cfg(test)]` blanks everything.
fn without_test_items(code: &[char]) -> Vec<char> {
    let mut out = code.to_vec();
    let attribute: Vec<char> = "#[cfg(test)]".chars().collect();
    let whole: Vec<char> = "#![cfg(test)]".chars().collect();
    let mut i = 0;
    while i < code.len() {
        if code[i..].starts_with(&whole) {
            return code.iter().map(|c| if *c == '\n' { '\n' } else { ' ' }).collect();
        }
        if code[i..].starts_with(&attribute) {
            let mut depth = 0usize;
            let mut end = i + attribute.len();
            while end < code.len() {
                match code[end] {
                    '(' | '[' | '{' => depth += 1,
                    ')' | ']' => depth = depth.saturating_sub(1),
                    '}' => {
                        depth = depth.saturating_sub(1);
                        if depth == 0 {
                            end += 1;
                            break;
                        }
                    }
                    ';' if depth == 0 => {
                        end += 1;
                        break;
                    }
                    _ => {}
                }
                end += 1;
            }
            for c in out[i..end.min(code.len())].iter_mut().filter(|c| **c != '\n') {
                *c = ' ';
            }
            i = end;
            continue;
        }
        i += 1;
    }
    out
}

/// Each line as (its code with comments, strings and characters replaced by
/// spaces, the text of its `//` comment). Block comments and raw strings
/// that span lines are followed across lines.
fn blanked(source: &str) -> Vec<(String, String)> {
    #[derive(Clone, Copy, PartialEq)]
    enum In {
        Code,
        Block(usize),
        Str,
        Raw(usize),
    }
    let mut state = In::Code;
    let mut lines = Vec::new();
    for line in source.lines() {
        let chars: Vec<char> = line.chars().collect();
        let mut code = String::new();
        let mut comment = String::new();
        let mut i = 0;
        while i < chars.len() {
            let c = chars[i];
            let next = chars.get(i + 1).copied();
            match state {
                In::Block(depth) => {
                    code.push(' ');
                    if c == '*' && next == Some('/') {
                        code.push(' ');
                        i += 1;
                        state = if depth == 1 { In::Code } else { In::Block(depth - 1) };
                    } else if c == '/' && next == Some('*') {
                        code.push(' ');
                        i += 1;
                        state = In::Block(depth + 1);
                    }
                }
                In::Str => {
                    code.push(' ');
                    if c == '\\' && next.is_some() {
                        code.push(' ');
                        i += 1;
                    } else if c == '"' {
                        state = In::Code;
                    }
                }
                In::Raw(hashes) => {
                    code.push(' ');
                    if c == '"' && chars[i + 1..].iter().take(hashes).filter(|h| **h == '#').count() == hashes && chars.len() - (i + 1) >= hashes {
                        for _ in 0..hashes {
                            code.push(' ');
                        }
                        i += hashes;
                        state = In::Code;
                    }
                }
                In::Code => {
                    if c == '/' && next == Some('/') {
                        comment = chars[i + 2..].iter().collect();
                        break;
                    } else if c == '/' && next == Some('*') {
                        code.push_str("  ");
                        i += 1;
                        state = In::Block(1);
                    } else if c == '"' {
                        code.push(' ');
                        state = In::Str;
                    } else if c == 'r' && (next == Some('"') || next == Some('#')) && !prev_is_word(&chars, i) {
                        let hashes = chars[i + 1..].iter().take_while(|h| **h == '#').count();
                        if chars.get(i + 1 + hashes) == Some(&'"') {
                            for _ in 0..hashes + 2 {
                                code.push(' ');
                            }
                            i += hashes + 1;
                            state = In::Raw(hashes);
                        } else {
                            code.push(c);
                        }
                    } else if c == '\'' {
                        // A character literal is 'x' or '\..' ; a lifetime has no closing quote.
                        let close = if next == Some('\\') { chars[i + 2..].iter().position(|q| *q == '\'').map(|p| i + 2 + p) } else if chars.get(i + 2) == Some(&'\'') { Some(i + 2) } else { None };
                        match close {
                            Some(end) => {
                                for _ in i..=end {
                                    code.push(' ');
                                }
                                i = end;
                            }
                            None => code.push(c),
                        }
                    } else {
                        code.push(c);
                    }
                }
            }
            i += 1;
        }
        // A string that does not end on its line goes on (a line ending in `\` or a plain multi-line one).
        lines.push((code, comment));
    }
    lines
}

fn prev_is_word(chars: &[char], i: usize) -> bool {
    i > 0 && (chars[i - 1].is_alphanumeric() || chars[i - 1] == '_')
}

fn word(c: char) -> bool {
    c.is_alphanumeric() || c == '_'
}

fn scan(line: usize, code: &str, found: &mut Vec<Site>) {
    let chars: Vec<char> = code.chars().collect();
    let mut i = 0;
    while i < chars.len() {
        let c = chars[i];
        if word(c) && !prev_is_word(&chars, i) {
            let end = i + chars[i..].iter().take_while(|w| word(**w)).count();
            let name: String = chars[i..end].iter().collect();
            let after = chars[end..].iter().find(|s| !s.is_whitespace()).copied();
            let before = chars[..i].iter().rev().find(|s| !s.is_whitespace()).copied();
            if before == Some('.') && after == Some('(') && METHODS.contains(&name.as_str()) {
                found.push(Site { line, kind: Kind::Unwrap, text: format!(".{name}(") });
            } else if chars.get(end) == Some(&'!') && MACROS.contains(&name.as_str()) {
                found.push(Site { line, kind: Kind::Macro, text: format!("{name}!") });
            }
            i = end;
            continue;
        }
        if c == '[' && i > 0 && (word(chars[i - 1]) || chars[i - 1] == ')' || chars[i - 1] == ']') {
            // `x[`, `f()[` and `a[0][`: an index. `vec![`, `#[`, `&[`, ` [` and `<[` are not.
            let start = chars[..i].iter().rev().take_while(|w| word(**w)).count();
            let word_before: String = chars[i - start..i].iter().collect();
            if !matches!(word_before.as_str(), "mut" | "in" | "return" | "else" | "match" | "if" | "dyn" | "impl" | "as" | "move") {
                found.push(Site { line, kind: Kind::Index, text: "[".into() });
            }
        }
        i += 1;
    }
}

#[cfg(test)]
mod tests;
