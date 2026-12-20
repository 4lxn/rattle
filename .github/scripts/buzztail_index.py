#!/usr/bin/env python3
# Copyright 2026 Open Rattle contributors
# SPDX-License-Identifier: Apache-2.0
"""The Buzztail package index: its record format, the record builder and rules V1 to V3 of the validator.

This is step 1 of rfcs/0000-package-index.md (section 2, "What the validator does"). It reads two folders, the index as
it is on `main` (OLD) and the index with a pull request applied (NEW), and says whether the change may merge. It never
touches the network, never runs a subprocess, and reads only the folders it is given (and never follows a symbolic
link). V4 and later (the download, the zip, the manifest inside it, `bazel query`) are not here.

Today nothing calls this program. It will decide what a bot merges, so every refusal has a stable code (`--explain`
prints them all with the rule that gives each) and hostile input is refused with a reason and never ends in a traceback.

  buzztail_index.py check OLD NEW --author ID [--approved ID]... [--recent-new-names N] [--author-login LOGIN] [--json]
      V1 to V3 for one pull request. OLD and NEW are index folders. ID is the numeric GitHub id of the pull
      request's author. --approved lists the ids of the accounts that approved it (an `owners` record that adds an
      account needs that account's approval). --recent-new-names is how many new names this account added in the
      last 24 hours (the bot counts them from the index's history); it is required when the change adds a new name.
  buzztail_index.py lint INDEX
      Check a whole index folder on its own: every package file, the names, and the names against each other.
  buzztail_index.py build MANIFEST --url URL --sha256 HEX --size BYTES --license SPDX [--description TEXT]
                                   [--repository URL]
      Print the index line (with its final newline) of the version that the archive's manifest describes.
  buzztail_index.py --explain
      Print every reason code with its rule and its words.

One line of text says the verdict: `ok: ...`, `refuse CODE: ...` or `hold CODE: ...` (a maintainer must look), or one
JSON object with --json. The exit code is the same, and a workflow merges only on 0:

  0  the change is valid           1  refused           2  held for a maintainer
  3  the arguments or the folders cannot be read (no verdict)           4  a bug in this program (no verdict)

A reason names the file and the line or field, and is one line of ASCII. Text that came from the input is in it
only as a quoted JSON string, cut short, with every backtick escaped. It is still a stranger's text: whoever shows a
reason to people shows it in a fenced code block, which that text cannot close, so nothing in it is read as markup.

Standard library only. Python 3.13 and 3.14. The vectors in buzztail_index_vectors/ are the specification as data: any
other implementation of the format (`stack/buzztail`, the website builder) passes the same files.
"""
import argparse
import json
import os
import re
import stat
import sys

# Limits. The record and file limits are the RFC's (section 1); the rest are this program's own, to keep a hostile
# input small.
MOST_RECORD = 4096  # bytes of one line, without its newline
MOST_FILE = 1 << 20  # bytes of a package file
MOST_ARCHIVE = 32 << 20  # `size` of a version: the largest archive (buzztail.bzl `_MOST_BYTES`)
LEAST_ARCHIVE = 22  # the smallest zip there is: an end-of-directory record and nothing else
MOST_TEXT = 280  # characters of a description or a yank reason
MOST_URL = 1024  # characters of a url or repository
MOST_LICENSE = 128  # characters of an SPDX expression
MOST_ID = (1 << 53) - 1  # the largest GitHub id (a JSON number that every reader keeps exact)
MOST_DEPTH = 6  # nesting of a record: the deepest legal one (owners) has 3
MOST_DIGITS = 18  # digits of a JSON integer
MOST_TREE_FILES = 2_000_000  # files in one folder tree
MOST_TREE_DEPTH = 8  # folders deep in a tree
MOST_MANIFEST = 1 << 20  # bytes of a manifest that `build` reads
MOST_MANIFEST_DEPTH = 16
MOST_NEW_NAMES = 3  # new names an account may add in 24 hours (V2)
SHORTEST_NAME, LONGEST_NAME = 3, 32  # V2, in the index only

