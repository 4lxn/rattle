//! A blocking SMTP client (RFC 5321). Plain TCP, no TLS: the password
//! goes in clear text, so AUTH PLAIN is only allowed on loopback or with
//! an explicit opt-in. See the crate README for the security note.
//!
//! Owns: `Client`, `Options`, `Error`. Never absorbs: building the
//! message (`message`), the encodings (`encoding`).
//!
//! The conversation: `EHLO`, optional `AUTH PLAIN`, `MAIL FROM`,
//! `RCPT TO` for each recipient, `DATA` with dot-stuffing, `QUIT`.
//! Multiline replies are read until the line with a space after the
//! code. Every read and write stops at a deadline.
//!
//! The properties kept, tested in `tests.rs`:
//! - An address with CR, LF, spaces or angle brackets is refused
//!   (command injection);
//! - A server error is returned with its code and text;
//! - Dot-stuffing: a line starting with `.` in the data is doubled;
//! - AUTH PLAIN is refused unless the peer is loopback or the caller
//!   set `allow_cleartext_auth`;
//! - Multiline replies are read correctly.

use crate::encoding::base64;
use std::io::{self, Read, Write};
use std::net::{IpAddr, SocketAddr, TcpStream, ToSocketAddrs};
use std::time::{Duration, Instant};

/// The options for connecting and sending.
#[derive(Clone, Debug)]
pub struct Options {
    /// The deadline for the conversation once the host is resolved:
    /// connect, EHLO, send, QUIT. When it passes, the operation fails
    /// with `Error::Timeout`. Name resolution (`to_socket_addrs`) is a
    /// blocking std call and is not bounded by the deadline.
    pub timeout: Duration,
    /// Credentials for `AUTH PLAIN`: `(username, password)`. The password
    /// goes in clear text (base64 does not encrypt); see the security
    /// note in the crate README.
    pub auth: Option<(String, String)>,
    /// Allows `AUTH PLAIN` to a non-loopback peer. There is no TLS, so
    /// the password crosses the network in clear text. Only set this
    /// when you trust the network.
    pub allow_cleartext_auth: bool,
}

impl Default for Options {
    fn default() -> Options {
        Options { timeout: Duration::from_secs(30), auth: None, allow_cleartext_auth: false }
    }
}

/// Why an SMTP operation failed.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Error {
    /// The host did not resolve or nothing accepted the connection.
    Connect(io::ErrorKind),
    /// The deadline passed.
    Timeout,
    /// The connection failed after it was made.
    Io(io::ErrorKind),
    /// The server sent something that is not an SMTP reply.
    Protocol(&'static str),
    /// The server refused a command. The code and the text are the
    /// server's own.
    Server(u16, String),
    /// Our own check refused the call before anything was sent.
    BadRequest(&'static str),
    /// AUTH PLAIN was asked for but is not allowed: the peer is not
    /// loopback and `allow_cleartext_auth` is not set.
    AuthNotAllowed,
}

impl Error {
    /// The server's code, when this is a server refusal.
    pub fn code(&self) -> Option<u16> {
        match self {
            Error::Server(code, _) => Some(*code),
            _ => None,
        }
    }
}

impl std::fmt::Display for Error {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            Error::Connect(k) => write!(f, "cannot connect: {k}"),
            Error::Timeout => f.write_str("timed out"),
            Error::Io(k) => write!(f, "connection failed: {k}"),
            Error::Protocol(w) => write!(f, "protocol error: {w}"),
            Error::Server(code, text) => write!(f, "server said {code}: {text}"),
            Error::BadRequest(w) => write!(f, "bad request: {w}"),
            Error::AuthNotAllowed => f.write_str(
                "AUTH PLAIN is not allowed: the peer is not loopback and allow_cleartext_auth is not set; \
                 there is no TLS, so the password would go in clear text",
            ),
        }
    }
}

impl std::error::Error for Error {}

/// A blocking SMTP connection.
pub struct Client {
    stream: TcpStream,
    peer: SocketAddr,
    options: Options,
    deadline: Instant,
}

