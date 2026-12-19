//! Writing a response: status line, headers and body, as bytes.
//!
//! Owns: `Response` and `to_bytes`.
//! Never absorbs: writing to the socket, which is `server`.
//! The properties it keeps, tested in `tests.rs`: a header name or value
//! that could end the line (CR, LF) is refused when it is added, so no
//! caller can split one response into two; `Content-Length` is always the
//! body's real length and is never taken from the caller; a `HEAD` answer,
//! 204 and 304 have no body, and 204 and 304 no `Content-Length`.

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Response {
    pub status: u16,
    headers: Vec<(String, String)>,
    pub body: Vec<u8>,
}

/// The header could end its line or names `Content-Length`, which this
/// crate writes itself.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct BadHeader(pub String);

impl Response {
    pub fn new(status: u16) -> Response {
        Response { status, headers: Vec::new(), body: Vec::new() }
    }

    /// A `text/plain; charset=utf-8` response.
    pub fn text(status: u16, body: &str) -> Response {
        let mut response = Response::new(status);
        response.headers.push(("Content-Type".into(), "text/plain; charset=utf-8".into()));
        response.body = body.as_bytes().to_vec();
        response
    }

    /// Adds a header, refusing one that would break the response.
    pub fn header(mut self, name: &str, value: &str) -> Result<Response, BadHeader> {
        let ends_line = |s: &str| s.bytes().any(|b| b == b'\r' || b == b'\n' || b == 0);
        let token = !name.is_empty()
            && name.bytes().all(|b| b.is_ascii_alphanumeric() || b"!#$%&'*+-.^_`|~".contains(&b));
        if !token || ends_line(value) || name.eq_ignore_ascii_case("content-length") {
            return Err(BadHeader(name.to_string()));
        }
        self.headers.push((name.to_string(), value.to_string()));
        Ok(self)
    }

    pub fn headers(&self) -> &[(String, String)] {
        &self.headers
    }

    pub fn to_bytes(&self) -> Vec<u8> {
        self.write(false)
    }

    /// The answer to `HEAD`: the head `to_bytes` would send, no body.
    pub fn to_head_bytes(&self) -> Vec<u8> {
        self.write(true)
    }

    fn write(&self, head_only: bool) -> Vec<u8> {
        // 1xx, 204 and 304 never have a body, nor a `Content-Length` (RFC 9110
        // sections 6.4.1, 8.6), so whatever body was set is not sent.
        let bodyless = matches!(self.status, 100..=199 | 204 | 304);
        let mut out = format!("HTTP/1.1 {} {}\r\n", self.status, reason(self.status));
        for (name, value) in &self.headers {
            out.push_str(&format!("{name}: {value}\r\n"));
        }
        if !bodyless {
            out.push_str(&format!("Content-Length: {}\r\n", self.body.len()));
        }
        out.push_str("\r\n");
        let mut bytes = out.into_bytes();
        if !bodyless && !head_only {
            bytes.extend_from_slice(&self.body);
        }
        bytes
    }
}

/// The reason phrase for the codes this stack sends; others get none.
pub fn reason(status: u16) -> &'static str {
    match status {
        200 => "OK",
        201 => "Created",
        204 => "No Content",
        301 => "Moved Permanently",
        304 => "Not Modified",
        400 => "Bad Request",
        404 => "Not Found",
        405 => "Method Not Allowed",
        413 => "Content Too Large",
        431 => "Request Header Fields Too Large",
        500 => "Internal Server Error",
        501 => "Not Implemented",
        503 => "Service Unavailable",
        505 => "HTTP Version Not Supported",
        _ => "",
    }
}
