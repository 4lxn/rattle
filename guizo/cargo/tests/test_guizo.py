# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0
#
# Written for the Guizo project. The command that it tests was taken from Open Rattle
# (https://github.com/openrattleorg/rattle) at commit a0582d826dd6f805ca2345c12ac156852eceab3c.

"""Tests of what `cargo guizo` does differently from `cargo rattle`: which compiler it takes, that it asks
no index by itself, folders with no manifest, `#[test]` functions without Bazel, and that no command lets a
test pass for a proof. No compiler and no network is needed."""

import contextlib
import importlib.util
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import test_cargo_guizo

HERE = Path(__file__).resolve().parent


def fresh():
    """The command as it is. The other tests share one that they give an index."""
    spec = importlib.util.spec_from_loader("as_it_is", test_cargo_guizo.LOADER.__class__("as_it_is", str(test_cargo_guizo.SCRIPT)))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Case(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name).resolve()
        self.command = fresh()
        self.command._toolchains_home = lambda: self.tmp / "home" / ".cargo-guizo"
        for patch in (mock.patch.object(Path, "home", return_value=self.tmp / "home"),
                      mock.patch.dict(os.environ, {"PATH": ""})):
            patch.start()
            self.addCleanup(patch.stop)
        for name in ("RATTLE_COMPILER", "RATTLE_STD", "GUIZO_HOME"):
            os.environ.pop(name, None)

    def write(self, name, text=""):
        path = self.tmp / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def installation(self, name):
        """The files that say where the compiler and its library are, as guizo/toolchain/package.sh leaves them."""
        self.write(name + "/bin/rattle")
        self.write(name + "/toolchain/steps/layout", "BIN=out/bin\nLIBRARY=core,std\nDEPS=core,std\n")
        for crate in ("core", "std"):
            self.write("%s/toolchain/root/out/bin/library/%s/%s.rti" % (name, crate, crate))
        return self.tmp / name

    def run_in(self, folder, *argv):
        out, err, code, before = io.StringIO(), io.StringIO(), 0, os.getcwd()
        os.chdir(folder)
        try:
            with mock.patch.object(self.command.sys, "argv", ["cargo-guizo", *argv]), \
                    contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                self.command.main()
        except SystemExit as stopped:
            code = stopped.code if isinstance(stopped.code, int) else 1
            err.write(stopped.code if isinstance(stopped.code, str) else "")
        finally:
            os.chdir(before)
        return code, out.getvalue(), err.getvalue()


class TheCompiler(Case):
    def test_an_installation_is_named_by_its_folder_its_bin_or_its_compiler(self):
        home = self.installation("guizo")
        for named in (home, home / "bin", home / "bin/rattle"):
            found = self.command.locate_compiler(str(named))
            self.assertEqual(found.exe, home / "bin/rattle")
            self.assertEqual(found.libraries(), ["core", "std"])
            self.assertEqual(found.library("std"), home / "toolchain/root/out/bin/library/std/std")

    def test_the_one_in_the_home_folder_is_found(self):
        os.chdir(self.tmp)
        self.addCleanup(os.chdir, HERE)
        self.assertIsNone(self.command.locate_compiler(None))
        home = self.installation("home/.guizo")
        self.assertEqual(self.command.locate_compiler(None).exe, home / "bin/rattle")

    def test_the_one_that_the_command_is_in_comes_before_the_path(self):
        os.chdir(self.tmp)
        self.addCleanup(os.chdir, HERE)
        home, other = self.installation("guizo"), self.installation("other")
        self.command.__file__ = str(home / "bin/cargo-guizo")
        with mock.patch.dict(os.environ, {"PATH": str(other / "bin")}):
            self.assertEqual(self.command.locate_compiler(None).exe, home / "bin/rattle")

    def test_an_installation_without_its_library_is_refused(self):
        self.write("guizo/bin/rattle")
        with self.assertRaises(SystemExit) as stopped:
            self.command.locate_compiler(str(self.tmp / "guizo"))
        self.assertIn("no installation of Guizo", str(stopped.exception))

    def test_an_installation_can_be_linked_under_a_name(self):
        home = self.installation("other")
        (home / "bin" / "rattle").chmod(0o755)
        self.assertIsNone(self.command._compiler_problem(home))
        self.assertEqual(self.command._program_of(home), home / "bin" / "rattle")
        self.assertIsNotNone(self.command._compiler_problem(self.tmp))


class NoIndex(Case):
    def test_no_command_asks_an_index_that_the_user_did_not_name(self):
        self.write("app/Rattle.json", '{"name": "app", "version": "0.1.0", "packages": {}}')
        with mock.patch.object(self.command, "fetch", side_effect=AssertionError("it asked the network")):
            for argv in (["search", "json"], ["add", "json"], ["update"], ["publish"], ["yank", "a", "0.1.0", "bad"]):
                code, _, err = self.run_in(self.tmp / "app", *argv)
                self.assertEqual(code, 1, argv)
                self.assertIn("Guizo has no package index", err)

    def test_nothing_is_sent_even_when_asked(self):
        (self.tmp / "index").mkdir()
        self.write("app/Rattle.json", "{}")
        with mock.patch.object(self.command, "run_gh", side_effect=AssertionError("it called gh")):
            code, _, err = self.run_in(self.tmp / "app", "publish", "--submit", "--index", str(self.tmp / "index"))
        self.assertEqual(code, 1)
        self.assertIn("Nothing was sent", err)

    def test_no_address_of_another_project_is_in_the_command_but_where_it_came_from(self):
        text = test_cargo_guizo.SCRIPT.read_text(encoding="utf-8")
        lines = [line for line in text.splitlines() if "openrattle" in line]
        self.assertEqual(lines, ["# (https://github.com/openrattleorg/rattle)"])


