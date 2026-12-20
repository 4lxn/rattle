//! Client-side routing. An app supplies the typed routes and components.
//! The browser owns web history. Other renderers can use [`History`].

use std::collections::BTreeSet;
use std::str::FromStr;
use ui::element::Element;

/// Implement this on an enum, matching patterns such as `["blog", id]` and
/// parsing each parameter into its field type. Segments are decoded text.
pub trait Route: Sized + Eq {
    fn from_segments(segments: &[&str]) -> Option<Self>;
    fn segments(&self) -> Vec<String>;
    fn view(&self) -> Element;
    fn not_found(path: &str) -> Element;

    /// Fill in typed fields after matching the path. By default the route
    /// ignores the query and fragment, even when they are malformed.
    fn with_params(self, _params: Params<'_>) -> Result<Self, ParamError> {
        Ok(self)
    }

    /// Query names and values in link order, before escaping.
    fn query(&self) -> Vec<(&str, String)> {
        Vec::new()
    }

    /// Fragment text without the leading `#`.
    fn fragment(&self) -> Option<String> {
        None
    }
}

/// An empty or malformed name, a repeated field, or a value that could
/// not be decoded or parsed. Query errors identify the requested field.
#[derive(Debug, PartialEq, Eq)]
pub enum ParamError {
    BadName,
    Duplicate(String),
    Query(String),
    Fragment,
}

/// Read fields on demand. Split delimiters before decoding so escaped
/// separators are data, and keep an empty value distinct from no value.
pub struct Params<'a> {
    query: &'a str,
    fragment: Option<&'a str>,
}

impl Params<'_> {
    /// Query names and values use form encoding. A raw `+` means a space.
    pub fn query<T: FromStr>(&self, name: &str) -> Result<Option<T>, ParamError> {
        let mut found = None;
        for pair in self.query.split('&').filter(|s| !s.is_empty()) {
            let (key, value) = pair.split_once('=').unwrap_or((pair, ""));
            if key.is_empty() {
                return Err(ParamError::BadName);
            }
            if decode(key, true).ok_or(ParamError::BadName)? != name {
                continue;
            }
            if found.is_some() {
                return Err(ParamError::Duplicate(name.into()));
            }
            found = Some(value);
        }
        found
            .map(|value| {
                decode(value, true)
                    .and_then(|s| s.parse().ok())
                    .ok_or_else(|| ParamError::Query(name.into()))
            })
            .transpose()
    }

    /// Fragments have no form encoding. A raw `+` is a literal plus.
    pub fn fragment<T: FromStr>(&self) -> Result<Option<T>, ParamError> {
        self.fragment
            .map(|raw| {
                decode(raw, false)
                    .and_then(|s| s.parse().ok())
                    .ok_or(ParamError::Fragment)
            })
            .transpose()
    }
}

#[derive(Debug, PartialEq, Eq)]
pub enum Location<R> {
    Page(R),
    NotFound(String),
}

impl<R: Route> Location<R> {
    /// Render an invalid parameter through the existing not-found page.
    /// Use `try_parse` to handle the error separately.
    pub fn parse(url: &str) -> Self {
        Self::try_parse(url).unwrap_or_else(|_| Self::NotFound(path_only(url).to_owned()))
    }

    /// Match the path first. An unknown path gives `Ok(NotFound(...))`
    /// even if its query or fragment would be invalid for another route.
    pub fn try_parse(url: &str) -> Result<Self, ParamError> {
        let path = path_only(url);
        let Some(route) = resolve::<R>(path) else {
            return Ok(Self::NotFound(path.to_owned()));
        };
        let suffix = &url[path.len()..];
        let (query, fragment) = match suffix.split_once('#') {
            Some((query, fragment)) => (query, Some(fragment)),
            None => (suffix, None),
        };
        route
            .with_params(Params {
                query: query.strip_prefix('?').unwrap_or(""),
                fragment,
            })
            .map(Self::Page)
    }

    pub fn view(&self) -> Element {
        match self {
            Self::Page(route) => route.view(),
            Self::NotFound(path) => R::not_found(path),
        }
    }
}

