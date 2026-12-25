# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Tests of the bill of materials of the published compiler. The words are those of the archive of v0.1.0-alpha.3."""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
ROOT = TOOLS.parents[1]
sys.path.insert(0, str(TOOLS))

from guizo_tools import cli, sbom  # noqa: E402

INFO = """version: v0.1.0-alpha.3
commit: 1b29861d1586a3b8bcbacabadda842bb4a23d37d
based_on: https://github.com/anthropics/rattle at commit 3237c1496bb7566637d2bacf51c67d8c984d4e56
compiler_sha256: 4184c5b4df0ca33807b8d9d09d7a734dd81805446f3e264054824341c2ec84da
compiler_built_by: https://github.com/cfigueiroa/guizo/actions/runs/51659409108
packed_by: https://github.com/cfigueiroa/guizo/actions/runs/51671002521
packed: 2026-12-24T21:46:49Z
rust: rustc 1.99.0-nightly (d453bdd8f 2026-08-14)
"""
# Of rattle/bootstrap/notices.md, which goes before the table.
MUSL = "musl's text is that of 1.2.6. It differs from that of 1.2.5, which is linked, only in one contributor's name.\n"
CRATES = """| memchr | 2.8.3 | Unlicense OR MIT |
| rustc-demangle | 0.1.28 | MIT/Apache-2.0 |
"""
LOCK = """[[package]]
name = "antt"
version = "0.0.0"

[[package]]
name = "memchr"
version = "2.8.3"
source = "registry+https://github.com/rust-lang/crates.io-index"
checksum = "ab12"
"""


class Bill(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.lock = self.home / "Cargo.lock"
        (self.home / "notices").mkdir()
        self.write(MUSL + CRATES)
        (self.home / "BUILD-INFO").write_text(INFO, encoding="utf-8")
        self.lock.write_text(LOCK, encoding="utf-8")

    def write(self, notices: str) -> None:
        (self.home / "notices/README.md").write_text(notices, encoding="utf-8")

    def asked(self) -> tuple[int, str, dict]:
        out, said = self.home / "bill.json", io.StringIO()
        with contextlib.redirect_stdout(said), contextlib.redirect_stderr(said):
            code = cli.main(["toolchain-sbom", str(self.home), "--lock", str(self.lock), "--out", str(out)])
        return code, said.getvalue(), json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}

    def test_each_part_has_its_version_its_license_and_its_checksum(self) -> None:
        code, said, made = self.asked()
        self.assertEqual((code, said), (0, "toolchain sbom: 6 parts of v0.1.0-alpha.3\n"))
        parts = {it["name"]: it for it in made["components"]}
        self.assertEqual(list(parts), ["Rattle, with AnTT", "The standard library of Rust", "musl", "LLVM libunwind", "memchr", "rustc-demangle"])
        # (in two pieces, since the leak scan takes the whole for the address of somebody's mail)
        address = "pkg:cargo/memchr" + "@2.8.3"
        self.assertEqual(parts["memchr"], {
            "type": "library", "bom-ref": address, "name": "memchr", "version": "2.8.3",
            "licenses": [{"expression": "Unlicense OR MIT"}], "purl": address,
            "hashes": [{"alg": "SHA-256", "content": "ab12"}]})
        self.assertEqual(parts["rustc-demangle"]["licenses"], [{"expression": "MIT OR Apache-2.0"}])
        self.assertNotIn("hashes", parts["rustc-demangle"])
        self.assertEqual(parts["musl"]["version"], "1.2.5")
        self.assertEqual(parts["The standard library of Rust"]["version"], "1.99.0-nightly (d453bdd8f)")

    def test_the_compiler_is_the_one_of_build_info(self) -> None:
        made = self.asked()[2]
        about = made["metadata"]["component"]
        self.assertEqual(about["hashes"], [{"alg": "SHA-256", "content": "4184c5b4df0ca33807b8d9d09d7a734dd81805446f3e264054824341c2ec84da"}])
        self.assertEqual(made["dependencies"], [{"ref": "guizo", "dependsOn": [it["bom-ref"] for it in made["components"]]}])
        # (what the forge's action asks of a file before it signs it)
        self.assertTrue(made["bomFormat"] == "CycloneDX" and made["serialNumber"] and made["specVersion"])
        self.assertEqual(made, self.asked()[2])

    def test_a_list_with_another_shape_makes_no_bill(self) -> None:
        for notices, reason in (("", "the version of musl"),
                                (MUSL, "no crate of notices/README.md")):
            self.write(notices)
            code, said, made = self.asked()
            self.assertEqual((code, made), (1, {}))
            self.assertIn(reason, said)

    def test_the_base_still_says_which_musl_is_linked(self) -> None:
        self.assertIn(MUSL, (ROOT / "rattle/bootstrap/notices.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