# Every code: (rule, status, words). A reason says more (the file, the line, the field); the code and the rule are
# fixed. The test checks that this table, the code and the vectors agree.
CODES = {
    # The file and its lines (V1: "Each line is JSON without duplicate keys, with exactly the keys above").
    "file-size": ("V1", "refuse", "a package file is larger than 1 MiB"),
    "file-empty": ("V1", "refuse", "a package file has no bytes"),
    "bom": ("V1", "refuse", "a byte order mark: the file is UTF-8 with none"),
    "utf8": ("V1", "refuse", "bytes that are not UTF-8"),
    "crlf": ("V1", "refuse", "a carriage return: lines end in \\n alone"),
    "final-newline": ("V1", "refuse", "the file does not end in a newline"),
    "blank-line": ("V1", "refuse", "an empty line"),
    "record-size": ("V1", "refuse", "a record is longer than 4 KiB"),
    "json-syntax": ("V1", "refuse", "a line is not JSON"),
    "json-trailing": ("V1", "refuse", "data follows the JSON value on its line"),
    "json-depth": ("V1", "refuse", "JSON nested too deeply"),
    "json-duplicate-key": ("V1", "refuse", "an object has one key twice"),
    "json-constant": ("V1", "refuse", "NaN, Infinity or -Infinity"),
    "json-number": ("V1", "refuse", "a number that is not a whole number of at most 18 digits"),
    "not-object": ("V1", "refuse", "a record is not a JSON object"),
    "record-type": ("V1", "refuse", "`t` is missing or is not owners, version, yank or unyank"),
    "key-unknown": ("V1", "refuse", "a key that the record type does not have"),
    "key-missing": ("V1", "refuse", "a key that the record type needs"),
    "key-order": ("V1", "refuse", "the keys are not in the order of the RFC's table"),
    "field-type": ("V1", "refuse", "a field has the wrong JSON type"),
    "vers-form": ("V1", "refuse", "a version is not three numbers without leading zeros"),
    "sha256-form": ("V1", "refuse", "a hash is not 64 lowercase hex digits"),
    "url-form": ("V1", "refuse", "a url or repository is not a plain https:// URL to a named host"),
    "size-range": ("V1", "refuse", "`size` is not from 22 to 33554432"),
    "crates-form": ("V1", "refuse", "`crates` is not the sorted names of crates of this package"),
    "requires-form": ("V1", "refuse", "`requires` is not an object of names and versions, sorted by name"),
    "text-form": ("V1", "refuse", "text that is empty, too long, padded, or has control or invisible characters"),
    "license-form": ("V1", "refuse", "`license` is not an SPDX expression"),
    "owners-form": ("V1", "refuse", "an `owners` entry that is not a numeric id and a login, or names an account twice"),
    "owners-empty": ("V1", "refuse", "an `owners` record with no owner in it"),
    "not-canonical": ("V1", "refuse", "a line is valid JSON but is not the compact form that the builder writes"),
    "first-record": ("V1", "refuse", "the first line of a file is not an `owners` record"),
    "version-duplicate": ("V1", "refuse", "a version has two records"),
    "yank-unknown": ("V1", "refuse", "a yank or unyank names a version that has no record before it"),
    "yank-state": ("V1", "refuse", "a yank of a yanked version, or an unyank of one that is not yanked"),
    # The change (V1).
    "tree-special": ("V1", "refuse", "a link or another file that is not a plain file"),
    "tree-limit": ("V1", "refuse", "a folder tree with too many files, or too deep"),
    "no-change": ("V1", "refuse", "nothing changed"),
    "change-count": ("V1", "refuse", "more than one file changed"),
    "path-form": ("V1", "refuse", "the changed file is not packages/XX/NAME.json with XX the first two letters of NAME"),
    "file-deleted": ("V1", "refuse", "the change deletes a file"),
    "file-mode": ("V1", "refuse", "the change only alters a file's executable bit"),
    "not-append": ("V1", "refuse", "the file after the change does not begin with the exact bytes of the file before"),
    "lines-combo": ("V1", "refuse", "the added lines are not one allowed set of records"),
    # The name (V2).
    "name-form": ("V2", "refuse", "a name is not 3 to 32 lowercase letters and digits starting with a letter"),
    "name-reserved": ("V2", "refuse", "a name in reserved.txt, or a device name of Windows"),
    "name-confusable": ("V2", "refuse", "a name whose confusable key is another name's"),
    "name-near": ("V2", "hold", "a name one edit away from another name"),
    "name-rate": ("V2", "refuse", "an account that added three new names in 24 hours adds another"),
    "reserved-invalid": ("V2", "refuse", "reserved.txt is missing or is not one name per line"),
    # The owner (V3).
    "owner-author": ("V3", "refuse", "the author is not an owner (for a new name: not the one owner)"),
    "owners-same": ("V3", "refuse", "an `owners` record that changes nothing"),
    "owners-login": ("V3", "refuse", "an `owners` record that changes the login of an owner who stays"),
    "owners-approval": ("V3", "hold", "an added owner who has not approved the pull request"),
    "owners-remove": ("V3", "hold", "an owner other than the author is removed"),
    # The builder (section 1: "The validator builds the record from [the manifest]").
    "manifest-form": ("build", "refuse", "a manifest that is not an object of the keys buzztail.bzl takes"),
    "manifest-name": ("build", "refuse", "the name in the manifest is not a name of the index"),
    "rattle-form": ("build", "refuse", "`rattle` is not a commit of 40 or 64 lowercase hex digits"),
}

# The exit code of each verdict (the module's docstring has the others).
STATUS_EXIT = {"ok": 0, "refuse": 1, "hold": 2}
EXIT_UNREADABLE, EXIT_BUG = 3, 4

OWNERS_KEYS = ["t", "github"]
VERSION_KEYS = ["t", "vers", "url", "sha256", "size", "crates", "requires", "rattle", "description", "license", "repository"]
VERSION_REQUIRED = ["t", "vers", "url", "sha256", "size", "crates", "requires", "license"]
YANK_KEYS = ["t", "vers", "reason"]
UNYANK_KEYS = ["t", "vers"]

# `[0-9]`, never `\d`, which takes other scripts' digits. A number has at most 9 digits: well inside Starlark's range.
_NUMBER = r"(?:0|[1-9][0-9]{0,8})"
_VERS = re.compile(r"%s(?:\.%s){2}" % (_NUMBER, _NUMBER))
_SHA256 = re.compile(r"[0-9a-f]{64}")
_NAME = re.compile(r"[a-z][a-z0-9]*")
_LOGIN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,38}")
_COMMIT = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")
_CRATE_TAIL = re.compile(r"[a-z0-9_]*")
_URL = re.compile(r"https://([A-Za-z0-9.-]+)(?::([0-9]{1,5}))?(/[A-Za-z0-9._~:/?@!$&'()*+,;=%-]*)?")
_PERCENT = re.compile(r"%(?![0-9A-Fa-f]{2})|%[01][0-9A-Fa-f]")
_PACKAGE_PATH = re.compile(r"packages/([^/]*)/([^/]*)")
# Characters that no text of a record may have: controls, format controls (zero width, direction), line and
# paragraph separators, surrogates, private use, tags and non-characters. Listed by range, not by Unicode category,
# so that a newer Python gives the same verdict.
_BAD_TEXT = re.compile(
    "[\u0000-\u001f\u007f-\u009f\u00ad\u061c\u180e\u200b-\u200f\u2028-\u202e\u2060-\u206f\ufeff\ufff9-\ufffb"
    "\ud800-\udfff\ue000-\uf8ff\ufdd0-\ufdef\U000e0000-\U000e007f\U000f0000-\U0010ffff"
    + "".join(chr(plane * 0x10000 + low) for plane in range(17) for low in (0xfffe, 0xffff)) + "]"
)
# Names that Windows cannot have as a file name, with or without an extension.
_WINDOWS_DEVICES = frozenset(["con", "prn", "aux", "nul"] + ["com%d" % n for n in range(10)] + ["lpt%d" % n for n in range(10)])
_ALPHABET = "abcdefghijklmnopqrstuvwxyz0123456789"


class Stop(Exception):
    """A verdict that is not `ok`: a code of CODES and the words that name the file, line or field."""

    def __init__(self, status, code, detail):
        super().__init__(code, detail)
        self.status, self.code, self.detail = status, code, detail


def refuse(code, detail):
    return Stop("refuse", code, detail)


def hold(code, detail):
    return Stop("hold", code, detail)


