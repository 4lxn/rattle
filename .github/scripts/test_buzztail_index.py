# Copyright 2026 Open Rattle contributors
# SPDX-License-Identifier: Apache-2.0
"""Tests for buzztail_index.py: the RFC's example rebuilt byte for byte, one vector per refusal, and the hostile inputs.

The vectors are files in buzztail_index_vectors/ (see its README.md): this test is one reader of them, and
stack/buzztail will be another. Each vector runs twice, on trees in memory and on folders on disk.
"""
import contextlib
import io
import json
import os
import random
import re
import stat
import tempfile
import unittest
from pathlib import Path

import buzztail_index as B

HERE = Path(__file__).resolve().parent
VECTORS = HERE / "buzztail_index_vectors"
SOURCE = (HERE / "buzztail_index.py").read_text(encoding="utf-8")
PATH = "packages/ht/http.json"


def read_tree(folder):
    """Every file below `folder`, as {path: bytes}, with the bytes exactly as stored."""
    found = {}
    for here, _, names in os.walk(folder):
        for name in names:
            path = Path(here) / name
            found[path.relative_to(folder).as_posix()] = path.read_bytes()
    return found


VALID = read_tree(VECTORS / "valid")
CASES = json.loads((VECTORS / "cases.json").read_text(encoding="utf-8"))
BUILDS = json.loads((VECTORS / "build.json").read_text(encoding="utf-8"))


def change_files(files, change):
    """`files` ({path: bytes or (bytes, executable)}) with a vector's `change` applied, as a new dict."""
    out = dict(files)
    for path, entry in change.items():
        if entry is None:
            out.pop(path, None)
            continue
        before = out.get(path, b"")
        before, executable = before if isinstance(before, tuple) else (before, False)
        if isinstance(entry, str):
            out[path] = entry.encode("utf-8")
        elif "symlink" in entry:
            out[path] = ("symlink", entry["symlink"])
        else:
            data = before
            if "append" in entry or "append_hex" in entry:
                piece = entry["append"].encode("utf-8") if "append" in entry else bytes.fromhex(entry["append_hex"])
                data = before + piece * entry.get("repeat", 1)
            out[path] = (data, entry.get("executable", executable))
    return out


def case_trees(case):
    old = change_files(VALID, case.get("old_change", {}))
    return old, change_files(old, case["change"])


def run_mem(case):
    old, new = case_trees(case)
    return run_case(case, B.MemTree(old), B.MemTree(new))


def write_disk(root, files):
    for path, content in files.items():
        target = Path(root) / path
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, tuple) and content[0] == "symlink":
            os.symlink(content[1], target)
            continue
        data, executable = content if isinstance(content, tuple) else (content, False)
        target.write_bytes(data)
        if executable:
            target.chmod(target.stat().st_mode | stat.S_IXUSR)


def run_disk(case):
    old, new = case_trees(case)
    with tempfile.TemporaryDirectory() as tmp:
        write_disk(Path(tmp) / "old", old)
        write_disk(Path(tmp) / "new", new)
        try:
            trees = B.DirTree(Path(tmp) / "old"), B.DirTree(Path(tmp) / "new")
        except B.Stop as stop:  # a folder tree that cannot be read is refused as it is listed
            return stop.status, stop.code, stop.detail
        return run_case(case, *trees)


def run_case(case, old, new):
    """The (status, code) that the validator gives a vector's trees."""
    try:
        if case.get("command", "check") == "lint":
            verdict = B.lint(new)
        else:
            verdict = B.check(old, new, author=case["author"], approved=case.get("approved", []),
                              recent_new_names=case.get("recent_new_names"), author_login=case.get("author_login"))
    except B.Stop as stop:
        verdict = B.Verdict(stop.status, stop.code, stop.detail)
    return verdict.status, verdict.code, verdict.detail


def can_symlink():
    with tempfile.TemporaryDirectory() as tmp:
        try:
            os.symlink("x", Path(tmp) / "l")
        except (OSError, NotImplementedError):
            return False
    return True


def can_chmod():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "f"
        path.write_bytes(b"")
        path.chmod(0o755)
        return bool(path.stat().st_mode & stat.S_IXUSR)


