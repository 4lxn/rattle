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

    def test_a_path_of_antt_through_a_where_is_no_address(self):
        self.assertEqual(rules("`lib.Low.f.@where.g` and `(f.@where.g).@where.h`"), [])
        for local in ("first.last", "a-b", "a_", "a+b"):
            with self.subTest(local=local):
                self.assertEqual(rules(f"to {local}@" + "corp.invalid"), ["email"])

    def test_a_line_can_opt_out_of_one_rule_only(self):
        line = "example 192." + "168.0.1 <!-- leakscan:allow private-ipv4 -->"
        self.assertEqual(rules(line), [])
        both = line + " C:" + "\\Users\\" + "x\\y"
        self.assertEqual(rules(both), ["windows-user-path"])

    def test_findings_carry_file_and_line(self):
        found = scan.scan_text("docs/a.md", "ok\n/ho" + "me/u/x\n", DOMAINS)
        self.assertEqual(len(found), 1)
        self.assertTrue(found[0].startswith("docs/a.md:2: unix-home-path"))

    def test_the_name_of_a_file_does_not_decide_whether_it_is_read(self):
        for name in ("a.md", "a.rs", "a.svg", "a.png", "a.unknown", "a"):
            with self.subTest(name=name):
                found = scan.scan_file(name, ("ok\r\n/ho" + "me/u/x\r\n").encode(), DOMAINS)
                self.assertEqual(found, [f"{name}:2: unix-home-path: /ho" + "me/u/x"])

    def test_a_file_that_is_not_text_is_a_finding(self):
        for data in (b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR", "a text in UTF-16".encode("utf-16")):
            with self.subTest(data=data[:8]):
                self.assertEqual(scan.scan_file("a.md", data, DOMAINS), [f"a.md: {scan.NOT_TEXT}"])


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
