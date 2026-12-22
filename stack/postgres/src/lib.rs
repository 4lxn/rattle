//! `postgres`: a blocking PostgreSQL client for the Rattle back end. See
//! issue #282.
//!
//! Owns: `Connection`, which connects, signs in with SCRAM-SHA-256, runs
//! statements through the extended query protocol with parameters in text
//! format, listens on channels and delivers their notifications
//! (`LISTEN`/`NOTIFY`), and ends the session with `Terminate`. Protocol 3.0
//! over plain TCP: there is no TLS yet (#271), so use it on a private
//! network, never across the internet. Clear-text and MD5 password requests
//! are refused.
//!
//! Everything it decides is in the pure modules: `message` decodes what the
//! server sends, `frontend` writes what we send, `scram` and `login` sign
//! in, `exchange` reads one answer, `row` and `param` are the values, and
//! `notify` quotes channel names and holds the notifications in a bounded
//! queue, and `value` is the text form of the rest (`f64`, `bytea`, `date`,
//! `timestamptz`, arrays). What stays here is trusted I/O: the socket, the
//! deadlines and the system's random bytes (Unix only for now).
//!
//! The properties it keeps, tested in `tests.rs`, `notify_tests.rs` and
//! `value_tests.rs`: the same answer whether bytes arrive whole or one at a
//! time; every length checked before it
//! allocates; no panic on what a server sends; SQL and values travel apart;
//! the server must prove it knows the password; after a server error the
//! connection is read up to `ReadyForQuery` and is usable again, and after
//! any other failure (a broken read, a timeout in a statement, a protocol
//! error) it is marked unusable and every later call says
//! `Error::Unusable` — a wait for a notification that runs out of time
//! between two messages is not a failure: it says `Ok(None)` and the
//! connection stays usable; a transaction guard that is dropped rolls back;
//! the connect deadline also covers looking up the host; notifications are
//! held bounded, in count and in bytes, and delivered in order; a raw
//! `LISTEN` or `UNLISTEN` in `query` is refused, `listen` and `unlisten` are
//! refused while a transaction is open (PostgreSQL applies them at commit),
//! and a connection that listens is never handed out by the pool.
//!
//! `Pool` (module `pool`, decisions in `reuse`) keeps connections to use again;
//! its doc lists what it keeps and the test of each.
//!
//! Like `ui`, these files are Rattle's Rust dialect (`.rs`), so rustc builds
//! them today; contracts come when a file is renamed to `.rt`.

pub mod base64;
pub mod error;
pub mod exchange;
pub mod frontend;
pub mod login;
pub mod message;
pub mod notify;
pub mod param;
pub mod pool;
pub mod reuse;
pub mod row;
pub mod scram;
pub mod value;

pub use error::{Error, ServerError};
pub use message::{Column, TxStatus};
pub use notify::Notification;
pub use param::ToParam;
pub use pool::{Pool, PoolError, PooledConnection, Stats};
pub use reuse::PoolOptions;
pub use row::{Row, Rows};
pub use value::{Bytea, CivilTime, Date, DateDay, FromText, TimestampTz};

use exchange::{Exchange, Limits, Outcome};
use login::{Login, Step};
use message::{Backend, Decoder};
use std::io::{self, Read, Write};
use std::net::{Shutdown, SocketAddr, TcpStream, ToSocketAddrs};
use std::sync::mpsc::{channel, RecvTimeoutError};
use std::time::{Duration, Instant};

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
}

impl Config {
    pub fn new(host: &str, port: u16, user: &str) -> Config {
        Config { host: host.to_string(), port, user: user.to_string(), password: None, database: None }
    }
    pub fn password(mut self, password: &str) -> Config {
        self.password = Some(password.to_string());
        self
    }
    pub fn database(mut self, database: &str) -> Config {
        self.database = Some(database.to_string());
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
    /// The most notifications one connection holds at once. A notification
    /// that arrives when the queue is full is `Error::TooLarge` and makes
    /// the connection unusable.
    pub max_notifications: usize,
    /// The most bytes of channel and payload text one connection's
    /// notification queue holds at once, counted the way `max_result_bytes`
    /// counts the bytes of a result. A notification that would pass the bound
    /// is `Error::TooLarge` and makes the connection unusable.
    pub max_notification_bytes: usize,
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
            max_notifications: 1000,
            max_notification_bytes: 64 * 1024 * 1024,
            nonce: urandom,
        }
    }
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

