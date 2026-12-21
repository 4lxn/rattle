//! A local component registry: a directory of `.rs` files, one per component.
//!
//! The registry never uses a network. `list` names the components in a
//! directory, and `install` copies one into a project's `components` directory
//! without replacing an existing file.

use std::fs::{self, OpenOptions};
use std::io::{self, Write};
use std::path::{Component, Path, PathBuf};

/// Lists the component names in `registry`, sorted by name.
///
/// A component is a regular `<name>.rs` file. Other files and directories are
/// ignored.
pub fn list(registry: &Path) -> io::Result<Vec<String>> {
    let mut names = Vec::new();
    for entry in fs::read_dir(registry).map_err(|error| at(registry, error))? {
        let entry = entry.map_err(|error| at(registry, error))?;
        let path = entry.path();
        let is_rust = match path.extension() {
            Some(extension) => extension == "rs",
            None => false,
        };
        if !path.is_file() || !is_rust {
            continue;
        }
        let Some(name) = path.file_stem().and_then(|name| name.to_str()) else {
            continue;
        };
        if valid_name(name) {
            names.push(name.to_string());
        }
    }
    names.sort();
    Ok(names)
}

/// Copies `name` from `registry` to `PROJECT/components/name.rs`.
///
/// The source is read before anything is written. An existing destination is
/// refused, so installing a component cannot overwrite local work.
pub fn install(registry: &Path, name: &str, project: &Path) -> io::Result<PathBuf> {
    if !valid_name(name) {
        return Err(io::Error::new(
            io::ErrorKind::InvalidInput,
            format!("invalid component name {name:?}"),
        ));
    }
    let source = registry.join(format!("{name}.rs"));
    let bytes = fs::read(&source).map_err(|error| at(&source, error))?;
    let components = project.join("components");
    let destination = components.join(format!("{name}.rs"));
    fs::create_dir_all(&components).map_err(|error| at(&components, error))?;
    let mut file = OpenOptions::new()
        .write(true)
        .create_new(true)
        .open(&destination)
        .map_err(|error| at(&destination, error))?;
    file.write_all(&bytes).map_err(|error| at(&destination, error))?;
    Ok(destination)
}

/// A component name is one normal file name, not a path or a Windows prefix.
fn valid_name(name: &str) -> bool {
    if name.is_empty()
        || name == "."
        || name == ".."
        || name.contains(':')
        || name.contains('/')
        || name.contains('\\')
    {
        return false;
    }
    let mut components = Path::new(name).components();
    matches!(components.next(), Some(Component::Normal(_))) && components.next().is_none()
}

/// Keeps the path in an I/O error, so the CLI can tell what was refused.
fn at(path: &Path, error: io::Error) -> io::Error {
    io::Error::new(error.kind(), format!("{}: {error}", path.display()))
}
