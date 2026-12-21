# Copyright 2026 Open Rattle contributors
# SPDX-License-Identifier: Apache-2.0
"""tracked_binaries.py: no build output or huge file reaches the index."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import tracked_binaries as T

HERE = Path(__file__).resolve().parent
BIG = T.EXECUTABLE + 1


class Rule(unittest.TestCase):
    def test_a_large_executable_is_refused(self):
        for head in (b"\x7fELF", b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe", b"MZ\x90\x00"):
            self.assertIsNotNone(T.why_refused(BIG, head), head)

    def test_a_small_hand_made_executable_is_kept(self):
        self.assertIsNone(T.why_refused(236, b"\x7fELF"))
        self.assertIsNone(T.why_refused(T.EXECUTABLE, b"\x7fELF"))

    def test_large_text_is_kept_up_to_the_limit(self):
        self.assertIsNone(T.why_refused(4_402_127, b"Cate"))
        self.assertIsNotNone(T.why_refused(T.LARGEST + 1, b"Cate"))


class Index(unittest.TestCase):
    def run_in(self, files):
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull)
            subprocess.run(["git", "init", "-q"], cwd=tmp, check=True, env=env)
            for name, data in files.items():
                (Path(tmp) / name).parent.mkdir(parents=True, exist_ok=True)
                (Path(tmp) / name).write_bytes(data)
            subprocess.run(["git", "add", "-A"], cwd=tmp, check=True, env=env)
            return subprocess.run([sys.executable, "-B", str(HERE / "tracked_binaries.py")], cwd=tmp,
                                  capture_output=True, text=True, env=env)

    def test_a_staged_build_output_fails_and_is_named(self):
        out = self.run_in({"src/a.rs": b"fn main() {}\n", "build/rattle": b"\xcf\xfa\xed\xfe" + b"\0" * BIG})
        self.assertEqual(out.returncode, 1, out.stdout)
        self.assertIn("build/rattle: a Mach-O executable", out.stderr)

    def test_source_and_small_fixtures_pass(self):
        out = self.run_in({"src/a.rs": b"fn main() {}\n", "examples/hello": b"\x7fELF" + b"\0" * 232})
        self.assertEqual(out.returncode, 0, out.stderr)


if __name__ == "__main__":
    unittest.main()