/// The socket and the decoder: reads and writes that stop at a deadline.
struct Wire {
    stream: TcpStream,
    decoder: Decoder,
}

impl Wire {
    fn left(deadline: Instant) -> Result<Duration, Error> {
        let left = deadline.saturating_duration_since(Instant::now());
        if left.is_zero() { Err(Error::Timeout) } else { Ok(left) }
    }

    /// Writes all of `bytes`. The timeout of a socket counts for each single
    /// `write`, and a slow reader lets each one make a little progress, so
    /// `write_all` could run on far past the deadline. The timeout is set to
    /// what is left before every `write` instead. And each `write` is given
    /// at most `WRITE_SLICE` bytes: on macOS the timeout counts each wait for
    /// room in the buffer, not the whole call, so one large `write` to a slow
    /// reader would never time out.
    fn write(&mut self, mut bytes: &[u8], deadline: Instant) -> Result<(), Error> {
        const WRITE_SLICE: usize = 64 * 1024;
        while !bytes.is_empty() {
            self.stream.set_write_timeout(Some(Self::left(deadline)?)).map_err(failure)?;
            match self.stream.write(&bytes[..bytes.len().min(WRITE_SLICE)]) {
                Ok(0) => return Err(Error::Io(io::ErrorKind::WriteZero)),
                Ok(n) => bytes = &bytes[n..],
                Err(e) if e.kind() == io::ErrorKind::Interrupted => {} // by a signal: try again
                Err(e) => return Err(failure(e)),
            }
        }
        Ok(())
    }

    fn read_message(&mut self, deadline: Instant) -> Result<Backend, Error> {
        let mut chunk = [0u8; 32 * 1024];
        loop {
            if let Some(message) = self.decoder.next_message()? {
                return Ok(message);
            }
            self.stream.set_read_timeout(Some(Self::left(deadline)?)).map_err(failure)?;
            match self.stream.read(&mut chunk) {
                Ok(0) => return Err(Error::Io(io::ErrorKind::UnexpectedEof)),
                Ok(n) => self.decoder.feed(&chunk[..n]),
                Err(e) if e.kind() == io::ErrorKind::Interrupted => {} // by a signal: try again
                Err(e) => return Err(failure(e)),
            }
        }
    }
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
    notifications: notify::Queue,
    channels: Vec<String>,
}

impl Connection {
    /// Connects and signs in.
    pub fn connect(config: &Config, options: &Options) -> Result<Connection, Error> {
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
        let mut wire = Wire { stream, decoder: Decoder::new(options.max_message) };
        wire.write(&startup, deadline)?;
        let mut notifications = notify::Queue::new(options.max_notifications, options.max_notification_bytes);
        let mut login = Login::new(config.password.clone(), options.nonce, options.max_iterations);
        let tx = loop {
            let message = match wire.read_message(deadline)? {
                Backend::Notification { pid, channel, payload } => {
                    notifications.push(Notification { pid, channel, payload })?;
                    continue;
                }
                message => message,
            };
            match login.on_message(message)? {
                Step::Send(bytes) => wire.write(&bytes, deadline)?,
                Step::Continue => {}
                Step::Ready(status) => break status,
            }
        };
        Ok(Connection { wire, options: *options, tx, unusable: false, ended: false, params: login.params, key: login.key, notifications, channels: Vec::new() })
    }

