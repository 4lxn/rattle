// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0

//! Cases to try both programs with: a registry, the lines of an agent, and when they came.

use std::ffi::OsString;
use std::path::Path;
use std::process::ExitCode;
use std::{fs, io};

use serde::Serialize;
use serde_json::Value;

use crate::{Ending, Facts, FromAgent, Machine, Stream, push_line};

/// What is in the place of the registry before the program runs.
enum Before {
    Nothing,
    Text(Vec<u8>),
    /// The file that the case before this one left.
    Same,
}

struct Case {
    before: Before,
    lines: Vec<u8>,
    seconds: u64,
}

impl Case {
    fn save(&self, folder: &Path, number: usize) -> io::Result<()> {
        match &self.before {
            Before::Nothing => fs::write(folder.join(format!("{number}.none")), b"")?,
            Before::Text(text) => fs::write(folder.join(format!("{number}.registry")), text)?,
            Before::Same => {}
        }
        fs::write(folder.join(format!("{number}.lines")), &self.lines)?;
        fs::write(folder.join(format!("{number}.seconds")), self.seconds.to_string())
    }
}

pub fn write(arguments: &[OsString]) -> ExitCode {
    let [seed, count, folder] = arguments else {
        return ExitCode::from(4);
    };
    let (Some(seed), Some(count)) = (number_in(seed), number_in(count)) else {
        return ExitCode::from(4);
    };
    let mut random = Random(seed);
    let mut cases = chosen();
    for _ in 0..count {
        cases.push(drawn(&mut random));
    }
    for (number, case) in cases.iter().enumerate() {
        if case.save(Path::new(folder), number).is_err() {
            return ExitCode::from(4);
        }
    }
    println!("{}", cases.len());
    ExitCode::SUCCESS
}

fn number_in(text: &OsString) -> Option<u64> {
    text.to_str()?.parse().ok()
}

// ---- The chosen ones

const WEB_1: &str = r#"{"name":"web-1","version":1,"first_seen":10,"last_seen":20,"facts":null}"#;
const DB_1: &str = r#"{"name":"db-1","version":2,"first_seen":11,"last_seen":21,"facts":{"processors":4,"memory_total":8,"memory_available":7,"processes":6,"up":5}}"#;