class Vectors(unittest.TestCase):
    def test_every_case_in_memory(self):
        for case in CASES:
            if case.get("needs") in ("symlink", "disk"):
                continue
            with self.subTest(case["id"]):
                status, code, detail = run_mem(case)
                self.assertEqual((status, code), (case["expect"]["status"], case["expect"].get("code", "")), detail)

    def test_every_case_on_disk(self):
        for case in CASES:
            needs = case.get("needs")
            if (needs == "symlink" and not can_symlink()) or (needs == "mode" and not can_chmod()):
                continue
            with self.subTest(case["id"]):
                status, code, detail = run_disk(case)
                self.assertEqual((status, code), (case["expect"]["status"], case["expect"].get("code", "")), detail)

    def test_every_code_has_a_vector(self):
        covered = {it["expect"].get("code") for it in CASES} | {it["expect"].get("code") for it in BUILDS}
        self.assertEqual(sorted(set(B.CODES) - covered), [])

    def test_every_code_is_in_the_table(self):
        used = set(re.findall(r'\b(?:refuse|hold)\(\s*"([a-z0-9-]+)"', SOURCE)) | set(re.findall(r'_Bad\(\s*"([a-z0-9-]+)"', SOURCE))
        used |= set(re.findall(r'_whole_number\(.*?, "([a-z0-9-]+)", "', SOURCE))
        self.assertEqual(sorted(used - set(B.CODES)), [])
        self.assertEqual(sorted(set(B.CODES) - used), [])

    def test_each_code_has_the_status_that_its_vectors_expect(self):
        for case in CASES:
            code = case["expect"].get("code")
            if code:
                self.assertEqual(B.CODES[code][1], case["expect"]["status"], case["id"])

    def test_the_vectors_have_unique_ids_and_are_ascii(self):
        ids = [it["id"] for it in CASES]
        self.assertEqual(len(ids), len(set(ids)))
        for name in ("cases.json", "build.json"):
            (VECTORS / name).read_bytes().decode("ascii")

    def test_the_valid_index_is_the_rfc_example(self):
        lines = VALID[PATH].split(b"\n")
        self.assertEqual(len(lines), 5)
        self.assertEqual([len(it) for it in lines[:4]], [58, 304, 304, 89])
        self.assertEqual(VALID["reserved.txt"], b"rattle\nbuzztail\nantt\n")

    def test_a_vector_changes_what_it_says(self):
        """A refusal vector that passes by chance would test nothing: it has to differ from the valid index."""
        for case in CASES:
            if case["id"] not in ("no-change-1", "lint-ok"):
                old, new = case_trees(case)
                self.assertNotEqual(old if case.get("command") != "lint" else VALID, new, case["id"])