def q(value, limit=48):
    """Text from the input as a quoted JSON string, cut short, with every non-ASCII character and every backtick
    escaped. The backtick is escaped so that the text cannot close a fenced code block that a reason is shown in."""
    text = value if isinstance(value, str) else repr(value)
    cut = text[:limit]
    return json.dumps(cut).replace("`", "\\u0060") + ("..." if len(text) > limit else "")


# ---------------------------------------------------------------------------------------------------------------------
# JSON, read strictly.


class _Bad(Exception):
    def __init__(self, code, detail):
        super().__init__(code, detail)
        self.code, self.detail = code, detail


def _pairs(items):
    found = {}
    for key, value in items:
        if key in found:
            raise _Bad("json-duplicate-key", "the key %s is there twice" % q(key))
        found[key] = value
    return found


def _no_float(text):
    raise _Bad("json-number", "the number %s is not a whole number" % q(text))


def _whole(text):
    if len(text.lstrip("-")) > MOST_DIGITS:
        raise _Bad("json-number", "the number %s has more than %d digits" % (q(text), MOST_DIGITS))
    return int(text)


def _no_constant(text):
    raise _Bad("json-constant", "%s is not a number" % q(text))


_DECODER = json.JSONDecoder(object_pairs_hook=_pairs, parse_float=_no_float, parse_int=_whole, parse_constant=_no_constant)


def _deepest(text):
    """How deeply brackets nest in a JSON text, not counting those inside strings."""
    depth = deepest = 0
    in_string = escaped = False
    for char in text:
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
        elif char == '"':
            in_string = True
        elif char in "[{":
            depth += 1
            deepest = max(deepest, depth)
        elif char in "]}":
            depth -= 1
    return deepest


def loads(text, most_depth=MOST_DEPTH):
    """The one JSON value that `text` is. Duplicate keys, NaN, floats, huge numbers, deep nesting and any data after
    the value raise `_Bad` with the code that says which."""
    if _deepest(text) > most_depth:
        raise _Bad("json-depth", "the JSON nests more than %d levels" % most_depth)
    try:
        value, end = _DECODER.raw_decode(text)
    except RecursionError:
        raise _Bad("json-depth", "the JSON nests too deeply") from None
    except ValueError as error:
        raise _Bad("json-syntax", "this is not JSON: %s at character %d" % (error.msg, error.pos + 1)) from None
    if end != len(text):
        raise _Bad("json-trailing", "data follows the JSON value, from character %d" % (end + 1))
    return value


def dumps(record):
    """A record as the RFC writes it: `json.dumps(record, separators=(",", ":"), ensure_ascii=False)`."""
    return json.dumps(record, separators=(",", ":"), ensure_ascii=False)


# ---------------------------------------------------------------------------------------------------------------------
# The fields of a record.


def _keys(value, order, required, where):
    for key in value:
        if key not in order:
            raise refuse("key-unknown", "%s has the key %s, which a `%s` record does not have" % (where, q(key), value["t"]))
    for key in required:
        if key not in value:
            raise refuse("key-missing", "%s has no `%s`" % (where, key))
    if list(value) != [key for key in order if key in value]:
        raise refuse("key-order", "%s has its keys in the order %s, and the RFC's table has %s" % (
            where, ",".join(q(k) for k in value), ",".join(q(k) for k in order if k in value)))


def _whole_number(value, low, high, code, field, where):
    if type(value) is not int:
        raise refuse("field-type", "%s: `%s` has to be a whole number" % (where, field))
    if not low <= value <= high:
        raise refuse(code, "%s: `%s` is %d, and has to be from %d to %d" % (where, field, value, low, high))
    return value


def _string(value, field, where):
    if type(value) is not str:
        raise refuse("field-type", "%s: `%s` has to be text" % (where, field))
    return value


def _text(value, field, where, least=1, most=MOST_TEXT):
    text = _string(value, field, where)
    if not least <= len(text) <= most:
        raise refuse("text-form", "%s: `%s` has %d characters, and has to have %d to %d" % (where, field, len(text), least, most))
    if _BAD_TEXT.search(text):
        raise refuse("text-form", "%s: `%s` has a control, invisible or private character" % (where, field))
    if text != text.strip():
        raise refuse("text-form", "%s: `%s` starts or ends with a space" % (where, field))
    return text


def _vers(value, field, where):
    text = _string(value, field, where)
    if not _VERS.fullmatch(text):
        raise refuse("vers-form", "%s: `%s` is %s, and has to be three numbers without leading zeros, like \"0.1.0\"" % (where, field, q(text)))
    return text


def _sha256(value, where):
    text = _string(value, "sha256", where)
    if not _SHA256.fullmatch(text):
        raise refuse("sha256-form", "%s: `sha256` has to be 64 lowercase hex digits, not %s" % (where, q(text)))
    return text


def _url(value, field, where):
    text = _string(value, field, where)
    problem = _url_problem(text)
    if problem:
        raise refuse("url-form", "%s: `%s` %s: %s" % (where, field, problem, q(text)))
    return text


def _url_problem(text):
    """Why this is not a URL that the index takes, or None. Only its form: whether the host is safe to fetch is V4."""
    if len(text) > MOST_URL:
        return "is longer than %d characters" % MOST_URL
    found = _URL.fullmatch(text)
    if not found:
        return "has to be https:// and a host, with no user name, no fragment and only the characters of a URL"
    host, port, path = found.groups()
    labels = host.split(".")
    if len(labels) < 2 or any(not it or len(it) > 63 or it[0] == "-" or it[-1] == "-" for it in labels) or len(host) > 253:
        return "has a host that is not a domain name with a dot in it"
    if not labels[-1][0].isalpha():
        return "has a host that looks like an IP address"
    if port is not None and not 1 <= int(port) <= 65535:
        return "has a port out of range"
    if path:
        if _PERCENT.search(path):
            return "has a broken or control percent escape"
        if any(it in (".", "..") for it in path.split("?")[0].split("/")):
            return "has a path with a `.` or `..` part"
    return None


def _license(value, where):
    text = _string(value, "license", where)
    if not 1 <= len(text) <= MOST_LICENSE or not _spdx(text):
        raise refuse("license-form", "%s: `license` is %s, and has to be an SPDX expression like \"Apache-2.0 OR MIT\"" % (where, q(text)))
    return text


