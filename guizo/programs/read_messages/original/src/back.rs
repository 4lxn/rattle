// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0

//! The other direction: what `write_to_agent` and `write_from_agent` do, and lines of JSON to try them with.

use std::io::{self, Read, Write};
use std::process::ExitCode;

use serde::Serialize;
use serde::de::DeserializeOwned;
use serde_json::Value;

use crate::{MOST, Random, bytes_of, push_frame};

/// The frames of the lines that are messages, and whether all of them are.
pub fn frames<Message: DeserializeOwned + Serialize>(input: &[u8]) -> (Vec<u8>, bool) {
    let mut frames = Vec::new();
    let mut is_fine = true;
    for line in lines(input) {
        match message::<Message>(line).map(|message| bytes_of(&message)) {
            Some(bytes) if bytes.len() <= MOST => push_frame(&mut frames, &bytes),
            _ => is_fine = false,
        }
    }
    (frames, is_fine)
}

/// The end of the last line may be missing. An empty line is one too, but not after the last end.
fn lines(input: &[u8]) -> Vec<&[u8]> {
    let mut lines: Vec<&[u8]> = input.split(|byte| *byte == b'\n').collect();
    if lines.last().is_some_and(|last| last.is_empty()) {
        lines.pop();
    }
    lines
}

/// The message that the line is, if the line says what the message does and no more.
///
/// `serde_json` with the plain derive also takes a line with members that it doesn't know, without an optional one,
/// with the fields as an array, or with `{"Facts":null}` for `"Facts"`. The proved programs don't. `looser` counts
/// these.
fn message<Message: DeserializeOwned + Serialize>(line: &[u8]) -> Option<Message> {
    let message: Message = serde_json::from_slice(line).ok()?;
    let tree: Value = serde_json::from_slice(line).ok()?;
    (serde_json::to_value(&message).ok()? == tree).then_some(message)
}

/// Prints how many lines there are, how many are messages, and how many more `serde_json` alone would take.
pub fn looser<Message: DeserializeOwned + Serialize>() -> ExitCode {
    let mut input = Vec::new();
    if io::stdin().lock().read_to_end(&mut input).is_err() {
        return ExitCode::from(1);
    }
    let lines = lines(&input);
    let messages = lines.iter().filter(|line| message::<Message>(line).is_some()).count();
    let taken = lines.iter().filter(|line| serde_json::from_slice::<Message>(line).is_ok()).count();
    println!("{} lines, {messages} messages, {} more for serde_json alone", lines.len(), taken - messages);
    ExitCode::SUCCESS
}

// ---- Lines to try it with

/// Values where something else is expected. Some fit all the same.
const ODD: &[&str] = &[
    "null", "true", "0", "-0", "-1", "1.0", "1e0", "1E400", "256", "65536", "4294967296", "18446744073709551615",
    "18446744073709551616", "\"\"", "\"Out\"", "[]", "{}", "[\"a\",[]]",
];

