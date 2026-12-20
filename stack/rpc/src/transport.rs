//! How a call reaches the server.
//!
//! Owns: the `Transport` trait and `HttpTransport`, which sends a call with
//! the `client` crate.
//! Never absorbs: encoding (`format.rs`) and the protocol (`lib.rs`).
//! A browser build gives its own `Transport` over `fetch` (the browser
//! keeps the cookies there); a test can give one with no socket at all.
//!
//! `HttpTransport` keeps the cookies its server sets, as a browser would
//! for one site, and sends them back on each call (RFC 6265 section 5.3,
//! narrowed): one transport is one origin, so `Domain` and `Path` are not
//! read; `Max-Age` of 0 or less deletes; a `Secure` cookie is never kept,
//! since this transport is plain `http://`. A cookie is kept until it is
//! deleted or the transport is dropped (`Expires` and a positive `Max-Age`
//! are not timed).

use client::request::Request;
use client::Options;
use session::cookie::Cookies;
use std::sync::Mutex;

/// What the server answered.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Reply {
    pub status: u16,
    pub content_type: Option<String>,
    pub body: Vec<u8>,
}

pub trait Transport {
    /// Sends `body` as `POST path` with `content_type`. An `Err` is a
    /// connection that failed, never an answer the server gave.
    fn post(&self, path: &str, content_type: &str, body: Vec<u8>) -> Result<Reply, String>;
}

/// Calls over HTTP/1.1 to `base`, such as `http://127.0.0.1:8080`.
pub struct HttpTransport {
    pub base: String,
    pub options: Options,
    jar: Mutex<Vec<(String, String)>>,
}

impl HttpTransport {
    pub fn new(base: &str) -> HttpTransport {
        HttpTransport { base: base.trim_end_matches('/').to_string(), options: Options::default(), jar: Mutex::new(Vec::new()) }
    }

    /// The cookies kept, in the order first set.
    pub fn cookies(&self) -> Vec<(String, String)> {
        self.jar.lock().unwrap_or_else(|e| e.into_inner()).clone()
    }

    /// Keeps or drops the cookie of one `Set-Cookie` field.
    fn keep(&self, field: &str) {
        let mut parts = field.split(';');
        let Some((name, value)) = Cookies::parse(parts.next().unwrap_or("")).pairs().first().cloned() else { return };
        let mut secure = false;
        let mut gone = false;
        for attribute in parts {
            let (key, val) = attribute.split_once('=').unwrap_or((attribute, ""));
            match key.trim().to_ascii_lowercase().as_str() {
                "secure" => secure = true,
                "max-age" => gone = val.trim().parse::<i64>().map_or(gone, |n| n <= 0),
                _ => {}
            }
        }
        let mut jar = self.jar.lock().unwrap_or_else(|e| e.into_inner());
        match jar.iter().position(|(n, _)| *n == name) {
            _ if secure => {}
            Some(at) if gone => {
                jar.remove(at);
            }
            Some(at) => jar[at].1 = value,
            None if gone => {}
            None => jar.push((name, value)),
        }
    }
}

impl Transport for HttpTransport {
    fn post(&self, path: &str, content_type: &str, body: Vec<u8>) -> Result<Reply, String> {
        let mut request = Request::new("POST", &format!("{}{path}", self.base)).and_then(|r| r.header("content-type", content_type));
        let cookie = self.cookies().iter().map(|(n, v)| format!("{n}={v}")).collect::<Vec<_>>().join("; ");
        if !cookie.is_empty() {
            request = request.and_then(|r| r.header("cookie", &cookie));
        }
        let request = request.map_err(|e| format!("{e:?}"))?.body(&body);
        let response = client::send(&request, &self.options).map_err(|e| format!("{e:?}"))?;
        for (name, value) in &response.headers {
            if name.eq_ignore_ascii_case("set-cookie") {
                self.keep(value);
            }
        }
        Ok(Reply {
            status: response.status,
            content_type: response.header("content-type").map(str::to_string),
            body: response.body,
        })
    }
}
