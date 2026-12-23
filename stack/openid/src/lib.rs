// Copyright 2026 Open Rattle contributors
// SPDX-License-Identifier: Apache-2.0

//! `openid`: signs people in at any OpenID Connect provider, from the button to a checked ID token
//! (OpenID Connect Core 1.0, section 3.1: the authorization code flow, always with PKCE). See issue #1408.
//!
//! Owns: the requests to the provider over `https` (its discovery document, its keys, the change of the code for
//! tokens), the sign-ins that wait for the person to come back, and the cookie that ties each to one browser.
//! Never absorbs: the checks themselves, which are pure and in `auth` (`oauth`, `discovery`, `jwk`, `id_token`),
//! who a person is in the app, the app's own session, and the clock: `now`, in seconds since 1970, is an argument.
//!
//! ```text
//!   let sign_in = SignIn::connect(app, roots, now)?;    // once, at start
//!   GET /sign-in         sign_in.start(request, now)    // the answer that sends the browser to the provider
//!   GET /sign-in/back    sign_in.finish(request, now)   // the person, or why not
//! ```
//!
//! The properties it keeps, tested in `tests.rs` against a provider on loopback that speaks real TLS:
//!
//! - Every address is `https`, and a provider whose certificate does not lead to the roots given is not spoken to.
//!   A redirect from the provider's own endpoints is not followed.
//! - The verifier, the state and the nonce are made for one sign-in from the OS random source, stay on the server,
//!   and are forgotten when that browser comes back with the state, before anything else is looked at. So each is
//!   used once, whether or not the sign-in worked.
//! - Only the browser that started a sign-in can finish it. A link with somebody else's code and state does nothing.
//! - A sign-in waits at most `LIFETIME` seconds and at most `MAX_WAITING` wait; past that the oldest is dropped, so
//!   the memory used is bounded and a flood cannot shut the door for longer than it lasts.
//! - No claim is given out before `auth::id_token::verify` took the token. When a token names a key that is not
//!   known, the keys are fetched again once, and not more often than every `KEY_WAIT` seconds; keys older than
//!   `KEY_AGE` are fetched again before they are used.
//! - The client secret, the code and the tokens are in no error and in no `Debug`.

use auth::discovery::{self, Document};
use auth::id_token::{self, Expected, IdToken};
use auth::jwk::{KeySet, SetError};
use auth::oauth::{self, AuthorizationRequest, Nonce, RedirectResult, State, Token, Verifier};
use auth::providers::ClientAuth;
use client::{Options, Roots};
use session::base64url;
use session::cookie::{Cookies, SetCookie};
use std::sync::{Arc, Mutex, MutexGuard};
use std::time::Duration;
use waiting::{Pending, Waiting};

mod waiting;

pub use waiting::{LIFETIME, MAX_WAITING};

/// The cookie that names the browser. It holds a random value and nothing else.
pub const COOKIE: &str = "__Host-openid";
/// The fewest seconds between two fetches of the keys because a token named an unknown one.
pub const KEY_WAIT: u64 = 60;
/// The most seconds that keys are used for, so one that the provider withdrew does not stay good here.
pub const KEY_AGE: u64 = 24 * 60 * 60;
/// How long one request to the provider may take.
const TIMEOUT: Duration = Duration::from_secs(10);

/// The app's registration at the provider.
#[derive(Clone)]
pub struct App {
    /// The provider's issuer address. A setting, never a visitor's input: whoever names it decides who may sign in.
    pub issuer: String,
    pub client_id: String,
    /// `None` for an app that was registered without one.
    pub client_secret: Option<String>,
    /// The full address of the route that calls `finish`, as registered.
    pub redirect_uri: String,
    /// What to ask for, with spaces between; `openid` has to be there.
    pub scope: String,
}

impl std::fmt::Debug for App {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "App {{ issuer: {:?}, client_id: {:?}, client_secret: hidden, redirect_uri: {:?}, scope: {:?} }}", self.issuer, self.client_id, self.redirect_uri, self.scope)
    }
}

/// Why a sign-in could not be prepared, started or finished. For the server's log; tell the person only that it did
/// not work and that they can try again.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Error {
    /// The issuer is not a plain `https` address, or the scope lacks `openid`.
    Settings(&'static str),
    /// The provider could not be reached, or its certificate was refused.
    Http(client::Error),
    /// The provider answered with this status where a 200 was needed.
    Status(u16),
    /// An answer that is not text.
    NotText,
    /// The discovery document was refused.
    Discovery(discovery::Refused),
    /// The key set was refused.
    Keys(SetError),
    /// The OS gave no random bytes.
    Random(crypto::random::Error),
    /// A request could not be built: a value too long, or an endpoint that cannot be used.
    Request(oauth::Refused),
    /// This browser has no such sign-in waiting: never started, started elsewhere, too old, or finished already.
    NotStarted,
    /// The address that the person came back to was refused.
    Redirect(oauth::RedirectRefused),
    /// The provider or the person said no: the `error` code, such as `access_denied`.
    Denied(String),
    /// The token endpoint said no: the `error` code, such as `invalid_grant`.
    TokenDenied(String),
    /// The answer of the token endpoint could not be read.
    Token(oauth::ReadRefused),
    /// The provider gave tokens, but no ID token.
    NoIdToken,
    /// The ID token was refused.
    IdToken(id_token::Failure),
}

