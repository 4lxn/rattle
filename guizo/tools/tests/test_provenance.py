# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from guizo_tools import provenance  # noqa: E402

MARKER = "Modified by the Guizo project"
UPSTREAM = {
    "README.md": "# Upstream\nCopyright 2026 Somebody\n",
    "NOTICE": "Upstream notice\nCopyright 2026 Somebody\n",
    "src/a.rs": "// Copyright 2026 Somebody\n// SPDX-License-Identifier: Apache-2.0\nfn a() {}\n",
}


def policy(*divergences):
    document = {
        "schema": 1,
        "base_tag": "base",
        "base_commit": "a" * 40,
        "owned": ["ours/", "OURS.md"],
        "modification_marker": MARKER,
        "divergence": [{"path": path, "kind": kind, "reason": "because"} for path, kind in divergences],
    }
    parsed, errors = provenance.parse_policy(document)
    assert parsed is not None, errors
    return parsed


def check(policy_, changes, head):
    return provenance.check(policy_, changes, UPSTREAM.__getitem__, head.__getitem__, UPSTREAM.__contains__)


class ProvenanceTest(unittest.TestCase):
    def test_new_files_under_owned_paths_need_no_declaration(self):
        self.assertEqual(check(policy(), {"ours/x.md": "added", "OURS.md": "added"}, {}), [])

    def test_an_undeclared_upstream_change_is_refused(self):
        problems = check(policy(), {"src/a.rs": "modified"}, {"src/a.rs": UPSTREAM["src/a.rs"] + MARKER})
        self.assertEqual(len(problems), 1)
        self.assertIn("does not declare", problems[0])

    def test_a_declared_change_with_notices_kept_passes(self):
        head = {"src/a.rs": UPSTREAM["src/a.rs"] + f"// {MARKER}: added b.\nfn b() {{}}\n"}
        self.assertEqual(check(policy(("src/a.rs", "modified")), {"src/a.rs": "modified"}, head), [])

    def test_removing_a_copyright_line_is_refused(self):
        head = {"src/a.rs": f"// SPDX-License-Identifier: Apache-2.0\n// {MARKER}\nfn a() {{}}\n"}
        problems = check(policy(("src/a.rs", "modified")), {"src/a.rs": "modified"}, head)
        self.assertTrue(any("lost the notice line" in problem for problem in problems), problems)

    def test_a_modified_file_without_the_marker_is_refused(self):
        head = {"src/a.rs": UPSTREAM["src/a.rs"] + "fn b() {}\n"}
        problems = check(policy(("src/a.rs", "modified")), {"src/a.rs": "modified"}, head)
        self.assertTrue(any("without the notice" in problem for problem in problems), problems)

    def test_a_notice_file_may_grow_but_not_shrink_or_vanish(self):
        declared = policy(("NOTICE", "modified"))
        grown = {"NOTICE": UPSTREAM["NOTICE"] + f"\n{MARKER}: addendum.\n"}
        self.assertEqual(check(declared, {"NOTICE": "modified"}, grown), [])
        shrunk = {"NOTICE": f"Copyright 2026 Somebody\n{MARKER}\n"}
        self.assertTrue(any("only gain lines" in problem for problem in check(declared, {"NOTICE": "modified"}, shrunk)))
        problems = check(policy(("NOTICE", "deleted")), {"NOTICE": "deleted"}, {})
        self.assertTrue(any("may not be deleted" in problem for problem in problems), problems)

    def test_stale_and_mismatched_declarations_are_refused(self):
        self.assertTrue(any("does not differ" in problem for problem in check(policy(("src/a.rs", "modified")), {}, {})))
        problems = check(policy(("src/a.rs", "deleted")), {"src/a.rs": "modified"}, {"src/a.rs": UPSTREAM["src/a.rs"] + MARKER})
        self.assertTrue(any("declared as deleted" in problem for problem in problems), problems)

    def test_an_upstream_file_cannot_be_relabelled_as_owned(self):
        relabel = provenance.Policy("base", "a" * 40, ("README.md",), MARKER, ())
        problems = provenance.check(
            relabel, {"README.md": "modified"}, UPSTREAM.__getitem__, {"README.md": "x"}.__getitem__, UPSTREAM.__contains__
        )
        self.assertTrue(any("may not exist upstream" in problem for problem in problems), problems)

    def test_a_declaration_under_an_owned_path_is_refused(self):
        problems = check(policy(("ours/x.md", "added")), {"ours/x.md": "added"}, {})
        self.assertTrue(any("under an owned path" in problem for problem in problems), problems)

    def test_policy_shape_errors(self):
        for broken in (
            {"schema": 2},
            {"schema": 1, "base_tag": "t", "base_commit": "short", "owned": ["a/"], "modification_marker": "m"},
            {"schema": 1, "base_tag": "t", "base_commit": "a" * 40, "owned": ["../x"], "modification_marker": "m"},
            {
                "schema": 1,
                "base_tag": "t",
                "base_commit": "a" * 40,
                "owned": ["a/"],
                "modification_marker": "m",
                "divergence": [{"path": "p", "kind": "moved", "reason": "r"}],
            },
        ):
            with self.subTest(broken=broken):
                parsed, errors = provenance.parse_policy(broken)
                self.assertIsNone(parsed)
                self.assertTrue(errors)

    def test_the_notice_of_expected_errors_stands_in_the_program(self):
        entries = policy(("t/a.stderr", "modified"), ("t/a.rt", "modified"))
        changes = {"t/a.stderr": "modified", "t/a.rt": "modified"}
        base = {"t/a.stderr": "error: old\n", "t/a.rt": "fn a() {}\n"}
        told = {"t/a.stderr": "error: new\n", "t/a.rt": f"fn a() {{}}\n// {MARKER}\n"}
        untold = told | {"t/a.rt": "fn a() { }\n"}
        found = [provenance.check(entries, changes, base.__getitem__, head.__getitem__, base.__contains__) for head in (told, untold)]
        self.assertEqual(found[0], [])
        self.assertEqual(sorted(problem.partition(":")[0] for problem in found[1]), ["t/a.rt", "t/a.stderr"])
        linked = told | {"t/a.rt": "../u/b.rt", "u/b.rt": told["t/a.rt"]}
        only = {"t/a.stderr": "modified"}
        self.assertEqual(provenance.check(policy(*only.items()), only, base.__getitem__, linked.__getitem__, base.__contains__), [])

    def test_the_notice_of_an_expected_output_stands_in_the_program(self):
        base = {"t/a.rt": "fn a() {}\n", "t/a.txt": "1\n", "t/a.stdout": "1\n", "t/words.txt": "one\n"}
        for output in ("t/a.txt", "t/a.stdout"):
            changes = {output: "modified", "t/a.rt": "modified"}
            told = {output: "2\n", "t/a.rt": f"fn a() {{}}\n// {MARKER}\n"}
            untold = told | {"t/a.rt": "fn a() { }\n"}
            entries = policy(*changes.items())
            found = [provenance.check(entries, changes, base.__getitem__, head.__getitem__, base.__contains__) for head in (told, untold)]
            self.assertEqual(found[0], [])
            self.assertEqual(sorted(problem.partition(":")[0] for problem in found[1]), sorted(changes))
        # A text that no program prints has room for its own.
        only = {"t/words.txt": "modified"}
        head = {"t/words.txt": "two\n"}
        found = provenance.check(policy(*only.items()), only, base.__getitem__, head.__getitem__, base.__contains__)
        self.assertEqual(found, [f"t/words.txt: modified without the notice {MARKER!r}"])

    def test_one_entry_may_name_several_files(self):
        head = {"src/a.rs": UPSTREAM["src/a.rs"] + MARKER, "README.md": UPSTREAM["README.md"]}
        document = {
            "schema": 1,
            "base_tag": "base",
            "base_commit": "a" * 40,
            "owned": ["ours/"],
            "modification_marker": MARKER,
            "divergence": [
                {"paths": ["src/a.rs", "README.md"], "kind": "modified", "reason": "One reason."},
                {"path": "src/b.rs", "kind": "added", "reason": "Another."},
            ],
        }
        parsed, errors = provenance.parse_policy(document)
        self.assertEqual(errors, [])
        changes = {"src/a.rs": "modified", "README.md": "modified", "src/b.rs": "added"}
        self.assertEqual(check(parsed, changes, head), [f"README.md: modified without the notice {MARKER!r}"])
        self.assertEqual(
            provenance.reasons_of(document),
            {"src/a.rs": "One reason.", "README.md": "One reason.", "src/b.rs": "Another."},
        )
        for changed, words in (
            ({"paths": ["src/a.rs", "src/b.rs"]}, "src/b.rs is declared twice"),
            ({"paths": ["src/a.rs", "src/a.rs"]}, "src/a.rs is declared twice"),
            ({"paths": []}, "not an empty one"),
            ({"paths": "src/a.rs"}, "must be a list"),
            ({"paths": ["src/a.rs", " "]}, "non-empty strings"),
            ({"path": "src/a.rs"}, "either path or paths"),
        ):
            with self.subTest(changed=changed):
                broken = document | {"divergence": [document["divergence"][0] | changed, document["divergence"][1]]}
                parsed, errors = provenance.parse_policy(broken)
                self.assertIsNone(parsed)
                self.assertIn(words, "\n".join(errors))

    def test_helpers(self):
        self.assertTrue(provenance.is_protected("x/LICENSE-MIT"))
        self.assertTrue(provenance.is_protected("NOTICE.md"))
        self.assertFalse(provenance.is_protected("docs/licensing.md"))
        self.assertTrue(provenance.is_owned("ours/deep/file", ("ours/",)))
        self.assertFalse(provenance.is_owned("ours2/file", ("ours/",)))
        self.assertFalse(provenance.is_owned("OURS.md.bak", ("OURS.md",)))


if __name__ == "__main__":
    unittest.main()
