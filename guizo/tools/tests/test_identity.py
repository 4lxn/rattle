# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from guizo_tools import identity  # noqa: E402

DOMAINS = ("users.noreply.github.com",)
ADDRESSES = ("forge@example.org",)
GOOD = "1+someone@users.noreply.github.com"
PRIVATE = "someone@example.com"


def problems(author, committer, addresses=ADDRESSES):
    return identity.check([identity.Commit("a" * 40, author, committer)], DOMAINS, addresses)


class IdentityCheckTest(unittest.TestCase):
    def test_allowed_author_and_committer_pass(self):
        self.assertEqual(problems(GOOD, GOOD), [])

    def test_a_listed_address_passes_in_both_roles(self):
        self.assertEqual(problems(GOOD, "forge@example.org"), [])
        self.assertEqual(problems("forge@example.org", GOOD), [])

    def test_the_address_of_the_forge_passes_when_listed(self):
        forge = "noreply@github.com"  # leakscan:allow email
        self.assertEqual(problems(GOOD, forge, (forge,)), [])
        self.assertEqual(len(problems(GOOD, forge)), 1)

    def test_a_private_author_is_found_and_not_printed(self):
        found = problems(PRIVATE, GOOD)
        self.assertEqual(found, ["aaaaaaaaaaaa: the author address is outside the allowed domains"])
        self.assertNotIn("example.com", found[0])

    def test_a_private_committer_is_found(self):
        found = problems(GOOD, PRIVATE)
        self.assertEqual(found, ["aaaaaaaaaaaa: the committer address is outside the allowed domains"])

    def test_both_addresses_give_two_findings(self):
        self.assertEqual(len(problems(PRIVATE, "other@example.com")), 2)

    def test_a_domain_that_only_looks_alike_fails(self):
        self.assertEqual(len(problems("x@users.noreply.github.com.example.com", GOOD)), 1)  # leakscan:allow email
        self.assertEqual(len(problems("x@evil-users.noreply.github.com", GOOD)), 1)  # leakscan:allow email
        self.assertEqual(len(problems("x@noreply.github.com", GOOD)), 1)  # leakscan:allow email

    def test_an_empty_or_malformed_address_fails(self):
        self.assertEqual(len(problems("", GOOD)), 1)
        self.assertEqual(len(problems("@users.noreply.github.com", GOOD)), 1)
        self.assertEqual(len(problems("users.noreply.github.com", GOOD)), 1)

    def test_the_address_is_compared_without_case(self):
        self.assertEqual(problems("1+someone@Users.NoReply.GitHub.com", "Forge@Example.org"), [])

    def test_no_commit_is_no_finding(self):
        self.assertEqual(identity.check([], DOMAINS, ADDRESSES), [])


class ParseLogTest(unittest.TestCase):
    def test_records_are_read_in_order(self):
        text = f"{'a' * 40}\x1f{PRIVATE}\x1fother@example.com\x1e\n{'b' * 40}\x1f{GOOD}\x1f{GOOD}\x1e\n"
        self.assertEqual(
            identity.parse_log(text),
            [
                identity.Commit("a" * 40, PRIVATE, "other@example.com"),
                identity.Commit("b" * 40, GOOD, GOOD),
            ],
        )

    def test_empty_output_is_no_commit(self):
        self.assertEqual(identity.parse_log(""), [])


class GitCommitsTest(unittest.TestCase):
    def git(self, root, *arguments, author=GOOD, committer=GOOD):
        environment = dict(os.environ)
        environment.update(
            {
                "GIT_AUTHOR_NAME": "A",
                "GIT_AUTHOR_EMAIL": author,
                "GIT_COMMITTER_NAME": "C",
                "GIT_COMMITTER_EMAIL": committer,
                "GIT_CONFIG_GLOBAL": str(Path(root) / "no-global-config"),
                "GIT_CONFIG_NOSYSTEM": "1",
            }
        )
        done = subprocess.run(["git", "-C", root, *arguments], capture_output=True, check=True, env=environment)
        return done.stdout.decode("utf-8").strip()

    def test_only_the_commits_after_the_base_are_read(self):
        with tempfile.TemporaryDirectory() as root:
            self.git(root, "init", "-q")
            self.git(root, "commit", "-q", "--allow-empty", "-m", "base", author=PRIVATE)
            base = self.git(root, "rev-parse", "HEAD")
            self.git(root, "commit", "-q", "--allow-empty", "-m", "ours")
            self.git(root, "commit", "-q", "--allow-empty", "-m", "leak", committer=PRIVATE)
            leak = self.git(root, "rev-parse", "HEAD")

            after = identity.git_commits(Path(root), base, "HEAD")
            self.assertEqual(len(after), 2)
            self.assertEqual(after[0].sha, leak)
            self.assertEqual(
                identity.check(after, DOMAINS, ADDRESSES),
                [f"{leak[:12]}: the committer address is outside the allowed domains"],
            )
            self.assertEqual(len(identity.git_commits(Path(root), "", "HEAD")), 3)


if __name__ == "__main__":
    unittest.main()