/// Lines that are hard to get right, for both directions.
const HARD: &[&str] = &[
    "",
    " ",
    "\"Facts\"",
    " \t\"\\u0046acts\"\r",
    "\"Facts\" \"Facts\"",
    "\"facts\"",
    "\"Ping\"",
    "{\"Facts\":null}",
    "{\"Facts\":{}}",
    "{\"Facts\":[]}",
    "{\"Ping\":{\"nonce\":0}}",
    "{\"Ping\":{\"nonce\":-0}}",
    "{\"Ping\":{\"nonce\":1.0}}",
    "{\"Ping\":{\"nonce\":1e0}}",
    "{\"Ping\":{\"nonce\":01}}",
    "{\"Ping\":{\"nonce\":\"1\"}}",
    "{\"Ping\":{\"nonce\":18446744073709551615}}",
    "{\"Ping\":{\"nonce\":18446744073709551616}}",
    "{\"Ping\":{\"nonce\":184467440737095516150}}",
    "{\"Ping\":{\"nonce\":1,\"nonce\":1}}",
    "{\"Ping\":{\"nonce\":1,\"more\":1}}",
    "{\"Ping\":{\"nonce\":1},\"Ping\":{\"nonce\":1}}",
    "{\"Ping\":{\"nonce\":1},\"Stop\":{\"task\":1}}",
    "{\"Ping\":{\"nonce\":1}}}",
    "{\"Ping\":{\"nonce\":1}",
    "{\"Ping\":{}}",
    "{\"Ping\":[1]}",
    "{\"Ping\":[]}",
    "{\"Ping\":1}",
    "{\"P\\u0069ng\":{\"n\\u006Fnce\":7}}",
    "{ \"Ping\" : { \"nonce\" : 7 } } ",
    "[{\"Ping\":{\"nonce\":1}}]",
    "{\"Run\":{\"task\":1,\"program\":\"\",\"arguments\":[],\"milliseconds\":4294967295}}",
    "{\"Run\":{\"task\":1,\"program\":\"\",\"arguments\":[],\"milliseconds\":4294967296}}",
    "{\"Run\":{\"milliseconds\":4,\"arguments\":[\"a\",\"b\"],\"program\":\"c\",\"task\":1}}",
    "{\"Run\":{\"task\":1,\"program\":\"\",\"arguments\":[1],\"milliseconds\":4}}",
    "{\"Run\":{\"task\":1,\"program\":null,\"arguments\":[],\"milliseconds\":4}}",
    "{\"Run\":[1,\"\",[],4]}",
    "{\"Run\":{\"task\":1,\"program\":\"\\ud83d\\udc0d\",\"arguments\":[\"\\ud83d\"],\"milliseconds\":4}}",
    "{\"Hello\":{\"version\":65535,\"name\":\"\"}}",
    "{\"Hello\":{\"version\":65536,\"name\":\"\"}}",
    "{\"Pong\":{\"nonce\":1}}",
    "{\"Output\":{\"task\":1,\"stream\":\"Out\",\"text\":\"\\u0000\"}}",
    "{\"Output\":{\"task\":1,\"stream\":{\"Out\":null},\"text\":\"\"}}",
    "{\"Output\":{\"task\":1,\"stream\":\"out\",\"text\":\"\"}}",
    "{\"Ended\":{\"task\":1,\"how\":\"TimedOut\"}}",
    "{\"Ended\":{\"task\":1,\"how\":{\"TimedOut\":null}}}",
    "{\"Ended\":{\"task\":1,\"how\":{\"Exited\":{\"code\":-0}}}}",
    "{\"Ended\":{\"task\":1,\"how\":{\"Exited\":{\"code\":0}}}}",
    "{\"Ended\":{\"task\":1,\"how\":{\"Exited\":{\"code\":-1}}}}",
    "{\"Ended\":{\"task\":1,\"how\":{\"Exited\":{\"code\":2147483647}}}}",
    "{\"Ended\":{\"task\":1,\"how\":{\"Exited\":{\"code\":2147483648}}}}",
    "{\"Ended\":{\"task\":1,\"how\":{\"Exited\":{\"code\":-2147483648}}}}",
    "{\"Ended\":{\"task\":1,\"how\":{\"Exited\":{\"code\":-2147483649}}}}",
    "{\"Ended\":{\"task\":1,\"how\":{\"Killed\":{\"signal\":255}}}}",
    "{\"Ended\":{\"task\":1,\"how\":{\"Killed\":{\"signal\":256}}}}",
    "{\"Ended\":{\"task\":1,\"how\":{\"NotStarted\":{\"reason\":null}}}}",
    "{\"Ended\":{\"task\":1,\"how\":{\"NotStarted\":{\"reason\":\"\"}}}}",
    "{\"Ended\":{\"task\":1,\"how\":{\"NotStarted\":{}}}}",
    "{\"Ended\":{\"task\":1,\"how\":{\"NotStarted\":[null]}}}",
];

/// Every extreme message, the hard lines, and then COUNT random messages, each in another form of the same JSON, then
/// COUNT with something wrong in them, most of the time.
pub fn corpus<Message: Serialize>(
    seed: &str,
    count: &str,
    extreme: Vec<Message>,
    message: fn(&mut Random) -> Message,
) -> ExitCode {
    let (Ok(seed), Ok(count)) = (seed.parse(), count.parse::<usize>()) else {
        return ExitCode::from(3);
    };
    let mut random = Random(seed);
    let mut text = Vec::new();
    for message in &extreme {
        serde_json::to_writer(&mut text, message).expect("a vector takes every write");
        text.push(b'\n');
    }
    for line in HARD {
        text.extend_from_slice(line.as_bytes());
        text.push(b'\n');
    }
    for round in 0..2 * count {
        let tree = serde_json::to_value(message(&mut random)).expect("each message has its JSON");
        let is_wrong = round >= count;
        let start = text.len();
        write(&mut random, is_wrong, &tree, &mut text);
        if is_wrong && random.below(2) == 0 {
            damage(&mut random, start, &mut text);
        }
        text.push(b'\n');
    }
    if io::stdout().lock().write_all(&text).is_err() {
        return ExitCode::from(1);
    }
    ExitCode::SUCCESS
}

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
/// may be there twice, or not at all, or with another value, and one that no message has may be there too.
fn write(random: &mut Random, is_wrong: bool, tree: &Value, text: &mut Vec<u8>) {
    spaces(random, text);
    match tree {
        Value::Object(members) => {
            let mut parts: Vec<Vec<u8>> = Vec::new();
            for (name, value) in members {
                let fault = if is_wrong { random.below(24) } else { 24 };
                let mut part = Vec::new();
                spaces(random, &mut part);
                write_string(random, name, &mut part);
                spaces(random, &mut part);
                part.push(b':');
                if fault == 0 || fault == 1 {
                    part.extend_from_slice(ODD[random.below(ODD.len())].as_bytes());
                } else {
                    write(random, is_wrong, value, &mut part);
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
        Value::Array(items) => {
            text.push(b'[');
            for (i, item) in items.iter().enumerate() {
                if i > 0 {
                    text.push(b',');
                }
                write(random, is_wrong, item, text);
            }
            text.push(b']');
        }
        Value::String(string) => write_string(random, string, text),
        other => serde_json::to_writer(&mut *text, other).expect("a vector takes every write"),
    }
    spaces(random, text);
}

fn spaces(random: &mut Random, text: &mut Vec<u8>) {
    while random.below(6) == 0 {
        text.push(b" \t\r"[random.below(3)]);
    }
}

fn write_string(random: &mut Random, string: &str, text: &mut Vec<u8>) {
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
