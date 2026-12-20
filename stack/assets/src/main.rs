// Copyright 2026 Open Rattle contributors
// SPDX-License-Identifier: Apache-2.0
//! `assets SOURCE OUTPUT`: copies every file under SOURCE into OUTPUT with
//! the hash of its content in its name, rewrites the references in its style
//! sheets to match, and writes OUTPUT/assets.json, the map from each name to
//! its hashed one. Prints one line for each file: its name and its hashed
//! name.

use std::path::Path;

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let [source, output] = args.as_slice() else {
        eprintln!("usage: assets SOURCE OUTPUT");
        std::process::exit(2);
    };
    match assets::build(Path::new(source), Path::new(output)) {
        Ok(manifest) => {
            for (name, hashed) in manifest.iter() {
                println!("{name} {hashed}");
            }
        }
        Err(e) => {
            eprintln!("assets: {e:?}");
            std::process::exit(1);
        }
    }
}
