//! The properties the crate doc claims, through the real routes and the
//! real `server::handle`.

use crate::{app, Notes, MAX_NOTE, MAX_NOTES};
use std::io::{Cursor, Read, Write};
use std::sync::{Arc, Mutex};

struct Pipe(Cursor<Vec<u8>>, Vec<u8>);

impl Read for Pipe {
    fn read(&mut self, buf: &mut [u8]) -> std::io::Result<usize> {
        self.0.read(buf)
    }
}

impl Write for Pipe {
    fn write(&mut self, buf: &[u8]) -> std::io::Result<usize> {
        self.1.write(buf)
    }
    fn flush(&mut self) -> std::io::Result<()> {
        Ok(())
    }
}

/// Sends one request to the app and returns (status, body).
fn ask(notes: &Notes, method: &str, path: &str, body: &str) -> (u16, String) {
    let request = format!("{method} {path} HTTP/1.1\r\nHost: a\r\nContent-Length: {}\r\n\r\n{body}", body.len());
    let mut pipe = Pipe(Cursor::new(request.into_bytes()), Vec::new());
    server::handle(&mut pipe, &app(notes.clone())).unwrap();
    let out = String::from_utf8(pipe.1).unwrap();
    let (head, body) = out.split_once("\r\n\r\n").unwrap();
    (head[9..12].parse().unwrap(), body.to_string())
}

fn new_notes() -> Notes {
    Arc::new(Mutex::new(Vec::new()))
}