/// Somebody who signed in.
#[derive(Clone, Debug)]
pub struct SignedIn {
    /// Who: find the account by `id.issuer()` and `id.subject()` together, never by the email address.
    pub id: IdToken,
    /// The tokens for the provider's own services. They are secrets.
    pub token: Token,
}

struct Keys {
    set: Arc<KeySet>,
    /// When the provider was last asked for them.
    asked: u64,
}

/// Sign-in at one provider. Make one at start and share it between the threads.
pub struct SignIn {
    app: App,
    document: Document,
    options: Options,
    keys: Mutex<Keys>,
    /// Held while the keys are fetched, so many sign-ins at once make one request.
    fetching: Mutex<()>,
    waiting: Waiting,
}

fn lock<T>(mutex: &Mutex<T>) -> MutexGuard<'_, T> {
    mutex.lock().unwrap_or_else(|poisoned| poisoned.into_inner())
}

impl SignIn {
    /// Reads the provider's document and its keys. `roots` are the certificates to trust for `https`.
    pub fn connect(app: App, roots: Arc<Roots>, now: u64) -> Result<SignIn, Error> {
        if !app.scope.split(' ').any(|scope| scope == "openid") {
            return Err(Error::Settings("the scope has to hold openid"));
        }
        let url = discovery::url(&app.issuer).ok_or(Error::Settings("the issuer has to be a plain https address"))?;
        let options = Options { timeout: TIMEOUT, max_body: discovery::MAX_DOCUMENT, tls: Some(roots), ..Options::default() };
        let document = discovery::read(&get(&url, &options)?, &app.issuer).map_err(Error::Discovery)?;
        let set = Arc::new(fetch_keys(&document, &options)?);
        let keys = Mutex::new(Keys { set, asked: now });
        Ok(SignIn { app, document, options, keys, fetching: Mutex::new(()), waiting: Waiting::new(MAX_WAITING) })
    }

    /// Starts a sign-in: the answer that sends this browser to the provider.
    pub fn start(&self, request: &http::request::Request, now: u64) -> Result<http::response::Response, Error> {
        // One name for each browser, so sign-ins in two tabs do not disturb each other.
        let browser = match browser_of(request) {
            Some(browser) => browser,
            None => base64url::encode(&random()?),
        };
        // Three buffers: the state is in the address, and must say nothing about the other two.
        let verifier = Verifier::new(&random()?).map_err(Error::Request)?;
        let state = State::new(&random()?).map_err(Error::Request)?;
        let nonce = Nonce::new(&random()?).map_err(Error::Request)?;
        let asked = AuthorizationRequest {
            client_id: &self.app.client_id,
            redirect_uri: &self.app.redirect_uri,
            scope: Some(&self.app.scope),
            state: &state,
            verifier: &verifier,
            resource: None,
            nonce: Some(&nonce),
        };
        let address = oauth::authorization_url(&self.document.authorization_endpoint, &asked).map_err(Error::Request)?;
        let cookie = SetCookie::new(COOKIE, &browser).max_age(LIFETIME);
        self.waiting.put(Pending { browser, verifier, state, nonce, started: now }, now);
        let answer = http::response::Response::new(302)
            .header("Location", &address)
            .and_then(|answer| answer.header("Cache-Control", "no-store"))
            .map_err(|_| Error::Request(oauth::Refused::Endpoint))?;
        cookie.add_to(answer).map_err(|_| Error::Settings("the cookie could not be written"))
    }

    /// Finishes a sign-in: `request` is the browser's, at the redirect address.
    ///
    /// Start the app's own session for the account of `id`, with a new session id, and send the browser on.
    pub fn finish(&self, request: &http::request::Request, now: u64) -> Result<SignedIn, Error> {
        let query = request.query.as_deref().unwrap_or("");
        // Taken out first: from here on this state, nonce and verifier are used up.
        let pending = browser_of(request)
            .zip(state_of(query))
            .and_then(|(browser, state)| self.waiting.take(&browser, &state, now))
            .ok_or(Error::NotStarted)?;
        let issuer = self.document.iss_parameter.then_some(self.document.issuer.as_str());
        let code = match oauth::check_redirect(query, &pending.state, issuer).map_err(Error::Redirect)? {
            RedirectResult::Code(code) => code,
            RedirectResult::Error { error, .. } => return Err(Error::Denied(error)),
        };
        let token = self.change(&code, &pending.verifier)?;
        let text = token.id_token.as_deref().ok_or(Error::NoIdToken)?;
        let id = self.check(text, &pending.nonce, now)?;
        Ok(SignedIn { id, token })
    }

