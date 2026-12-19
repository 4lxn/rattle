//! Reading an answer: the head, where its body ends, and chunked coding.
//!
//! Owns: `parse_head`, `framing` and `Chunked`, over bytes already read.
//! Never absorbs: reading the socket or the clock, which is `lib.rs`.
//! The properties it keeps, tested in `tests.rs`: a head is accepted only
//! when it is complete and well formed, and one over `max_head` bytes or
//! `max_headers` fields is refused, never cut; the body length follows
//! RFC 9112 section 6.3: none for HEAD, 204 and 304, `Content-Length` when
//! it is a single number, chunked when that is the only transfer coding,
//! else the connection's end; a `Content-Length` beside `Transfer-Encoding`,
//! two different ones, a bad one or any other transfer coding is refused, so
//! nobody in front of us and we can disagree about where the body ends;
//! chunk sizes are checked for overflow, extensions are ignored, trailers
//! are read and dropped, and body, framing lines and trailers have limits.

use crate::{Error, Options};

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Head {
    pub status: u16,
    /// Names as sent; look them up with `header`, which ignores case.
    pub headers: Vec<(String, String)>,
}

impl Head {
    /// The first field named `name`, ignoring case.
    pub fn header(&self, name: &str) -> Option<&str> {
        self.headers.iter().find(|(n, _)| n.eq_ignore_ascii_case(name)).map(|(_, v)| v.as_str())
    }
}

#[derive(Debug, PartialEq, Eq)]
pub enum Parsed {
    /// The head, and how many bytes of the input it took.
    Done(Head, usize),
    /// No blank line yet: read more and call again.
    Incomplete,
}

/// Reads the head at the start of `input`.
pub fn parse_head(input: &[u8], options: &Options) -> Result<Parsed, Error> {
    let too_large = Error::TooLarge("the head");
    let end = match input.windows(4).position(|w| w == b"\r\n\r\n") {
        Some(i) => i + 4,
        None if input.len() >= options.max_head => return Err(too_large),
        None => return Ok(Parsed::Incomplete),
    };
    if end > options.max_head {
        return Err(too_large);
    }
    let head = std::str::from_utf8(&input[..end - 4]).map_err(|_| Error::Malformed("the head is not UTF-8"))?;
    let mut lines = head.split("\r\n");
    let status = status_line(lines.next().unwrap_or(""))?;
    let mut headers = Vec::new();
    for line in lines {
        if headers.len() == options.max_headers {
            return Err(Error::TooLarge("the fields"));
        }
        headers.push(field_line(line)?);
    }
    Ok(Parsed::Done(Head { status, headers }, end))
}

fn plain(s: &str) -> bool {
    s.bytes().all(|b| (b >= b' ' || b == b'\t') && b != 0x7f)
}

fn status_line(line: &str) -> Result<u16, Error> {
    let bad = Error::Malformed("the status line");
    let rest = line.strip_prefix("HTTP/1.1 ").or_else(|| line.strip_prefix("HTTP/1.0 ")).ok_or(bad)?;
    let (code, reason) = rest.split_at_checked(3).ok_or(bad)?;
    // A reason phrase may be empty, and some servers leave out the space too.
    if !code.bytes().all(|b| b.is_ascii_digit()) || !(reason.is_empty() || reason.starts_with(' ')) || !plain(reason) {
        return Err(bad);
    }
    let status: u16 = code.parse().map_err(|_| bad)?;
    if status < 100 { Err(bad) } else { Ok(status) }
}

