//! How a call reaches the server.
//!
//! Owns: the `Transport` trait and `HttpTransport`, which sends a call with
//! the `client` crate.
//! Never absorbs: encoding (`format.rs`) and the protocol (`lib.rs`).
//! A browser build gives its own `Transport` over `fetch`; a test can give
//! one that calls `Route::answer` with no socket at all.

use client::request::Request;
use client::Options;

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
}

impl HttpTransport {
    pub fn new(base: &str) -> HttpTransport {
        HttpTransport { base: base.trim_end_matches('/').to_string(), options: Options::default() }
    }
}

impl Transport for HttpTransport {
    fn post(&self, path: &str, content_type: &str, body: Vec<u8>) -> Result<Reply, String> {
        let request = Request::new("POST", &format!("{}{path}", self.base))
            .and_then(|r| r.header("content-type", content_type))
            .map_err(|e| format!("{e:?}"))?
            .body(&body);
        let response = client::send(&request, &self.options).map_err(|e| format!("{e:?}"))?;
        Ok(Reply {
            status: response.status,
            content_type: response.header("content-type").map(str::to_string),
            body: response.body,
        })
    }
}
