//! JSON Patch (RFC 6902): a list of operations that change a `Value`.
//!
//! Owns: reading a patch document into operations, and applying a patch
//! atomically — if one operation fails, nothing changes.
//! Never absorbs: naming a value, which is `pointer.rs`.
//!
//! Six operations: `add`, `remove`, `replace`, `move`, `copy`, `test`.
//! The patch is applied to a copy, so a failure leaves the original alone.
//! `apply` also bounds what it builds: a document over `MAX_SIZE` nodes or
//! deeper than `MAX_DEPTH` is refused, the input first and then whatever an
//! operation puts into it, so a hostile patch cannot fill memory or drive a
//! recursive walk, encode or drop past the stack. The size is kept as it
//! changes, so an operation costs what it moves and not the whole document.

use crate::decode::MAX_DEPTH;
use crate::pointer;
use crate::Value;
use std::collections::HashMap;

/// The most nodes `apply` will build in one document.
///
/// Without a bound, `copy` can clone the whole document into its own child
/// on every operation until memory runs out.
pub const MAX_SIZE: usize = 1_000_000;

/// One operation of a JSON Patch.
#[derive(Clone, Debug, PartialEq)]
pub enum Operation {
    /// Add a value at `path`. For an array, inserts at the index (`-` appends).
    /// For an object, adds a new key or replaces an existing one.
    Add { path: String, value: Value },
    /// Remove the value at `path`. The path must exist.
    Remove { path: String },
    /// Replace the value at `path`. The path must exist.
    Replace { path: String, value: Value },
    /// Remove the value at `from` and add it at `path`.
    Move { from: String, path: String },
    /// Copy the value at `from` to `path`.
    Copy { from: String, path: String },
    /// Fail unless the value at `path` equals `value`.
    Test { path: String, value: Value },
}

/// Why a patch does not apply, and which operation failed.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct PatchError {
    /// Index of the operation in the patch, counting from zero.
    pub at: usize,
    pub why: &'static str,
}

/// Turn a decoded JSON Patch document into operations.
///
/// `value` is the decoded patch: an array of operation objects. An unknown
/// `op`, a missing or duplicated `op`/`path`/`from`/`value`, a member of the
/// wrong type and a pointer that does not parse are refused; members an
/// operation does not use are ignored (RFC 6902 sections 3 and 4, A.11).
/// A `value` member too large or too deep is refused as well: the patch may
/// be built directly rather than read, and cloning the member would recurse
/// once per nesting level.
pub fn operations(value: &Value) -> Result<Vec<Operation>, PatchError> {
    let Value::Array(items) = value else {
        return Err(PatchError { at: 0, why: "patch document is not an array" });
    };
    let mut out = Vec::with_capacity(items.len());
    for (at, item) in items.iter().enumerate() {
        let op = operation(item).map_err(|why| PatchError { at, why })?;
        out.push(op);
    }
    Ok(out)
}

/// One operation object of a patch document.
fn operation(value: &Value) -> Result<Operation, &'static str> {
    let Value::Object(entries) = value else {
        return Err("operation is not an object");
    };
    let mut op = None;
    let mut path = None;
    let mut from = None;
    let mut val = None;
    for (key, member) in entries {
        match key.as_str() {
            "op" => member_once(&mut op, member, "duplicate op")?,
            "path" => member_once(&mut path, member, "duplicate path")?,
            "from" => member_once(&mut from, member, "duplicate from")?,
            "value" => member_once(&mut val, member, "duplicate value")?,
            // A member the operation does not use is ignored (A.11).
            _ => {}
        }
    }
    let op = op.ok_or("missing op")?;
    let op = op.as_str().ok_or("op is not a string")?;
    if !matches!(op, "add" | "remove" | "replace" | "move" | "copy" | "test") {
        return Err("unknown op");
    }
    let path = path.ok_or("missing path")?;
    let path = path.as_str().ok_or("path is not a string")?;
    pointer::parse(path).map_err(|e| e.0)?;
    match op {
        "add" => Ok(Operation::Add { path: path.into(), value: valued(val)? }),
        "remove" => Ok(Operation::Remove { path: path.into() }),
        "replace" => Ok(Operation::Replace { path: path.into(), value: valued(val)? }),
        "move" | "copy" => {
            let from = from.ok_or("missing from")?;
            let from = from.as_str().ok_or("from is not a string")?;
            pointer::parse(from).map_err(|e| e.0)?;
            if op == "move" {
                Ok(Operation::Move { from: from.into(), path: path.into() })
            } else {
                Ok(Operation::Copy { from: from.into(), path: path.into() })
            }
        }
        "test" => Ok(Operation::Test { path: path.into(), value: valued(val)? }),
        _ => unreachable!("unknown op checked above"),
    }
}