def _spdx(text):
    """Whether `text` has the form of an SPDX license expression: ids, `+`, `WITH`, `AND`, `OR`, brackets, single
    spaces. Whether an id is on the SPDX list is not asked: the list changes."""
    tokens = re.findall(r"\(|\)| |[A-Za-z0-9.:+-]+", text)
    if "".join(tokens) != text:
        return False
    words = [it for it in tokens if it != " "]
    rebuilt = ""
    for index, word in enumerate(words):
        if index and words[index - 1] != "(" and word != ")":
            rebuilt += " "
        rebuilt += word
    if rebuilt != text:
        return False
    position = 0
    depth = 0

    def simple():
        nonlocal position
        if position >= len(words) or words[position] in ("(", ")", "AND", "OR", "WITH"):
            return False
        word = words[position]
        position += 1
        if word.startswith("DocumentRef-"):
            reference, _, rest = word.partition(":")
            return bool(re.fullmatch(r"DocumentRef-[A-Za-z0-9.-]+", reference) and re.fullmatch(r"LicenseRef-[A-Za-z0-9.-]+", rest))
        if word.startswith("LicenseRef-"):
            return bool(re.fullmatch(r"LicenseRef-[A-Za-z0-9.-]+", word))
        return bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]*\+?", word))

    def term():
        nonlocal position, depth
        if position < len(words) and words[position] == "(":
            position += 1
            depth += 1
            if depth > 8 or not expression() or position >= len(words) or words[position] != ")":
                return False
            position += 1
            depth -= 1
            return True
        if not simple():
            return False
        if position < len(words) and words[position] == "WITH":
            position += 1
            if position >= len(words) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]*", words[position]) or words[position] in ("AND", "OR"):
                return False
            position += 1
        return True

    def expression():
        nonlocal position
        if not term():
            return False
        while position < len(words) and words[position] in ("AND", "OR"):
            position += 1
            if not term():
                return False
        return True

    return expression() and position == len(words)


def _owners_list(value, where):
    if type(value) is not list:
        raise refuse("field-type", "%s: `github` has to be a list" % where)
    if not value:
        raise refuse("owners-empty", "%s: `github` is empty, and a package needs an owner" % where)
    seen_ids, seen_logins = set(), set()
    for number, entry in enumerate(value, 1):
        here = "%s: entry %d of `github`" % (where, number)
        if type(entry) is not dict:
            raise refuse("owners-form", "%s is not an object" % here)
        if list(entry) != ["id", "login"]:
            raise refuse("owners-form", "%s has the keys %s, and has to have exactly \"id\" and \"login\", in that order" % (
                here, ",".join(q(k) for k in entry)))
        if type(entry["id"]) is not int:
            raise refuse("owners-form", "%s: `id` has to be a whole number" % here)
        _whole_number(entry["id"], 1, MOST_ID, "owners-form", "id", here)
        login = _string(entry["login"], "login", here)
        if not _LOGIN.fullmatch(login):
            raise refuse("owners-form", "%s has the login %s, and a login has 1 to 39 letters, digits, dashes and underscores" % (here, q(login)))
        if entry["id"] in seen_ids or login.lower() in seen_logins:
            raise refuse("owners-form", "%s names an account that is in the list already" % here)
        seen_ids.add(entry["id"])
        seen_logins.add(login.lower())
    return value


def _crate_ok(crate, name):
    """buzztail.bzl: a crate is named `NAME`, or `NAME_` and more lowercase letters, digits and underscores."""
    return crate == name or (crate.startswith(name + "_") and _CRATE_TAIL.fullmatch(crate[len(name) + 1:]) is not None)


def _crates(value, name, where):
    if type(value) is not list or not value or any(type(it) is not str for it in value):
        raise refuse("crates-form", "%s: `crates` has to be a list of one or more crate names" % where)
    for crate in value:
        if len(crate) > 64 or not _crate_ok(crate, name):
            raise refuse("crates-form", "%s: the crate %s has to be named %s, or %s and more lowercase letters, digits and underscores" % (
                where, q(crate), q(name), q(name + "_")))
    if value != sorted(set(value)):
        raise refuse("crates-form", "%s: `crates` has to be sorted, with no name twice" % where)
    return value


def _requires(value, name, where):
    if type(value) is not dict:
        raise refuse("requires-form", "%s: `requires` has to be an object" % where)
    for key, version in value.items():
        if not _NAME.fullmatch(key) or len(key) > LONGEST_NAME or key == name:
            raise refuse("requires-form", "%s: `requires` has the name %s, and has to name other packages" % (where, q(key)))
        if type(version) is not str or not _VERS.fullmatch(version):
            raise refuse("requires-form", "%s: `requires` asks for %s of %s, and has to ask for a version like \"0.1.0\"" % (where, q(version), q(key)))
    if list(value) != sorted(value):
        raise refuse("requires-form", "%s: `requires` has to be sorted by name" % where)
    return value


def check_record(value, name, where):
    """The record `value` (a parsed line) of the package `name`, or a refusal. It is the same dictionary, since the
    JSON reader has made a new one and key order is part of what is checked."""
    if type(value) is not dict:
        raise refuse("not-object", "%s is not a JSON object" % where)
    kind = value.get("t")
    if list(value)[:1] != ["t"] or type(kind) is not str or kind not in ("owners", "version", "yank", "unyank"):
        raise refuse("record-type", "%s has no `t` first, or has %s, and `t` is one of owners, version, yank and unyank" % (where, q(kind)))
    if kind == "owners":
        _keys(value, OWNERS_KEYS, OWNERS_KEYS, where)
        _owners_list(value["github"], where)
    elif kind == "version":
        _keys(value, VERSION_KEYS, VERSION_REQUIRED, where)
        _vers(value["vers"], "vers", where)
        _url(value["url"], "url", where)
        _sha256(value["sha256"], where)
        _whole_number(value["size"], LEAST_ARCHIVE, MOST_ARCHIVE, "size-range", "size", where)
        _crates(value["crates"], name, where)
        _requires(value["requires"], name, where)
        if "rattle" in value:
            commit = _string(value["rattle"], "rattle", where)
            if not _COMMIT.fullmatch(commit):
                raise refuse("rattle-form", "%s: `rattle` is %s, and has to be a commit of 40 or 64 lowercase hex digits" % (where, q(commit)))
        if "description" in value:
            _text(value["description"], "description", where)
        _license(value["license"], where)
        if "repository" in value:
            _url(value["repository"], "repository", where)
    elif kind == "yank":
        _keys(value, YANK_KEYS, YANK_KEYS, where)
        _vers(value["vers"], "vers", where)
        _text(value["reason"], "reason", where)
    else:
        _keys(value, UNYANK_KEYS, UNYANK_KEYS, where)
        _vers(value["vers"], "vers", where)
    return value


