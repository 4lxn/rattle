// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0

//! Reads CSV with a header row, and writes one JSON object for each record, on a line of its own.
//!
//! It ends with 1, and says where, when the input is not CSV, when two columns have one name, or when a
//! record has another number of fields than the header.

use csv::{Limits, Reader, Record};
use json::{Object, Value, encode};
use std::io::{Read, Write};

fn object(reader: &Reader, record: Record) -> Result<Value, String> {
    let header = reader.header().unwrap_or_default();
    if header.len() != record.len() {
        return Err(format!("{} fields under {} columns", record.len(), header.len()));
    }
    let mut members = Object::new();
    for (name, field) in header.iter().zip(record) {
        if members.contains_key(name) {
            return Err(format!("two columns are called {name}"));
        }
        members.push((name.clone(), Value::String(field)));
    }
    Ok(Value::Object(members))
}

fn convert(mut input: &[u8]) -> Result<String, String> {
    let mut reader = Reader::new(b',', Limits::new(1 << 20, 1 << 10, 1 << 20)).with_header();
    let mut text = String::new();
    let mut count = 0;
    loop {
        let is_last = input.is_empty();
        let read = if is_last {
            reader.finish()
        } else {
            reader.feed(input).map(|(used, record)| {
                input = &input[used..];
                record
            })
        };
        match read.map_err(|error| format!("line {}: {:?}", error.line, error.kind))? {
            Some(record) => {
                count += 1;
                let value = object(&reader, record).map_err(|why| format!("record {count}: {why}"))?;
                text.push_str(&encode(&value));
                text.push('\n');
            }
            None if is_last => return Ok(text),
            None => {}
        }
    }
}

fn main() {
    let mut input = Vec::new();
    std::io::stdin().read_to_end(&mut input).expect("the input can be read");
    match convert(&input) {
        Ok(text) => std::io::stdout().write_all(text.as_bytes()).expect("the output can be written"),
        Err(why) => {
            eprintln!("csv_to_json: {why}");
            std::process::exit(1);
        }
    }
}
