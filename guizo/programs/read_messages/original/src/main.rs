// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0

//! What `read_to_agent` and `read_from_agent` do, in Rust with the crates `postcard` and `serde_json`.
//!
//!     read_messages to-agent < FRAMES
//!     read_messages from-agent < FRAMES
//!     read_messages to-agent --corpus SEED COUNT > FRAMES
//!     read_messages from-agent --corpus SEED COUNT > FRAMES
//!     read_messages to-agent --vectors
//!     read_messages from-agent --vectors
//!
//! With `--corpus` it writes frames instead: every variant with its extreme values, then COUNT random messages, then
//! COUNT of them damaged. The same seed gives the same frames. With `--vectors` it prints a message for each variant,
//! its bytes in hexadecimal and then its JSON. The tests of the library `messages` have these.
//!
//! And what `write_to_agent` and `write_from_agent` do, for both directions too:
//!
//!     read_messages to-agent --back < LINES
//!     read_messages to-agent --looser < LINES
//!     read_messages to-agent --lines SEED COUNT > LINES
//!     read_messages to-agent --largest > LINES
//!     read_messages to-agent --messages SEED COUNT > FRAMES
//!
//! `--looser` counts the lines that only `serde_json` takes. `--lines` writes lines to try it with, `--largest` the
//! largest message that a frame takes and one that is a byte longer, and `--messages` the corpus without the damage.

use std::io::{self, Read, Write};
use std::process::ExitCode;

use serde::de::DeserializeOwned;
use serde::{Deserialize, Serialize};

mod back;

#[derive(Clone, Serialize, Deserialize)]
enum ToAgent {
    Ping { nonce: u64 },
    Facts,
    Run { task: u64, program: String, arguments: Vec<String>, milliseconds: u32 },
    Stop { task: u64 },
}

#[derive(Clone, Serialize, Deserialize)]
enum FromAgent {
    Hello { version: u16, name: String },
    Pong { nonce: u64 },
    Facts { processors: u32, memory_total: u64, memory_available: u64, processes: u32, up: u64 },
    Output { task: u64, stream: Stream, text: String },
    Ended { task: u64, how: Ending },
}

#[derive(Clone, Serialize, Deserialize)]
enum Stream {
    Out,
    Error,
}

#[derive(Clone, Serialize, Deserialize)]
enum Ending {
    Exited { code: i32 },
    Killed { signal: u8 },
    TimedOut,
    NotStarted { reason: Option<String> },
}

/// What a line says of a frame that is no message, and of the place where the input can't be cut.
#[derive(Serialize)]
enum Trouble {
    Malformed { frame: u64, bytes: u64 },
    Broken { at: u64 },
}

/// The most bytes that a frame may say it has.
const MOST: usize = 1_048_576;

fn main() -> ExitCode {
    let arguments: Vec<String> = std::env::args().skip(1).collect();
    let arguments: Vec<&str> = arguments.iter().map(String::as_str).collect();
    match arguments[..] {
        ["to-agent"] => run(report::<ToAgent>),
        ["from-agent"] => run(report::<FromAgent>),
        ["to-agent", "--corpus", seed, count] => corpus(seed, count, extreme_to_agent(), random_to_agent),
        ["from-agent", "--corpus", seed, count] => corpus(seed, count, extreme_from_agent(), random_from_agent),
        ["to-agent", "--vectors"] => vectors(&vectors_to_agent()),
        ["from-agent", "--vectors"] => vectors(&vectors_from_agent()),
        ["to-agent", "--back"] => run(back::frames::<ToAgent>),
        ["from-agent", "--back"] => run(back::frames::<FromAgent>),
        ["to-agent", "--looser"] => back::looser::<ToAgent>(),
        ["from-agent", "--looser"] => back::looser::<FromAgent>(),
        ["to-agent", "--lines", seed, count] => back::corpus(seed, count, extreme_to_agent(), random_to_agent),
        ["from-agent", "--lines", seed, count] => back::corpus(seed, count, extreme_from_agent(), random_from_agent),
        ["to-agent", "--largest"] => largest(|length| ToAgent::Run {
            task: 0,
            program: long_word(length - 7),
            arguments: Vec::new(),
            milliseconds: 0,
        }),
        ["from-agent", "--largest"] => largest(|length| FromAgent::Output {
            task: 0,
            stream: Stream::Out,
            text: long_word(length - 6),
        }),
        ["to-agent", "--messages", seed, count] => messages(seed, count, extreme_to_agent(), random_to_agent),
        ["from-agent", "--messages", seed, count] => messages(seed, count, extreme_from_agent(), random_from_agent),
        _ => {
            eprintln!("usage: read_messages to-agent|from-agent [--corpus SEED COUNT | --vectors | ...]");
            ExitCode::from(3)
        }
    }
}