def line_bytes(record):
    """The line of a record, with its newline, as the RFC says the builder writes it."""
    return (dumps(record) + "\n").encode("utf-8")


# ---------------------------------------------------------------------------------------------------------------------
# A package file.


class State:
    """What the lines of a package file say so far."""

    def __init__(self):
        self.records = []  # the validated records, in order
        self.owners = []  # the latest `owners` list
        self.versions = {}  # vers -> its record
        self.yanked = set()

    def add(self, record, where):
        kind = record["t"]
        if not self.records and kind != "owners":
            raise refuse("first-record", "%s is a `%s` record, and the first line of a file has to be `owners`" % (where, kind))
        if kind == "owners":
            self.owners = record["github"]
        elif kind == "version":
            if record["vers"] in self.versions:
                raise refuse("version-duplicate", "%s: the version %s has a record already" % (where, q(record["vers"])))
            self.versions[record["vers"]] = record
        else:
            if record["vers"] not in self.versions:
                raise refuse("yank-unknown", "%s: %s has no `version` record before this line" % (where, q(record["vers"])))
            if (kind == "yank") == (record["vers"] in self.yanked):
                raise refuse("yank-state", "%s: the version %s is %s" % (
                    where, q(record["vers"]), "yanked already" if kind == "yank" else "not yanked, so there is nothing to undo"))
            (self.yanked.add if kind == "yank" else self.yanked.discard)(record["vers"])
        self.records.append(record)


def parse_line(raw, name, where):
    """One line (bytes, without its newline) as a validated record."""
    if raw == b"":
        raise refuse("blank-line", "%s is empty, and a package file has no blank line" % where)
    if len(raw) > MOST_RECORD:
        raise refuse("record-size", "%s has %d bytes, and a record has at most %d" % (where, len(raw), MOST_RECORD))
    if raw.startswith(b"\xef\xbb\xbf"):
        raise refuse("bom", "%s starts with a byte order mark" % where)
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as error:
        raise refuse("utf8", "%s is not UTF-8 (byte %d)" % (where, error.start + 1)) from None
    if "\r" in text:
        raise refuse("crlf", "%s has a carriage return, and lines end in \\n alone" % where)
    try:
        value = loads(text)
    except _Bad as bad:
        raise refuse(bad.code, "%s: %s" % (where, bad.detail)) from None
    record = check_record(value, name, where)
    if dumps(record) != text:
        raise refuse("not-canonical", "%s is not the compact form: it has to read %s" % (where, q(dumps(record), 120)))
    return record


def parse_file(data, name, where):
    """A whole package file as a State, or the first refusal."""
    if len(data) > MOST_FILE:
        raise refuse("file-size", "%s has %d bytes, and a package file has at most %d" % (where, len(data), MOST_FILE))
    if not data:
        raise refuse("file-empty", "%s has no bytes" % where)
    if data.startswith(b"\xef\xbb\xbf"):
        raise refuse("bom", "%s starts with a byte order mark" % where)
    if not data.endswith(b"\n"):
        raise refuse("final-newline", "%s does not end in a newline" % where)
    state = State()
    for number, raw in enumerate(data.split(b"\n")[:-1], 1):
        here = "%s line %d" % (where, number)
        state.add(parse_line(raw, name, here), here)
    return state


# ---------------------------------------------------------------------------------------------------------------------
# Folder trees, read without following a link.


class MemTree:
    """A tree held in memory: path ("packages/ht/http.json") -> bytes, or (bytes, executable). For tests."""

    def __init__(self, files):
        self._data = {}
        self.files = {}
        for path, content in files.items():
            data, executable = content if isinstance(content, tuple) else (content, False)
            self._data[path] = data
            self.files[path] = (len(data), bool(executable))

    def read(self, path, limit):
        return self._data[path][:limit]

    def chunks(self, path):
        yield self._data[path]


class DirTree:
    """A folder on disk. It lists every file below it once, and refuses a link or any file that is not a plain file,
    a tree of more than MOST_TREE_FILES files, or one deeper than MOST_TREE_DEPTH. A top-level `.git` is ignored."""

    def __init__(self, root):
        self.root = os.fspath(root)
        self.files = {}
        if not os.path.isdir(self.root):
            raise NotADirectoryError(self.root)
        pending = [("", self.root, 0)]
        while pending:
            prefix, folder, depth = pending.pop()
            with os.scandir(folder) as entries:
                for entry in entries:
                    if not prefix and entry.name == ".git":
                        continue
                    path = prefix + entry.name
                    info = entry.stat(follow_symlinks=False)
                    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0):
                        raise refuse("tree-special", "%s is a link, which an index has none of" % q(path))
                    if stat.S_ISDIR(info.st_mode):
                        if depth + 1 > MOST_TREE_DEPTH:
                            raise refuse("tree-limit", "%s is more than %d folders deep" % (q(path), MOST_TREE_DEPTH))
                        pending.append((path + "/", entry.path, depth + 1))
                    elif stat.S_ISREG(info.st_mode):
                        if len(self.files) >= MOST_TREE_FILES:
                            raise refuse("tree-limit", "the tree %s has more than %d files" % (q(self.root), MOST_TREE_FILES))
                        self.files[path] = (info.st_size, bool(info.st_mode & 0o111))
                    else:
                        raise refuse("tree-special", "%s is not a plain file" % q(path))

    def _open(self, path):
        flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
        handle = os.open(os.path.join(self.root, *path.split("/")), flags)
        if not stat.S_ISREG(os.fstat(handle).st_mode):
            os.close(handle)
            raise refuse("tree-special", "%s is not a plain file" % q(path))
        return os.fdopen(handle, "rb")

    def read(self, path, limit):
        with self._open(path) as file:
            return file.read(limit)

    def chunks(self, path):
        with self._open(path) as file:
            while True:
                piece = file.read(1 << 16)
                if not piece:
                    return
                yield piece


