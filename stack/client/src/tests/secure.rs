//! `https://` and `wss://` where no process is needed: what is refused before a connection is made, and what
//! ends at the deadline. The live tests against `openssl s_server` are in `tls.rs`.

use crate::request::Request;
use crate::websocket::{connect, connect_secure};
use crate::{open, send, Error, Options, Roots};
use std::net::TcpListener;
use std::sync::Arc;
use std::time::{Duration, Instant};

fn options_with(roots: Arc<Roots>) -> Options {
    Options { timeout: Duration::from_secs(30), tls: Some(roots), ..Options::default() }
}

fn get(url: &str) -> Request {
    Request::new("GET", url).unwrap()
}

#[test]
fn the_url_without_roots_is_refused_before_a_connection_is_made() {
    // Nothing is listening that could be told: a listener that must never be asked.
    let listener = TcpListener::bind("127.0.0.1:0").unwrap();
    listener.set_nonblocking(true).unwrap();
    let port = listener.local_addr().unwrap().port();
    let url = format!("https://127.0.0.1:{port}/");
    assert!(matches!(send(&get(&url), &Options::default()), Err(Error::BadUrl(_))));
    assert!(matches!(open(&get(&url), &Options::default()), Err(Error::BadUrl(_))));
    let wss = format!("wss://127.0.0.1:{port}/");
    assert!(matches!(connect_secure(&wss, &[], &Options::default()), Err(Error::BadUrl(_))));
    assert_eq!(listener.accept().unwrap_err().kind(), std::io::ErrorKind::WouldBlock, "a connection was made");
}

#[test]
fn a_secure_connection_to_a_server_that_says_nothing_ends_at_the_deadline() {
    let listener = TcpListener::bind("127.0.0.1:0").unwrap();
    let port = listener.local_addr().unwrap().port();
    let roots = Arc::new(Roots::new());
    let options = Options { timeout: Duration::from_millis(500), tls: Some(roots), ..Options::default() };
    let started = Instant::now();
    let error = send(&get(&format!("https://localhost:{port}/")), &options).unwrap_err();
    assert_eq!(error, Error::Timeout);
    let took = started.elapsed();
    assert!(took >= Duration::from_millis(400) && took < Duration::from_secs(10), "{took:?}");
    drop(listener);
}

#[test]
fn a_wss_url_is_refused_by_connect_and_a_ws_url_by_connect_secure() {
    let options = options_with(Arc::new(Roots::new()));
    assert!(matches!(connect("wss://localhost:1/", &[], &options), Err(Error::BadUrl(_))));
    assert!(matches!(connect("https://localhost:1/", &[], &options), Err(Error::BadUrl(_))));
    assert!(matches!(connect_secure("ws://localhost:1/", &[], &options), Err(Error::BadUrl(_))));
    assert!(matches!(connect_secure("http://localhost:1/", &[], &options), Err(Error::BadUrl(_))));
}