/// Put `member` in `slot`, refusing a second member of the same name.
fn member_once<'a>(
    slot: &mut Option<&'a Value>,
    member: &'a Value,
    why: &'static str,
) -> Result<(), &'static str> {
    if slot.is_some() {
        return Err(why);
    }
    *slot = Some(member);
    Ok(())
}

/// The member, or why it is missing.
fn required<'a>(member: Option<&'a Value>, why: &'static str) -> Result<&'a Value, &'static str> {
    member.ok_or(why)
}

/// The `value` member of an operation that uses one: present, within the
/// bounds `apply` keeps, and cloned.
///
/// The bound is needed here and not only in `apply_one`: `operations` takes
/// directly-built values (A.13 and the duplicate-member tests), and
/// `Value::clone` recurses once per nesting level, so an unbounded member
/// would run the clone past the stack instead of returning an error.
fn valued(val: Option<&Value>) -> Result<Value, &'static str> {
    let value = required(val, "missing value")?;
    bounded_value(value)?;
    Ok(value.clone())
}

/// Apply `patch` to `document`, returning the new document.
///
/// If any operation fails, the document is unchanged, and the error names
/// the operation that failed. A document over `MAX_SIZE` nodes or deeper
/// than `MAX_DEPTH` is refused, both the input and the result after every
/// operation: a recursive walk, encode or drop of a deeper value could
/// overflow the stack.
pub fn apply(document: &Value, patch: &[Operation]) -> Result<Value, PatchError> {
    let (size, depth) = measure(document);
    if size > MAX_SIZE {
        return Err(PatchError { at: 0, why: "document is too large" });
    }
    if depth > MAX_DEPTH {
        return Err(PatchError { at: 0, why: "document is too deep" });
    }
    let mut doc = Document { root: document.clone(), size };
    for (at, op) in patch.iter().enumerate() {
        apply_one(&mut doc, op).map_err(|why| PatchError { at, why })?;
    }
    Ok(doc.root)
}

/// The document being patched, with its number of nodes.
struct Document {
    root: Value,
    size: usize,
}

/// The total nodes and the deepest container nesting of `value`.
///
/// Walked with an explicit stack, so a value of any depth is measured
/// without using the call stack. The depth counts the arrays and objects
/// on the deepest path, the root container included, so it matches
/// `decode` exactly: `MAX_DEPTH` nested arrays or objects is the most
/// `decode` reads, an empty innermost included.
fn measure(value: &Value) -> (usize, usize) {
    let mut size = 0;
    let mut depth = 0;
    // `d` is how many containers enclose `current`; the root is enclosed
    // by none. A container at `d` is the (d + 1)-th nested one and raises
    // the depth to d + 1; its children are enclosed by one more
    // container. A scalar encloses nothing, and the containers enclosing
    // it already count one level more, so scalars never raise the depth.
    let mut stack = vec![(value, 0usize)];
    while let Some((current, d)) = stack.pop() {
        size += 1;
        match current {
            Value::Array(items) => {
                depth = depth.max(d + 1);
                for item in items {
                    stack.push((item, d + 1));
                }
            }
            Value::Object(entries) => {
                depth = depth.max(d + 1);
                for (_, item) in entries {
                    stack.push((item, d + 1));
                }
            }
            _ => {}
        }
    }
    (size, depth)
}

/// Refuse a patch value too large or too deep to clone or compare: the
/// result could never come back within the bounds `apply` keeps.
fn bounded_value(value: &Value) -> Result<(), &'static str> {
    let (size, depth) = measure(value);
    if size > MAX_SIZE {
        return Err("value is too large");
    }
    if depth > MAX_DEPTH {
        return Err("value is too deep");
    }
    Ok(())
}

fn apply_one(doc: &mut Document, op: &Operation) -> Result<(), &'static str> {
    match op {
        Operation::Add { path, value } => {
            bounded_value(value)?;
            add(doc, path, value.clone())
        }
        Operation::Remove { path } => remove(doc, path).map(drop),
        Operation::Replace { path, value } => {
            bounded_value(value)?;
            replace(doc, path, value.clone())
        }
        Operation::Move { from, path } => {
            if is_child(from, path) {
                return Err("cannot move into a child of the from location");
            }
            let value = remove(doc, from)?;
            add(doc, path, value)
        }
        Operation::Copy { from, path } => {
            let value = pointer::resolve(&doc.root, from).map_err(|e| e.0)?.clone();
            add(doc, path, value)
        }
        Operation::Test { path, value } => {
            bounded_value(value)?;
            let actual = pointer::resolve(&doc.root, path).map_err(|e| e.0)?;
            if !json_eq(actual, value) {
                return Err("test operation failed");
            }
            Ok(())
        }
    }
}

/// True when `child` is `parent` plus at least one more token.
fn is_child(parent: &str, child: &str) -> bool {
    child.len() > parent.len()
        && child.starts_with(parent)
        && child.as_bytes()[parent.len()] == b'/'
}

