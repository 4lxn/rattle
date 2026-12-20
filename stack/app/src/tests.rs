// Copyright 2026 Open Rattle contributors
// SPDX-License-Identifier: Apache-2.0

use std::fs;
use std::io::{self, Cursor, Read, Write};
use std::path::PathBuf;

use crate::args::{self, Command};
use crate::{page, run, template};

/// A fresh empty folder under the system's temporary folder.
fn folder(name: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!("app-{}-{name}", std::process::id()));
    let _ = fs::remove_dir_all(&dir);
    fs::create_dir_all(&dir).unwrap();
    dir
}

fn parsed(line: &str) -> Result<Command, String> {
    let words: Vec<&str> = line.split_whitespace().collect();
    args::parse(&words)
}

#[test]
fn a_command_line_means_one_command_or_is_refused() {
    assert_eq!(parsed(""), Ok(Command::Help));
    assert_eq!(parsed("help"), Ok(Command::Help));
    assert_eq!(parsed("new shop"), Ok(Command::New { name: "shop".into() }));
    assert_eq!(parsed("serve"), Ok(Command::Serve { dir: ".".into(), port: args::DEFAULT_PORT }));
    assert_eq!(parsed("serve shop --port 9000"), Ok(Command::Serve { dir: "shop".into(), port: 9000 }));
    assert_eq!(parsed("serve --port 1 shop"), Ok(Command::Serve { dir: "shop".into(), port: 1 }));
    assert_eq!(parsed("serve --port 65535"), Ok(Command::Serve { dir: ".".into(), port: 65535 }));
    assert_eq!(parsed("bundle"), Ok(Command::Bundle { dir: ".".into(), out: None }));
    assert_eq!(parsed("bundle shop --out site"), Ok(Command::Bundle { dir: "shop".into(), out: Some("site".into()) }));
    for refused in [
        "build",
        "help me",
        "new",
        "new --force",
        "new shop extra",
        "serve --port",
        "serve --port 0",
        "serve --port 65536",
        "serve --port -1",
        "serve --port 80x",
        "serve --port 1 --port 2",
        "serve a b",
        "serve --out x",
        "bundle --out",
        "bundle --out a --out b",
        "bundle a b",
        "bundle --port 1",
    ] {
        assert!(parsed(refused).is_err(), "{refused:?} was taken");
    }
}

#[test]
fn only_plain_lowercase_names_are_valid() {
    for good in ["a", "shop", "my-shop", "app2", "a-b-c", &"a".repeat(template::MAX_NAME)] {
        assert!(template::valid_name(good), "{good:?}");
        assert!(template::files(good).is_some(), "{good:?}");
    }
    for bad in ["", "Shop", "2app", "-shop", "shop-", "my_shop", "my shop", "../x", "a/b", ".", "é", "<b>", &"a".repeat(template::MAX_NAME + 1)] {
        assert!(!template::valid_name(bad), "{bad:?}");
        assert!(template::files(bad).is_none(), "{bad:?}");
    }
}

#[test]
fn new_refuses_a_bad_name_or_an_existing_folder_and_writes_nothing() {
    let parent = folder("new-refuses");
    assert!(run::create(&parent, "../escape").is_err());
    assert!(run::create(&parent, "Bad").is_err());
    assert_eq!(fs::read_dir(&parent).unwrap().count(), 0, "a refused name wrote something");
    fs::create_dir(parent.join("taken")).unwrap();
    fs::write(parent.join("taken/notes.txt"), "mine").unwrap();
    let error = run::create(&parent, "taken").unwrap_err();
    assert_eq!(error.kind(), io::ErrorKind::AlreadyExists);
    assert_eq!(fs::read_to_string(parent.join("taken/notes.txt")).unwrap(), "mine");
    assert_eq!(fs::read_dir(parent.join("taken")).unwrap().count(), 1);
}