fn path_only(url: &str) -> &str {
    &url[..url.find(['?', '#']).unwrap_or(url.len())]
}

fn resolve<R: Route>(path: &str) -> Option<R> {
    let rest = path.strip_prefix('/')?;
    if rest.is_empty() {
        return R::from_segments(&[]);
    }
    let segments = rest.split('/').map(segment).collect::<Option<Vec<_>>>()?;
    let parts: Vec<_> = segments.iter().map(String::as_str).collect();
    R::from_segments(&parts)
}

fn segment(raw: &str) -> Option<String> {
    if raw.contains('\\') {
        return None;
    }
    let text = decode(raw, false)?;
    // Browsers collapse dot segments, even when the dots are escaped.
    match text.as_str() {
        "" | "." | ".." => None,
        _ => Some(text),
    }
}

fn decode(raw: &str, form: bool) -> Option<String> {
    let mut bytes = raw.bytes();
    let mut out = Vec::with_capacity(raw.len());
    while let Some(b) = bytes.next() {
        match b {
            b'%' => {
                let hi = char::from(bytes.next()?).to_digit(16)?;
                let lo = char::from(bytes.next()?).to_digit(16)?;
                out.push((hi * 16 + lo) as u8);
            }
            b'+' if form => out.push(b' '),
            0..=31 | 127 => return None,
            _ => out.push(b),
        }
    }
    String::from_utf8(out).ok()
}

fn encode(out: &mut String, part: &str) {
    const HEX: &[u8; 16] = b"0123456789ABCDEF";
    for byte in part.bytes() {
        if byte.is_ascii_alphanumeric() || b"-._~".contains(&byte) {
            out.push(char::from(byte));
        } else {
            out.push('%');
            out.push(char::from(HEX[usize::from(byte >> 4)]));
            out.push(char::from(HEX[usize::from(byte & 15)]));
        }
    }
}

/// The variant has no representable path or its path selects another route.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct BadLink;

/// Build a rooted link, escaping each parameter separately. Check the
/// inverse mapping too: e.g. a post slug "new" might select the editor.
pub fn href<R: Route>(route: &R) -> Result<String, BadLink> {
    let mut path = String::from("/");
    for (i, part) in route.segments().iter().enumerate() {
        if part.is_empty() {
            return Err(BadLink);
        }
        if i != 0 {
            path.push('/');
        }
        encode(&mut path, part);
    }
    let mut names = BTreeSet::new();
    for (name, value) in route.query() {
        if name.is_empty() || !names.insert(name) {
            return Err(BadLink);
        }
        path.push(if names.len() == 1 { '?' } else { '&' });
        encode(&mut path, name);
        path.push('=');
        encode(&mut path, &value);
    }
    if let Some(fragment) = route.fragment() {
        path.push('#');
        encode(&mut path, &fragment);
    }
    if !matches!(Location::<R>::try_parse(&path), Ok(Location::Page(ref page)) if page == route) {
        return Err(BadLink);
    }
    Ok(path)
}

/// History for renderers without browser history. Always has a current page.
pub struct History<R> {
    entries: Vec<Location<R>>,
    index: usize,
}

impl<R: Route> History<R> {
    pub fn new(url: &str) -> Self {
        Self {
            entries: vec![Location::parse(url)],
            index: 0,
        }
    }

    pub fn current(&self) -> &Location<R> {
        &self.entries[self.index]
    }

    /// A successful push after going back replaces the forward branch.
    pub fn push(&mut self, route: R) -> Result<(), BadLink> {
        href(&route)?;
        self.entries.truncate(self.index + 1);
        self.entries.push(Location::Page(route));
        self.index += 1;
        Ok(())
    }

    pub fn back(&mut self) -> bool {
        if self.index == 0 {
            return false;
        }
        self.index -= 1;
        true
    }

    pub fn forward(&mut self) -> bool {
        if self.index + 1 == self.entries.len() {
            return false;
        }
        self.index += 1;
        true
    }
}
