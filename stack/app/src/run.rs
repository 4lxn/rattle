// Copyright 2026 Open Rattle contributors
// SPDX-License-Identifier: Apache-2.0

//! The part that touches the disk and the socket: each command, done.
//!
//! Every decision comes from the pure modules (`args`, `template`, `page`);
//! what stays here is making folders, reading and writing files, and
//! listening.

use std::fs::{self, OpenOptions};
use std::io::{self, Write};
use std::net::TcpListener;
use std::path::{Path, PathBuf};

use assets::Manifest;
use files::Files;
use http::router::Router;
use server::{Call, Handler};

use crate::page;
use crate::template;

/// Writes a new app called `name` into `parent/name` and gives that folder.
/// Refuses a name `template::valid_name` refuses, and a folder that is
/// already there, before writing anything.
pub fn create(parent: &Path, name: &str) -> io::Result<PathBuf> {
    let files = template::files(name).ok_or_else(|| {
        io::Error::new(io::ErrorKind::InvalidInput, format!("{name:?} is not a valid name: use lowercase letters, digits and inner hyphens, starting with a letter"))
    })?;
    let folder = parent.join(name);
    // `create_dir`, not `create_dir_all`: it fails if the folder is there.
    fs::create_dir(&folder)?;
    for (path, text) in files {
        let path = folder.join(path);
        if let Some(parent) = path.parent() {
            fs::create_dir_all(parent)?;
        }
        OpenOptions::new().write(true).create_new(true).open(&path)?.write_all(text.as_bytes())?;
    }
    Ok(folder)
}

/// The router `serve` uses: every request goes to the files of `dir`, and a
/// path that ends in `/` to that folder's `index.html`.
pub fn router(dir: &Path) -> io::Result<Router<Handler>> {
    let files = Files::new(dir, "")?;
    let handler = move |call: &Call| match page::with_index(&call.request.path) {
        Some(index) => {
            let mut request = call.request.clone();
            request.path = index;
            files.respond(&request)
        }
        None => files.respond(call.request),
    };
    Ok(Router::new().fallback(Box::new(handler) as Handler))
}

/// Serves `dir` at http://127.0.0.1:`port`/ until the process is stopped.
pub fn serve(dir: &Path, port: u16) -> io::Result<()> {
    let router = router(dir)?;
    let listener = TcpListener::bind(("127.0.0.1", port))?;
    eprintln!("app: serving {} at http://{}/", dir.display(), listener.local_addr()?);
    server::serve(listener, router)
}

/// What `bundle` wrote.
#[derive(Debug)]
pub struct Bundled {
    pub out: PathBuf,
    pub pages: Vec<String>,
    pub manifest: Manifest,
}

/// Writes the app in `dir` into `out` (`dir/dist` when `None`): `assets/`
/// under hashed names, then each page at the top of `dir` pointed at them.
/// A page that names a missing asset stops it before any page is written.
pub fn bundle(dir: &Path, out: Option<&Path>) -> Result<Bundled, String> {
    let shown = |path: &Path, e: io::Error| format!("{}: {e}", path.display());
    let dir = fs::canonicalize(dir).map_err(|e| shown(dir, e))?;
    let out = out.map_or_else(|| dir.join(crate::args::DEFAULT_OUT), Path::to_path_buf);
    fs::create_dir_all(&out).map_err(|e| shown(&out, e))?;
    let out = fs::canonicalize(&out).map_err(|e| shown(&out, e))?;
    if dir.starts_with(&out) {
        return Err(format!("{} would write over the app in {}", out.display(), dir.display()));
    }
    let source = dir.join(page::ASSETS);
    let manifest = if source.is_dir() {
        assets::build(&source, &out.join(page::ASSETS)).map_err(|e| format!("{e:?}"))?
    } else {
        Manifest::default()
    };
    let map = manifest.import_map(&format!("/{}", page::ASSETS));
    let mut names: Vec<String> = Vec::new();
    for entry in fs::read_dir(&dir).map_err(|e| shown(&dir, e))? {
        let entry = entry.map_err(|e| shown(&dir, e))?;
        let name = entry.file_name().to_string_lossy().into_owned();
        if name.ends_with(".html") && entry.file_type().map_err(|e| shown(&entry.path(), e))?.is_file() {
            names.push(name);
        }
    }
    names.sort();
    // Every page first, so one with a missing asset leaves none half done.
    let mut pages = Vec::new();
    for name in &names {
        let path = dir.join(name);
        let html = fs::read_to_string(&path).map_err(|e| shown(&path, e))?;
        let text = page::rewrite(&html, |asset| manifest.get(asset).map(String::from), map.as_deref()).map_err(|e| format!("{name}: {e}"))?;
        pages.push((name, text));
    }
    for (name, text) in &pages {
        let path = out.join(name);
        let beside = out.join(format!("{name}.partial"));
        fs::write(&beside, text).map_err(|e| shown(&beside, e))?;
        fs::rename(&beside, &path).map_err(|e| shown(&path, e))?;
    }
    Ok(Bundled { out, pages: names, manifest })
}
