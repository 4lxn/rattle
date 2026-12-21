# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from guizo_tools import scan  # noqa: E402

DOMAINS = ["users.noreply.github.com", "example.org"]


def rules(text):
    return sorted({finding.split(": ")[1] for finding in scan.scan_text("f.md", text, DOMAINS)})


class LeakScanTest(unittest.TestCase):
    def test_clean_text_has_no_finding(self):
        text = "See rattle/bootstrap.sh:7 and https://example.org/a/b.\nContact dev@example.org.\nVersion 10.2.3 of x.\n"
        self.assertEqual(scan.scan_text("f.md", text, DOMAINS), [])

    def test_each_leak_class_is_caught(self):
        # The samples are assembled at run time so that this file does not trip the scan itself.
        samples = {
            "private-key": "-----BEGIN OPENSSH " + "PRIVATE KEY-----",
            "github-token": "token gh" + "p_" + "a" * 36,
            "aws-key": "AK" + "IA" + "ABCDEFGHIJKLMNOP",
            "slack-token": "xo" + "xb-123456789012-abcdef",
            "bearer-token": "Authorization" + ": " + "b" * 30,
            "windows-user-path": "C:" + "\\Users\\" + "someone\\file.txt",
            "msys-user-path": "see /c" + "/Users/" + "someone/file",
            "unix-home-path": "/ho" + "me/someone/.ssh/id",
            "private-ipv4": "host 192." + "168.1.20 answers",
            "email": "write to someone@" + "corp.invalid",
        }
        for rule, sample in samples.items():
            with self.subTest(rule=rule):
                self.assertIn(rule, rules(sample), sample)

    def test_a_line_can_opt_out_of_one_rule_only(self):
        line = "example 192." + "168.0.1 <!-- leakscan:allow private-ipv4 -->"
        self.assertEqual(rules(line), [])
        both = line + " C:" + "\\Users\\" + "x\\y"
        self.assertEqual(rules(both), ["windows-user-path"])

    def test_findings_carry_file_and_line(self):
        found = scan.scan_text("docs/a.md", "ok\n/ho" + "me/u/x\n", DOMAINS)
        self.assertEqual(len(found), 1)
        self.assertTrue(found[0].startswith("docs/a.md:2: unix-home-path"))

    def test_tsv_files_are_scanned_for_leaks(self):
        tsv_path = Path("guizo/ci/mutations/sample.tsv")
        self.assertTrue(scan.is_text_candidate(tsv_path))
        email = "someone@" + "corp.invalid"
        home = "/ho" + "me/someone/secret"
        found = scan.scan_text(str(tsv_path), f"id\tkind\n{email}\t{home}\n", DOMAINS)
        self.assertEqual(len(found), 2)
        self.assertTrue(any("email:" in item for item in found))
        self.assertTrue(any("unix-home-path:" in item for item in found))


class LinkTest(unittest.TestCase):
    FILES = {"docs/A.md", "docs/sub/B.md", "README.md", "docs"}

    def broken(self, name, text):
        return scan.broken_links(name, text, self.FILES.__contains__)

    def test_good_links_pass(self):
        text = "[a](A.md) [b](sub/B.md#part) [r](../README.md) [web](https://example.org) [top](#here) [abs](/README.md)\n"
        self.assertEqual(self.broken("docs/INDEX.md", text), [])

    def test_a_missing_target_is_reported_with_its_line(self):
        found = self.broken("docs/INDEX.md", "fine\n[gone](missing.md)\n")
        self.assertEqual(found, ["docs/INDEX.md:2: broken link to missing.md"])

    def test_a_link_that_climbs_out_of_the_repository_is_broken(self):
        self.assertEqual(len(self.broken("README.md", "[x](../outside.md)\n")), 1)

    def test_code_is_ignored(self):
        text = "```\n[x](nope.md)\n```\nand `[y](nope.md)` inline\n"
        self.assertEqual(self.broken("docs/INDEX.md", text), [])


if __name__ == "__main__":
    unittest.main()