fn run(report: fn(&[u8]) -> (Vec<u8>, bool)) -> ExitCode {
    let mut input = Vec::new();
    if io::stdin().lock().read_to_end(&mut input).is_err() {
        return ExitCode::from(1);
    }
    let (text, is_fine) = report(&input);
    if io::stdout().lock().write_all(&text).is_err() {
        return ExitCode::from(1);
    }
    ExitCode::from(if is_fine { 0 } else { 2 })
}

fn report<Message: DeserializeOwned + Serialize>(input: &[u8]) -> (Vec<u8>, bool) {
    let mut text = Vec::new();
    let mut is_fine = true;
    let mut number = 0;
    let mut left = input;
    while !left.is_empty() {
        let Some((content, rest)) = frame(left) else {
            push_line(&mut text, &Trouble::Broken { at: (input.len() - left.len()) as u64 });
            return (text, false);
        };
        // `from_bytes` lets bytes follow a message.
        match postcard::take_from_bytes::<Message>(content) {
            Ok((message, [])) => push_line(&mut text, &message),
            _ => {
                push_line(&mut text, &Trouble::Malformed { frame: number, bytes: content.len() as u64 });
                is_fine = false;
            }
        }
        number += 1;
        left = rest;
    }
    (text, is_fine)
}

fn frame(bytes: &[u8]) -> Option<(&[u8], &[u8])> {
    let (size, rest) = bytes.split_first_chunk::<4>()?;
    let size = u32::from_le_bytes(*size) as usize;
    if size > MOST { None } else { rest.split_at_checked(size) }
}

fn push_line(text: &mut Vec<u8>, line: &impl Serialize) {
    serde_json::to_writer(&mut *text, line).expect("a vector takes every write");
    text.push(b'\n');
}

// ---- The vectors

fn vectors_to_agent() -> Vec<ToAgent> {
    vec![
        ToAgent::Ping { nonce: 300 },
        ToAgent::Facts,
        ToAgent::Run {
            task: 1,
            program: "ls".to_owned(),
            arguments: vec!["-l".to_owned(), "caf\u{e9}".to_owned()],
            milliseconds: 60_000,
        },
        ToAgent::Stop { task: u64::MAX },
    ]
}

fn vectors_from_agent() -> Vec<FromAgent> {
    let ended = |how| FromAgent::Ended { task: 5, how };
    vec![
        FromAgent::Hello { version: 65_535, name: "agent \"7\"".to_owned() },
        FromAgent::Pong { nonce: 1 << 63 },
        FromAgent::Facts {
            processors: 64,
            memory_total: 274_877_906_944,
            memory_available: 127,
            processes: 128,
            up: 86_400,
        },
        FromAgent::Output { task: 5, stream: Stream::Out, text: "a\tb\n\u{1f}".to_owned() },
        FromAgent::Output { task: 5, stream: Stream::Error, text: String::new() },
        ended(Ending::Exited { code: -129 }),
        ended(Ending::Killed { signal: 255 }),
        ended(Ending::TimedOut),
        ended(Ending::NotStarted { reason: None }),
        ended(Ending::NotStarted { reason: Some("no such file".to_owned()) }),
    ]
}

fn vectors(all: &[impl Serialize]) -> ExitCode {
    for message in all {
        let bytes: String = bytes_of(message).iter().map(|byte| format!("{byte:02x}")).collect();
        println!("{bytes} {}", serde_json::to_string(message).expect("each message has its JSON"));
    }
    ExitCode::SUCCESS
}

// ---- The corpus

const WORDS: [&str; 12] = [
    "",
    "a",
    "ls",
    "/usr/bin/env",
    "C:\\tools\\it.exe",
    "two words",
    "\"quoted\"",
    "tab\there, line\nend, return\r",
    "\u{0}\u{1}\u{8}\u{c}\u{1b}\u{1f}\u{7f}",
    "caf\u{e9} \u{2014} \u{20ac}",
    "\u{1f40d} \u{10ffff}",
    "\u{d7ff}\u{e000}\u{fffd}",
];

fn long_word(length: usize) -> String {
    "0123456789abcdef".chars().cycle().take(length).collect()
}

