//! The local component registry and its fixture.

use std::fs;
use std::io;
use std::path::{Path, PathBuf};

use crate::registry::{install, list};

const CARD: &str = include_str!("fixtures/registry/card.rs");

/// A fresh empty folder under the system's temporary folder.
fn folder(name: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!("ui-registry-{}-{name}", std::process::id()));
    let _ = fs::remove_dir_all(&dir);
    fs::create_dir_all(&dir).unwrap();
    dir
}

fn fixture(registry: &Path) {
    fs::create_dir_all(registry).unwrap();
    fs::write(registry.join("card.rs"), CARD).unwrap();
}

#[test]
fn a_local_registry_installs_a_fixture_without_overwriting() {
    let work = folder("install");
    let registry = work.join("registry");
    let project = work.join("project");
    fixture(&registry);
    fs::create_dir(&project).unwrap();

    assert_eq!(list(&registry).unwrap(), vec!["card".to_string()]);
    let destination = install(&registry, "card", &project).unwrap();
    assert_eq!(destination, project.join("components/card.rs"));
    assert_eq!(fs::read_to_string(&destination).unwrap(), CARD);

    let error = install(&registry, "card", &project).unwrap_err();
    assert_eq!(error.kind(), io::ErrorKind::AlreadyExists);
    assert_eq!(fs::read_to_string(&destination).unwrap(), CARD);
    fs::remove_dir_all(&work).unwrap();
}

#[test]
fn a_local_registry_lists_only_components_and_rejects_bad_names() {
    let work = folder("list");
    let registry = work.join("registry");
    let project = work.join("project");
    fixture(&registry);
    fs::write(registry.join("zeta.rs"), CARD).unwrap();
    fs::write(registry.join("alpha.rs"), CARD).unwrap();
    fs::write(registry.join("notes.txt"), "not a component").unwrap();
    fs::create_dir(registry.join("directory.rs")).unwrap();
    fs::create_dir(&project).unwrap();

    assert_eq!(list(&registry).unwrap(), vec!["alpha".to_string(), "card".to_string(), "zeta".to_string()]);
    for bad in ["", ".", "..", "../card", "card/other", "card\\other", "C:", "C:foo"] {
        let error = install(&registry, bad, &project).unwrap_err();
        assert_eq!(error.kind(), io::ErrorKind::InvalidInput, "{bad:?}");
    }
    assert!(install(&registry, "missing", &project).is_err());
    assert!(!project.join("components").exists(), "a refused install wrote something");
    fs::remove_dir_all(&work).unwrap();
}

#[test]
#[cfg(panic = "unwind")]
fn an_installed_fixture_compiles_and_renders() {
    let dir = std::env::current_exe().unwrap().parent().unwrap().to_path_buf();
    let rlib = dir.join("libui.rlib");
    assert!(rlib.exists(), "no {}: run through stack/test.sh", rlib.display());
    let work = folder("compile");
    let registry = work.join("registry");
    let project = work.join("project");
    fixture(&registry);
    fs::create_dir(&project).unwrap();
    install(&registry, "card", &project).unwrap();
    let program = "#[path = \"components/card.rs\"]\nmod card;\n\nfn main() {\n    let page = card::card(\"Hello\").unwrap();\n    println!(\"{}\", ui::render::render_to_string(&page));\n}\n";
    let source = project.join("main.rs");
    fs::write(&source, program).unwrap();
    let built = std::process::Command::new("rustc")
        .args(["--edition", "2024", "-D", "warnings", "-L"])
        .arg(&dir)
        .arg("--extern")
        .arg(format!("ui={}", rlib.display()))
        .arg(&source)
        .arg("-o")
        .arg(work.join("check"))
        .output()
        .unwrap();
    assert!(built.status.success(), "{}", String::from_utf8_lossy(&built.stderr));
    let ran = std::process::Command::new(work.join("check")).output().unwrap();
    assert!(ran.status.success());
    assert_eq!(String::from_utf8(ran.stdout).unwrap(), "<section class=\"card\">Hello</section>\n");
    fs::remove_dir_all(&work).unwrap();
}
