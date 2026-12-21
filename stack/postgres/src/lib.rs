//! `postgres`: a blocking PostgreSQL client for the Rattle back end. See
//! issue #282.
//!
//! Owns: `Connection`, which connects, signs in with SCRAM-SHA-256, runs
//! statements through the extended query protocol with parameters in text
//! format, copies data in and out in text format (`copy_from_stdin` and
//! `copy_to_stdout`), and ends the session with `Terminate`. Protocol 3.0 over plain
//! TCP, or TLS 1.3 when `Config::tls` gives the roots to trust (`SSLRequest`, or
//! `sslnegotiation=direct`): the certificate is always checked, against the
//! roots and the host name, and a server that does not do TLS is an error,
//! never a fall back to plain text. Without `Config::tls` the connection is
//! plain: use that on a private network only. Clear-text and MD5 password
//! requests are refused.
//!
//! Everything it decides is in the pure modules: `message` decodes what the
//! server sends, `frontend` writes what we send, `scram` and `login` sign
//! in, `exchange` reads one answer, `copy` runs the COPY operations, `row`
//! and `param` are the values, and `value` is the text form of the rest
//! (`f64`, `bytea`, `date`, `timestamptz`, arrays). What stays here is
//! trusted I/O: the socket, the deadlines and the system's random bytes (Unix
//! only for now). `upgrade` decides what the answer to `SSLRequest` allows.
//!
//! The properties it keeps, tested in `tests.rs`, `tests/copy_tests.rs` and
//! `value_tests.rs`:
//! the same answer whether bytes arrive whole or one at a time; every length
//! checked before it allocates; no panic on what a server sends; SQL and
//! values travel apart; the server must prove it knows the password; after a
//! server error the connection is read up to `ReadyForQuery` and is usable
//! again, and after any other failure (a broken read, a timeout, a protocol
//! error) it is marked unusable and every later call says `Error::Unusable`; a
//! transaction guard that is dropped rolls back; the connect deadline also
//! covers looking up the host; COPY in text format runs in and out with its
//! limits, its middle errors read to `ReadyForQuery`, and a `CopyFail` abort
//! that leaves the connection usable.
//!
//! `Pool` (module `pool`, decisions in `reuse`) keeps connections to use again;
//! its doc lists what it keeps and the test of each.
//!
//! Like `ui`, these files are Rattle's Rust dialect (`.rs`), so rustc builds
//! them today; contracts come when a file is renamed to `.rt`.

pub mod base64;
pub mod copy;
pub mod error;
pub mod exchange;
pub mod frontend;
pub mod login;
pub mod message;
pub mod param;
pub mod pool;
pub mod reuse;
pub mod row;
pub mod scram;
pub mod upgrade;
pub mod value;

pub use copy::{CopyIn, CopyOut};
pub use error::{Error, ServerError};
pub use message::{Column, TxStatus};
pub use param::ToParam;
pub use pool::{Pool, PoolError, PooledConnection, Stats};
pub use reuse::PoolOptions;
pub use row::{Row, Rows};
pub use x509::trust::Roots;
pub use value::{Bytea, CivilTime, Date, DateDay, FromText, TimestampTz};

use exchange::{Exchange, Limits, Outcome};
use login::{Login, Step};
use message::{Backend, Decoder};
use std::io::{self, Read, Write};
use std::net::{Shutdown, SocketAddr, TcpStream, ToSocketAddrs};
use std::sync::mpsc::{channel, RecvTimeoutError};
use std::sync::Arc;
use std::time::{Duration, Instant};
use tls::client::{ClientConfig, ServerName};
use tls::stream::TlsStream;
use x509::trust::RootVerifier;

/// The protocol name that PostgreSQL 17 sends and expects in ALPN.
const ALPN: &[u8] = b"postgresql";

/// Fills the buffer with random bytes. The caller can replace it, so a test
/// can fix the nonce of SCRAM.
pub type NonceSource = fn(&mut [u8]) -> io::Result<()>;

/// Random bytes from the operating system, through `crypto::random::fill`: `/dev/urandom` on Unix and
/// `ProcessPrng` on Windows. On any other system `fill` has no source and says `Unsupported`, so this fails with
/// that error and sign-in fails with it: "this system has no source of random bytes here". A test or a caller that has a
/// source of its own sets `Options::nonce`.
pub fn urandom(buf: &mut [u8]) -> io::Result<()> {
    crypto::random::fill(buf).map_err(io::Error::other)
}