impl Client {
    /// Connects to `host`:`port` and says `EHLO`. The conversation after
    /// name resolution must finish within `options.timeout` (name
    /// resolution itself is a blocking std call, not bounded by it).
    pub fn connect(host: &str, port: u16, options: Options) -> Result<Client, Error> {
        let deadline = Instant::now().checked_add(options.timeout).ok_or(Error::BadRequest("the timeout is too long"))?;
        let addrs: Vec<SocketAddr> = (host, port).to_socket_addrs().map_err(|e| Error::Connect(e.kind()))?.collect();
        let mut last_error = None;
        for addr in addrs {
            let left = deadline.saturating_duration_since(Instant::now());
            if left.is_zero() {
                return Err(Error::Timeout);
            }
            match TcpStream::connect_timeout(&addr, left) {
                Ok(stream) => {
                    let mut client = Client { stream, peer: addr, options, deadline };
                    client.read_reply()?; // the 220 greeting
                    client.ehlo()?;
                    let auth = client.options.auth.clone();
                    if let Some((user, password)) = auth {
                        client.auth_plain(&user, &password)?;
                    }
                    return Ok(client);
                }
                Err(e) => last_error = Some(e),
            }
        }
        Err(Error::Connect(last_error.map_or(io::ErrorKind::NotFound, |e| e.kind())))
    }

    /// Sends one message: `MAIL FROM`, `RCPT TO` for each recipient,
    /// `DATA` with the message bytes (dot-stuffed).
    pub fn send(&mut self, from: &str, to: &[String], message: &[u8]) -> Result<(), Error> {
        check_address("MAIL FROM", from)?;
        for recipient in to {
            check_address("RCPT TO", recipient)?;
        }
        if to.is_empty() {
            return Err(Error::BadRequest("there is no recipient"));
        }
        self.command(&format!("MAIL FROM:<{from}>"))?;
        for recipient in to {
            self.command(&format!("RCPT TO:<{recipient}>"))?;
        }
        self.command("DATA")?;
        // Dot-stuffing: a line starting with `.` is doubled (RFC 5321
        // section 4.5.2). The data is terminated by `<CRLF>.<CRLF>`
        // (RFC 5321 section 4.1.1.4): the message is first made to end
        // with CRLF, then `.\r\n` is sent, so a message that already
        // ends with CRLF does not gain a blank line.
        let stuffed = dot_stuff(message);
        self.write_all(&stuffed)?;
        if stuffed.ends_with(b"\r\n") {
            self.write_all(b".\r\n")?;
        } else {
            self.write_all(b"\r\n.\r\n")?;
        }
        self.read_reply()?;
        Ok(())
    }

    /// Says `QUIT` and closes the connection.
    pub fn quit(mut self) -> Result<(), Error> {
        let result = self.command("QUIT");
        let _ = self.stream.shutdown(std::net::Shutdown::Both);
        result
    }

    /// `EHLO` with this crate's name as the domain.
    fn ehlo(&mut self) -> Result<(), Error> {
        self.command("EHLO openrattle.mail")
    }

    /// `AUTH PLAIN`: the peer must be loopback, or the caller must have
    /// set `allow_cleartext_auth`. There is no TLS.
    fn auth_plain(&mut self, username: &str, password: &str) -> Result<(), Error> {
        if !cleartext_auth_allowed(self.peer.ip(), self.options.allow_cleartext_auth) {
            return Err(Error::AuthNotAllowed);
        }
        // AUTH PLAIN: base64 of \0username\0password.
        let token = base64(format!("\0{username}\0{password}").as_bytes());
        self.command(&format!("AUTH PLAIN {token}"))
    }

    /// Sends one command line and reads its reply. A reply with a code
    /// of 400 or more is an `Error::Server`.
    fn command(&mut self, line: &str) -> Result<(), Error> {
        self.write_all(line.as_bytes())?;
        self.write_all(b"\r\n")?;
        self.read_reply()
    }

    /// Reads a reply, which may span several lines: each line is a
    /// three-digit code, a separator (space for the last line, dash for
    /// continuation) and text. The last line's code of 400 or more is
    /// an `Error::Server` with its code and text.
    fn read_reply(&mut self) -> Result<(), Error> {
        let (code, text) = loop {
            let line = self.read_line()?;
            let bytes = line.as_bytes();
            if bytes.len() < 4 || !bytes[..3].iter().all(|b| b.is_ascii_digit()) {
                return Err(Error::Protocol("a reply line without a three-digit code"));
            }
            let separator = bytes[3];
            if separator != b' ' && separator != b'-' {
                return Err(Error::Protocol("a reply line with a bad separator"));
            }
            // The three code bytes are ASCII digits and the separator is
            // ASCII, so both slices below fall on char boundaries.
            let code: u16 = line[..3].parse().map_err(|_| Error::Protocol("a reply code that is not a number"))?;
            let text = line[4..].to_string();
            if separator == b' ' {
                break (code, text);
            }
        };
        if code >= 400 {
            return Err(Error::Server(code, text));
        }
        Ok(())
    }