def _same_bytes(old, new, path):
    a, b = old.chunks(path), new.chunks(path)
    left = right = b""
    while True:
        while len(left) < 65536:
            piece = next(a, b"")
            if not piece:
                break
            left += piece
        while len(right) < 65536:
            piece = next(b, b"")
            if not piece:
                break
            right += piece
        if not left and not right:
            return True
        size = min(len(left), len(right))
        if size == 0 or left[:size] != right[:size]:
            return False
        left, right = left[size:], right[size:]


def changes(old, new):
    """The files that differ between two trees, as sorted (path, kind) with kind added, deleted, changed or mode."""
    found = []
    for path in sorted(set(old.files) | set(new.files)):
        before, after = old.files.get(path), new.files.get(path)
        if before is None:
            found.append((path, "added"))
        elif after is None:
            found.append((path, "deleted"))
        elif before[0] != after[0] or not _same_bytes(old, new, path):
            found.append((path, "changed"))
        elif before[1] != after[1]:
            found.append((path, "mode"))
    return found


# ---------------------------------------------------------------------------------------------------------------------
# Names (V2).


def confusable_key(name):
    """`0` read as `o`, `1` as `l`, `rn` as `m` (RFC, V2)."""
    return name.replace("0", "o").replace("1", "l").replace("rn", "m")


def _neighbors(name):
    """Every name one edit away: a letter dropped, added or changed, or two neighbors swapped."""
    found = set()
    for index in range(len(name) + 1):
        for letter in _ALPHABET:
            found.add(name[:index] + letter + name[index:])
    for index in range(len(name)):
        found.add(name[:index] + name[index + 1:])
        for letter in _ALPHABET:
            found.add(name[:index] + letter + name[index + 1:])
        if index + 1 < len(name):
            found.add(name[:index] + name[index + 1] + name[index] + name[index + 2:])
    found.discard(name)
    return found


def package_name(path):
    """The name that a path `packages/XX/NAME.json` gives, or None when the path has no such shape. The folder
    has to be the name's first two letters."""
    found = _PACKAGE_PATH.fullmatch(path)
    if not found or not found.group(2).endswith(".json"):
        return None
    name = found.group(2)[:-5]
    if not _NAME.fullmatch(name) or len(name) > LONGEST_NAME or found.group(1) != name[:2]:
        return None
    return name


def read_reserved(tree):
    """The names of reserved.txt: one per line, `\\n`, no blank line."""
    if "reserved.txt" not in tree.files:
        raise refuse("reserved-invalid", "the index has no reserved.txt")
    data = tree.read("reserved.txt", MOST_FILE + 1)
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise refuse("reserved-invalid", "reserved.txt is not UTF-8") from None
    if len(data) > MOST_FILE or not text.endswith("\n") and text:
        raise refuse("reserved-invalid", "reserved.txt is too large or does not end in a newline")
    names = text.split("\n")[:-1]
    for number, name in enumerate(names, 1):
        if not _NAME.fullmatch(name) or len(name) > LONGEST_NAME:
            raise refuse("reserved-invalid", "reserved.txt line %d is %s, and has to be a name" % (number, q(name)))
    return names


def _all_names(tree):
    return sorted(filter(None, (package_name(path) for path in tree.files)))


def check_name(name, others, reserved):
    """V2 for a new `name`, given the names that exist and the reserved ones. Returns nothing, or raises."""
    if not _NAME.fullmatch(name) or not SHORTEST_NAME <= len(name) <= LONGEST_NAME:
        raise refuse("name-form", "the name %s is not %d to %d lowercase letters and digits, starting with a letter" % (
            q(name), SHORTEST_NAME, LONGEST_NAME))
    if name in reserved or name in _WINDOWS_DEVICES:
        raise refuse("name-reserved", "the name %s is reserved" % q(name))
    key = confusable_key(name)
    for other in list(reserved) + list(others):
        if confusable_key(other) == key:
            raise refuse("name-confusable", "the name %s reads like the %s %s, whose confusable key is the same, %s" % (
                q(name), "reserved name" if other in reserved else "name", q(other), q(key)))
    close = _neighbors(name) & (set(reserved) | set(others))
    if close:
        raise hold("name-near", "the name %s is one edit from %s, so a maintainer decides" % (q(name), q(sorted(close)[0])))


# ---------------------------------------------------------------------------------------------------------------------
# The change (V1 to V3).


class Verdict:
    def __init__(self, status, code, detail):
        self.status, self.code, self.detail = status, code, detail

    def as_dict(self):
        return {"status": self.status, "code": self.code, "rule": CODES[self.code][0] if self.code else "", "detail": self.detail}

    def line(self):
        if self.status == "ok":
            return "ok: %s" % self.detail
        return "%s %s: %s" % (self.status, self.code, self.detail)


def _added_kinds(old_exists, added):
    kinds = [it["t"] for it in added]
    allowed = [["owners", "version"]] if not old_exists else [["version"], ["yank"], ["unyank"], ["owners"]]
    if kinds not in allowed:
        wanted = "owners and version, for a new name" if not old_exists else "one `version`, one `yank`, one `unyank` or one `owners`"
        raise refuse("lines-combo", "the change adds %s, and an allowed change adds %s" % (
            "no line" if not kinds else ", ".join(kinds), wanted))


def _check_owner_record(record, old_owners, author, approved, where):
    """V3 for an added `owners` record that changes the owners of a package that exists."""
    before = {it["id"]: it["login"] for it in old_owners}
    after = {it["id"]: it["login"] for it in record["github"]}
    if before == after:
        raise refuse("owners-same", "%s changes nothing" % where)
    for ident in before.keys() & after.keys():
        if before[ident] != after[ident]:
            raise refuse("owners-login", "%s changes the login of the owner %d from %s to %s" % (where, ident, q(before[ident]), q(after[ident])))
    removed = sorted(before.keys() - after.keys())
    added = sorted(after.keys() - before.keys())
    if any(it != author for it in removed):
        raise hold("owners-remove", "%s removes %s, and only the author may remove themselves" % (where, q(", ".join(str(it) for it in removed if it != author))))
    missing = [it for it in added if it not in approved]
    if missing:
        raise hold("owners-approval", "%s adds the account %d, which has not approved the pull request" % (where, missing[0]))