class Builder(unittest.TestCase):
    def build(self, vector):
        text = vector["manifest_text"] if "manifest_text" in vector else json.dumps(vector["manifest"])
        return B.build_version(B.read_manifest(text), **vector["args"])

    def test_every_build_vector(self):
        for vector in BUILDS:
            with self.subTest(vector["id"]):
                if "line" in vector["expect"]:
                    self.assertEqual(self.build(vector), vector["expect"]["line"].encode("utf-8"))
                else:
                    with self.assertRaises(B.Stop) as caught:
                        self.build(vector)
                    self.assertEqual(caught.exception.code, vector["expect"]["code"])

    def test_the_rfc_example_lines_are_rebuilt_byte_for_byte(self):
        lines = VALID[PATH].split(b"\n")
        manifest = {"name": "http", "version": "0.1.0", "crates": {"http": {"path": "."}}, "requires": {"ascii": "0.2.0"}}
        args = dict(url="https://github.com/someone/http/releases/download/v0.1.0/http-0.1.0.zip", description="An HTTP/1.1 parser",
                    sha256="53d60abdb42fd37a50a40c2d55ec8ca1a9e049bb4301035c13eafb6fa31753bb", size=48211, license="Apache-2.0")
        self.assertEqual(B.build_version(manifest, **args), lines[1] + b"\n")
        args.update(url=args["url"].replace("0.1.0", "0.1.1"), size=48390,
                    sha256="b2bc88467c1dc2631530efd32d636ecca9c60eb32e458be6627638e58e6e7d86")
        self.assertEqual(B.build_version(dict(manifest, version="0.1.1"), **args), lines[2] + b"\n")
        self.assertEqual(B.build_owners([(1000001, "someone")]), lines[0] + b"\n")
        self.assertEqual(B.build_yank("0.1.0", "unsound contract of Request::parse, fixed in 0.1.1"), lines[3] + b"\n")
        self.assertEqual(B.build_unyank("0.1.0"), b'{"t":"unyank","vers":"0.1.0"}\n')

    def test_the_rfc_example_hashes_are_those_of_its_strings(self):
        import hashlib
        for vers, want in (("0.1.0", "53d60abd"), ("0.1.1", "b2bc8846")):
            self.assertTrue(hashlib.sha256(("http-%s example archive" % vers).encode()).hexdigest().startswith(want))

    def test_what_the_builder_writes_the_validator_accepts(self):
        """Over many forms of the same manifest: the line is canonical, so the validator takes it back as it is."""
        rng = random.Random(7)
        for _ in range(300):
            crates = {"http" + rng.choice(["", "_a", "_b", "_z9"]): {} for _ in range(rng.randint(1, 3))}
            requires = {rng.choice(["ascii", "zlib", "json", "a1b"]): "%d.%d.%d" % (rng.randint(0, 9), rng.randint(0, 99), rng.randint(0, 99))
                        for _ in range(rng.randint(0, 3))}
            manifest = {"name": "http", "version": "%d.%d.%d" % (rng.randint(0, 99), rng.randint(0, 99), rng.randint(0, 99)),
                        "crates": crates, "requires": requires}
            if rng.random() < 0.5:
                manifest["rattle"] = "%040x" % rng.getrandbits(160)
            line = B.build_version(manifest, url="https://example.org/a/b%d.zip" % rng.randint(0, 99), sha256="%064x" % rng.getrandbits(256),
                                   size=rng.randint(22, 32 << 20), license="MIT OR (Apache-2.0 WITH LLVM-exception)",
                                   description=rng.choice([None, "x", "\u00fc\u00df \"q\" \\ /"]))
            self.assertEqual(B.parse_line(line[:-1], "http", "line"), json.loads(line))
            self.assertTrue(line.endswith(b"\n") and line.count(b"\n") == 1)

    def test_the_cli_builds_the_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "buzztail.json"
            path.write_text(json.dumps({"name": "http", "version": "0.1.0", "crates": {"http": {"path": "."}}, "requires": {"ascii": "0.2.0"}}, indent=2) + "\n")
            out = io.BytesIO()
            text = io.TextIOWrapper(out, encoding="utf-8", newline="")
            with contextlib.redirect_stdout(text):
                text.buffer  # the CLI writes to sys.stdout.buffer
                code = B.main(["build", str(path), "--url", "https://github.com/someone/http/releases/download/v0.1.0/http-0.1.0.zip",
                               "--sha256", "53d60abdb42fd37a50a40c2d55ec8ca1a9e049bb4301035c13eafb6fa31753bb", "--size", "48211",
                               "--license", "Apache-2.0", "--description", "An HTTP/1.1 parser"])
            text.flush()
        self.assertEqual(code, 0)
        self.assertEqual(out.getvalue(), VALID[PATH].split(b"\n")[1] + b"\n")