/// Lines that may stand between those two in a registry. Most are no machine.
const BETWEEN: &[&str] = &[
    "",
    " ",
    "{}",
    "[]",
    "null",
    "\"web-1\"",
    r#"{"name":"it","version":1,"first_seen":1,"last_seen":1,"facts":null}"#,
    r#"{"facts":null,"last_seen":1,"first_seen":1,"version":1,"name":"it"}"#,
    r#" { "name" : "it" , "version" : 1 , "first_seen" : 1 , "last_seen" : 1 , "facts" : null } "#,
    "\t{\"name\":\"it\",\"version\":1,\"first_seen\":1,\"last_seen\":1,\"facts\":null}\r",
    r#"{"n\u0061me":"it","version":1,"first_seen":1,"last_seen":1,"facts":null}"#,
    r#"{"name":"web-1","version":1,"first_seen":1,"last_seen":1,"facts":null}"#,
    r#"{"name":"web\u002d1","version":1,"first_seen":1,"last_seen":1,"facts":null}"#,
    r#"{"name":"db-1","version":1,"first_seen":1,"last_seen":1,"facts":null}"#,
    r#"{"name":"WEB-1","version":1,"first_seen":1,"last_seen":1,"facts":null}"#,
    r#"{"name":"web-1 ","version":1,"first_seen":1,"last_seen":1,"facts":null}"#,
    r#"{"name":"","version":0,"first_seen":0,"last_seen":0,"facts":null}"#,
    r#"{"name":null,"version":1,"first_seen":1,"last_seen":1,"facts":null}"#,
    r#"{"name":1,"version":1,"first_seen":1,"last_seen":1,"facts":null}"#,
    r#"{"name":"it","version":65535,"first_seen":18446744073709551615,"last_seen":18446744073709551615,"facts":null}"#,
    r#"{"name":"it","version":65536,"first_seen":1,"last_seen":1,"facts":null}"#,
    r#"{"name":"it","version":1,"first_seen":18446744073709551616,"last_seen":1,"facts":null}"#,
    r#"{"name":"it","version":1,"first_seen":1,"last_seen":18446744073709551616,"facts":null}"#,
    r#"{"name":"it","version":-1,"first_seen":1,"last_seen":1,"facts":null}"#,
    r#"{"name":"it","version":1.0,"first_seen":1,"last_seen":1,"facts":null}"#,
    r#"{"name":"it","version":01,"first_seen":1,"last_seen":1,"facts":null}"#,
    r#"{"name":"it","version":1,"first_seen":2,"last_seen":1,"facts":null}"#,
    r#"{"name":"it","version":1,"first_seen":1,"last_seen":1}"#,
    r#"{"name":"it","version":1,"first_seen":1,"last_seen":1,"facts":null,"note":"by hand"}"#,
    r#"{"name":"it","version":1,"first_seen":1,"last_seen":1,"note":null}"#,
    r#"{"name":"it","name":"it","version":1,"first_seen":1,"last_seen":1,"facts":null}"#,
    r#"{"name":"it","version":1,"first_seen":1,"last_seen":1,"facts":{}}"#,
    r#"{"name":"it","version":1,"first_seen":1,"last_seen":1,"facts":[1,2,3,4,5]}"#,
    r#"{"name":"it","version":1,"first_seen":1,"last_seen":1,"facts":{"processors":4294967295,"memory_total":18446744073709551615,"memory_available":0,"processes":4294967295,"up":18446744073709551615}}"#,
    r#"{"name":"it","version":1,"first_seen":1,"last_seen":1,"facts":{"processors":4294967296,"memory_total":1,"memory_available":0,"processes":1,"up":1}}"#,
    r#"{"name":"it","version":1,"first_seen":1,"last_seen":1,"facts":{"up":1,"processes":2,"memory_available":3,"memory_total":4,"processors":5}}"#,
    r#"{"name":"it","version":1,"first_seen":1,"last_seen":1,"facts":{"processors":1,"memory_total":1,"memory_available":0,"processes":1}}"#,
    r#"["it",1,1,1,null]"#,
    r#"{"name":"\ud83d\udda5","version":1,"first_seen":1,"last_seen":1,"facts":null}"#,
    r#"{"name":"\ud83d","version":1,"first_seen":1,"last_seen":1,"facts":null}"#,
    r#"{"name":"it","version":1,"first_seen":1,"last_seen":1,"facts":null}{}"#,
    r#"{"name":"it","version":1,"first_seen":1,"last_seen":1,"facts":null"#,
];