fn extreme_to_agent() -> Vec<ToAgent> {
    let mut all = vec![ToAgent::Facts];
    for number in numbers() {
        all.push(ToAgent::Ping { nonce: number });
        all.push(ToAgent::Stop { task: number });
        all.push(ToAgent::Run {
            task: number,
            program: "it".to_owned(),
            arguments: Vec::new(),
            milliseconds: number as u32,
        });
    }
    for word in WORDS {
        all.push(ToAgent::Run {
            task: 1,
            program: word.to_owned(),
            arguments: vec![word.to_owned(); 2],
            milliseconds: u32::MAX,
        });
    }
    let words = WORDS.map(str::to_owned).to_vec();
    all.push(ToAgent::Run { task: 1, program: long_word(127), arguments: words, milliseconds: 0 });
    let many = vec![String::new(); 300];
    all.push(ToAgent::Run { task: 1, program: long_word(20_000), arguments: many, milliseconds: 0 });
    all
}

fn extreme_from_agent() -> Vec<FromAgent> {
    let mut all = Vec::new();
    for number in numbers() {
        all.push(FromAgent::Hello { version: number as u16, name: "it".to_owned() });
        all.push(FromAgent::Pong { nonce: number });
        all.push(FromAgent::Facts {
            processors: number as u32,
            memory_total: number,
            memory_available: number / 2,
            processes: (number / 3) as u32,
            up: !number,
        });
        all.push(FromAgent::Ended { task: number, how: Ending::TimedOut });
        all.push(FromAgent::Ended { task: 0, how: Ending::Exited { code: number as i32 } });
        all.push(FromAgent::Ended { task: 0, how: Ending::Exited { code: !(number as i32) } });
        all.push(FromAgent::Ended { task: 0, how: Ending::Killed { signal: number as u8 } });
    }
    all.push(FromAgent::Ended { task: 0, how: Ending::NotStarted { reason: None } });
    for word in WORDS.iter().map(|word| word.to_string()).chain([long_word(128), long_word(20_000)]) {
        all.push(FromAgent::Hello { version: 1, name: word.clone() });
        all.push(FromAgent::Output { task: 1, stream: Stream::Out, text: word.clone() });
        all.push(FromAgent::Output { task: 1, stream: Stream::Error, text: word.clone() });
        all.push(FromAgent::Ended { task: 0, how: Ending::NotStarted { reason: Some(word) } });
    }
    all
}

/// 0, 1, and the numbers beside each power of two.
fn numbers() -> Vec<u64> {
    let mut all = vec![0, 1, u64::MAX];
    for bit in 1..64 {
        let power = 1u64 << bit;
        all.extend([power - 1, power, power + 1]);
    }
    all
}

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

    fn word(&mut self) -> String {
        if self.below(2) == 0 {
            return WORDS[self.below(WORDS.len())].to_owned();
        }
        let length = self.below(200);
        (0..length)
            .map(|_| {
                let most = [0x80, 0x800, 0x1_0000, 0x11_0000][self.below(4)];
                char::from_u32(self.below(most) as u32).unwrap_or('?')
            })
            .collect()
    }
}

fn random_to_agent(random: &mut Random) -> ToAgent {
    match random.below(4) {
        0 => ToAgent::Ping { nonce: random.number() },
        1 => ToAgent::Facts,
        2 => {
            let count = random.below(6);
            ToAgent::Run {
                task: random.number(),
                program: random.word(),
                arguments: (0..count).map(|_| random.word()).collect(),
                milliseconds: random.number() as u32,
            }
        }
        _ => ToAgent::Stop { task: random.number() },
    }
}

fn random_from_agent(random: &mut Random) -> FromAgent {
    match random.below(5) {
        0 => FromAgent::Hello { version: random.number() as u16, name: random.word() },
        1 => FromAgent::Pong { nonce: random.number() },
        2 => FromAgent::Facts {
            processors: random.number() as u32,
            memory_total: random.number(),
            memory_available: random.number(),
            processes: random.number() as u32,
            up: random.number(),
        },
        3 => {
            let stream = if random.below(2) == 0 { Stream::Out } else { Stream::Error };
            FromAgent::Output { task: random.number(), stream, text: random.word() }
        }
        _ => {
            let how = match random.below(4) {
                0 => Ending::Exited { code: random.number() as i32 },
                1 => Ending::Killed { signal: random.number() as u8 },
                2 => Ending::TimedOut,
                _ => Ending::NotStarted {
                    reason: if random.below(3) == 0 { None } else { Some(random.word()) },
                },
            };
            FromAgent::Ended { task: random.number(), how }
        }
    }
}