class Hostile(unittest.TestCase):
    """Inputs built to hurt: each is refused with a reason from the table and never raises."""

    def verdict(self, tail, **kw):
        old = B.MemTree(VALID)
        new = B.MemTree(change_files(VALID, {PATH: {"append": tail}}))
        return B.check(old, new, author=kw.get("author", 1000001), approved=kw.get("approved", []), recent_new_names=0)

    def test_hostile_lines(self):
        lines = [
            b"", b"\n", b"\r\n", b"{", b"}", b"[", b"null\n", b"1\n", b'""\n', b"\xef\xbb\xbf" + b'{"t":"unyank","vers":"0.1.0"}\n',
            b"\xff\xfe\n", b"\x00\n", b'{"t":"unyank","vers":"0.1.0"}\x00\n', b'{"t":"unyank","vers":"0.1.0"}\r\n',
            b'{"t":"unyank","vers":"0.1.0"}{"t":"unyank","vers":"0.1.0"}\n', b"[" * 100000 + b"\n", b"{" * 100000 + b"\n",
            b'{"a":' * 5000 + b"\n", b'{"t":"unyank","vers":"' + b"9" * 5000 + b'"}\n', b'{"t":"unyank","vers":"0.1.0","x":' + b"1" * 5000 + b"}\n",
            b'{"t":"yank","vers":"0.1.1","reason":' + b"9" * 4300 + b"}\n", b'{"t":"yank","vers":"0.1.1","reason":1e999}\n',
            b'{"t":"yank","vers":"0.1.1","reason":-0}\n', b'{"t":"yank","vers":"0.1.1","reason":Infinity}\n',
            b'{"t":"yank","vers":"0.1.1","reason":"\\ud800\\udc00"}\n', b'{"t":"yank","vers":"0.1.1","reason":"\\udc00"}\n',
            b'{"t":"yank","vers":"0.1.1","reason":"\xed\xa0\x80"}\n', b'{"t":"yank","vers":"0.1.1","reason":"\xc0\x80"}\n',
            b'{"t":"unyank","vers":"0.1.0"}\n' + b"\n", b'\n{"t":"unyank","vers":"0.1.0"}\n', b'{"t":{"t":"x"}}\n', b'{"t":["unyank"]}\n',
            b'{"t":"yank","vers":["0.1.1"],"reason":"x"}\n', b'{"t":"yank","vers":{"a":1},"reason":"x"}\n', b'{"t":"yank","vers":null,"reason":"x"}\n',
            b'{"t":"owners","github":{"id":1}}\n', b'{"t":"owners","github":[[]]}\n', b'{"t":"owners","github":[{"id":true,"login":"a"}]}\n',
            b'{"t":"owners","github":[{"id":1,"login":"a"},{"id":2,"login":"A"}]}\n', b'{"t":"owners","github":[{"id":1,"login":"\xe2\x80\xae"}]}\n',
            b'{"t":"unyank","vers":"0.1.0"}' + b" " * 5000 + b"\n", b"x" * (1 << 21) + b"\n",
        ]
        for raw in lines:
            with self.subTest(raw[:60]):
                verdict = B.check(B.MemTree(VALID), B.MemTree(dict(VALID, **{PATH: VALID[PATH] + raw})), author=1000001, recent_new_names=0)
                self.assertEqual(verdict.status, "refuse")
                self.assertIn(verdict.code, B.CODES)
                self.assertTrue(verdict.detail.isascii() and "\n" not in verdict.detail and "\r" not in verdict.detail)

    def test_text_in_a_reason_cannot_carry_a_line_break_or_close_a_code_block(self):
        """The bot posts reasons into a pull request, in a fenced code block: a name or a field that the author chose
        is quoted and escaped, and has no backtick."""
        evil = 'x\\n::set-output name=a::b\\u202e\\"\\u0000'
        verdict = self.verdict('{"t":"yank","vers":"0.1.1","reason":"%s"}\n' % evil)
        self.assertEqual(verdict.code, "text-form")
        files = {"packages/ev/ev\u202eil.json": ASCII_FILE}
        verdict = B.check(B.MemTree(VALID), B.MemTree(dict(VALID, **files)), author=1000002, recent_new_names=0)
        self.assertEqual(verdict.code, "name-form")
        self.assertTrue(verdict.detail.isascii())
        self.assertNotIn("\u202e", verdict.detail)
        verdict = self.verdict('{"t":"unyank","vers":"0.1.0","```\\n@everyone":1}\n')
        self.assertEqual(verdict.code, "key-unknown")
        self.assertIn('"\\u0060\\u0060\\u0060\\n@everyone"', verdict.detail)
        self.assertNotIn("```", verdict.detail)

    def test_q_quotes_and_cuts(self):
        self.assertEqual(B.q("a\nb"), '"a\\nb"')
        self.assertEqual(B.q("x" * 100), '"' + "x" * 48 + '"...')
        self.assertEqual(B.q("\ud800"), '"\\ud800"')
        self.assertEqual(B.q("a`b"), '"a\\u0060b"')
        self.assertEqual(json.loads(B.q("a`b\\u0060")), "a`b\\u0060")
        self.assertEqual(B.q(None), '"None"')

    def test_the_depth_limit_is_not_the_recursion_limit(self):
        with self.assertRaises(B._Bad) as caught:
            B.loads("[" * 50000)
        self.assertEqual(caught.exception.code, "json-depth")

    def test_a_valid_description_of_many_scripts_is_taken(self):
        line = B.build_version({"name": "http", "version": "0.1.0", "crates": {"http": {}}}, url="https://example.org/x.zip", sha256="0" * 64,
                               size=100, license="MIT", description="\u00fc \u4e2d\u6587 \U0001f600")
        self.assertEqual(B.parse_line(line[:-1], "http", "x")["description"], "\u00fc \u4e2d\u6587 \U0001f600")

    def test_private_use_and_noncharacters_are_refused(self):
        for char in ("\ue000", "\U000f0000", "\ufffe", "\U0001ffff", "\u2028", "\u00ad", "\U000e0001", "\u061c"):
            with self.subTest(hex(ord(char))):
                with self.assertRaises(B.Stop) as caught:
                    B.build_yank("0.1.0", "a%sb" % char)
                self.assertEqual(caught.exception.code, "text-form")

    def test_numbers_of_other_scripts_are_no_digits(self):
        for text in ("\u0660.1.0", "\uff10.1.0", "0.1.\u0663", "0.1.0\n", "0.1.0 ", " 0.1.0"):
            with self.assertRaises(B.Stop):
                B.build_unyank(text)

    def test_the_sha_regex_does_not_take_a_trailing_newline(self):
        with self.assertRaises(B.Stop) as caught:
            B.build_version({"name": "http", "version": "0.1.0", "crates": {"http": {}}}, url="https://example.org/x.zip",
                            sha256="0" * 64 + "\n", size=100, license="MIT")
        self.assertEqual(caught.exception.code, "sha256-form")

    def test_the_limits(self):
        with self.assertRaises(B.Stop) as caught:  # a file one byte over
            B.parse_file(b"x" * (B.MOST_FILE + 1), "http", "f")
        self.assertEqual(caught.exception.code, "file-size")
        B.build_version({"name": "http", "version": "0.1.0", "crates": {"http": {}}}, url="https://example.org/x.zip", sha256="0" * 64,
                        size=32 << 20, license="MIT")  # exactly 32 MiB is allowed, as buzztail.bzl allows it
        B.build_version({"name": "http", "version": "0.1.0", "crates": {"http": {}}}, url="https://example.org/x.zip", sha256="0" * 64,
                        size=22, license="MIT", description="d" * 280)
        with self.assertRaises(B.Stop):
            B.build_version({"name": "http", "version": "0.1.0", "crates": {"http": {}}}, url="https://example.org/x.zip", sha256="0" * 64,
                            size=21, license="MIT")

    def test_a_line_of_exactly_4096_bytes_is_read_and_one_more_is_not(self):
        head = b'{"t":"yank","vers":"0.1.1","reason":"'
        for size, expected in ((4096, "text-form"), (4097, "record-size")):  # the first is past the size check
            line = head + b"a" * (size - len(head) - 2) + b'"}'
            self.assertEqual(len(line), size)
            with self.assertRaises(B.Stop) as caught:
                B.parse_line(line, "http", "x")
            self.assertEqual(caught.exception.code, expected)

    def test_the_tree_file_limit(self):
        old = B.MOST_TREE_FILES
        try:
            B.MOST_TREE_FILES = 3
            with tempfile.TemporaryDirectory() as tmp:
                for number in range(4):
                    (Path(tmp) / ("f%d" % number)).write_bytes(b"")
                with self.assertRaises(B.Stop) as caught:
                    B.DirTree(tmp)
                self.assertEqual(caught.exception.code, "tree-limit")
        finally:
            B.MOST_TREE_FILES = old

    def test_a_dot_git_folder_at_the_top_is_ignored_and_one_below_is_not(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / ".git").mkdir()
            (Path(tmp) / ".git" / "HEAD").write_bytes(b"x")
            (Path(tmp) / "packages").mkdir()
            (Path(tmp) / "packages" / ".git").write_bytes(b"x")
            self.assertEqual(sorted(B.DirTree(tmp).files), ["packages/.git"])

    @unittest.skipUnless(can_symlink(), "this machine makes no symbolic links")
    def test_a_link_is_never_followed(self):
        with tempfile.TemporaryDirectory() as tmp:
            outside = Path(tmp) / "outside"
            outside.mkdir()
            (outside / "secret").write_bytes(b"secret")
            (Path(tmp) / "tree").mkdir()
            os.symlink(outside, Path(tmp) / "tree" / "link")
            with self.assertRaises(B.Stop) as caught:
                B.DirTree(Path(tmp) / "tree")
            self.assertEqual(caught.exception.code, "tree-special")