    /// Reads one line, ending at CRLF, up to the deadline.
    fn read_line(&mut self) -> Result<String, Error> {
        let mut line = Vec::new();
        let mut byte = [0u8; 1];
        loop {
            self.set_read_timeout()?;
            match self.stream.read(&mut byte) {
                Ok(0) => return Err(Error::Io(io::ErrorKind::UnexpectedEof)),
                Ok(_) => {
                    if byte[0] == b'\n' {
                        if line.last() == Some(&b'\r') {
                            line.pop();
                        }
                        return String::from_utf8(line).map_err(|_| Error::Protocol("a reply that is not UTF-8"));
                    }
                    line.push(byte[0]);
                    if line.len() > 512 {
                        return Err(Error::Protocol("a reply line longer than 512 bytes"));
                    }
                }
                Err(e) if e.kind() == io::ErrorKind::Interrupted => {}
                Err(e) => return Err(failure(e)),
            }
        }
    }

    /// Writes all of `bytes`, stopping at the deadline.
    fn write_all(&mut self, mut bytes: &[u8]) -> Result<(), Error> {
        while !bytes.is_empty() {
            self.set_write_timeout()?;
            match self.stream.write(&bytes[..bytes.len().min(64 * 1024)]) {
                Ok(0) => return Err(Error::Io(io::ErrorKind::WriteZero)),
                Ok(n) => bytes = &bytes[n..],
                Err(e) if e.kind() == io::ErrorKind::Interrupted => {}
                Err(e) => return Err(failure(e)),
            }
        }
        Ok(())
    }

    fn set_read_timeout(&self) -> Result<(), Error> {
        let left = self.deadline.saturating_duration_since(Instant::now());
        if left.is_zero() {
            return Err(Error::Timeout);
        }
        self.stream.set_read_timeout(Some(left)).map_err(failure)
    }

    fn set_write_timeout(&self) -> Result<(), Error> {
        let left = self.deadline.saturating_duration_since(Instant::now());
        if left.is_zero() {
            return Err(Error::Timeout);
        }
        self.stream.set_write_timeout(Some(left)).map_err(failure)
    }
}

/// Whether `AUTH PLAIN` may be sent to `peer`: the peer must be loopback,
/// or the caller must have set `allow_cleartext_auth` explicitly. There
/// is no TLS, so otherwise the password would cross the network in clear
/// text (base64 does not encrypt).
pub(crate) fn cleartext_auth_allowed(peer: IpAddr, allow_cleartext: bool) -> bool {
    let loopback = match peer {
        IpAddr::V4(a) => a.is_loopback(),
        IpAddr::V6(a) => a.is_loopback(),
    };
    loopback || allow_cleartext
}

/// Refuses an address with CR, LF, spaces or angle brackets: they could
/// inject a new SMTP command.
fn check_address(command: &'static str, address: &str) -> Result<(), Error> {
    if address.is_empty() {
        return Err(Error::BadRequest("an address is empty"));
    }
    for c in address.chars() {
        if matches!(c, '\r' | '\n' | ' ' | '<' | '>' | '\0') {
            return Err(Error::BadRequest(match command {
                "MAIL FROM" => "the sender address contains a character that could inject a command",
                _ => "a recipient address contains a character that could inject a command",
            }));
        }
    }
    Ok(())
}

/// Doubles every line that starts with `.` (RFC 5321 section 4.5.2), so
/// the server does not mistake it for the end of the data. A line starts
/// at the beginning of the message or after a CRLF; a lone LF does not
/// end a line, so a dot after one is left alone.
fn dot_stuff(message: &[u8]) -> Vec<u8> {
    let mut out = Vec::with_capacity(message.len() + 16);
    for (i, &b) in message.iter().enumerate() {
        let at_line_start = i == 0 || (i >= 2 && message[i - 1] == b'\n' && message[i - 2] == b'\r');
        if at_line_start && b == b'.' {
            out.push(b'.');
        }
        out.push(b);
    }
    out
}

fn failure(e: io::Error) -> Error {
    match e.kind() {
        io::ErrorKind::TimedOut | io::ErrorKind::WouldBlock => Error::Timeout,
        kind => Error::Io(kind),
    }
}