def check(old, new, *, author, approved=(), recent_new_names=None, author_login=None):
    """V1 to V3 for the change from index tree `old` to `new`. Returns a Verdict. The arguments are what the bot knows
    and the folders do not: the author's numeric GitHub id, the ids that approved the pull request, and how many new
    names the author added in the last 24 hours (needed when this adds one). Raises ValueError for a bad argument."""
    if type(author) is not int or not 1 <= author <= MOST_ID:
        raise ValueError("author has to be a numeric GitHub id")
    approved = frozenset(approved)
    try:
        return _check(old, new, author, approved, recent_new_names, author_login)
    except Stop as stop:
        return Verdict(stop.status, stop.code, stop.detail)


def _check(old, new, author, approved, recent_new_names, author_login):
    found = changes(old, new)
    if not found:
        raise refuse("no-change", "the two trees are the same")
    if len(found) > 1:
        raise refuse("change-count", "%d files changed, and exactly one file of packages/ may: %s" % (
            len(found), ", ".join(q(path, 60) for path, _ in found[:3]) + (", ..." if len(found) > 3 else "")))
    path, kind = found[0]
    if kind == "deleted":
        raise refuse("file-deleted", "%s is deleted, and a package file is never deleted" % q(path, 80))
    if kind == "mode":
        raise refuse("file-mode", "%s has the same bytes and another executable bit" % q(path, 80))
    shape = _PACKAGE_PATH.fullmatch(path)
    if not shape or not shape.group(2).endswith(".json"):
        raise refuse("path-form", "the changed file %s is not packages/XX/NAME.json" % q(path, 80))
    name = shape.group(2)[:-5]
    if not _NAME.fullmatch(name) or not SHORTEST_NAME <= len(name) <= LONGEST_NAME:
        raise refuse("name-form", "the name %s in the path is not %d to %d lowercase letters and digits, starting with a letter" % (
            q(name), SHORTEST_NAME, LONGEST_NAME))
    if shape.group(1) != name[:2]:
        raise refuse("path-form", "the changed file %s is in the folder %s, and it has to be %s, the first two letters of the name" % (
            q(path, 80), q(shape.group(1)), q(name[:2])))
    where = path
    exists = path in old.files
    if exists:
        if old.files[path][0] > MOST_FILE:
            raise refuse("file-size", "%s at main has more than %d bytes" % (path, MOST_FILE))
        old_data = old.read(path, MOST_FILE + 1)
        try:
            old_state = parse_file(old_data, name, "%s at main" % path)
        except Stop as stop:
            raise Stop(stop.status, stop.code, "the index itself is not valid: " + stop.detail) from None
    else:
        old_data, old_state = b"", State()
    if new.files[path][0] > MOST_FILE:
        raise refuse("file-size", "%s has more than %d bytes" % (path, MOST_FILE))
    new_data = new.read(path, MOST_FILE + 1)
    if not new_data.startswith(old_data):
        raise refuse("not-append", "%s does not begin with the %d bytes that it has at main" % (path, len(old_data)))
    new_state = parse_file(new_data, name, where)
    added = new_state.records[len(old_state.records):]
    _added_kinds(exists, added)

    # V2, for a name that is new.
    if not exists:
        if recent_new_names is None:
            raise ValueError("the change adds a new name, so recent_new_names (--recent-new-names) is needed")
        if recent_new_names >= MOST_NEW_NAMES:
            raise refuse("name-rate", "this account added %d new names in 24 hours, and may add %d" % (recent_new_names, MOST_NEW_NAMES))
        check_name(name, [it for it in _all_names(old) if it != name], read_reserved(old))

    # V3.
    if not exists:
        first = added[0]["github"]
        if len(first) != 1 or first[0]["id"] != author:
            raise refuse("owner-author", "%s: the first `owners` of a new name has to name the author, %d, alone" % (where, author))
        if author_login is not None and first[0]["login"].lower() != author_login.lower():
            raise refuse("owner-author", "%s: the login %s is not the author's, %s" % (where, q(first[0]["login"]), q(author_login)))
        return Verdict("ok", "", "the new package %s, owned by %d, with its first version %s" % (name, author, added[1]["vers"]))
    if author not in {it["id"] for it in old_state.owners}:
        raise refuse("owner-author", "%s: the author, %d, is not an owner of the package at main" % (where, author))
    record = added[0]
    if record["t"] == "owners":
        _check_owner_record(record, old_state.owners, author, approved, where)
        return Verdict("ok", "", "a new `owners` record for %s" % name)
    return Verdict("ok", "", "a `%s` record of %s for %s" % (record["t"], record["vers"], name))


def lint(tree):
    """A whole index on its own: every file under packages/ is valid, its names are, and no two names are confusable."""
    reserved = read_reserved(tree)
    names = {}
    for path in sorted(tree.files):
        if not path.startswith("packages/"):
            continue
        name = package_name(path)
        if name is None:
            raise refuse("path-form", "the file %s is not packages/XX/NAME.json" % q(path, 80))
        if not SHORTEST_NAME <= len(name) <= LONGEST_NAME:
            raise refuse("name-form", "the name %s is not %d to %d characters" % (q(name), SHORTEST_NAME, LONGEST_NAME))
        if name in reserved or name in _WINDOWS_DEVICES:
            raise refuse("name-reserved", "the name %s is reserved" % q(name))
        state = parse_file(tree.read(path, MOST_FILE + 1), name, path)
        names[name] = state
    keys = {}
    for other in list(reserved) + sorted(names):
        key = confusable_key(other)
        if key in keys and keys[key] != other:
            raise refuse("name-confusable", "the names %s and %s have the same confusable key" % (q(keys[key]), q(other)))
        keys[key] = other
    return Verdict("ok", "", "%d packages, %d versions" % (len(names), sum(len(it.versions) for it in names.values())))


# ---------------------------------------------------------------------------------------------------------------------
# The record builder.


def read_manifest(text):
    """A manifest (the `buzztail.json` of an archive) as a dictionary, read strictly."""
    try:
        if text.startswith("\ufeff"):
            raise refuse("bom", "the manifest starts with a byte order mark")
        value = loads(text.strip(" \t\r\n"), MOST_MANIFEST_DEPTH)
    except _Bad as bad:
        raise refuse(bad.code, "the manifest: " + bad.detail) from None
    if type(value) is not dict:
        raise refuse("manifest-form", "the manifest is not a JSON object")
    return value