ASCII_FILE = (b'{"t":"owners","github":[{"id":1000002,"login":"other"}]}\n')


class Names(unittest.TestCase):
    def test_the_confusable_key(self):
        self.assertEqual(B.confusable_key("rnodern"), B.confusable_key("modern"))
        self.assertEqual(B.confusable_key("m0dern"), B.confusable_key("modern"))
        self.assertEqual(B.confusable_key("buzztai1"), "buzztail")
        self.assertEqual(B.confusable_key("rrnn"), "rmn")
        self.assertEqual(B.confusable_key("http"), "http")

    def test_neighbors_are_the_names_one_edit_away(self):
        near = B._neighbors("http")
        for name in ("htp", "httpx", "xhttp", "httq", "htpt", "thtp", "ttp"):
            self.assertIn(name, near)
        for name in ("http", "ht", "hhttpp", "ahttpb"):
            self.assertNotIn(name, near)

    def test_every_windows_device_name_is_refused(self):
        for name in ("con", "prn", "aux", "nul", "com1", "com9", "lpt1", "com0"):
            with self.assertRaises(B.Stop) as caught:
                B.check_name(name, [], [])
            self.assertEqual(caught.exception.code, "name-reserved")

    def test_package_name_reads_a_path(self):
        self.assertEqual(B.package_name("packages/ht/http.json"), "http")
        for path in ("packages/xx/http.json", "packages/ht/Http.json", "packages/ht/http.txt", "packages/ht/http.json/x", "packages/h/http.json",
                     "packages/ht/../http.json", "packages//http.json", "packages/ht/.json", "x/ht/http.json", "packages/ht/http.JSON"):
            self.assertIsNone(B.package_name(path), path)


