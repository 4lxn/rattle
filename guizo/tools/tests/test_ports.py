# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

import copy
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from guizo_tools import ports, registry  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
COMMIT = "c" * 40
ORIGIN = registry.Upstream(
    id="some-hash",
    name="Some hash",
    kind="project",
    url="https://example.org/hash",
    repo="example/hash",
    license="Apache-2.0",
    relation="port-candidate",
    area="hashing",
    priority="P1",
    cadence="monthly",
    classification="VERIFIED",
    last_checked="2026-12-23",
    notes="An origin.",
)
HASH = {
    "name": "hash",
    "origin": "some-hash",
    "commit": COMMIT,
    "licence": "Apache-2.0",
    "licence_file": "guizo/programs/hash/LICENSE",
    "paths": ["guizo/programs/hash"],
    "changes": "Nothing but the notes.",
    "level": "VALIDATED",
    "property": "The result is the hash.",
    "classification": "EXPERIMENTAL",
    "cryptographic": True,
    "ported": "2026-12-22",
    "compared": "2026-12-23",
    "evidence": ["guizo/programs/hash/README.md"],
    "used_by": ["guizo/programs/print_hash"],
}
NOTE = f"// From example/hash, src/lib.rt, commit\n// {COMMIT}, under Apache-2.0.\n"


class PortsTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.write("guizo/NOTICE", "guizo/programs/hash, from https://github.com/example/hash\n")
        self.write("guizo/programs/hash/LICENSE", "The licence.\n")
        self.write("guizo/programs/hash/README.md", "# Hash\n")
        self.write("guizo/programs/hash/BUILD.bazel", 'rattle_library(name = "hash")\nrattle_test(name = "t", crate = "//hash")\n')
        self.write("guizo/programs/hash/src/lib.rt", NOTE)
        self.write("guizo/programs/hash/specs/Lib.antt", NOTE.replace("//", "--"))
        self.uses("print_hash", '"//hash"')

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="")

    def uses(self, crate, rest):
        self.write(f"guizo/programs/{crate}/BUILD.bazel", f'rattle_binary(\n    name = "{crate}",\n    deps = [\n        {rest},\n    ],\n)\n')

    def check(self, *entries, origin=ORIGIN):
        document = {"schema": 1, "port": [copy.deepcopy(entry) for entry in entries]}
        return ports.validate(document, [origin], self.root)

    def refused(self, words, *entries, **changed):
        found, errors = self.check(*(entries or [dict(HASH, **changed)]))
        self.assertIn(words, "\n".join(errors))
        return found

    def test_a_good_registry_passes(self):
        found, errors = self.check(HASH)
        self.assertEqual(errors, [])
        self.assertEqual([(port.name, port.level) for port in found], [("hash", "VALIDATED")])

    def test_every_broken_field_is_refused(self):
        broken = {
            "name": ("Not a crate", "name must be"),
            "origin": ("nobody", "not in the registry of upstreams"),
            "commit": ("c" * 7, "full commit id"),
            "licence": ("Apache-2.0 OR", "not an SPDX expression"),
            "changes": (" ", "changes is empty"),
            "level": ("PERFECT", "is not one of PORTED, VALIDATED, PROVEN"),
            "classification": ("TRUE", "not a fact label"),
            "ported": ("22/12/2026", "ported must be a date"),
            "compared": ("yesterday", "compared must be a date"),
            "paths": ([], "paths is empty"),
            "evidence": ([], "evidence is empty"),
        }
        for key, (value, words) in broken.items():
            with self.subTest(key=key):
                self.assertEqual(self.refused(words, **{key: value}), [])

    def test_the_keys_and_their_kinds(self):
        short = dict(HASH)
        del short["licence"]
        self.refused("missing key licence", short)
        self.refused("unknown key colour", colour="red")
        self.refused("commit must be a string", commit=7)
        self.refused("cryptographic must be true or false", cryptographic="yes")
        self.refused("paths must be a list of strings", paths="guizo/programs/hash")
        self.refused("used_by must be a list of strings", used_by=[1])
        self.refused("used_by names something twice", used_by=["guizo/programs/print_hash"] * 2)

    def test_a_licence_that_is_not_the_one_of_the_origin(self):
        self.refused("'MIT' is not the origin's, 'Apache-2.0'", licence="MIT")
        self.refused("not an SPDX expression", licence="UNKNOWN")
        # The forge does not know the licence of every origin. Then the entry has what the files say.
        unknown = registry.Upstream(**{**vars(ORIGIN), "license": "UNKNOWN"})
        self.assertEqual(self.check(dict(HASH, licence="MIT"), origin=unknown)[1], [])

    def test_a_port_that_is_proven_names_the_property(self):
        self.refused("must name the property", level="PROVEN", property=" ")
        self.assertEqual(self.check(dict(HASH, level="PROVEN"))[1], [])
        self.assertEqual(self.check(dict(HASH, level="PORTED", property=""))[1], [])

    def test_a_cryptographic_port_is_experimental(self):
        self.refused("a cryptographic port is EXPERIMENTAL", classification="MEASURED")
        self.assertEqual(self.check(dict(HASH, classification="MEASURED", cryptographic=False))[1], [])

    def test_the_origin_is_not_compared_before_the_port(self):
        self.refused("compared is before ported", compared="2026-12-21")

    def test_a_path_that_is_not_there(self):
        self.refused("'guizo/programs/hush' is not a path", paths=["guizo/programs/hush"])
        self.refused("'guizo/programs/hash/COPYING' is not a path", licence_file="guizo/programs/hash/COPYING")
        self.refused("'guizo/no-record.json' is not a path", evidence=["guizo/no-record.json"])
        for name in ("guizo/programs/../programs/hash", "guizo\\programs\\hash", self.root.as_posix()):
            with self.subTest(name=name):
                self.refused("is not a path of this repository", paths=[name])
        # These two are there, and neither is a file. The empty name is the root of the repository.
        for name in ("", "guizo/programs/hash"):
            with self.subTest(name=name):
                self.refused(f"{name!r} is not a file", licence_file=name)
                self.refused(f"{name!r} is not a file", evidence=[name])

    def test_a_folder_that_is_not_a_crate(self):
        self.refused("guizo/programs/hash/src is not a crate", paths=["guizo/programs/hash/src"])
        self.write("guizo/programs/notes/page.md", "")
        self.refused("guizo/programs/notes is not a crate", paths=["guizo/programs/notes"])
        self.uses("empty", '"@rattle//library/std"')
        self.refused("guizo/programs/empty has no source file", paths=["guizo/programs/empty"])

    def test_a_source_that_does_not_say_where_it_came_from(self):
        for text in ("fn hash() {}\n", NOTE.replace(COMMIT, "d" * 40), NOTE.replace("example/hash", "example/other")):
            with self.subTest(text=text):
                self.write("guizo/programs/hash/src/more/deep.rt", text)
                self.refused("guizo/programs/hash/src/more/deep.rt does not name example/hash and the commit", HASH)

    def test_a_notice_that_does_not_name_the_port(self):
        self.write("guizo/NOTICE", "guizo/programs/hash\n")
        self.refused("guizo/NOTICE does not name example/hash", HASH)
        self.write("guizo/NOTICE", "https://github.com/example/hash\n")
        self.refused("guizo/NOTICE does not name guizo/programs/hash", HASH)
        (self.root / "guizo/NOTICE").unlink()
        self.refused("guizo/NOTICE does not name guizo/programs/hash", HASH)

    def test_a_user_that_the_entry_leaves_out(self):
        self.refused("used_by lacks guizo/programs/print_hash", used_by=[])
        # A crate inside the folder of the port came with it.
        self.uses("hash/check", '"//hash"')
        self.assertEqual(self.check(HASH)[1], [])
        for crate, label in (("sign", '"//hash:hash"'), ("sign", '"@guizo_programs//hash"'), ("tools/seal", '"//hash"')):
            with self.subTest(crate=crate, label=label):
                self.uses(crate, label)
                self.refused(f"used_by lacks guizo/programs/{crate},", HASH)

    def test_a_user_that_does_not_use_it(self):
        self.refused("used_by has guizo/programs/hash,", used_by=["guizo/programs/print_hash", "guizo/programs/hash"])
        for rest in ('"//hash_fast"', '"@rattle//hash"', '"//other",\n        # "//hash"'):
            with self.subTest(rest=rest):
                self.uses("print_hash", rest)
                self.refused("used_by has guizo/programs/print_hash,", HASH)

    def library(self, **changed):
        """An entry about a library in Rust, which another one uses."""
        note = f"// From example/hash, src/lib.rs, commit\n// {COMMIT}, under Apache-2.0.\n"
        self.write("guizo/NOTICE", "guizo/stack/two-words and guizo/cargo, from https://github.com/example/hash\n")
        self.write("guizo/stack/two-words/src/lib.rs", note)
        self.write("guizo/stack/user/src/lib.rs", "use two_words::Word;\n")
        paths = {"paths": ["guizo/stack/two-words"], "used_by": ["guizo/stack/user"]}
        return dict(HASH, name="two_words", cryptographic=False, **{**paths, **changed})

    def test_a_library_is_a_port_too(self):
        entry = self.library()
        self.assertEqual(self.check(entry)[1], [])
        self.write("guizo/stack/two-words/src/deep.rs", "fn word() {}\n")
        self.refused("guizo/stack/two-words/src/deep.rs does not name example/hash and the commit", entry)
        (self.root / "guizo/stack/two-words/src/lib.rs").unlink()
        self.refused("guizo/stack/two-words is not a crate", entry)

    def test_a_library_that_the_declared_user_does_not_name(self):
        entry = self.library()
        for text in ("fn main() {}\n", "// two_words::Word\n", "use crate::two_words::Word;\n", "use not_two_words::Word;\n"):
            with self.subTest(text=text):
                self.write("guizo/stack/user/src/lib.rs", text)
                self.refused("used_by has guizo/stack/user, which does not name it", entry)
        self.refused("used_by has guizo/stack/nobody,", self.library(used_by=["guizo/stack/nobody"]))

    def test_the_command_is_a_port_too(self):
        entry = self.library(paths=["guizo/cargo"], used_by=[])
        self.write("guizo/cargo/README.md", "# The command\n")
        self.refused("guizo/cargo has no source file", entry)
        self.write("guizo/cargo/cargo-guizo", "#!/usr/bin/env python3\n")
        self.refused("guizo/cargo/cargo-guizo does not name example/hash and the commit", entry)
        self.write("guizo/cargo/cargo-guizo", f"#!/usr/bin/env python3\n# From example/hash, commit {COMMIT}.\n")
        self.assertEqual(self.check(entry)[1], [])
        self.write("guizo/tools/run.py", "")
        self.refused("guizo/tools is not a crate", self.library(paths=["guizo/tools"], used_by=[]))

    def test_an_entry_twice(self):
        found = self.refused("hash is in an entry before this one", HASH, HASH)
        self.assertEqual(len(found), 1)
        self.refused("guizo/programs/hash is in an entry before this one", HASH, dict(HASH, name="hush"))

    def test_a_document_that_is_no_registry(self):
        for document, words in (
            ([], "not a TOML table"),
            ({"schema": 1}, "no [[port]] entry"),
            ({"schema": 2, "port": [HASH]}, "schema must be 1"),
            ({"schema": 1, "port": [HASH], "ports": []}, "unknown top level keys: ports"),
            ({"schema": 1, "port": ["hash"]}, "not a table"),
        ):
            with self.subTest(words=words):
                self.assertIn(words, "\n".join(ports.validate(document, [ORIGIN], self.root)[1]))

    def test_a_file_that_is_not_toml_is_an_error_not_a_crash(self):
        found, errors = ports.load(Path(__file__), [ORIGIN], self.root)
        self.assertEqual(found, [])
        self.assertEqual(len(errors), 1)
        self.assertEqual(len(ports.load(self.root / "no-file.toml", [ORIGIN], self.root)[1]), 1)

    def test_the_registry_of_this_repository_is_good(self):
        upstreams, errors = registry.load(ROOT / "guizo/registry/upstreams.toml", require_base=True)
        self.assertEqual(errors, [])
        found, errors = ports.load(ROOT / "guizo/registry/ports.toml", upstreams, ROOT)
        self.assertEqual(errors, [])
        self.assertIn("sha256", [port.name for port in found])


if __name__ == "__main__":
    unittest.main()