class NoManifest(Case):
    def test_the_crate_has_the_name_of_the_folder(self):
        for folder, crate, package in (("change", "change", "change"), ("my-app", "my_app", "myapp"),
                                       ("2nd", "crate_2nd", "crate2nd"), ("std", "std_", "std")):
            self.write(folder + "/src/main.rt")
            manifest = self.command._json_object(self.tmp / folder / "Rattle.json")
            self.assertEqual((list(manifest["crates"]), manifest["name"]), ([crate], package))

    def test_a_manifest_above_counts_before_a_plain_folder(self):
        self.write("app/Rattle.json", "{}")
        self.write("app/crates/low/src/lib.rt")
        self.assertEqual(self.command.package_root(self.tmp / "app/crates/low/src"), self.tmp / "app")
        (self.tmp / "app/Rattle.json").unlink()
        self.assertEqual(self.command.package_root(self.tmp / "app/crates/low/src"), self.tmp / "app/crates/low")

    def test_clean_leaves_the_target_of_such_a_folder_alone(self):
        self.write("app/src/main.rs")
        kept = self.write("app/target/debug/app")
        code, _, err = self.run_in(self.tmp / "app", "clean")
        self.assertEqual(code, 1)
        self.assertIn("removes nothing", err)
        self.assertTrue(kept.is_file())


class TestFunctions(Case):
    """`test` in a package with no Bazel around, with a stand-in for what builds and runs the functions."""

    def setUp(self):
        super().setUp()
        self.write("app/src/main.rt", "fn main() {}\n")
        self.installation("home/.guizo")

    def run_test(self, results, *argv):
        """`results`: the (name, passes) of the crate's tests, or None for one that does not compile."""
        asked = []

        def stand_in(job, crate, words, no_run=False, tally=None):
            asked.append((crate.name, words, no_run))
            if results is None:
                return None
            chosen = [passes for name, passes in results if not words or any(w in name for w in words)]
            tally["chosen"] += len(chosen)
            return len(results), 0 if no_run else chosen.count(False)
        with mock.patch.object(self.command, "run_crate_tests", stand_in):
            return self.run_in(self.tmp / "app", "test", *argv) + (asked,)

    def test_functions_that_pass_are_no_proof_and_it_says_so(self):
        code, _, err, asked = self.run_test([("one", True)])
        self.assertEqual((code, asked), (0, [("app", [], False)]))
        self.assertIn(self.command.NOT_A_PROOF, err)
        self.assertIn("nothing was proved", err)

    def test_one_that_fails_ends_it_with_101(self):
        code, _, err, _ = self.run_test([("one", True), ("two", False)])
        self.assertEqual(code, 101)
        self.assertIn("error: 1 test failed", err)

    def test_the_filter_chooses_by_name(self):
        self.assertEqual(self.run_test([("one", True), ("two", False)], "one")[0], 0)

    def test_what_does_not_compile_ends_it_with_101(self):
        self.assertEqual(self.run_test(None)[0], 101)

    def test_no_test_at_all_is_not_a_pass(self):
        code, _, err, _ = self.run_test([])
        self.assertEqual(code, 1)
        self.assertIn("there is no test in", err)

    def test_a_filter_that_matches_nothing_is_not_a_pass(self):
        code, _, err, _ = self.run_test([("one", True)], "three")
        self.assertEqual(code, 1)
        self.assertIn("no test here matches 'three'", err)

    def test_a_folder_of_tests_that_is_for_bazel_is_not_left_out_in_silence(self):
        self.write("app/tests/BUILD.bazel")
        code, _, err, _ = self.run_test([("one", True)])
        self.assertEqual(code, 0)
        self.assertIn("tests was not run: it has a build file", err)

    def test_nothing_goes_after_two_dashes(self):
        code, _, err, asked = self.run_test([("one", True)], "--", "--nocapture")
        self.assertEqual((code, asked), (1, []))
        self.assertIn("takes nothing after `--`", err)


class TheScriptThatTakesIt(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location("take", HERE.parent / "take.py")
        self.take = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.take)

    def test_a_note_can_be_taken_off_again(self):
        for name, text in (("cargo-rattle", "#!/usr/bin/env python3\n# Copyright\ncode\n"),
                           ("tests/a.py", "# Copyright\ncode\n"), ("a.md", "# Title\n\nText\n")):
            noted = self.take.noted(name, text, self.take.COMMIT)
            self.assertIn(self.take.URL, noted)
            self.assertIn(self.take.COMMIT, noted)
            self.assertEqual(self.take.without_note(name, noted), text)
            self.assertEqual(self.take.without_note(name, text), text)

    def test_a_path_of_the_origin_keeps_its_name(self):
        self.assertEqual(self.take.renamed("cargo rattle, cargo-rattle.py, stack/cargo-rattle/x"),
                         "cargo guizo, cargo-guizo.py, stack/cargo-rattle/x")

    def test_what_both_sides_changed_in_one_place_is_a_conflict(self):
        self.assertEqual(self.take.merged(b"a\nb\nc\nd\ne\n", b"a\nb\nc\nd\nE\n", b"A\nb\nc\nd\nE\n"), (b"A\nb\nc\nd\ne\n", 0))
        self.assertEqual(self.take.merged(b"ours\n", b"base\n", b"theirs\n")[1], 1)


if __name__ == "__main__":
    unittest.main()
