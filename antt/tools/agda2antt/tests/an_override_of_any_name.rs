// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0

//! A name may hold a character that Windows refuses in the name of a file. The file of its override spells such a character
//! with a percent sign and two digits, and the converter finds it there. This runs the built program over fixtures/modules,
//! where the function `one` of the module `Above.Scale` is given the name `one*`.

use std::path::Path;
use std::process::Command;

/// Runs `emit` with one override: that of `name`, in `file` of the folder `folder`. Whether it ended well, what it said, and the
/// module `Above.Scale` as it wrote it.
fn emitted(folder: &str, file: &str, name: &str) -> (bool, String, String) {
    let fixture = Path::new(env!("CARGO_MANIFEST_DIR")).join("fixtures/modules");
    let dir = std::env::temp_dir().join(format!("agda2antt-{folder}-{}", std::process::id()));
    let _ = std::fs::remove_dir_all(&dir);
    let overrides = dir.join("overrides").join(folder);
    std::fs::create_dir_all(&overrides).unwrap();
    let text = format!("abbrev pub {name} : ℕ\n{name} = zero\n");
    std::fs::write(overrides.join(file), text).unwrap();
    std::fs::write(dir.join("antt-project.json"), r#"{"name": "starred"}"#).unwrap();
    let dump = std::fs::read_to_string(fixture.join("dumps/Above.dump")).unwrap();
    let starred = dump.replace("\"Above.Scale.one\"", "\"Above.Scale.one*\"");
    assert_ne!(starred, dump, "the fixture has no function of that name");
    std::fs::write(dir.join("Above.dump"), starred).unwrap();
    let out = Command::new(env!("CARGO_BIN_EXE_agda2antt"))
        .arg("emit")
        .arg("--library")
        .arg(fixture.join("agda/modules.agda-lib"))
        .arg("--work")
        .arg(dir.join("work"))
        .arg("--out")
        .arg(dir.join("src"))
        .arg(dir.join("Above.dump"))
        .output()
        .unwrap();
    let module = std::fs::read_to_string(dir.join("src/Above/Scale.antt")).unwrap_or_default();
    let _ = std::fs::remove_dir_all(&dir);
    (
        out.status.success(),
        String::from_utf8_lossy(&out.stderr).into_owned(),
        module,
    )
}

#[test]
fn an_override_is_found_under_the_name_that_every_system_takes() {
    let (ok, said, module) = emitted("Above.Scale", "one%2A.antt", "one*");
    assert!(ok, "{said}");
    let spliced = "-- @generated one*\n-- OVERRIDE (hand-written: overrides/Above.Scale/one%2A.antt)\nabbrev pub one* : ℕ\none* = zero\n";
    assert!(module.contains(spliced), "{module}\n{said}");
}

/// The place is the folder of the module, and an override in the folder of the file fails the run.
#[test]
fn an_override_in_the_other_folder_is_found_there_and_refused() {
    let (ok, said, _) = emitted("Above", "Scale-one%2A.antt", "Scale-one*");
    let refusal = "STALE OVERRIDE overrides/Above/Scale-one%2A.antt is not applied: its place is overrides/Above.Scale/one%2A.antt";
    assert!(!ok && said.contains(refusal), "{said}");
}