/// A byte changed, cut or added, a varint made longer, a length that lies, or only noise.
fn damage(random: &mut Random, mut bytes: Vec<u8>) -> Vec<u8> {
    let at = random.below(bytes.len().max(1));
    match random.below(8) {
        0 if !bytes.is_empty() => bytes[at] = random.next() as u8,
        1 if !bytes.is_empty() => bytes[at] ^= 1 << random.below(8),
        2 if !bytes.is_empty() => {
            bytes.remove(at);
        }
        3 => bytes.truncate(at),
        4 => bytes.insert(at, random.next() as u8),
        // The same number in more bytes, if a varint ends here. It may be more than its type takes.
        5 if !bytes.is_empty() && bytes[at] < 128 => {
            bytes[at] += 128;
            let more = random.below(11);
            let mut end = vec![128; more];
            end.push([0, 0, 0, 1, 2, 3, 4, 15, 16][random.below(9)]);
            bytes.splice(at + 1..at + 1, end);
        }
        6 if !bytes.is_empty() => bytes[at] = [0, 1, 2, 3, 4, 5, 127, 128, 255][random.below(9)],
        _ => {
            let length = random.below(12);
            bytes = (0..length).map(|_| random.next() as u8).collect();
        }
    }
    bytes
}

fn corpus<Message: Serialize>(
    seed: &str,
    count: &str,
    extreme: Vec<Message>,
    message: fn(&mut Random) -> Message,
) -> ExitCode {
    let (Ok(seed), Ok(count)) = (seed.parse(), count.parse::<usize>()) else {
        return ExitCode::from(3);
    };
    let mut random = Random(seed);
    let mut frames = Vec::new();
    for message in &extreme {
        push_frame(&mut frames, &bytes_of(message));
    }
    // Each number of a variant, a long one too, with what an extreme message has after it.
    for message in extreme.iter().take(40) {
        let bytes = bytes_of(message);
        for first in 0..8 {
            let long = first + 128;
            let forms: [&[u8]; 5] = [
                &[first],
                &[long, 128, 0],
                &[long, 128, 128, 128, 0],
                &[long, 128, 128, 128, 16],
                &[long, 128, 128, 128, 128, 0],
            ];
            for form in forms {
                push_frame(&mut frames, &[form, &bytes[1..]].concat());
            }
        }
    }
    for _ in 0..count {
        push_frame(&mut frames, &bytes_of(&message(&mut random)));
    }
    for _ in 0..count {
        let bytes = bytes_of(&message(&mut random));
        push_frame(&mut frames, &damage(&mut random, bytes));
    }
    if io::stdout().lock().write_all(&frames).is_err() {
        return ExitCode::from(1);
    }
    ExitCode::SUCCESS
}

fn messages<Message: Serialize>(
    seed: &str,
    count: &str,
    extreme: Vec<Message>,
    message: fn(&mut Random) -> Message,
) -> ExitCode {
    let (Ok(seed), Ok(count)) = (seed.parse(), count.parse::<usize>()) else {
        return ExitCode::from(3);
    };
    let mut random = Random(seed);
    let mut frames = Vec::new();
    for message in &extreme {
        push_frame(&mut frames, &bytes_of(message));
    }
    for _ in 0..count {
        push_frame(&mut frames, &bytes_of(&message(&mut random)));
    }
    if io::stdout().lock().write_all(&frames).is_err() {
        return ExitCode::from(1);
    }
    ExitCode::SUCCESS
}

/// The lines of a message with as many bytes as a frame takes, and of one with a byte more.
fn largest<Message: Serialize>(message: fn(usize) -> Message) -> ExitCode {
    for length in [MOST, MOST + 1] {
        let message = message(length);
        assert_eq!(bytes_of(&message).len(), length);
        println!("{}", serde_json::to_string(&message).expect("each message has its JSON"));
    }
    ExitCode::SUCCESS
}

fn bytes_of(message: &impl Serialize) -> Vec<u8> {
    postcard::to_stdvec(message).expect("a vector takes every message")
}

fn push_frame(frames: &mut Vec<u8>, content: &[u8]) {
    frames.extend_from_slice(&(content.len() as u32).to_le_bytes());
    frames.extend_from_slice(content);
}