fn field_line(line: &str) -> Result<(String, String), Error> {
    // A name with no colon, or a line folded onto the last one (it starts
    // with a space), is refused: RFC 9112 section 5.2.
    let bad = Error::Malformed("a field line");
    let (name, value) = line.split_once(':').ok_or(bad)?;
    let token = !name.is_empty()
        && name.bytes().all(|b| b.is_ascii_alphanumeric() || b"!#$%&'*+-.^_`|~".contains(&b));
    let value = value.trim_matches(|c| c == ' ' || c == '\t');
    if !token || !plain(value) {
        return Err(bad);
    }
    Ok((name.to_string(), value.to_string()))
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Framing {
    /// No body at all.
    None,
    Length(usize),
    Chunked,
    /// The body is whatever arrives before the server closes.
    UntilClose,
}

/// Where the body of the answer to a `method` request ends.
pub fn framing(method: &str, head: &Head, options: &Options) -> Result<Framing, Error> {
    if method == "HEAD" || head.status == 204 || head.status == 304 {
        return Ok(Framing::None);
    }
    let named = |name: &'static str| head.headers.iter().filter(move |(n, _)| n.eq_ignore_ascii_case(name));
    let mut codings = named("transfer-encoding");
    let mut lengths = named("content-length");
    if let Some((_, coding)) = codings.next() {
        if lengths.next().is_some() {
            return Err(Error::Malformed("Content-Length beside Transfer-Encoding"));
        }
        if codings.next().is_some() || !coding.eq_ignore_ascii_case("chunked") {
            return Err(Error::Malformed("a transfer coding other than a single chunked"));
        }
        return Ok(Framing::Chunked);
    }
    let mut length = None;
    for (_, value) in lengths {
        if value.is_empty() || !value.bytes().all(|b| b.is_ascii_digit()) {
            return Err(Error::Malformed("Content-Length is not a number"));
        }
        let n: usize = value.parse().map_err(|_| Error::TooLarge("the body"))?;
        if length.is_some_and(|l| l != n) {
            return Err(Error::Malformed("two different Content-Lengths"));
        }
        length = Some(n);
    }
    match length {
        Some(n) if n > options.max_body => Err(Error::TooLarge("the body")),
        Some(n) => Ok(Framing::Length(n)),
        None => Ok(Framing::UntilClose),
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum State {
    Size,
    Extension,
    SizeLf,
    Data(usize),
    DataCr,
    DataLf,
    Trailer,
    TrailerLine,
    TrailerLf,
    EndLf,
    Done,
}

/// A chunked body being decoded, a few bytes or many at a time.
pub struct Chunked {
    state: State,
    size: usize,
    /// Bytes of the size line, or of the whole trailer section.
    line: usize,
    trailers: usize,
    limits: Options,
    pub body: Vec<u8>,
}

impl Chunked {
    pub fn new(limits: &Options) -> Chunked {
        Chunked { state: State::Size, size: 0, line: 0, trailers: 0, limits: *limits, body: Vec::new() }
    }

    pub fn is_done(&self) -> bool {
        self.state == State::Done
    }

    /// Takes the next bytes. Bytes after the end are left unread.
    pub fn feed(&mut self, input: &[u8]) -> Result<(), Error> {
        let mut i = 0;
        while i < input.len() && !self.is_done() {
            if let State::Data(left) = self.state {
                let n = left.min(input.len() - i);
                self.body.extend_from_slice(&input[i..i + n]);
                i += n;
                self.state = if n == left { State::DataCr } else { State::Data(left - n) };
            } else {
                self.step(input[i])?;
                i += 1;
            }
        }
        Ok(())
    }

    fn step(&mut self, b: u8) -> Result<(), Error> {
        let bad = Error::Malformed("the chunked coding");
        self.line += 1;
        if self.line > self.limits.max_head {
            return Err(Error::TooLarge("a chunk size line or the trailers"));
        }
        self.state = match (self.state, b) {
            (State::Size, _) if b.is_ascii_hexdigit() => {
                let digit = (b as char).to_digit(16).unwrap_or(0) as usize;
                self.size = self.size.checked_mul(16).and_then(|s| s.checked_add(digit)).ok_or(Error::TooLarge("a chunk"))?;
                if self.size > self.limits.max_body - self.body.len() {
                    return Err(Error::TooLarge("the body"));
                }
                State::Size
            }
            // `line > 1`: at least one digit came first. BWS before `;` is allowed.
            (State::Size, b';' | b' ' | b'\t') if self.line > 1 => State::Extension,
            (State::Size, b'\r') if self.line > 1 => State::SizeLf,
            (State::Extension, b'\r') => State::SizeLf,
            (State::Extension, b'\n') => return Err(bad),
            (State::Extension, _) => State::Extension,
            (State::SizeLf, b'\n') if self.size > 0 => State::Data(std::mem::take(&mut self.size)),
            (State::SizeLf, b'\n') => {
                self.line = 0;
                State::Trailer
            }
            (State::DataCr, b'\r') => State::DataLf,
            (State::DataLf, b'\n') => {
                self.line = 0;
                State::Size
            }
            (State::Trailer, b'\r') => State::EndLf,
            (State::Trailer, b'\n') => return Err(bad),
            (State::Trailer, _) => {
                self.trailers += 1;
                if self.trailers > self.limits.max_headers {
                    return Err(Error::TooLarge("the trailers"));
                }
                State::TrailerLine
            }
            (State::TrailerLine, b'\r') => State::TrailerLf,
            (State::TrailerLine, b'\n') => return Err(bad),
            (State::TrailerLine, _) => State::TrailerLine,
            (State::TrailerLf, b'\n') => State::Trailer,
            (State::EndLf, b'\n') => State::Done,
            _ => return Err(bad),
        };
        Ok(())
    }
}
