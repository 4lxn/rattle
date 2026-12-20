import tempfile
import unittest
from pathlib import Path

import floor_docs

GOOD = """schema: cicd
document: CICD
enforcement:
  a-rule:
  - gate:check.sh
body:
  a-rule: Words.
"""


def tree(text):
    d = Path(tempfile.mkdtemp())
    (d / "check.sh").write_text("")
    (d / "CICD.yaml").write_text(text)
    return d


class FloorDocs(unittest.TestCase):
    def test_the_real_files_pass(self):
        root = Path(__file__).resolve().parents[2]
        if not (root / "DOCUMENTATION.yaml").is_file():
            self.skipTest("a copy of .github alone (ci_controls); floor_docs.py runs on the checkout in CI")
        self.assertEqual(floor_docs.check(root), [])

    def test_a_bound_rule_passes(self):
        self.assertEqual(floor_docs.check(required=(), root=tree(GOOD)), [])

    def test_a_rule_with_no_check_is_refused(self):
        p = floor_docs.check(required=(), root=tree(GOOD + "  other: More words.\n"))
        self.assertEqual(len(p), 1)
        self.assertIn("other: a rule with no check", p[0])

    def test_a_ref_that_does_not_resolve_is_refused(self):
        p = floor_docs.check(required=(), root=tree(GOOD.replace("gate:check.sh", "gate:gone.sh")))
        self.assertEqual(len(p), 1)
        self.assertIn("no such file", p[0])

    def test_a_check_with_no_rule_is_refused(self):
        p = floor_docs.check(required=(), root=tree(GOOD.replace("body:\n  a-rule: Words.\n", "body:\n")))
        self.assertIn("checks with no rule", p[0])

    def test_a_missing_required_document_is_refused(self):
        d = tree(GOOD)
        p = floor_docs.check(d, required=("CICD", "FIXLOG"))
        self.assertEqual(p, ["FIXLOG.yaml: missing, and every checkout holds it"])

    def test_a_required_document_that_names_another_is_refused(self):
        d = tree(GOOD)
        (d / "FIXLOG.yaml").write_text("schema: fixlog\ndocument: CICD\nbody: {}\n")
        p = floor_docs.check(d, required=("FIXLOG",))
        self.assertEqual(p, ["FIXLOG.yaml: has no 'document: FIXLOG' line"])


if __name__ == "__main__":
    unittest.main()
