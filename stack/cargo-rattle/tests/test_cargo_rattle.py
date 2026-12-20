# Copyright 2026 Zdgsd
# SPDX-License-Identifier: Apache-2.0

"""Tests for the cargo rattle command half: packing, adding, proof-status.

The fetch half (rattle/bazel/crates.bzl) checks hashes at build time; these
tests cover the paths that can fail quietly outside Bazel: a malformed
archive, a missing manifest, a bad name, and the checksum `add` writes.

Run: python3 -m unittest discover -s tests -v
"""

import contextlib
import hashlib
import importlib.machinery
import importlib.util
import io
import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "cargo-rattle"
LOADER = importlib.machinery.SourceFileLoader("cargo_rattle", str(SCRIPT))
SPEC = importlib.util.spec_from_loader(LOADER.name, LOADER)
assert SPEC is not None and SPEC.loader is not None
cargo_rattle = importlib.util.module_from_spec(SPEC)
LOADER.exec_module(cargo_rattle)


def run_cargo_rattle(*argv, by_cargo=True):
    """Run main() with argv; return (exit_code, stdout, stderr).

    exit_code 0 means success, 1 means a `die()` refusal (the script's
    SystemExit path), and a missing SystemExit means success without exit.
    """
    old_argv = cargo_rattle.sys.argv
    old_cwd = os.getcwd()
    out, err = io.StringIO(), io.StringIO()
    code = 0
    try:
        cargo_rattle.sys.argv = ["cargo-rattle", *(["rattle"] if by_cargo else []), *argv]
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            cargo_rattle.main()
    except SystemExit as e:
        # die() is sys.exit("cargo rattle: ..."): the message IS the code, and a
        # string code means exit status 1. Fold it into err so tests read it.
        if isinstance(e.code, str):
            err.write(e.code + "\n")
            code = 1
        elif e.code is not None:
            code = e.code
    finally:
        cargo_rattle.sys.argv = old_argv
        os.chdir(old_cwd)
    return code, out.getvalue(), err.getvalue()


def _cwd(folder: Path):
    """os.chdir for tests; returns a context manager that restores the cwd."""
    @contextlib.contextmanager
    def _ctx():
        old = os.getcwd()
        os.chdir(folder)
        try:
            yield
        finally:
            os.chdir(old)
    return _ctx()


def make_package(root: Path, *, name: str = "demo", version: str = "0.1.0",
                 with_manifest: bool = True) -> Path:
    """A minimal package folder: src/lib.rt, optional Rattle.json."""
    (root / "src").mkdir(parents=True, exist_ok=True)
    (root / "src" / "lib.rt").write_text("pub fn answer() -> u32 { 42 }\n",
                                         encoding="utf-8")
    if with_manifest:
        (root / "Rattle.json").write_text(
            json.dumps({"name": name, "version": version,
                        "crates": {name: {"path": "."}}}) + "\n",
            encoding="utf-8")
    return root