/// Split `path` into the pointer to its parent and its last token (unescaped).
fn split_path(path: &str) -> Result<(String, String), &'static str> {
    if path.is_empty() {
        return Err("path must not be empty");
    }
    let Some(slash) = path.rfind('/') else {
        return Err("path must start with /");
    };
    let parent = &path[..slash];
    let last = pointer::unescape(&path[slash + 1..]).map_err(|e| e.0)?;
    Ok((parent.to_string(), last))
}

/// The size of the document once `value` takes the place of `old`, if it and
/// the depth stay within bounds. `path` is where `value` goes: each of its
/// tokens is one array or object around it.
fn grown(size: usize, path: &str, value: &Value, old: Option<&Value>) -> Result<usize, &'static str> {
    let (added, depth) = measure(value);
    let removed = old.map_or(0, |old| measure(old).0);
    let size = size - removed + added;
    if size > MAX_SIZE {
        return Err("document is too large");
    }
    if path.matches('/').count() + depth > MAX_DEPTH {
        return Err("document is too deep");
    }
    Ok(size)
}

fn add(doc: &mut Document, path: &str, value: Value) -> Result<(), &'static str> {
    if path.is_empty() {
        doc.size = grown(doc.size, path, &value, Some(&doc.root))?;
        doc.root = value;
        return Ok(());
    }
    let (parent_path, last) = split_path(path)?;
    let parent = pointer::resolve_mut(&mut doc.root, &parent_path).map_err(|e| e.0)?;
    match parent {
        Value::Object(entries) => {
            if let Some((_, old)) = entries.iter_mut().find(|(k, _)| *k == last) {
                doc.size = grown(doc.size, path, &value, Some(old))?;
                *old = value;
            } else {
                doc.size = grown(doc.size, path, &value, None)?;
                entries.push((last, value));
            }
            Ok(())
        }
        Value::Array(items) => {
            let index = if last == "-" { items.len() } else { pointer::index(&last).map_err(|e| e.0)? };
            if index > items.len() {
                return Err("array index out of bounds");
            }
            doc.size = grown(doc.size, path, &value, None)?;
            items.insert(index, value);
            Ok(())
        }
        _ => Err("cannot add a child to a scalar"),
    }
}

/// Takes the value at `path` out of the document and returns it.
fn remove(doc: &mut Document, path: &str) -> Result<Value, &'static str> {
    if path.is_empty() {
        return Err("cannot remove the whole document");
    }
    let (parent_path, last) = split_path(path)?;
    let parent = pointer::resolve_mut(&mut doc.root, &parent_path).map_err(|e| e.0)?;
    let value = match parent {
        Value::Object(entries) => {
            let Some(pos) = entries.iter().position(|(k, _)| *k == last) else {
                return Err("no such key to remove");
            };
            entries.remove(pos).1
        }
        Value::Array(items) => {
            if last == "-" {
                return Err("'-' does not name an array element");
            }
            let index = pointer::index(&last).map_err(|e| e.0)?;
            if index >= items.len() {
                return Err("array index out of bounds");
            }
            items.remove(index)
        }
        _ => return Err("cannot remove a child of a scalar"),
    };
    doc.size -= measure(&value).0;
    Ok(value)
}

fn replace(doc: &mut Document, path: &str, value: Value) -> Result<(), &'static str> {
    if path.is_empty() {
        doc.size = grown(doc.size, path, &value, Some(&doc.root))?;
        doc.root = value;
        return Ok(());
    }
    // The target must exist, so `-` and a missing key fail here.
    pointer::resolve(&doc.root, path).map_err(|e| e.0)?;
    let target = pointer::resolve_mut(&mut doc.root, path).map_err(|e| e.0)?;
    doc.size = grown(doc.size, path, &value, Some(target))?;
    *target = value;
    Ok(())
}

/// RFC 6902 equality: objects compare without regard to key order.
fn json_eq(a: &Value, b: &Value) -> bool {
    match (a, b) {
        (Value::Null, Value::Null) => true,
        (Value::Bool(x), Value::Bool(y)) => x == y,
        (Value::Number(x), Value::Number(y)) => x == y,
        (Value::String(x), Value::String(y)) => x == y,
        (Value::Array(x), Value::Array(y)) => {
            x.len() == y.len() && x.iter().zip(y.iter()).all(|(a, b)| json_eq(a, b))
        }
        (Value::Object(x), Value::Object(y)) => {
            // Looked up by key in a map: searching the other list for each key
            // would take the square of a large object's size.
            let others: HashMap<&str, &Value> = y.iter().map(|(k, v)| (k.as_str(), v)).collect();
            x.len() == y.len()
                && x.iter().all(|(k, v)| others.get(k.as_str()).is_some_and(|v2| json_eq(v, v2)))
        }
        _ => false,
    }
}

#[cfg(test)]
mod tests;