/// Where and who. The password is kept out of `Debug`.
#[derive(Clone)]
pub struct Config {
    pub host: String,
    pub port: u16,
    pub user: String,
    pub password: Option<String>,
    /// Defaults to the user name on the server.
    pub database: Option<String>,
    /// TLS, or none (plain text). See `Tls`.
    pub tls: Option<Tls>,
}

/// What it takes to talk TLS to the server. This is libpq's `sslmode=verify-full`: the chain must lead to one of
/// `roots` and the certificate must be for `name`, or the connection is refused before the start-up message, a
/// password or a statement is sent. There is no default set of roots, and no setting that skips a check
/// (`sslmode=require` and `prefer` are not here on purpose: they encrypt, but they talk to anyone).
#[derive(Clone)]
pub struct Tls {
    /// The certificates that are trusted (`sslrootcert`). An empty set trusts nothing, so no server passes.
    pub roots: Arc<Roots>,
    /// The name the certificate has to be for, a host name or an IP address. `None`: `Config::host`.
    pub server_name: Option<String>,
    /// `sslnegotiation=direct` (PostgreSQL 17 and later): the TLS handshake starts at once, with ALPN `postgresql`,
    /// and no `SSLRequest` is sent. Otherwise `SSLRequest` is sent first, as before.
    pub direct: bool,
}

impl Tls {
    pub fn new(roots: Arc<Roots>) -> Tls {
        Tls { roots, server_name: None, direct: false }
    }
}

impl Config {
    pub fn new(host: &str, port: u16, user: &str) -> Config {
        Config { host: host.to_string(), port, user: user.to_string(), password: None, database: None, tls: None }
    }
    pub fn password(mut self, password: &str) -> Config {
        self.password = Some(password.to_string());
        self
    }
    pub fn database(mut self, database: &str) -> Config {
        self.database = Some(database.to_string());
        self
    }
    /// Asks for TLS with the roots to trust; the name checked is `host`.
    pub fn tls(mut self, roots: Arc<Roots>) -> Config {
        self.tls = Some(Tls::new(roots));
        self
    }
    /// Asks for TLS with `tls` as it is.
    pub fn with_tls(mut self, tls: Tls) -> Config {
        self.tls = Some(tls);
        self
    }
}

impl std::fmt::Debug for Config {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.debug_struct("Config")
            .field("host", &self.host)
            .field("port", &self.port)
            .field("user", &self.user)
            .field("password", &self.password.as_ref().map(|_| "..."))
            .field("database", &self.database)
            .field("tls", &self.tls)
            .finish()
    }
}

impl std::fmt::Debug for Tls {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.debug_struct("Tls")
            .field("roots", &self.roots.len())
            .field("server_name", &self.server_name)
            .field("direct", &self.direct)
            .finish()
    }
}

/// The limits and the clock.
#[derive(Clone, Copy, Debug)]
pub struct Options {
    /// For connecting and signing in together.
    pub connect_timeout: Duration,
    /// For one statement: writing it and reading its whole answer. One
    /// deadline, so a server that sends a byte now and then cannot hold the
    /// caller. When it passes the connection is unusable.
    pub timeout: Duration,
    /// The largest single message from the server.
    pub max_message: usize,
    /// The most rows in one answer.
    pub max_rows: usize,
    /// The most bytes of values in one answer.
    pub max_result_bytes: usize,
    /// The most PBKDF2 iterations we do for a server (PostgreSQL's default is 4096).
    pub max_iterations: u32,
    pub nonce: NonceSource,
}

impl Default for Options {
    fn default() -> Options {
        Options {
            connect_timeout: Duration::from_secs(10),
            timeout: Duration::from_secs(30),
            max_message: 16 * 1024 * 1024,
            max_rows: 1_000_000,
            max_result_bytes: 64 * 1024 * 1024,
            max_iterations: 600_000,
            nonce: urandom,
        }
    }
}