class Spdx(unittest.TestCase):
    def test_forms(self):
        for good in ("MIT", "Apache-2.0", "Apache-2.0 OR MIT", "MIT AND (Apache-2.0 OR BSD-3-Clause)", "GPL-2.0+", "Apache-2.0 WITH LLVM-exception",
                     "LicenseRef-mine", "DocumentRef-x:LicenseRef-y", "((MIT))", "MIT OR Apache-2.0 OR ISC"):
            self.assertTrue(B._spdx(good), good)
        for bad in ("", " ", "MIT ", " MIT", "MIT  OR ISC", "MIT or ISC", "MIT OR", "OR MIT", "(MIT", "MIT)", "()", "MIT OR()", "MIT AND AND ISC",
                    "MIT WITH", "MIT+ +", "Apache 2.0", "MIT,ISC", "(MIT)ISC", "(MIT)OR ISC", "MIT\n", "AND", "MIT WITH AND", "-MIT", "MIT/ISC",
                    "(" * 20 + "MIT" + ")" * 20, "LicenseRef-", "DocumentRef-x", "DocumentRef-x:foo"):
            self.assertFalse(B._spdx(bad), repr(bad))


class Command(unittest.TestCase):
    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = B.main(list(argv))
            except SystemExit as stop:
                code = stop.code
        return code, out.getvalue(), err.getvalue()

    def trees(self, change, tmp):
        old = Path(tmp) / "old"
        new = Path(tmp) / "new"
        write_disk(old, VALID)
        write_disk(new, change_files(VALID, change))
        return str(old), str(new)

    def test_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            old, new = self.trees({PATH: {"append": '{"t":"unyank","vers":"0.1.0"}\n'}}, tmp)
            code, out, err = self.run_cli("check", old, new, "--author", "1000001")
            self.assertEqual((code, out.startswith("ok: "), err), (0, True, ""))
            self.assertEqual(self.run_cli("check", old, new, "--author", "7")[0], 1)
            code, out, _ = self.run_cli("check", old, new, "--author", "7", "--json")
            self.assertEqual(json.loads(out), {"status": "refuse", "code": "owner-author", "rule": "V3", "detail": json.loads(out)["detail"]})
            old, new = self.trees({PATH: {"append": B.build_owners([(1000001, "someone"), (1000002, "other")]).decode()}}, tmp)
            code, out, _ = self.run_cli("check", old, new, "--author", "1000001")
            self.assertEqual((code, out.split(":")[0]), (2, "hold owners-approval"))
            self.assertEqual(self.run_cli("check", old, new, "--author", "1000001", "--approved", "1000002")[0], 0)

    def test_unreadable_input_and_bad_arguments_are_no_verdict(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(self.run_cli("check", tmp + "/nope", tmp + "/nope2", "--author", "1")[0], 3)
            self.assertEqual(self.run_cli("check", tmp, tmp)[0], 3)
            self.assertEqual(self.run_cli("check", tmp, tmp, "--author", "-1")[0], 3)
            self.assertEqual(self.run_cli("check", tmp, tmp, "--author", "x")[0], 3)
            self.assertEqual(self.run_cli("nonsense")[0], 3)
            self.assertEqual(self.run_cli()[0], 3)
            self.assertEqual(self.run_cli("build", tmp + "/nope", "--url", "u", "--sha256", "s", "--size", "1", "--license", "MIT")[0], 3)

    def test_a_new_name_needs_the_count_of_recent_names(self):
        case = next(it for it in CASES if it["id"] == "accept-new-name")
        with tempfile.TemporaryDirectory() as tmp:
            old, new = self.trees(case["change"], tmp)
            self.assertEqual(self.run_cli("check", old, new, "--author", "1000002")[0], 3)
            self.assertEqual(self.run_cli("check", old, new, "--author", "1000002", "--recent-new-names", "0")[0], 0)
            self.assertEqual(self.run_cli("check", old, new, "--author", "1000002", "--recent-new-names", "3")[0], 1)
            self.assertEqual(self.run_cli("check", old, new, "--author", "1000002", "--recent-new-names", "0", "--author-login", "nobody")[0], 1)

    def test_a_bug_is_exit_4_and_no_traceback(self):
        original = B.check
        B.check = lambda *a, **k: 1 / 0
        try:
            with tempfile.TemporaryDirectory() as tmp:
                old, new = self.trees({PATH: {"append": '{"t":"unyank","vers":"0.1.0"}\n'}}, tmp)
                code, out, err = self.run_cli("check", old, new, "--author", "1")
        finally:
            B.check = original
        self.assertEqual((code, out), (4, ""))
        self.assertIn("internal error (ZeroDivisionError)", err)
        self.assertNotIn("Traceback", err)

    def test_lint_and_explain(self):
        code, out, _ = self.run_cli("lint", str(VECTORS / "valid"))
        self.assertEqual((code, out), (0, "ok: 1 packages, 2 versions\n"))
        code, out, _ = self.run_cli("--explain")
        self.assertEqual(code, 0)
        self.assertEqual(len(out.splitlines()), len(B.CODES))

    def test_build_refusal_goes_to_stderr_with_exit_1(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "m.json"
            path.write_text('{"name":"http","name":"x"}')
            code, out, err = self.run_cli("build", str(path), "--url", "https://example.org/x.zip", "--sha256", "0" * 64, "--size", "100", "--license", "MIT")
            self.assertEqual((code, out), (1, ""))
            self.assertTrue(err.startswith("refuse json-duplicate-key: "))


class Fuzz(unittest.TestCase):
    """A short, seeded run. The long runs of the review are not part of the test suite."""

    def test_random_mutations_are_taken_or_refused_with_a_known_reason(self):
        rng = random.Random(20261220)
        source = VALID[PATH]
        alphabet = b'{}[]":,\\ \n\r0123456789abcdefxyz.-+eE\xc3\xa4\xff'
        taken = 0
        for _ in range(3000):
            data = bytearray(source)
            for _ in range(rng.randint(1, 4)):
                where = rng.randrange(len(data) + 1)
                action = rng.randrange(4)
                if action == 0 and data:
                    del data[min(where, len(data) - 1)]
                elif action == 1:
                    data.insert(where, rng.choice(alphabet))
                elif action == 2 and data:
                    data[min(where, len(data) - 1)] = rng.choice(alphabet)
                else:
                    start = rng.randrange(len(data) + 1)
                    data[where:where] = data[start:start + rng.randint(0, 50)]
            try:
                state = B.parse_file(bytes(data), "http", "f")
            except B.Stop as stop:
                self.assertIn(stop.code, B.CODES)
                continue
            taken += 1
            self.assertEqual(b"".join(B.line_bytes(it) for it in state.records), bytes(data))
        self.assertGreater(taken, 0)


if __name__ == "__main__":
    unittest.main()