class PackTests(unittest.TestCase):
    def test_pack_writes_archive_with_manifest_and_sha256(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = make_package(Path(directory) / "pkg")
            with _cwd(folder):
                code, out, _ = run_cargo_rattle("pack")
            self.assertEqual(code, 0, out)
            self.assertIn("demo-0.1.0.zip", out)
            archive = folder / "demo-0.1.0.zip"
            self.assertTrue(archive.exists())
            with zipfile.ZipFile(archive) as z:
                names = z.namelist()
                self.assertIn("demo-0.1.0/Rattle.json", names)
                self.assertIn("demo-0.1.0/src/lib.rt", names)
                manifest = json.loads(z.read("demo-0.1.0/Rattle.json"))
            self.assertEqual(manifest["name"], "demo")
            self.assertEqual(manifest["version"], "0.1.0")

    def test_runs_the_same_by_hand_as_through_cargo(self):
        # Cargo runs `cargo-rattle rattle pack` for `cargo rattle pack`; by
        # hand it is `cargo-rattle pack`. Both must make the same archive.
        for by_cargo in (True, False):
            with tempfile.TemporaryDirectory() as directory:
                folder = make_package(Path(directory) / "pkg")
                with _cwd(folder):
                    code, out, _ = run_cargo_rattle("pack", by_cargo=by_cargo)
                self.assertEqual(code, 0, out)
                self.assertTrue((folder / "demo-0.1.0.zip").exists(), by_cargo)

    def test_pack_never_puts_an_archive_inside_itself(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = make_package(Path(directory) / "pkg")
            (folder / "demo-0.0.9.zip").write_bytes(b"an older archive")
            with _cwd(folder):
                self.assertEqual(run_cargo_rattle("pack")[0], 0)
                code, out, _ = run_cargo_rattle("pack", ".")
            self.assertEqual(code, 0, out)
            with zipfile.ZipFile(folder / "demo-0.1.0.zip") as z:
                names = z.namelist()
            self.assertEqual(
                sorted(names), ["demo-0.1.0/Rattle.json", "demo-0.1.0/src/lib.rt"])

    def test_pack_excludes_build_wiring_and_git(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = make_package(Path(directory) / "pkg")
            (folder / "BUILD.bazel").write_text('rattle_library(name = "demo")\n')
            (folder / ".git").mkdir()
            (folder / ".git" / "config").write_text("x = 1\n")
            (folder / "helper.bzl").write_text("# wiring\n")
            with _cwd(folder):
                code, _, _ = run_cargo_rattle("pack")
            self.assertEqual(code, 0)
            with zipfile.ZipFile(folder / "demo-0.1.0.zip") as z:
                names = z.namelist()
            self.assertNotIn("demo-0.1.0/BUILD.bazel", names)
            self.assertNotIn("demo-0.1.0/helper.bzl", names)
            self.assertFalse(any(n.startswith("demo-0.1.0/.git/") for n in names))

    def test_pack_synthesises_manifest_from_rattle_toml(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = make_package(Path(directory) / "pkg", with_manifest=False)
            (folder / "BUILD.bazel").write_text('rattle_library(name = "demo")\n')
            (folder / "rattle.toml").write_text(
                '[package]\nname = "demo"\nversion = "0.2.0"\n')
            with _cwd(folder):
                code, out, _ = run_cargo_rattle("pack")
            self.assertEqual(code, 0, out)
            self.assertIn("synthesised", out)
            with zipfile.ZipFile(folder / "demo-0.2.0.zip") as z:
                manifest = json.loads(z.read("demo-0.2.0/Rattle.json"))
            self.assertEqual(manifest["version"], "0.2.0")
            self.assertEqual(list(manifest["crates"]), ["demo"])

    def test_pack_refuses_a_non_package_name(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = make_package(Path(directory) / "pkg", name="Bad-Name")
            with _cwd(folder):
                code, out, err = run_cargo_rattle("pack")
            self.assertEqual(code, 1)
            self.assertIn("not a package name", err)
            self.assertFalse((folder / "Bad-Name-0.1.0.zip").exists())


class AddTests(unittest.TestCase):
    def _pack(self, folder: Path) -> Path:
        """Pack a folder and return the archive path."""
        with _cwd(folder):
            code, _, _ = run_cargo_rattle("pack")
        self.assertEqual(code, 0)
        return folder / "demo-0.1.0.zip"

    def test_add_writes_entry_and_rechecks_sha256(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = self._pack(make_package(root / "pkg"))
            program = root / "program"
            program.mkdir()
            with _cwd(program):
                code, out, _ = run_cargo_rattle("add", archive.as_uri())
            self.assertEqual(code, 0, out)
            entry = json.loads((program / "Rattle.json").read_text())
            dep = entry["packages"]["demo"]
            expected = hashlib.sha256(archive.read_bytes()).hexdigest()
            self.assertEqual(dep["sha256"], expected)
            self.assertEqual(dep["version"], "0.1.0")

    def test_add_refuses_a_non_zip(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bad = root / "bad.zip"
            bad.write_bytes(b"not a zip at all")
            with _cwd(root):
                code, out, err = run_cargo_rattle("add", bad.as_uri())
            self.assertEqual(code, 1)
            self.assertIn("not a zip archive", err)

    def test_add_refuses_an_archive_without_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bare = root / "bare.zip"
            with zipfile.ZipFile(bare, "w") as z:
                z.writestr("bare-0.1.0/src/lib.rt", "pub fn f() -> u32 { 1 }\n")
            with _cwd(root):
                code, out, err = run_cargo_rattle("add", bare.as_uri())
            self.assertEqual(code, 1)
            self.assertIn("no Rattle.json inside", err)


class ProofStatusTests(unittest.TestCase):
    def test_proof_status_json_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "rattle.toml").write_text(
                '[package]\nname = "demo"\nversion = "0.1.0"\nproved = true\n'
                '\n[proof]\nchecked = "2026-12-19"\n', encoding="utf-8")
            with _cwd(root):
                code, out, _ = run_cargo_rattle("proof-status", "--json")
            self.assertEqual(code, 0, out)
            rows = json.loads(out)
            self.assertEqual(rows[0]["package"], "demo")
            self.assertTrue(rows[0]["proved"])


if __name__ == "__main__":
    unittest.main()