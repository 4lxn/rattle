# Copyright 2026 Open Rattle contributors
# SPDX-License-Identifier: Apache-2.0
import tempfile
import unittest
from pathlib import Path

import naming

ROOT = naming.ROOT


def tree(files, words=("http", "ui", "web", "crates"), retired=(("buzztail", "`cargo rattle`", "rfcs/old.md"),)):
    d = Path(tempfile.mkdtemp())
    rows = "\n".join(f"| {w} | x |" for w in words)
    gone = "\n".join(f"| {n} | {u} | {k} |" for n, u, k in retired)
    (d / "NAMING.md").write_text(f"# Naming\n\n## Words\n\n| Word | Meaning |\n|---|---|\n{rows}\n\n"
                                 f"## Retired names\n\n| Name | Use instead | Kept only in |\n|---|---|---|\n{gone}\n")
    for path, body in files.items():
        (d / path).parent.mkdir(parents=True, exist_ok=True)
        (d / path).write_text(body)
    return d, ["NAMING.md", *files]


class Naming(unittest.TestCase):
    def test_the_repository_follows_its_naming_rule(self):
        self.assertEqual(naming.check(ROOT, naming.tracked(ROOT)), [])

    def test_plain_names_pass(self):
        root, files = tree({"stack/ui-web/README.md": "", "stack/http2/README.md": "", "rattle/bazel/crates.bzl": ""})
        self.assertEqual(naming.check(root, files), [])

    def test_an_invented_crate_folder_is_refused(self):
        root, files = tree({"stack/snakeskin/README.md": ""})
        [error] = naming.check(root, files)
        self.assertIn("stack/snakeskin/: the word 'snakeskin'", error)

    def test_an_invented_word_in_a_bazel_file_is_refused(self):
        root, files = tree({"rattle/bazel/fangs.bzl": ""})
        [error] = naming.check(root, files)
        self.assertIn("rattle/bazel/fangs.bzl", error)

    def test_a_retired_name_in_text_or_a_path_is_refused(self):
        root, files = tree({"docs/a.md": "Install Buzztail first", "tools/buzztail.sh": ""})
        errors = naming.check(root, files)
        self.assertEqual(len(errors), 2, errors)
        self.assertTrue(all("retired name 'buzztail'" in e for e in errors))

    def test_a_retired_name_stays_in_the_files_its_row_keeps(self):
        root, files = tree({"rfcs/old.md": "The draft's name, Buzztail, was dropped."})
        self.assertEqual(naming.check(root, files), [])


if __name__ == "__main__":
    unittest.main()