def build_version(manifest, *, url, sha256, size, license, description=None, repository=None):
    """The index line (bytes, with its newline) of one version. `manifest` is what the archive's buzztail.json says,
    as buzztail.bzl reads it (its keys are name, version, crates and rattle, plus `requires`, which the RFC for
    packages adds in its step 3). The rest is what the author gives. The line is checked by the validator's own
    rules before it is returned, so that the builder cannot write a line that the validator refuses."""
    if type(manifest) is not dict:
        raise refuse("manifest-form", "the manifest is not a JSON object")
    for key in manifest:
        if key not in ("name", "version", "crates", "requires", "rattle"):
            raise refuse("manifest-form", "the manifest has the key %s, which buzztail.bzl does not take" % q(key))
    for key in ("name", "version", "crates"):
        if key not in manifest:
            raise refuse("manifest-form", "the manifest has no `%s`" % key)
    name = manifest["name"]
    if type(name) is not str or not _NAME.fullmatch(name) or not SHORTEST_NAME <= len(name) <= LONGEST_NAME:
        raise refuse("manifest-name", "the manifest's name %s is not %d to %d lowercase letters and digits, starting with a letter" % (
            q(name), SHORTEST_NAME, LONGEST_NAME))
    crates = manifest["crates"]
    if type(crates) is not dict or not crates:
        raise refuse("manifest-form", "`crates` of the manifest has to be an object with at least one crate")
    record = {"t": "version", "vers": manifest["version"], "url": url, "sha256": sha256, "size": size,
              "crates": sorted(crates), "requires": manifest.get("requires", {})}
    if type(record["requires"]) is dict:
        record["requires"] = {key: record["requires"][key] for key in sorted(record["requires"])}
    if "rattle" in manifest:
        record["rattle"] = manifest["rattle"]
    if description is not None:
        record["description"] = description
    record["license"] = license
    if repository is not None:
        record["repository"] = repository
    check_record(record, name, "the record of %s" % q(name))
    return line_bytes(record)


def build_owners(accounts):
    """An `owners` line from a list of (id, login)."""
    record = {"t": "owners", "github": [{"id": ident, "login": login} for ident, login in accounts]}
    check_record(record, "x", "the `owners` record")
    return line_bytes(record)


def build_yank(vers, reason):
    record = {"t": "yank", "vers": vers, "reason": reason}
    check_record(record, "x", "the `yank` record")
    return line_bytes(record)


def build_unyank(vers):
    record = {"t": "unyank", "vers": vers}
    check_record(record, "x", "the `unyank` record")
    return line_bytes(record)


# ---------------------------------------------------------------------------------------------------------------------
# The command line.


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        sys.stderr.write("buzztail_index: %s\n" % message)
        sys.exit(EXIT_UNREADABLE)


def _number(text):
    if not re.fullmatch(r"[0-9]{1,18}", text):
        raise argparse.ArgumentTypeError("%r is not a whole number" % text)
    return int(text)


def explain():
    width = max(len(code) for code in CODES)
    return "\n".join("%-*s  %-5s %-6s %s" % (width, code, rule, status, words) for code, (rule, status, words) in CODES.items())


def _print(verdict, as_json):
    if as_json:
        print(json.dumps(verdict.as_dict(), ensure_ascii=True, separators=(",", ":")))
    else:
        print(verdict.line())
    return STATUS_EXIT[verdict.status]


def main(argv=None):
    parser = _Parser(prog="buzztail_index.py", description="The Buzztail package index: validator V1 to V3 and record builder.")
    parser.add_argument("--explain", action="store_true", help="print every reason code with its rule and words")
    sub = parser.add_subparsers(dest="command")
    p = sub.add_parser("check", help="V1 to V3 for the change from OLD to NEW")
    p.add_argument("old")
    p.add_argument("new")
    p.add_argument("--author", type=_number, required=True)
    p.add_argument("--approved", type=_number, action="append", default=[])
    p.add_argument("--recent-new-names", type=_number)
    p.add_argument("--author-login")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("lint", help="check a whole index folder")
    p.add_argument("index")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("build", help="the index line of a version, from its manifest")
    p.add_argument("manifest")
    p.add_argument("--url", required=True)
    p.add_argument("--sha256", required=True)
    p.add_argument("--size", type=_number, required=True)
    p.add_argument("--license", required=True)
    p.add_argument("--description")
    p.add_argument("--repository")
    args = parser.parse_args(argv)
    if args.explain:
        print(explain())
        return 0
    if args.command is None:
        parser.error("say check, lint or build, or --explain")
    try:
        if args.command == "build":
            with open(args.manifest, "rb") as file:
                data = file.read(MOST_MANIFEST + 1)
            if len(data) > MOST_MANIFEST:
                raise refuse("manifest-form", "the manifest has more than %d bytes" % MOST_MANIFEST)
            try:
                text = data.decode("utf-8")
            except UnicodeDecodeError:
                raise refuse("utf8", "the manifest is not UTF-8") from None
            line = build_version(read_manifest(text), url=args.url, sha256=args.sha256, size=args.size, license=args.license,
                                 description=args.description, repository=args.repository)
            sys.stdout.buffer.write(line)
            sys.stdout.buffer.flush()
            return 0
        if args.command == "lint":
            return _print(lint(DirTree(args.index)), args.json)
        return _print(check(DirTree(args.old), DirTree(args.new), author=args.author, approved=args.approved,
                            recent_new_names=args.recent_new_names, author_login=args.author_login), args.json)
    except Stop as stop:
        if args.command == "build":
            sys.stderr.write("%s %s: %s\n" % (stop.status, stop.code, stop.detail))
            return STATUS_EXIT[stop.status]
        return _print(Verdict(stop.status, stop.code, stop.detail), getattr(args, "json", False))
    except (OSError, ValueError) as error:
        sys.stderr.write("buzztail_index: cannot read the input: %s%s\n" % (type(error).__name__, ": %s" % error if isinstance(error, ValueError) else ""))
        return EXIT_UNREADABLE
    except Exception as error:  # a bug here must never look like a verdict
        sys.stderr.write("buzztail_index: internal error (%s); this is a bug, not a verdict\n" % type(error).__name__)
        return EXIT_BUG


if __name__ == "__main__":
    sys.exit(main())