#[test]
fn a_note_added_through_the_api_is_listed_and_shown() {
    let notes = new_notes();
    assert_eq!(ask(&notes, "POST", "/api/notes", r#"{"text": "buy milk"}"#), (201, r#"{"count":1}"#.into()));
    assert_eq!(ask(&notes, "GET", "/api/notes", ""), (200, r#"{"notes":["buy milk"]}"#.into()));
    let (status, page) = ask(&notes, "GET", "/", "");
    assert_eq!(status, 200);
    assert!(page.starts_with("<!DOCTYPE html><html lang=\"en\">"), "{page}");
    assert!(page.contains("<li>buy milk</li>"), "{page}");
    assert_eq!(ask(&notes, "GET", "/health", ""), (200, "ok".into()));
}

#[test]
fn a_note_cannot_add_markup_to_the_page() {
    let notes = new_notes();
    let attack = r#"{"text": "<script>alert(1)</script><img src=x onerror=y>&"}"#;
    assert_eq!(ask(&notes, "POST", "/api/notes", attack).0, 201);
    let page = ask(&notes, "GET", "/", "").1;
    assert!(!page.contains("<script") && !page.contains("<img"), "{page}");
    assert!(page.contains("&lt;script&gt;alert(1)&lt;/script&gt;&lt;img src=x onerror=y&gt;&amp;"), "{page}");
}

#[test]
fn a_note_shows_exactly_as_typed_or_is_refused() {
    let notes = new_notes();
    assert_eq!(ask(&notes, "POST", "/api/notes", r#"{"text": "one\r\ntwo\rthree\tfour\u0001"}"#).0, 201);
    let page = ask(&notes, "GET", "/", "").1;
    assert!(page.contains("<li>one&#13;\ntwo&#13;three\tfour\u{1}</li>"), "{page:?}");
    // No page can show U+0000 (a parser drops it), so such a note is refused.
    assert_eq!(ask(&notes, "POST", "/api/notes", r#"{"text": "a\u0000b"}"#), (400, "the note has a NUL character".into()));
    assert_eq!(notes.lock().unwrap().len(), 1);
}

#[test]
fn bad_notes_are_refused_and_change_nothing() {
    let notes = new_notes();
    let long = format!(r#"{{"text": "{}"}}"#, "é".repeat(MAX_NOTE + 1));
    let exact = format!(r#"{{"text": "{}"}}"#, "é".repeat(MAX_NOTE));
    for body in ["", "nope", "[]", r#"{"text": 1}"#, r#"{"txt": "a"}"#, r#"{"text": "a", "x": 1}"#, r#"{"text": ""}"#, long.as_str()] {
        assert_eq!(ask(&notes, "POST", "/api/notes", body).0, 400, "{body}");
    }
    assert!(notes.lock().unwrap().is_empty());
    assert_eq!(ask(&notes, "POST", "/api/notes", &exact).0, 201);
}

#[test]
fn the_list_keeps_only_the_newest_notes() {
    let notes = new_notes();
    for i in 0..MAX_NOTES + 3 {
        assert_eq!(ask(&notes, "POST", "/api/notes", &format!(r#"{{"text": "n{i}"}}"#)).0, 201);
    }
    let kept = notes.lock().unwrap().clone();
    assert_eq!(kept.len(), MAX_NOTES);
    assert_eq!(kept.first().map(String::as_str), Some("n3"));
    assert_eq!(kept.last().map(String::as_str), Some(format!("n{}", MAX_NOTES + 2).as_str()));
}

fn args(list: &[&str]) -> Vec<String> {
    list.iter().map(|s| s.to_string()).collect()
}

#[test]
fn the_command_line_is_an_address_and_optionally_tls_with_two_files() {
    let plain = |address: &str| crate::Options { address: address.into(), tls: None };
    assert_eq!(crate::parse_args(&args(&[]), None), Ok(plain("0.0.0.0:8080")));
    assert_eq!(crate::parse_args(&args(&[]), Some("9000")), Ok(plain("0.0.0.0:9000")));
    assert_eq!(crate::parse_args(&args(&["127.0.0.1:1"]), Some("9000")), Ok(plain("127.0.0.1:1")));
    let tls = Some(("c.pem".into(), "k.pem".into()));
    let with = |address: &str| crate::Options { address: address.into(), tls: tls.clone() };
    assert_eq!(crate::parse_args(&args(&["--tls", "c.pem", "k.pem"]), None), Ok(with("0.0.0.0:8080")));
    assert_eq!(crate::parse_args(&args(&["--tls", "c.pem", "k.pem", "[::1]:8443"]), None), Ok(with("[::1]:8443")));
    assert_eq!(crate::parse_args(&args(&["[::1]:8443", "--tls", "c.pem", "k.pem"]), Some("1")), Ok(with("[::1]:8443")));
    assert!(crate::parse_args(&args(&["--tsl", "a", "b"]), None).unwrap_err().starts_with("unknown option --tsl"));
    for bad in [&["--tls"][..], &["--tls", "c.pem"], &["--tls", "a", "b", "--tls", "c", "d"], &["--tsl", "a", "b"], &["a:1", "b:2"]] {
        let message = crate::parse_args(&args(bad), None).unwrap_err();
        assert!(message.ends_with(crate::USAGE), "{bad:?}: {message}");
    }
}

#[test]
fn with_tls_the_same_routes_are_served_over_https_and_without_it_over_http() {
    let present = |tool: &str, flag: &str| std::process::Command::new(tool).arg(flag).output().is_ok();
    if !present("openssl", "version") || !present("curl", "--version") {
        eprintln!("skipped: openssl or curl is not installed");
        return;
    }
    let dir = std::env::temp_dir().join(format!("notes-tls-test-{}", std::process::id()));
    std::fs::create_dir_all(&dir).unwrap();
    let made = std::process::Command::new("openssl")
        .args(["req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256", "-nodes", "-keyout", "key.pem", "-out", "chain.pem"])
        .args(["-days", "2", "-subj", "/CN=localhost", "-addext", "subjectAltName=DNS:localhost,IP:127.0.0.1"])
        .current_dir(&dir)
        .output()
        .unwrap();
    assert!(made.status.success(), "{}", String::from_utf8_lossy(&made.stderr));
    let tls = https::Tls::from_pem_files(&dir.join("chain.pem"), &dir.join("key.pem")).unwrap();
    let notes: Notes = Arc::new(Mutex::new(Vec::new()));
    let secure = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
    let plain = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
    let (secure_port, plain_port) = (secure.local_addr().unwrap().port(), plain.local_addr().unwrap().port());
    let (a, b) = (notes.clone(), notes.clone());
    std::thread::spawn(move || crate::serve(secure, a, Some(tls)));
    std::thread::spawn(move || crate::serve(plain, b, None));
    let curl = |args: &[&str]| {
        let out = std::process::Command::new("curl")
            .args(["-sS", "--max-time", "30", "--cacert"])
            .arg(dir.join("chain.pem"))
            .arg("--resolve")
            .arg(format!("localhost:{secure_port}:127.0.0.1"))
            .args(args)
            .output()
            .unwrap();
        (out.status.success(), String::from_utf8_lossy(&out.stdout).into_owned())
    };
    let https = |path: &str| format!("https://localhost:{secure_port}{path}");
    assert_eq!(curl(&[&https("/health")]), (true, "ok".to_string()));
    assert_eq!(curl(&["-X", "POST", "-d", r#"{"text": "over tls"}"#, &https("/api/notes")]).0, true);
    // the note made over HTTPS is in the list that plain HTTP serves: one app, two ways to reach it
    assert_eq!(curl(&[&format!("http://127.0.0.1:{plain_port}/api/notes")]), (true, r#"{"notes":["over tls"]}"#.to_string()));
    // and plain HTTP to the TLS port, and TLS to the plain one, get nothing of the app
    assert!(!curl(&[&format!("http://127.0.0.1:{secure_port}/health")]).1.contains("ok"));
    assert!(!curl(&[&format!("https://localhost:{plain_port}/health"), "--resolve", &format!("localhost:{plain_port}:127.0.0.1"), "--max-time", "2"]).0);
    let _ = std::fs::remove_dir_all(&dir);
}