#[test]
fn a_new_app_bundles_cleanly_with_its_pages_on_the_hashed_assets() {
    let parent = folder("new-bundles");
    let app = run::create(&parent, "shop").unwrap();
    for (path, _) in template::files("shop").unwrap() {
        assert!(app.join(path).is_file(), "{path} was not written");
    }
    let bundled = run::bundle(&app, None).unwrap();
    assert_eq!(bundled.out, fs::canonicalize(app.join(args::DEFAULT_OUT)).unwrap());
    assert_eq!(bundled.pages, ["index.html"]);
    let html = fs::read_to_string(bundled.out.join("index.html")).unwrap();
    for name in ["style.css", "app.js", "label.js"] {
        let hashed = bundled.manifest.get(name).unwrap();
        assert_ne!(hashed, name);
        assert!(bundled.out.join("assets").join(hashed).is_file(), "{hashed} is missing");
        if name != "label.js" {
            assert!(html.contains(&format!("\"assets/{hashed}\"")), "{name} is not pointed at {hashed}:\n{html}");
        }
        assert!(!html.contains(&format!("\"assets/{name}\"")), "{name} is still named as it was");
    }
    // label.js is only imported by app.js: the import map sends it on.
    let map = html.find("<script type=\"importmap\">").expect("no import map");
    assert!(html[map..].contains(&format!("\"/assets/label.js\":\"/assets/{}\"", bundled.manifest.get("label.js").unwrap())));
    assert!(map < html.find("<script type=\"module\"").unwrap());
    assert!(!bundled.out.join("index.html.partial").exists());
    // A second bundle of the same app gives the same page.
    run::bundle(&app, None).unwrap();
    assert_eq!(fs::read_to_string(bundled.out.join("index.html")).unwrap(), html);
}

/// A connection whose request is `input` and whose response goes to `output`.
struct Duplex {
    input: Cursor<Vec<u8>>,
    output: Vec<u8>,
}

impl Read for Duplex {
    fn read(&mut self, buf: &mut [u8]) -> io::Result<usize> {
        self.input.read(buf)
    }
}

impl Write for Duplex {
    fn write(&mut self, buf: &[u8]) -> io::Result<usize> {
        self.output.write(buf)
    }
    fn flush(&mut self) -> io::Result<()> {
        Ok(())
    }
}

fn get(router: &http::router::Router<server::Handler>, path: &str) -> String {
    let request = format!("GET {path} HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n");
    let mut stream = Duplex { input: Cursor::new(request.into_bytes()), output: Vec::new() };
    server::handle(&mut stream, router).unwrap();
    String::from_utf8_lossy(&stream.output).into_owned()
}

#[test]
fn serve_answers_a_folder_with_its_index_and_leaves_the_rest_to_files() {
    let dir = folder("serve");
    fs::write(dir.join("index.html"), "top page").unwrap();
    fs::create_dir(dir.join("docs")).unwrap();
    fs::write(dir.join("docs/index.html"), "docs page").unwrap();
    fs::create_dir(dir.join("empty")).unwrap();
    fs::write(dir.join(".secret"), "hidden").unwrap();
    let router = run::router(&dir).unwrap();
    let top = get(&router, "/");
    assert!(top.starts_with("HTTP/1.1 200") && top.ends_with("top page"), "{top}");
    let docs = get(&router, "/docs/");
    assert!(docs.starts_with("HTTP/1.1 200") && docs.ends_with("docs page"), "{docs}");
    assert!(get(&router, "/docs/index.html").ends_with("docs page"));
    for missing in ["/empty/", "/docs", "/nothing.html", "/.secret", "/../index.html", "/%2e%2e/"] {
        let answer = get(&router, missing);
        assert!(answer.starts_with("HTTP/1.1 404") || answer.starts_with("HTTP/1.1 400"), "{missing}: {answer}");
    }
    assert_eq!(page::with_index("/a/"), Some("/a/index.html".into()));
    assert_eq!(page::with_index("/a"), None);
}

fn hashes(name: &str) -> Option<String> {
    match name {
        "app.js" => Some("app.111.js".into()),
        "style.css" => Some("style.222.css".into()),
        "img/logo.png" => Some("img/logo.333.png".into()),
        _ => None,
    }
}

