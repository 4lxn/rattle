//! The properties the crate doc claims.

use crate::{sites, Kind, Site};

fn kinds(source: &str) -> Vec<(usize, Kind, String)> {
    sites(source).into_iter().map(|Site { line, kind, text }| (line, kind, text)).collect()
}

#[test]
fn unwrap_and_expect_are_found_with_their_line() {
    let source = "fn f(x: Option<u8>) -> u8 {\n    let y = x.unwrap();\n    x.expect(\"why\") + y\n}\n";
    assert_eq!(kinds(source), vec![(2, Kind::Unwrap, ".unwrap(".into()), (3, Kind::Unwrap, ".expect(".into())]);
    let errors = "let a = r.unwrap_err();\nlet b = r\n    .expect_err(\"x\");";
    assert_eq!(kinds(errors), vec![(1, Kind::Unwrap, ".unwrap_err(".into()), (3, Kind::Unwrap, ".expect_err(".into())]);
}

#[test]
fn the_calls_that_cannot_panic_are_not_found() {
    let source = "x.unwrap_or(0); x.unwrap_or_else(|| 1); x.unwrap_or_default(); x.get(3); v.first(); fn unwrap() {} let expect = 1; x.map(|e| e);";
    assert_eq!(kinds(source), vec![]);
}

#[test]
fn the_macros_that_panic_are_found_and_the_others_are_not() {
    let source = "panic!(\"a\");\nunreachable!();\ntodo!();\nunimplemented!();\nassert!(x);\nassert_eq!(a, b);\nassert_ne!(a, b);\ndebug_assert!(x);\ndebug_assert_eq!(a, b);\ndebug_assert_ne!(a, b);\nformat!(\"x\"); vec![1]; println!(\"y\"); matches!(a, B);";
    let found = kinds(source);
    assert_eq!(found.len(), 10, "{found:?}");
    assert!(found.iter().all(|(_, kind, _)| *kind == Kind::Macro));
    assert_eq!(found[0].2, "panic!");
    assert_eq!(found[9].0, 10);
}

#[test]
fn indexing_and_slicing_are_found() {
    let source = "let a = v[0];\nlet b = &s[1..];\nlet c = f()[2];\nlet d = m[i][j];\nlet e = self.items[k];";
    let found = kinds(source);
    assert_eq!(found.iter().map(|(line, kind, _)| (*line, *kind)).collect::<Vec<_>>(), vec![
        (1, Kind::Index), (2, Kind::Index), (3, Kind::Index), (4, Kind::Index), (4, Kind::Index), (5, Kind::Index),
    ]);
}

#[test]
fn types_patterns_attributes_and_macros_with_brackets_are_not_indexing() {
    let source = "#[derive(Debug)]\nfn f(a: &[u8], b: &mut [u8], c: [u8; 4]) -> Vec<[u8; 2]> {\n    let [x, y] = c; let v = vec![1, 2]; let w: &[u8] = &[1];\n    if let [first, ..] = a { return vec![]; }\n    match a { [] => {} _ => {} }\n    let t = (1, 2); for z in [1, 2] {} Some(1)\n}";
    assert_eq!(kinds(source), vec![]);
}

#[test]
fn text_in_comments_strings_and_characters_never_counts() {
    let source = concat!(
        "// x.unwrap() and panic!() and v[0]\n",
        "/// doc: x.unwrap()\n",
        "/* block: v[0]\n   still block: panic!() */ let a = 1;\n",
        "let s = \"x.unwrap() v[0] panic!()\";\n",
        "let t = \"two\\\"quotes.unwrap()\\\"\";\n",
        "let r = r#\"raw .expect(\"x\") v[1]\"#;\n",
        "let c = '[';\n",
        "let multi = \"first line\n    v[0] x.unwrap() still text\";\n",
        "let life: &'static str = \"\"; fn g<'a>(x: &'a [u8]) {}\n",
    );
    assert_eq!(kinds(source), vec![]);
    // Code after a string on the same line still counts.
    assert_eq!(kinds("let s = \"text\"; s.unwrap();"), vec![(1, Kind::Unwrap, ".unwrap(".into())]);
}

#[test]
fn the_test_module_is_not_scanned() {
    let source = "fn f() { a.unwrap(); }\n\n#[cfg(test)]\nmod tests {\n    fn t() { b.unwrap(); panic!(); v[0]; }\n}\n";
    assert_eq!(kinds(source), vec![(1, Kind::Unwrap, ".unwrap(".into())]);
}

#[test]
fn a_test_only_item_in_the_middle_hides_only_itself() {
    let source = concat!(
        "#[cfg(test)] use helper::*;\n",
        "fn first() { a.unwrap(); }\n",
        "#[cfg(test)]\n",
        "fn only_for_tests(x: [u8; 2]) -> u8 {\n    if x[0] == 0 { panic!(); }\n    x[1]\n}\n",
        "#[cfg(test)]\n#[derive(Debug)]\nstruct Probe { a: [u8; 4] }\n",
        "#[cfg(test)]\nconst TABLE: [u8; 2] = [1, 2];\n",
        "fn after() { b.expect(\"x\"); }\n",
        "#[cfg(test)]\nmod tests {\n    fn t() { c.unwrap(); }\n}\n",
        "fn last() { d.unwrap(); }\n",
    );
    assert_eq!(kinds(source), vec![
        (2, Kind::Unwrap, ".unwrap(".into()),
        (13, Kind::Unwrap, ".expect(".into()),
        (18, Kind::Unwrap, ".unwrap(".into()),
    ]);
}

#[test]
fn code_that_is_not_for_tests_only_is_scanned_and_a_whole_test_file_is_skipped() {
    assert_eq!(kinds("#[cfg(not(test))]\nfn f() { a.unwrap(); }").len(), 1);
    assert_eq!(kinds("#[cfg(feature = \"x\")]\nfn f() { a.unwrap(); }").len(), 1);
    assert_eq!(kinds("#![cfg(test)]\nfn f() { a.unwrap(); }"), vec![]);
}

#[test]
fn a_line_with_a_reason_is_allowed_and_one_without_is_not() {
    let source = "let a = v[0]; // no-panic-ok: v has one element, set three lines up\nlet b = v[0]; // no-panic-ok:\nlet c = v[0]; // no-panic-ok\nlet d = v[0]; // not a marker\nlet e = v[0];\nlet f = v[0]; // no-panic-ok:   \n";
    assert_eq!(kinds(source).iter().map(|(line, _, _)| *line).collect::<Vec<_>>(), vec![2, 3, 4, 5, 6]);
}

#[test]
fn it_does_not_panic_itself_on_odd_input() {
    for source in ["", "\"", "'", "r#\"", "/*", "x[", "[", "!", ".", "a.unwrap", "'\\", "\"\\", "r##\"abc\"#", "é[0]", "'é'.unwrap()"] {
        let _ = sites(source);
    }
}

#[test]
fn this_crate_keeps_its_own_rule_where_it_can() {
    // Its own code uses indexing, so it is not clean; what it must not use is unwrap, expect or the macros.
    let own = sites(include_str!("lib.rs"));
    let worse: Vec<_> = own.iter().filter(|site| site.kind != Kind::Index).collect();
    assert_eq!(worse, Vec::<&Site>::new());
}