    /// Runs one statement. `$1`, `$2`, ... in `sql` stand for `params`; the
    /// values are sent apart from the SQL, so nothing in them can change
    /// what the statement does. Only one statement at a time (the extended
    /// protocol refuses `a; b`). A raw `LISTEN` or `UNLISTEN` is refused:
    /// use `listen` and `unlisten`, so the pool can tell a connection that
    /// listens.
    pub fn query(&mut self, sql: &str, params: &[&dyn ToParam]) -> Result<Rows, Error> {
        if self.unusable {
            return Err(Error::Unusable);
        }
        if notify::is_listen_statement(sql) {
            return Err(Error::BadRequest("LISTEN and UNLISTEN go through listen and unlisten, so the pool can tell a listening connection"));
        }
        self.statement(sql, params)
    }

    /// `query` without the LISTEN refusal: `listen` and `unlisten` build
    /// those statements themselves and track them in `channels`.
    fn statement(&mut self, sql: &str, params: &[&dyn ToParam]) -> Result<Rows, Error> {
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

    /// Listens on `channel`. The name is quoted as a SQL identifier, so it
    /// cannot change the statement. PostgreSQL applies `LISTEN` at commit,
    /// so it is refused while a transaction is open: a rollback would undo
    /// it and the record of what the session listens on could not be
    /// trusted. A pooled connection is closed when it is returned while it
    /// is listening.
    pub fn listen(&mut self, channel: &str) -> Result<(), Error> {
        if self.unusable {
            return Err(Error::Unusable);
        }
        if self.tx != TxStatus::Idle {
            return Err(Error::BadRequest("LISTEN is applied at commit and a rollback would undo it; listen outside a transaction"));
        }
        let sql = notify::listen(channel)?;
        match self.statement(&sql, &[]) {
            Ok(_) => {
                self.remember_channel(channel);
                Ok(())
            }
            Err(e) => {
                // The statement was sent. A server error means the server
                // refused LISTEN, so the session does not listen. Any other
                // failure leaves the connection unusable and the pool closes
                // it; should the connection stay usable without a server
                // error, LISTEN may have taken effect, so the channel is
                // recorded as possibly listened to.
                if self.is_usable() && !matches!(&e, Error::Server(_)) {
                    self.remember_channel(channel);
                }
                Err(e)
            }
        }
    }

    /// Stops listening on `channel`. Refused while a transaction is open,
    /// as `listen` is: PostgreSQL applies `UNLISTEN` at commit, and a
    /// rollback would leave the server listening while the record says it
    /// does not. A failure after the statement was sent keeps the channel
    /// recorded, so the record never says "not listening" while the server
    /// may listen. Leaving the last channel drops the notifications still
    /// queued.
    pub fn unlisten(&mut self, channel: &str) -> Result<(), Error> {
        if self.unusable {
            return Err(Error::Unusable);
        }
        if self.tx != TxStatus::Idle {
            return Err(Error::BadRequest("UNLISTEN is applied at commit and a rollback would leave the server listening; unlisten outside a transaction"));
        }
        let sql = notify::unlisten(channel)?;
        self.statement(&sql, &[])?;
        self.channels.retain(|c| c.as_str() != channel);
        if self.channels.is_empty() {
            self.notifications.clear();
        }
        Ok(())
    }

    /// For the pool: a connection handed to another caller carries no
    /// notification of the one before.
    pub(crate) fn drop_notifications(&mut self) {
        self.notifications.clear();
    }

    /// Records that the session listens on `channel`, once.
    fn remember_channel(&mut self, channel: &str) {
        if !self.channels.iter().any(|c| c.as_str() == channel) {
            self.channels.push(channel.to_string());
        }
    }

    /// Sends `payload` on `channel` with `NOTIFY`.
    pub fn notify(&mut self, channel: &str, payload: &str) -> Result<(), Error> {
        if self.unusable {
            return Err(Error::Unusable);
        }
        let sql = notify::notify(channel, payload)?;
        self.query(&sql, &[]).map(|_| ())
    }

    /// Waits at most `timeout` for the next notification, oldest first.
    /// Notifications already queued are returned without reading the socket.
    /// `Ok(None)` says the time was up: nothing arrived between two
    /// messages, no half statement is on the wire and the decoder keeps the
    /// bytes of a message that has only partly arrived, so the connection
    /// stays usable and the next call can wait again. A timeout while the
    /// connection is being read on to `ReadyForQuery` after a server error
    /// is an error instead, because the state of that answer is then
    /// unknown.
    pub fn next_notification(&mut self, timeout: Duration) -> Result<Option<Notification>, Error> {
        if self.unusable {
            return Err(Error::Unusable);
        }
        if let Some(notification) = self.notifications.pop() {
            return Ok(Some(notification));
        }
        let deadline = Instant::now().checked_add(timeout).ok_or(Error::BadRequest("the notification timeout is too long"))?;
        let result = self.wait_notification(deadline);
        if let Err(e) = &result
            && !e.leaves_connection_usable()
        {
            self.make_unusable();
        }
        result
    }

    /// Whether this session has an active `LISTEN` channel.
    pub fn is_listening(&self) -> bool {
        !self.channels.is_empty()
    }

    /// The number of notifications waiting to be delivered.
    pub fn pending_notifications(&self) -> usize {
        self.notifications.len()
    }

    fn wait_notification(&mut self, deadline: Instant) -> Result<Option<Notification>, Error> {
        // After a non-fatal server error the connection must be read on to
        // `ReadyForQuery` before it can carry on, as the exchange machine does
        // in its `State::Skipping`. Until that arrives, notifications are
        // queued but not returned, and anything else is a protocol error.
        let mut skipping: Option<ServerError> = None;
        loop {
            let message = match self.wire.read_message(deadline) {
                Ok(message) => message,
                // Between two messages there is no half statement on the
                // wire and the decoder keeps the bytes of a message that has
                // only partly arrived, so a wait that simply runs out of time
                // leaves the connection usable. While skipping to
                // `ReadyForQuery` after a server error the state of the
                // answer is unknown, and the timeout is returned as an error
                // so that the connection is marked unusable.
                Err(Error::Timeout) if skipping.is_none() => return Ok(None),
                Err(e) => return Err(e),
            };
            match message {
                Backend::Notification { pid, channel, payload } => {
                    self.notifications.push(Notification { pid, channel, payload })?;
                    if skipping.is_some() {
                        continue;
                    }
                    if let Some(notification) = self.notifications.pop() {
                        return Ok(Some(notification));
                    }
                    return Err(Error::Protocol("the notification queue is empty"));
                }
                Backend::Notice(_) | Backend::ParameterStatus { .. } | Backend::NegotiateProtocolVersion => {}
                Backend::ReadyForQuery(status) => {
                    self.tx = status;
                    if let Some(e) = skipping {
                        return Err(Error::Server(e));
                    }
                }
                Backend::Error(e) => {
                    if e.is_fatal() {
                        return Err(Error::Server(e));
                    }
                    if skipping.is_some() {
                        return Err(Error::Protocol("a second error before ReadyForQuery"));
                    }
                    skipping = Some(e);
                }
                _ => return Err(Error::Protocol("a message that does not belong while waiting for a notification")),
            }
        }
    }

    fn run(&mut self, bytes: &[u8]) -> Result<Rows, Error> {
        let deadline = Instant::now().checked_add(self.options.timeout).ok_or(Error::BadRequest("the timeout is too long"))?;
        self.wire.write(bytes, deadline)?;
        let mut exchange = Exchange::new(Limits { max_rows: self.options.max_rows, max_bytes: self.options.max_result_bytes });
        loop {
            let message = match self.wire.read_message(deadline)? {
                Backend::Notification { pid, channel, payload } => {
                    self.notifications.push(Notification { pid, channel, payload })?;
                    continue;
                }
                message => message,
            };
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
        let _ = self.wire.stream.shutdown(Shutdown::Both);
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
mod notify_tests;

#[cfg(test)]
mod value_tests;