#[test]
fn only_the_src_and_href_that_name_an_asset_are_rewritten() {
    let html = concat!(
        "<link rel=stylesheet HREF=\"assets/style.css\">",
        "<img src='/assets/img/logo.png?v=1' alt=\"assets/app.js\" data-src=\"assets/app.js\">",
        "<a href=./assets/style.css#top>x</a>",
        "<a href=\"assetsx/app.js\">y</a><a href=\"other/assets/app.js\">z</a>",
        "<a href=\"https://example.com/assets/app.js\">w</a>",
        "<p>see assets/app.js or src=\"assets/app.js\" here</p>",
    );
    let out = page::rewrite(html, hashes, None).unwrap();
    assert_eq!(
        out,
        concat!(
            "<link rel=stylesheet HREF=\"assets/style.222.css\">",
            "<img src='/assets/img/logo.333.png?v=1' alt=\"assets/app.js\" data-src=\"assets/app.js\">",
            "<a href=./assets/style.222.css#top>x</a>",
            "<a href=\"assetsx/app.js\">y</a><a href=\"other/assets/app.js\">z</a>",
            "<a href=\"https://example.com/assets/app.js\">w</a>",
            "<p>see assets/app.js or src=\"assets/app.js\" here</p>",
        )
    );
}

#[test]
fn a_page_that_names_a_missing_asset_is_an_error() {
    let error = page::rewrite("<script src=\"assets/gone.js\"></script>", hashes, None).unwrap_err();
    assert!(error.contains("assets/gone.js"), "{error}");
    assert!(page::rewrite("<img src=/assets/gone.png>", hashes, None).is_err());
    assert!(page::rewrite("<a href=\"assets/\">folder</a>", hashes, None).is_ok());
}

#[test]
fn comments_declarations_and_script_text_are_left_alone() {
    let html = concat!(
        "<!DOCTYPE html><!-- <img src=\"assets/gone.png\"> -->",
        "<script>if (a < b) { x = '<img src=\"assets/gone.png\">'; }</script>",
        "<STYLE>p::before { content: \"<a href='assets/gone.css'>\" }</style>",
        "<script src=\"assets/app.js\"></script>",
    );
    let out = page::rewrite(html, hashes, None).unwrap();
    assert!(out.ends_with("<script src=\"assets/app.111.js\"></script>"), "{out}");
    assert!(out.contains("<!-- <img src=\"assets/gone.png\"> -->"));
    assert!(out.contains("'<img src=\"assets/gone.png\">'"));
}

#[test]
fn the_import_map_goes_once_before_the_first_script() {
    let map = "{\"imports\":{}}";
    let html = "<head><title>t</title><Script type=module src=\"assets/app.js\"></script><script>1</script></head>";
    let out = page::rewrite(html, hashes, Some(map)).unwrap();
    assert_eq!(
        out,
        "<head><title>t</title><script type=\"importmap\">{\"imports\":{}}</script>\n<Script type=module src=\"assets/app.111.js\"></script><script>1</script></head>"
    );
    assert_eq!(page::rewrite("<p>no scripts</p>", hashes, Some(map)).unwrap(), "<p>no scripts</p>");
    assert_eq!(page::rewrite("<!-- <script> --><p>x</p>", hashes, Some(map)).unwrap(), "<!-- <script> --><p>x</p>");
}

#[test]
fn bundle_refuses_the_apps_own_folder_and_writes_no_page_when_one_is_broken() {
    let parent = folder("bundle-refuses");
    let app = run::create(&parent, "site").unwrap();
    assert!(run::bundle(&app, Some(&app)).is_err());
    assert!(run::bundle(&app, Some(&parent)).is_err());
    assert_eq!(fs::read_to_string(app.join("README.md")).unwrap(), template::files("site").unwrap()[4].1);
    // It sorts after index.html, so index.html is ready before it fails.
    // Not UTF-8, so it cannot be read as a page.
    fs::write(app.join("zz.html"), b"<p>\xff</p>").unwrap();
    let out = parent.join("out");
    let error = run::bundle(&app, Some(&out)).unwrap_err();
    assert!(error.contains("zz.html"), "{error}");
    assert!(!out.join("index.html").exists(), "a page was written though another is broken");
    assert!(!out.join("zz.html").exists());
}
