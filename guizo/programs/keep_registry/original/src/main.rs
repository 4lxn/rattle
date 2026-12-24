// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0

//! What `keep_registry` does, in Rust with the crates `serde` and `serde_json`.
//!
//!     keep_registry FILE SECONDS < LINES
//!     keep_registry --cases SEED COUNT FOLDER
//!     keep_registry --looser FILE...
//!
//! With `--cases` it writes cases to try both programs with, and prints how many: the chosen ones, then COUNT that it
//! draws. The same seed gives the same cases. `--looser` counts the lines that only `serde_json` takes for machines.

use std::ffi::OsString;
use std::fs::{self, OpenOptions};
use std::io::{self, ErrorKind, Read, Write};
use std::os::unix::ffi::OsStrExt;
use std::os::unix::fs::OpenOptionsExt;
use std::path::Path;
use std::process::ExitCode;

use serde::de::DeserializeOwned;
use serde::{Deserialize, Serialize};
use serde_json::Value;

mod cases;

#[derive(Clone, Serialize, Deserialize)]
struct Machine {
    name: String,
    version: u16,
    first_seen: u64,
    last_seen: u64,
    facts: Option<Facts>,
}

#[derive(Clone, Serialize, Deserialize)]
struct Facts {
    processors: u32,
    memory_total: u64,
    memory_available: u64,
    processes: u32,
    up: u64,
}

#[derive(Clone, Serialize, Deserialize)]
enum FromAgent {
    Hello { version: u16, name: String },
    Pong { nonce: u64 },
    Facts(Facts),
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

/// Why the file is as it was.
enum Trouble {
    NoLines,
    NoFile,
    Line(u64),
    NotSaved,
}

fn main() -> ExitCode {
    let arguments: Vec<OsString> = std::env::args_os().skip(1).collect();
    match arguments.first().and_then(|first| first.to_str()) {
        Some("--cases") => return cases::write(&arguments[1..]),
        Some("--looser") => return looser(&arguments[1..]),
        _ => {}
    }
    let usage = || {
        eprintln!("usage: keep_registry FILE SECONDS");
        ExitCode::from(1)
    };
    let [file, seconds] = &arguments[..] else {
        return usage();
    };
    let Ok(seconds) = serde_json::from_slice::<u64>(seconds.as_bytes()) else {
        return usage();
    };
    let mut draft = file.clone();
    draft.push(".new");
    // Linux takes 4096 bytes with the 0 at the end.
    if draft.len() >= 4096 {
        return usage();
    }
    match keep(Path::new(file), Path::new(&draft), seconds) {
        Ok(true) => ExitCode::SUCCESS,
        Ok(false) => ExitCode::from(2),
        Err(Trouble::NoLines) => failed("the lines can't be read"),
        Err(Trouble::NoFile) => failed("the registry can't be read"),
        Err(Trouble::NotSaved) => failed("the new registry can't be saved"),
        Err(Trouble::Line(number)) => {
            eprintln!("keep_registry: line {number} of the registry is no machine, or its name is there already");
            ExitCode::from(3)
        }
    }
}

fn failed(what: &str) -> ExitCode {
    eprintln!("keep_registry: {what}");
    ExitCode::from(1)
}

fn keep(file: &Path, draft: &Path, seconds: u64) -> Result<bool, Trouble> {
    let mut news = Vec::new();
    io::stdin().lock().read_to_end(&mut news).map_err(|_| Trouble::NoLines)?;
    let old = match fs::read(file) {
        Err(error) if error.kind() == ErrorKind::NotFound => Vec::new(),
        old => old.map_err(|_| Trouble::NoFile)?,
    };
    let (text, is_fine) = update(&old, &news, seconds).map_err(Trouble::Line)?;
    save(file, draft, &text).map_err(|_| Trouble::NotSaved)?;
    Ok(is_fine)
}

fn save(file: &Path, draft: &Path, text: &[u8]) -> io::Result<()> {
    let mut made = OpenOptions::new().write(true).create_new(true).mode(0o600).open(draft)?;
    let saved = made.write_all(text).and_then(|()| made.sync_all()).and_then(|()| fs::rename(draft, file));
    if saved.is_err() {
        let _ = fs::remove_file(draft);
    }
    saved
}

/// The new text and whether every line was a message, or the number of the line that is no machine or repeats a name.
fn update(text: &[u8], news: &[u8], seconds: u64) -> Result<(Vec<u8>, bool), u64> {
    let mut machines: Vec<Machine> = Vec::new();
    for (i, line) in lines(text).into_iter().enumerate() {
        match exactly::<Machine>(line) {
            Some(machine) if machines.iter().all(|it| it.name != machine.name) => machines.push(machine),
            _ => return Err(i as u64 + 1),
        }
    }
    let mut is_fine = true;
    let mut speaker: Option<String> = None;
    for line in lines(news) {
        let Some(message) = exactly::<FromAgent>(line) else {
            is_fine = false;
            continue;
        };
        if let FromAgent::Hello { name, .. } = &message {
            speaker = Some(name.clone());
        }
        let Some(who) = &speaker else {
            is_fine = false;
            continue;
        };
        match machines.iter().position(|it| it.name == *who) {
            Some(i) => {
                machines[i].last_seen = seconds;
                match message {
                    FromAgent::Hello { version, .. } => machines[i].version = version,
                    FromAgent::Facts(facts) => machines[i].facts = Some(facts),
                    _ => {}
                }
            }
            None => {
                if let FromAgent::Hello { version, name } = message {
                    machines.push(Machine { name, version, first_seen: seconds, last_seen: seconds, facts: None });
                }
            }
        }
    }
    let mut text = Vec::new();
    for machine in &machines {
        push_line(&mut text, machine);
    }
    Ok((text, is_fine))
}

/// The end of the last line may be missing. An empty line is one too, but not after the last end.
fn lines(input: &[u8]) -> Vec<&[u8]> {
    let mut lines: Vec<&[u8]> = input.split(|byte| *byte == b'\n').collect();
    if lines.last().is_some_and(|last| last.is_empty()) {
        lines.pop();
    }
    lines
}

/// What the line is, if it says what that says and no more.
///
/// `serde_json` with the plain derive also takes a line with members that it doesn't know, without the facts, or with
/// the fields as an array. The proved program doesn't.
fn exactly<Thing: DeserializeOwned + Serialize>(line: &[u8]) -> Option<Thing> {
    let thing: Thing = serde_json::from_slice(line).ok()?;
    let tree: Value = serde_json::from_slice(line).ok()?;
    (serde_json::to_value(&thing).ok()? == tree).then_some(thing)
}

fn push_line(text: &mut Vec<u8>, line: &impl Serialize) {
    serde_json::to_writer(&mut *text, line).expect("a vector takes every write");
    text.push(b'\n');
}

fn looser(files: &[OsString]) -> ExitCode {
    let (mut all, mut exact, mut taken) = (0, 0, 0);
    for file in files {
        let Ok(text) = fs::read(file) else {
            return ExitCode::from(1);
        };
        for line in lines(&text) {
            all += 1;
            exact += usize::from(exactly::<Machine>(line).is_some());
            taken += usize::from(serde_json::from_slice::<Machine>(line).is_ok());
        }
    }
    println!("{all} lines of registries, {exact} machines, {} more for serde_json alone", taken - exact);
    ExitCode::SUCCESS
}