/// The settings of the TLS client: the roots to trust and the name to check, `host` unless `tls` says another.
/// The name is parsed here, so that one that cannot be in a certificate is refused before anything is connected.
fn secure_config(config: &Config, tls: &Tls) -> Result<Arc<ClientConfig>, Error> {
    let host = tls.server_name.as_deref().unwrap_or(&config.host);
    let name = ServerName::parse(host)
        .map_err(|_| Error::BadRequest("the host is not a name that a certificate can be for"))?;
    let mut client = ClientConfig::new(name, Box::new(RootVerifier::new(tls.roots.clone())));
    client.alpn = vec![ALPN.to_vec()];
    Ok(Arc::new(client))
}

fn failure(e: io::Error) -> Error {
    match e.kind() {
        io::ErrorKind::TimedOut | io::ErrorKind::WouldBlock => Error::Timeout,
        kind => Error::Io(kind),
    }
}

/// Runs `look`, a lookup of a host's addresses, and waits for it only until
/// `deadline`. The system's lookup cannot be given a time limit, so it runs
/// in a thread of its own; one that is too slow is left to finish alone.
fn resolve(deadline: Instant, look: impl FnOnce() -> io::Result<Vec<SocketAddr>> + Send + 'static) -> Result<Vec<SocketAddr>, Error> {
    let (done, answer) = channel();
    std::thread::Builder::new().spawn(move || drop(done.send(look()))).map_err(|e| Error::Connect(e.kind()))?;
    match answer.recv_timeout(deadline.saturating_duration_since(Instant::now())) {
        Ok(found) => found.map_err(|e| Error::Connect(e.kind())),
        Err(RecvTimeoutError::Timeout) => Err(Error::Timeout),
        Err(RecvTimeoutError::Disconnected) => Err(Error::Connect(io::ErrorKind::Other)),
    }
}

/// Gives a TLS stream the deadline of the call about to be made: every read and write of the socket under it is
/// then given a timeout of what is left.
fn arm(stream: &mut TlsStream<TcpStream>, deadline: Instant) {
    stream.set_deadline(Some(deadline));
}

/// The socket, bare or inside TLS.
enum Transport {
    Plain(TcpStream),
    Tls(Box<TlsStream<TcpStream>>),
}

/// The transport and the decoder: reads and writes that stop at a deadline.
struct Wire {
    transport: Transport,
    decoder: Decoder,
}

impl Wire {
    fn left(deadline: Instant) -> Result<Duration, Error> {
        let left = deadline.saturating_duration_since(Instant::now());
        if left.is_zero() { Err(Error::Timeout) } else { Ok(left) }
    }

    /// What an `io::Error` of the transport means: a failure of the secure channel (a refused certificate, an
    /// alert, a cut without `close_notify`) has its own error, the rest is the socket's.
    fn failed(&self, e: io::Error) -> Error {
        if let Transport::Tls(stream) = &self.transport
            && let Some(tls) = stream.error()
        {
            return Error::Tls(tls);
        }
        failure(e)
    }

    /// Writes all of `bytes`. The timeout of a socket counts for each single
    /// `write`, and a slow reader lets each one make a little progress, so
    /// `write_all` could run on far past the deadline. The timeout is set to
    /// what is left before every `write` instead. And each `write` is given
    /// at most `WRITE_SLICE` bytes: on macOS the timeout counts each wait for
    /// room in the buffer, not the whole call, so one large `write` to a slow
    /// reader would never time out. (A TLS stream does the same with the
    /// deadline it is given.)
    fn write(&mut self, mut bytes: &[u8], deadline: Instant) -> Result<(), Error> {
        const WRITE_SLICE: usize = 64 * 1024;
        while !bytes.is_empty() {
            let slice = &bytes[..bytes.len().min(WRITE_SLICE)];
            let result = match &mut self.transport {
                Transport::Plain(stream) => {
                    stream.set_write_timeout(Some(Self::left(deadline)?)).map_err(failure)?;
                    stream.write(slice)
                }
                Transport::Tls(stream) => {
                    arm(stream, deadline);
                    stream.write(slice)
                }
            };
            match result {
                Ok(0) => return Err(Error::Io(io::ErrorKind::WriteZero)),
                Ok(n) => bytes = &bytes[n..],
                Err(e) if e.kind() == io::ErrorKind::Interrupted => {} // by a signal: try again
                Err(e) => return Err(self.failed(e)),
            }
        }
        // What a TLS stream has taken but not given to the socket yet goes out now.
        let flushed = match &mut self.transport {
            Transport::Plain(_) => Ok(()),
            Transport::Tls(stream) => {
                arm(stream, deadline);
                stream.flush()
            }
        };
        flushed.map_err(|e| self.failed(e))
    }

