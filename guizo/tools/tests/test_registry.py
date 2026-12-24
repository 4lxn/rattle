# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from guizo_tools import registry  # noqa: E402

BASE = {
    "id": "rattle",
    "name": "Rattle",
    "kind": "project",
    "url": "https://example.org/rattle",
    "repo": "example/rattle",
    "license": "Apache-2.0",
    "relation": "base",
    "area": "language",
    "priority": "P0",
    "cadence": "daily",
    "classification": "VERIFIED",
    "last_checked": "2026-12-20",
    "notes": "The base of the fork.",
    "base_commit": "a" * 40,
}
PAPER = {
    "id": "some-paper",
    "name": "Some paper",
    "kind": "paper",
    "url": "https://example.org/paper",
    "repo": "",
    "license": "n/a",
    "relation": "attack-literature",
    "area": "traffic analysis",
    "priority": "P2",
    "cadence": "quarterly",
    "classification": "DOCUMENTED UPSTREAM",
    "last_checked": "2026-12-20",
    "notes": "A reference.",
}


def document(*entries):
    return {"schema": 1, "upstream": [copy.deepcopy(entry) for entry in entries]}


class RegistryTest(unittest.TestCase):
    def errors(self, doc, require_base=True):
        return registry.validate(doc, require_base=require_base)[1]

    def test_a_good_registry_passes(self):
        entries, errors = registry.validate(document(BASE, PAPER), require_base=True)
        self.assertEqual(errors, [])
        self.assertEqual([entry.id for entry in entries], ["rattle", "some-paper"])

    def test_every_broken_field_is_refused(self):
        broken = {
            "id": "Not Kebab",
            "kind": "library",
            "relation": "friend",
            "cadence": "hourly",
            "priority": "P9",
            "classification": "TRUE",
            "url": "http://example.org",
            "repo": "no-slash",
            "license": "MIT OR",
            "last_checked": "20/12/2026",
            "area": " ",
            "notes": "",
        }
        for key, value in broken.items():
            with self.subTest(key=key):
                entry = dict(PAPER, **{key: value})
                self.assertTrue(self.errors(document(BASE, entry)), f"{key}={value!r} was accepted")

    def test_missing_and_unknown_keys_are_refused(self):
        entry = dict(PAPER)
        del entry["license"]
        self.assertIn("missing key license", " ".join(self.errors(document(BASE, entry))))
        self.assertIn("unknown key colour", " ".join(self.errors(document(BASE, dict(PAPER, colour="red")))))

    def test_duplicate_ids_are_refused(self):
        self.assertIn("duplicate id", " ".join(self.errors(document(BASE, PAPER, PAPER))))

    def test_a_repository_that_is_gone(self):
        there = dict(PAPER, repo="some/paper")
        self.assertEqual(self.errors(document(BASE, dict(there, gone="2026-12-24"))), [])
        self.assertIn("gone must be a date", " ".join(self.errors(document(BASE, dict(there, gone="yesterday")))))
        self.assertIn("gone must be a date", " ".join(self.errors(document(BASE, dict(there, gone="")))))
        self.assertIn("gone must be a string", " ".join(self.errors(document(BASE, dict(there, gone=True)))))
        for entries in ((BASE, dict(PAPER, gone="2026-12-24")), (dict(BASE, gone="2026-12-24"),)):
            self.assertIn("gone is only for a repository", " ".join(self.errors(document(*entries))))

    def test_the_base_rules(self):
        self.assertIn("exactly one", " ".join(self.errors(document(PAPER))))
        self.assertIn("exactly one", " ".join(self.errors(document(BASE, dict(BASE, id="second")))))
        self.assertIn("full commit id", " ".join(self.errors(document(dict(BASE, base_commit="abc")))))
        self.assertIn("only for the base", " ".join(self.errors(document(BASE, dict(PAPER, base_commit="b" * 40)))))
        self.assertEqual(self.errors(document(PAPER), require_base=False), [])
        self.assertIn("may not have a base", " ".join(self.errors(document(BASE), require_base=False)))

    def test_licence_expressions(self):
        for good in ("MIT", "MIT OR Apache-2.0", "(MIT OR Apache-2.0) AND BSD-3-Clause", "GPL-2.0-only WITH Linux-syscall-note"):
            with self.subTest(good=good):
                self.assertEqual(self.errors(document(BASE, dict(PAPER, license=good))), [])
        self.assertEqual(registry.license_ids("(MIT OR Apache-2.0) AND ISC"), ["MIT", "Apache-2.0", "ISC"])

    def test_a_file_that_is_not_toml_is_an_error_not_a_crash(self):
        entries, errors = registry.load(Path(__file__), require_base=True)
        self.assertEqual(entries, [])
        self.assertEqual(len(errors), 1)


if __name__ == "__main__":
    unittest.main()
