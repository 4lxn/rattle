//! Reading a request head: the request line and the headers, up to the
//! blank line.
//!
//! Owns: `parse`, `Request` and the limits on a head.
//! Never absorbs: reading the socket or the body, which is `server`.
//! The properties it keeps, tested in `tests.rs`: a head is accepted only
//! when it is complete and well formed; a head longer than `MAX_HEAD` or
//! with more than `MAX_HEADERS` headers is refused, never cut; a request
//! whose body length is ambiguous (two different `Content-Length`s, a
//! `Content-Length` beside a `Transfer-Encoding`, `Transfer-Encoding` in
//! HTTP/1.0, `chunked` twice or not last) is refused, and a coding other
//! than `chunked` is not supported, so a proxy in front of us and we can
//! never disagree about where the body ends (RFC 9112 section 6.3).

/// The longest head we read, blank line included.
pub const MAX_HEAD: usize = 16 * 1024;
/// The most headers one request may carry.
pub const MAX_HEADERS: usize = 100;

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Request {
    pub method: String,
    /// The path, without the query: always starts with `/`.
    pub path: String,
    /// What came after `?`, if anything.
    pub query: Option<String>,
    /// `(1, 0)` or `(1, 1)`.
    pub version: (u8, u8),
    /// Names as sent; look them up with `header`, which ignores case.
    pub headers: Vec<(String, String)>,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Refused {
    /// Not a request this crate can read; answer 400.
    Malformed,
    /// The head is longer than `MAX_HEAD` or has too many headers; answer 431.
    TooLarge,
    /// An HTTP version other than 1.0 or 1.1; answer 505.
    Version,
    /// A transfer coding other than `chunked`; answer 501 (RFC 9112 section 6.1).
    Unsupported,
}

/// Where a request's body ends.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Framing {
    /// This many bytes follow the head (0 with no `Content-Length`).
    Length(usize),
    /// The body is chunked: read it with `chunked::Decoder`.
    Chunked,
}

#[derive(Debug, PartialEq, Eq)]
pub enum Parsed {
    /// The head, and how many bytes of the input it took.
    Done(Request, usize),
    /// No blank line yet: read more and call again.
    Incomplete,
}

/// Reads the head at the start of `input`.
pub fn parse(input: &[u8]) -> Result<Parsed, Refused> {
    let end = match find_blank_line(input) {
        Some(end) => end,
        None if input.len() >= MAX_HEAD => return Err(Refused::TooLarge),
        None => return Ok(Parsed::Incomplete),
    };
    if end > MAX_HEAD {
        return Err(Refused::TooLarge);
    }
    let head = std::str::from_utf8(&input[..end - 4]).map_err(|_| Refused::Malformed)?;
    let mut lines = head.split("\r\n");
    let (method, target, version) = request_line(lines.next().unwrap_or(""))?;
    let mut headers = Vec::new();
    for line in lines {
        if headers.len() == MAX_HEADERS {
            return Err(Refused::TooLarge);
        }
        headers.push(header_line(line)?);
    }
    let (path, query) = match target.split_once('?') {
        Some((path, query)) => (path.to_string(), Some(query.to_string())),
        None => (target.to_string(), None),
    };
    let request = Request { method: method.to_string(), path, query, version, headers };
    request.framing()?;
    Ok(Parsed::Done(request, end))
}

impl Request {
    /// The first header named `name`, ignoring case.
    pub fn header(&self, name: &str) -> Option<&str> {
        self.headers.iter().find(|(n, _)| n.eq_ignore_ascii_case(name)).map(|(_, v)| v.as_str())
    }

    /// Whether the connection ends after this request: it is HTTP/1.0 (we
    /// never keep those) or some `Connection` field lists `close`, in any
    /// case, among others (RFC 9110 section 7.6.1).
    pub fn wants_close(&self) -> bool {
        self.version == (1, 0)
            || self.headers.iter().any(|(name, value)| {
                name.eq_ignore_ascii_case("connection")
                    && value.split(',').any(|item| item.trim_matches(|c| c == ' ' || c == '\t').eq_ignore_ascii_case("close"))
            })
    }