    fn read_message(&mut self, deadline: Instant) -> Result<Backend, Error> {
        let mut chunk = [0u8; 32 * 1024];
        loop {
            if let Some(message) = self.decoder.next_message()? {
                return Ok(message);
            }
            let result = match &mut self.transport {
                Transport::Plain(stream) => {
                    stream.set_read_timeout(Some(Self::left(deadline)?)).map_err(failure)?;
                    stream.read(&mut chunk)
                }
                Transport::Tls(stream) => {
                    arm(stream, deadline);
                    stream.read(&mut chunk)
                }
            };
            match result {
                Ok(0) => return Err(Error::Io(io::ErrorKind::UnexpectedEof)),
                Ok(n) => self.decoder.feed(&chunk[..n]),
                Err(e) if e.kind() == io::ErrorKind::Interrupted => {} // by a signal: try again
                Err(e) => return Err(self.failed(e)),
            }
        }
    }

    /// Puts the socket under the transport in or out of nonblocking mode, for a read of what the server has
    /// already sent (COPY looks at that between two writes).
    fn set_nonblocking(&self, on: bool) -> io::Result<()> {
        match &self.transport {
            Transport::Plain(stream) => stream.set_nonblocking(on),
            Transport::Tls(stream) => stream.get_ref().set_nonblocking(on),
        }
    }

    /// One read of what is there now, through TLS when the connection has it: with the socket nonblocking, a
    /// read that finds nothing is `WouldBlock`. What a TLS stream has already taken off the socket and decrypted
    /// comes first, and the bytes read are the stream's plain text, never the encrypted bytes of the socket.
    fn read_now(&mut self, buf: &mut [u8], deadline: Instant) -> io::Result<usize> {
        match &mut self.transport {
            Transport::Plain(stream) => stream.read(buf),
            Transport::Tls(stream) => {
                arm(stream, deadline);
                stream.read(buf)
            }
        }
    }

    /// Ends the transport: a TLS stream says `close_notify` first (best effort, within a few seconds), then the
    /// socket is shut down.
    fn shut_down(&mut self) {
        match &mut self.transport {
            Transport::Plain(stream) => drop(stream.shutdown(Shutdown::Both)),
            Transport::Tls(stream) => {
                stream.set_deadline(Instant::now().checked_add(Duration::from_secs(5)));
                let _ = stream.close();
                let _ = stream.get_ref().shutdown(Shutdown::Both);
            }
        }
    }
}

/// Asks the server for TLS on a plain socket (`SSLRequest`) and checks the answer. Only `S` goes on. The answer is
/// read one byte at a time and the socket is looked at afterwards: a byte that is already waiting there came from
/// someone on the path and is refused (see `upgrade`).
fn request_tls(stream: &mut TcpStream, deadline: Instant) -> Result<(), Error> {
    let request = frontend::ssl_request();
    let mut at = 0;
    while at < request.len() {
        stream.set_write_timeout(Some(Wire::left(deadline)?)).map_err(failure)?;
        match stream.write(&request[at..]) {
            Ok(0) => return Err(Error::Io(io::ErrorKind::WriteZero)),
            Ok(n) => at += n,
            Err(e) if e.kind() == io::ErrorKind::Interrupted => {}
            Err(e) => return Err(failure(e)),
        }
    }
    let mut byte = [0u8; 1];
    loop {
        stream.set_read_timeout(Some(Wire::left(deadline)?)).map_err(failure)?;
        match stream.read(&mut byte) {
            Ok(0) => return Err(Error::Io(io::ErrorKind::UnexpectedEof)),
            Ok(_) => break,
            Err(e) if e.kind() == io::ErrorKind::Interrupted => {}
            Err(e) => return Err(failure(e)),
        }
    }
    upgrade::answer(byte[0])?;
    // Nothing may be waiting: the server speaks again only after our `ClientHello`.
    stream.set_nonblocking(true).map_err(failure)?;
    let waiting = match stream.peek(&mut byte) {
        Ok(n) => Ok(if n == 0 { None } else { Some(n) }),
        Err(e) if e.kind() == io::ErrorKind::WouldBlock => Ok(Some(0)),
        Err(e) => Err(failure(e)),
    };
    stream.set_nonblocking(false).map_err(failure)?;
    upgrade::quiet(waiting?)
}