/// Lines of an agent. What comes before the first `Hello` counts for nobody.
const TALKS: &[&[&str]] = &[
    &[],
    &[""],
    &["{}"],
    &[r#"{"Pong":{"nonce":1}}"#],
    &[FACTS],
    &[HELLO],
    &[HELLO, HELLO],
    &[HELLO, FACTS],
    &[FACTS, HELLO],
    &[HELLO, "", FACTS],
    &[HELLO, "{\"Hello\":", FACTS],
    &[HELLO, r#"{"Hello":{"version":4,"name":"db-1"}}"#, FACTS],
    &[HELLO, r#"{"Hello":{"version":4,"name":"new-1"}}"#, FACTS, HELLO],
    &[r#"{"Hello":{"version":4,"name":"new-1"}}"#, r#"{"Hello":{"version":5,"name":"new-1"}}"#],
    &[HELLO, r#"{"Pong":{"nonce":1}}"#, r#"{"Output":{"task":1,"stream":"Out","text":"a\nb"}}"#],
    &[HELLO, r#"{"Ended":{"task":1,"how":"TimedOut"}}"#],
    &[HELLO, r#"{"Malformed":{"frame":0,"bytes":1}}"#, FACTS],
    &[r#"{"Hello":{"name":"web-1","version":65535}}"#],
    &[r#"{"Hello":{"name":"web-1","version":65536}}"#, FACTS],
    &[r#"{"Hello":{"name":"web-1"}}"#],
    &[r#"{"Hello":{"version":4,"name":"web-1","more":1}}"#],
    &[r#"{"Facts":[1,2,3,4,5]}"#, HELLO],
];
const HELLO: &str = r#"{"Hello":{"version":3,"name":"web-1"}}"#;
const FACTS: &str = r#"{"Facts":{"processors":1,"memory_total":2,"memory_available":3,"processes":4,"up":5}}"#;

fn chosen() -> Vec<Case> {
    let mut cases = Vec::new();
    let two = [WEB_1, DB_1].join("\n");
    for before in ["", "\n", &two, &(two.clone() + "\n"), &(two.clone() + "\n\n")] {
        for talk in TALKS {
            for end in ["", "\n"] {
                let before = Before::Text(before.as_bytes().to_vec());
                cases.push(Case { before, lines: (talk.join("\n") + end).into_bytes(), seconds: 100 });
            }
        }
    }
    for talk in TALKS {
        cases.push(Case { before: Before::Nothing, lines: talk.join("\n").into_bytes(), seconds: u64::MAX });
    }
    for line in BETWEEN {
        for text in [
            format!("{WEB_1}\n{line}\n{DB_1}\n"),
            format!("{line}\n{WEB_1}\n{DB_1}\n"),
            format!("{WEB_1}\n{DB_1}\n{line}"),
        ] {
            let before = Before::Text(text.into_bytes());
            cases.push(Case { before, lines: [HELLO, FACTS].join("\n").into_bytes(), seconds: 100 });
        }
    }
    for bytes in [&b"\xef\xbb\xbf"[..], b"\x00", b"\xff", b"\r"] {
        let before = Before::Text([bytes, WEB_1.as_bytes(), b"\n"].concat());
        cases.push(Case { before, lines: [bytes, HELLO.as_bytes(), b"\n"].concat(), seconds: 100 });
    }
    // One new machine after the other in the same file, each with a name that is hard to write.
    let every: String = (0..0x3000).chain((0x3000..0x11_0000).step_by(0x101)).filter_map(char::from_u32).collect();
    let mut before = Before::Nothing;
    for (i, name) in WORDS.iter().map(|word| word.to_string()).chain([every]).enumerate() {
        let mut lines = Vec::new();
        push_line(&mut lines, &FromAgent::Hello { version: i as u16, name });
        push_line(&mut lines, &FromAgent::Facts(facts(&mut Random(i as u64))));
        cases.push(Case { before, lines, seconds: i as u64 });
        before = Before::Same;
    }
    // And one after the other gets a new version.
    for word in WORDS {
        let mut lines = Vec::new();
        push_line(&mut lines, &FromAgent::Hello { version: 500, name: word.to_owned() });
        cases.push(Case { before: Before::Same, lines, seconds: 1000 });
    }
    cases
}

// ---- The drawn ones

const WORDS: [&str; 12] = [
    "",
    "a",
    "web-1",
    "db-1",
    "two words",
    "back\\slash\\",
    "\"quoted\"",
    "tab\there, line\nend, return\r",
    "\u{0}\u{1}\u{8}\u{c}\u{1b}\u{1f}\u{7f}",
    "caf\u{e9} \u{2014} \u{20ac}",
    "\u{1f40d} \u{10ffff}",
    "\u{d7ff}\u{e000}\u{fffd}\u{2028}",
];

/// The generator SplitMix64, which is in the public domain.
struct Random(u64);

impl Random {
    fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9e37_79b9_7f4a_7c15);
        let mut it = self.0;
        it = (it ^ (it >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
        it = (it ^ (it >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
        it ^ (it >> 31)
    }

    fn below(&mut self, limit: usize) -> usize {
        (self.next() % limit as u64) as usize
    }

    /// Of any size: as many bits as chance gives it.
    fn number(&mut self) -> u64 {
        let bits = self.below(64);
        self.next() >> bits
    }

    /// Most names come back often.
    fn name(&mut self) -> String {
        if self.below(5) > 0 {
            return WORDS[self.below(WORDS.len())].to_owned();
        }
        let length = self.below(12);
        (0..length)
            .map(|_| {
                let most = [0x80, 0x800, 0x1_0000, 0x11_0000][self.below(4)];
                char::from_u32(self.below(most) as u32).unwrap_or('?')
            })
            .collect()
    }
}

fn facts(random: &mut Random) -> Facts {
    Facts {
        processors: random.number() as u32,
        memory_total: random.number(),
        memory_available: random.number(),
        processes: random.number() as u32,
        up: random.number(),
    }
}

fn message(random: &mut Random) -> FromAgent {
    match random.below(10) {
        0..4 => FromAgent::Hello { version: random.number() as u16, name: random.name() },
        4..7 => FromAgent::Facts(facts(random)),
        7 => FromAgent::Pong { nonce: random.number() },
        8 => {
            let stream = if random.below(2) == 0 { Stream::Out } else { Stream::Error };
            FromAgent::Output { task: random.number(), stream, text: random.name() }
        }
        _ => {
            let how = match random.below(4) {
                0 => Ending::Exited { code: random.number() as i32 },
                1 => Ending::Killed { signal: random.number() as u8 },
                2 => Ending::TimedOut,
                _ => Ending::NotStarted { reason: if random.below(3) == 0 { None } else { Some(random.name()) } },
            };
            FromAgent::Ended { task: random.number(), how }
        }
    }
}

fn drawn(random: &mut Random) -> Case {
    let before = match random.below(16) {
        0 => Before::Nothing,
        1..9 => Before::Same,
        kind => Before::Text(registry(random, kind >= 13)),
    };
    let is_wrong = random.below(3) == 0;
    let mut lines = Vec::new();
    if random.below(5) > 0 {
        push_line(&mut lines, &FromAgent::Hello { version: random.number() as u16, name: random.name() });
    }
    for _ in 0..random.below(8) {
        let message = message(random);
        push(random, is_wrong, &message, &mut lines);
    }
    if random.below(4) == 0 {
        lines.pop();
    }
    Case { before, lines, seconds: random.number() }
}

/// If it is to be wrong, a name may be there twice, and a line may be damaged.
fn registry(random: &mut Random, is_wrong: bool) -> Vec<u8> {
    let mut machines: Vec<Machine> = Vec::new();
    let most = [3, 6, 30][random.below(3)];
    for _ in 0..random.below(most) {
        let name = random.name();
        if machines.iter().all(|it| it.name != name) || (is_wrong && random.below(8) == 0) {
            let facts = if random.below(3) == 0 { None } else { Some(facts(random)) };
            let (first_seen, last_seen) = (random.number(), random.number());
            machines.push(Machine { name, version: random.number() as u16, first_seen, last_seen, facts });
        }
    }
    let mut text = Vec::new();
    for machine in &machines {
        push(random, is_wrong, machine, &mut text);
    }
    if random.below(4) == 0 {
        text.pop();
    }
    text
}

/// One line, in another form of the same JSON. If it is to be wrong, there is often something wrong in it.
fn push(random: &mut Random, is_wrong: bool, line: &impl Serialize, text: &mut Vec<u8>) {
    let tree = serde_json::to_value(line).expect("each line has its JSON");
    let is_wrong = is_wrong && random.below(3) == 0;
    let start = text.len();
    spell(random, is_wrong, &tree, text);
    if is_wrong && random.below(2) == 0 {
        damage(random, start, text);
    }
    text.push(b'\n');
}

/// Values where something else is expected. Some fit all the same.
const ODD: &[&str] = &[
    "null", "true", "0", "-0", "-1", "1.0", "1e0", "1E400", "256", "65536", "4294967296", "18446744073709551615",
    "18446744073709551616", "\"\"", "\"web-1\"", "[]", "{}", "[\"a\",[]]",
];

/// Bytes that mean something in JSON, and some that can't be there.
const BYTES: &[u8] = b"{}[]:,\"\\0123456789-+.eEntu \t\r\n/\x00\x1f\x7f\x80\xc3\xff";

/// A byte changed, cut or added, which may also be the end of a line.
fn damage(random: &mut Random, start: usize, text: &mut Vec<u8>) {
    if text.len() == start {
        return;
    }
    let at = start + random.below(text.len() - start);
    let byte = BYTES[random.below(BYTES.len())];
    match random.below(4) {
        0 => text[at] = byte,
        1 => text.insert(at, byte),
        2 => text.truncate(at),
        _ => {
            text.remove(at);
        }
    }
}

/// The same JSON with its members in another order, spaces, and characters as escapes. If it is to be wrong, a member
/// may be there twice, or not at all, or with another value, and one that nobody knows may be there too.
fn spell(random: &mut Random, is_wrong: bool, tree: &Value, text: &mut Vec<u8>) {
    spaces(random, text);
    match tree {
        Value::Object(members) => {
            let mut parts: Vec<Vec<u8>> = Vec::new();
            for (name, value) in members {
                let fault = if is_wrong { random.below(24) } else { 24 };
                let mut part = Vec::new();
                spaces(random, &mut part);
                spell_string(random, name, &mut part);
                spaces(random, &mut part);
                part.push(b':');
                if fault == 0 || fault == 1 {
                    part.extend_from_slice(ODD[random.below(ODD.len())].as_bytes());
                } else {
                    spell(random, is_wrong, value, &mut part);
                }
                match fault {
                    2 => parts.push(part.clone()),
                    3 => parts.push(b"\"more\":1".to_vec()),
                    _ => {}
                }
                if fault != 4 {
                    parts.push(part);
                }
            }
            for i in (1..parts.len()).rev() {
                parts.swap(i, random.below(i + 1));
            }
            text.push(b'{');
            text.extend_from_slice(&parts.join(&b','));
            text.push(b'}');
        }
        Value::String(string) => spell_string(random, string, text),
        other => serde_json::to_writer(&mut *text, other).expect("a vector takes every write"),
    }
    spaces(random, text);
}

fn spaces(random: &mut Random, text: &mut Vec<u8>) {
    while random.below(6) == 0 {
        text.push(b" \t\r"[random.below(3)]);
    }
}

fn spell_string(random: &mut Random, string: &str, text: &mut Vec<u8>) {
    let often = [2, 10, 1000][random.below(3)];
    text.push(b'"');
    for c in string.chars() {
        if c < ' ' || c == '"' || c == '\\' || random.below(often) == 0 {
            let mut units = [0; 2];
            for unit in c.encode_utf16(&mut units) {
                let escape = match (*unit, random.below(3)) {
                    (8, 0) => "\\b".to_owned(),
                    (9, 0) => "\\t".to_owned(),
                    (10, 0) => "\\n".to_owned(),
                    (12, 0) => "\\f".to_owned(),
                    (13, 0) => "\\r".to_owned(),
                    (34, 0) => "\\\"".to_owned(),
                    (47, 0) => "\\/".to_owned(),
                    (92, 0) => "\\\\".to_owned(),
                    (unit, 1) => format!("\\u{unit:04X}"),
                    (unit, _) => format!("\\u{unit:04x}"),
                };
                text.extend_from_slice(escape.as_bytes());
            }
        } else {
            text.extend_from_slice(c.encode_utf8(&mut [0; 4]).as_bytes());
        }
    }
    text.push(b'"');
}