    /// How the body ends (RFC 9112 section 6.3). `Transfer-Encoding` is
    /// taken only as one `chunked` in one field line, in HTTP/1.1, with no
    /// `Content-Length`; each way to smuggle a second reading is refused.
    pub fn framing(&self) -> Result<Framing, Refused> {
        let mut codings = Vec::new();
        for (name, value) in &self.headers {
            if name.eq_ignore_ascii_case("transfer-encoding") {
                codings.extend(value.split(',').map(|c| c.trim_matches(|c| c == ' ' || c == '\t')));
            }
        }
        if codings.is_empty() {
            return self.content_length().map(Framing::Length);
        }
        // Not allowed in HTTP/1.0, and a length beside it is a request that a
        // proxy may read the other way (section 6.1).
        if self.version == (1, 0) || self.header("content-length").is_some() {
            return Err(Refused::Malformed);
        }
        let chunked = |c: &str| c.eq_ignore_ascii_case("chunked");
        // An empty item, or `chunked` not last (so also `chunked` twice; section 6.3).
        if codings.iter().any(|c| c.is_empty())
            || codings.iter().position(|c| chunked(c)).is_some_and(|i| i + 1 != codings.len())
        {
            return Err(Refused::Malformed);
        }
        match codings.as_slice() {
            [only] if chunked(only) => Ok(Framing::Chunked),
            _ => Err(Refused::Unsupported),
        }
    }

    /// How many body bytes `Content-Length` promises: 0 with none.
    fn content_length(&self) -> Result<usize, Refused> {
        let mut length = None;
        for (name, value) in &self.headers {
            if !name.eq_ignore_ascii_case("content-length") {
                continue;
            }
            if value.is_empty() || !value.bytes().all(|b| b.is_ascii_digit()) {
                return Err(Refused::Malformed);
            }
            let n: usize = value.parse().map_err(|_| Refused::Malformed)?;
            if length.is_some_and(|l| l != n) {
                return Err(Refused::Malformed);
            }
            length = Some(n);
        }
        Ok(length.unwrap_or(0))
    }
}

fn find_blank_line(input: &[u8]) -> Option<usize> {
    input.windows(4).position(|w| w == b"\r\n\r\n").map(|i| i + 4)
}

/// RFC 9110 `token` characters, used by methods and header names.
fn is_token(s: &str) -> bool {
    !s.is_empty()
        && s.bytes().all(|b| b.is_ascii_alphanumeric() || b"!#$%&'*+-.^_`|~".contains(&b))
}

fn request_line(line: &str) -> Result<(&str, &str, (u8, u8)), Refused> {
    let mut parts = line.split(' ');
    let (Some(method), Some(target), Some(version), None) =
        (parts.next(), parts.next(), parts.next(), parts.next())
    else {
        return Err(Refused::Malformed);
    };
    // The target is visible ASCII (RFC 3986), as the grammar has it: no byte from 0x7f up.
    if !is_token(method) || !target.starts_with('/') || target.bytes().any(|b| b <= b' ' || b >= 0x7f) {
        return Err(Refused::Malformed);
    }
    let version = match version {
        "HTTP/1.1" => (1, 1),
        "HTTP/1.0" => (1, 0),
        v if v.starts_with("HTTP/") => return Err(Refused::Version),
        _ => return Err(Refused::Malformed),
    };
    Ok((method, target, version))
}

fn header_line(line: &str) -> Result<(String, String), Refused> {
    // A name with no colon, or a line folded onto the last one (it starts
    // with a space), is refused: RFC 9112 section 5.2.
    let (name, value) = line.split_once(':').ok_or(Refused::Malformed)?;
    if !is_token(name) {
        return Err(Refused::Malformed);
    }
    let value = value.trim_matches(|c| c == ' ' || c == '\t');
    if value.bytes().any(|b| (b < b' ' && b != b'\t') || b == 0x7f) {
        return Err(Refused::Malformed);
    }
    Ok((name.to_string(), value.to_string()))
}