/// One session. Not for sharing between threads without a lock: one
/// statement at a time.
pub struct Connection {
    wire: Wire,
    options: Options,
    tx: TxStatus,
    unusable: bool,
    ended: bool,
    params: Vec<(String, String)>,
    key: Option<(i32, Vec<u8>)>,
}

impl Connection {
    /// Connects and signs in.
    pub fn connect(config: &Config, options: &Options) -> Result<Connection, Error> {
        // The TLS settings are checked first: a name that no certificate can be for is refused before any
        // connection is made.
        let secure = config.tls.as_ref().map(|tls| secure_config(config, tls)).transpose()?;
        let deadline = Instant::now().checked_add(options.connect_timeout).ok_or(Error::BadRequest("the timeout is too long"))?;
        let startup = {
            let mut pairs = vec![("user", config.user.as_str()), ("client_encoding", "UTF8")];
            if let Some(database) = &config.database {
                pairs.push(("database", database));
            }
            frontend::startup(&pairs)?
        };
        let (host, port) = (config.host.clone(), config.port);
        let mut addresses = resolve(deadline, move || (host.as_str(), port).to_socket_addrs().map(Iterator::collect))?.into_iter();
        let mut failed = io::ErrorKind::NotFound;
        let stream = loop {
            let Some(address) = addresses.next() else { return Err(Error::Connect(failed)) };
            let left = deadline.saturating_duration_since(Instant::now());
            if left.is_zero() {
                return Err(Error::Timeout);
            }
            match TcpStream::connect_timeout(&address, left) {
                Ok(stream) => break stream,
                Err(e) if e.kind() == io::ErrorKind::TimedOut => return Err(Error::Timeout),
                Err(e) => failed = e.kind(),
            }
        };
        let _ = stream.set_nodelay(true);
        // TLS comes first and carries everything else: the start-up message, which names the user, and the
        // password proof only go out once the server's certificate has been checked.
        let transport = match (secure, &config.tls) {
            (Some(secure), Some(tls)) => {
                let mut stream = stream;
                if !tls.direct {
                    request_tls(&mut stream, deadline)?;
                }
                match TlsStream::connect(stream, secure, Some(deadline)) {
                    Ok(stream) => {
                        // `sslnegotiation=direct` is only for a server that has said it speaks PostgreSQL.
                        if tls.direct && stream.alpn().as_deref() != Some(ALPN) {
                            return Err(Error::Protocol("the server did not agree to the ALPN name postgresql"));
                        }
                        Transport::Tls(Box::new(stream))
                    }
                    Err(tls::stream::ConnectError::Tls(e)) => return Err(Error::Tls(e)),
                    Err(tls::stream::ConnectError::Io(e)) => return Err(failure(e)),
                }
            }
            _ => Transport::Plain(stream),
        };
        let mut wire = Wire { transport, decoder: Decoder::new(options.max_message) };
        wire.write(&startup, deadline)?;
        let mut login = Login::new(config.password.clone(), options.nonce, options.max_iterations);
        let tx = loop {
            let message = wire.read_message(deadline)?;
            match login.on_message(message)? {
                Step::Send(bytes) => wire.write(&bytes, deadline)?,
                Step::Continue => {}
                Step::Ready(status) => break status,
            }
        };
        Ok(Connection { wire, options: *options, tx, unusable: false, ended: false, params: login.params, key: login.key })
    }

    /// Runs one statement. `$1`, `$2`, ... in `sql` stand for `params`; the
    /// values are sent apart from the SQL, so nothing in them can change
    /// what the statement does. Only one statement at a time (the extended
    /// protocol refuses `a; b`).
    pub fn query(&mut self, sql: &str, params: &[&dyn ToParam]) -> Result<Rows, Error> {
        if self.unusable {
            return Err(Error::Unusable);
        }
        let values: Vec<Option<String>> = params.iter().map(|p| p.to_param()).collect();
        let bytes = frontend::query(sql, &values)?;
        let result = self.run(&bytes);
        if let Err(e) = &result
            && !e.leaves_connection_usable()
        {
            self.make_unusable();
        }
        result
    }