    /// Changes the code for tokens at the token endpoint.
    fn change(&self, code: &str, verifier: &Verifier) -> Result<Token, Error> {
        let secret = self.app.client_secret.as_deref();
        let in_body = secret.filter(|_| self.document.client_auth == ClientAuth::Parameters);
        let body = oauth::code_request_body(code, &self.app.client_id, &self.app.redirect_uri, verifier, in_body).map_err(Error::Request)?;
        let mut request = client::request::Request::new("POST", &self.document.token_endpoint)
            .and_then(|r| r.header("Content-Type", "application/x-www-form-urlencoded"))
            .and_then(|r| r.header("Accept", "application/json"))
            .map_err(Error::Http)?;
        if let (Some(secret), ClientAuth::Basic) = (secret, self.document.client_auth) {
            let basic = oauth::basic_authorization(&self.app.client_id, secret).map_err(Error::Request)?;
            request = request.header("Authorization", &basic).map_err(Error::Http)?;
        }
        let (status, text) = send(&request.body(body.as_bytes()), &self.options)?;
        if status == 200 {
            return oauth::parse_token_response(&text).map_err(Error::Token);
        }
        // RFC 6749 section 5.2: the reason is in the body. Something in front of the provider may answer otherwise.
        Err(oauth::parse_error_response(&text).map_or(Error::Status(status), |refused| Error::TokenDenied(refused.error)))
    }

    /// Checks an ID token with the provider's keys, and once more with fresh ones when it names an unknown key.
    fn check(&self, token: &str, nonce: &Nonce, now: u64) -> Result<IdToken, Error> {
        let expected = Expected::new(self.document.issuer.as_str(), &self.app.client_id, nonce.as_str());
        let (mut set, asked) = {
            let keys = lock(&self.keys);
            (Arc::clone(&keys.set), keys.asked)
        };
        if now.abs_diff(asked) > KEY_AGE {
            set = self.fresh_keys(&set, now)?.unwrap_or(set);
        }
        match id_token::verify(&set, token, now, &expected) {
            Err(id_token::Failure::UnknownKey) => {
                let fresh = self.fresh_keys(&set, now)?.ok_or(Error::IdToken(id_token::Failure::UnknownKey))?;
                id_token::verify(&fresh, token, now, &expected).map_err(Error::IdToken)
            }
            checked => checked.map_err(Error::IdToken),
        }
    }

    /// Keys newer than `seen`, from the provider or from another sign-in that has just fetched them. `None` when the
    /// provider was asked less than `KEY_WAIT` seconds ago.
    fn fresh_keys(&self, seen: &Arc<KeySet>, now: u64) -> Result<Option<Arc<KeySet>>, Error> {
        let _turn = lock(&self.fetching);
        {
            let mut keys = lock(&self.keys);
            if !Arc::ptr_eq(&keys.set, seen) {
                return Ok(Some(Arc::clone(&keys.set)));
            }
            if now.abs_diff(keys.asked) < KEY_WAIT {
                return Ok(None);
            }
            keys.asked = now;
        }
        let set = Arc::new(fetch_keys(&self.document, &self.options)?);
        lock(&self.keys).set = Arc::clone(&set);
        Ok(Some(set))
    }
}

/// 256 bits from the OS.
fn random() -> Result<[u8; oauth::MIN_RANDOM], Error> {
    crypto::random::array().map_err(Error::Random)
}

/// The name of the browser, when it sent exactly one that could be ours.
fn browser_of(request: &http::request::Request) -> Option<String> {
    let cookies = Cookies::from_request(request);
    match cookies.all(COOKIE).as_slice() {
        [one] if base64url::decode(one).is_ok_and(|bytes| bytes.len() == oauth::MIN_RANDOM) => Some(one.to_string()),
        _ => None,
    }
}

/// The first `state` of a query. `oauth::check_redirect` reads the query in full and refuses a second one.
fn state_of(query: &str) -> Option<String> {
    query.split('&').find_map(|part| part.strip_prefix("state=")).and_then(http::router::percent_decode)
}

fn fetch_keys(document: &Document, options: &Options) -> Result<KeySet, Error> {
    KeySet::from_json(&get(&document.jwks_uri, options)?).map_err(Error::Keys)
}

/// The text at `url`. Anything but a 200 is an error, a redirect too.
fn get(url: &str, options: &Options) -> Result<String, Error> {
    let request = client::request::Request::new("GET", url).and_then(|r| r.header("Accept", "application/json")).map_err(Error::Http)?;
    match send(&request, options)? {
        (200, text) => Ok(text),
        (status, _) => Err(Error::Status(status)),
    }
}

fn send(request: &client::request::Request, options: &Options) -> Result<(u16, String), Error> {
    let answer = client::send(request, options).map_err(Error::Http)?;
    let text = String::from_utf8(answer.body).map_err(|_| Error::NotText)?;
    Ok((answer.status, text))
}

#[cfg(test)]
mod tests;