    /// Runs a statement and gives the count from its tag (0 if it has none).
    pub fn execute(&mut self, sql: &str, params: &[&dyn ToParam]) -> Result<u64, Error> {
        Ok(self.query(sql, params)?.rows_affected().unwrap_or(0))
    }

    fn run(&mut self, bytes: &[u8]) -> Result<Rows, Error> {
        let deadline = Instant::now().checked_add(self.options.timeout).ok_or(Error::BadRequest("the timeout is too long"))?;
        self.wire.write(bytes, deadline)?;
        let mut exchange = Exchange::new(Limits { max_rows: self.options.max_rows, max_bytes: self.options.max_result_bytes });
        loop {
            let message = self.wire.read_message(deadline)?;
            match exchange.on_message(message)? {
                Outcome::More => {}
                Outcome::Fatal(e) => return Err(Error::Server(e)),
                Outcome::Done(result, status) => {
                    self.tx = status;
                    return result.map_err(Error::Server);
                }
            }
        }
    }

    fn make_unusable(&mut self) {
        self.unusable = true;
        self.wire.shut_down();
    }

    /// Whether the connection can run another statement.
    pub fn is_usable(&self) -> bool {
        !self.unusable
    }

    /// What the server said at the last `ReadyForQuery`.
    pub fn tx_status(&self) -> TxStatus {
        self.tx
    }

    /// A run-time parameter the server reported at start-up, such as `server_version`.
    pub fn parameter(&self, name: &str) -> Option<&str> {
        self.params.iter().find(|(n, _)| n == name).map(|(_, v)| v.as_str())
    }

    /// The process ID of the server backend.
    pub fn backend_pid(&self) -> Option<i32> {
        self.key.as_ref().map(|(pid, _)| *pid)
    }

    /// Starts a transaction. The guard rolls back when it is dropped without
    /// `commit`.
    pub fn transaction(&mut self) -> Result<Transaction<'_>, Error> {
        if self.unusable {
            return Err(Error::Unusable);
        }
        if self.tx != TxStatus::Idle {
            return Err(Error::BadRequest("already in a transaction"));
        }
        self.query("BEGIN", &[])?;
        Ok(Transaction { conn: self, done: false })
    }

    /// Ends the session with `Terminate` and closes the socket.
    pub fn close(mut self) -> Result<(), Error> {
        self.terminate()
    }

    fn terminate(&mut self) -> Result<(), Error> {
        if self.ended {
            return Ok(());
        }
        self.ended = true;
        let result = if self.unusable {
            Ok(())
        } else {
            let deadline = Instant::now() + Duration::from_secs(5).min(self.options.timeout);
            self.wire.write(&frontend::terminate(), deadline)
        };
        self.make_unusable();
        result
    }
}

impl Drop for Connection {
    fn drop(&mut self) {
        let _ = self.terminate();
    }
}

/// A transaction. `commit` ends it; dropping it any other way rolls back.
pub struct Transaction<'a> {
    conn: &'a mut Connection,
    done: bool,
}

impl Transaction<'_> {
    pub fn query(&mut self, sql: &str, params: &[&dyn ToParam]) -> Result<Rows, Error> {
        self.conn.query(sql, params)
    }

    pub fn execute(&mut self, sql: &str, params: &[&dyn ToParam]) -> Result<u64, Error> {
        self.conn.execute(sql, params)
    }

    /// `COMMIT`. If the transaction had failed, the server rolls it back
    /// instead and this says `Error::RolledBack`.
    pub fn commit(mut self) -> Result<(), Error> {
        self.done = true;
        let rows = self.conn.query("COMMIT", &[])?;
        if rows.tag() == "ROLLBACK" { Err(Error::RolledBack) } else { Ok(()) }
    }

    pub fn rollback(mut self) -> Result<(), Error> {
        self.done = true;
        self.conn.query("ROLLBACK", &[]).map(|_| ())
    }
}

impl Drop for Transaction<'_> {
    fn drop(&mut self) {
        // A failure here has made the connection unusable already (see `query`).
        if !self.done && self.conn.is_usable() {
            let _ = self.conn.query("ROLLBACK", &[]);
        }
    }
}

#[cfg(test)]
mod tests;

#[cfg(test)]
mod value_tests;
