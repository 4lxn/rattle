# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from guizo_tools import watch  # noqa: E402
from guizo_tools.registry import Upstream  # noqa: E402

BASE_COMMIT = "a" * 40


def upstream(identifier, repo, relation="reference", license="MIT", base_commit="", gone=""):
    return Upstream(
        id=identifier,
        name=identifier,
        kind="project",
        url="https://example.org",
        repo=repo,
        license=license,
        relation=relation,
        area="x",
        priority="P1",
        cadence="weekly",
        classification="VERIFIED",
        last_checked="2026-12-20",
        notes="n",
        base_commit=base_commit,
        gone=gone,
    )


def node(head=BASE_COMMIT, release="v1", license="MIT", archived=False, name=None):
    return {
        "nameWithOwner": name,
        "isArchived": archived,
        "pushedAt": "2026-12-01T00:00:00Z",
        "licenseInfo": {"spdxId": license} if license else None,
        "defaultBranchRef": {"name": "main", "target": {"oid": head, "committedDate": "2026-12-01T00:00:00Z"}},
        "latestRelease": {"tagName": release, "publishedAt": "2026-11-01T00:00:00Z"} if release else None,
    }


class FakeForge:
    """Answers queries from a table and records how many requests were made."""

    def __init__(self, nodes):
        self.nodes = nodes
        self.queries = []

    def __call__(self, query):
        self.queries.append(query)
        data = {}
        for alias, owner, name in __import__("re").findall(r'(r\d+): repository\(owner: "([^"]+)", name: "([^"]+)"\)', query):
            data[alias] = self.nodes.get(f"{owner}/{name}")
        return {"data": data}


UPSTREAMS = [
    upstream("base", "up/base", relation="base", license="Apache-2.0", base_commit=BASE_COMMIT),
    upstream("lib", "up/lib"),
    upstream("paper", ""),
]


def kinds(events):
    return sorted((event.upstream, event.kind) for event in events)


class WatchTest(unittest.TestCase):
    def take(self, nodes):
        return watch.snapshot(UPSTREAMS, FakeForge(nodes), "2026-12-20T00:00:00Z")

    def test_one_request_covers_a_batch_and_entries_without_repo_are_skipped(self):
        forge = FakeForge({"up/base": node(license="Apache-2.0"), "up/lib": node()})
        taken = watch.snapshot(UPSTREAMS, forge, "2026-12-20T00:00:00Z")
        self.assertEqual(len(forge.queries), 1)
        self.assertEqual(sorted(taken["upstreams"]), ["base", "lib"])
        self.assertEqual(taken["upstreams"]["lib"]["release_tag"], "v1")

    def test_batches_split_large_registries(self):
        many = [upstream(f"u{index}", f"up/r{index}") for index in range(5)]
        forge = FakeForge({f"up/r{index}": node() for index in range(5)})
        watch.snapshot(many, forge, "t", batch=2)
        self.assertEqual(len(forge.queries), 3)

    def test_nothing_changed_means_no_event(self):
        nodes = {"up/base": node(license="Apache-2.0"), "up/lib": node()}
        self.assertEqual(watch.diff(UPSTREAMS, self.take(nodes), self.take(nodes)), [])

    def test_first_run_reports_first_seen(self):
        nodes = {"up/base": node(license="Apache-2.0"), "up/lib": node()}
        self.assertEqual(kinds(watch.diff(UPSTREAMS, None, self.take(nodes))), [("base", "FIRST_SEEN"), ("lib", "FIRST_SEEN")])

    def test_every_change_is_reported(self):
        old = self.take({"up/base": node(license="Apache-2.0"), "up/lib": node()})
        new = self.take(
            {
                "up/base": node(head="b" * 40, license="Apache-2.0"),
                "up/lib": node(head="c" * 40, release="v2", license="GPL-3.0-only", archived=True, name="new/lib"),
            }
        )
        self.assertEqual(
            kinds(watch.diff(UPSTREAMS, old, new)),
            [
                ("base", "BASE_MOVED"),
                ("base", "HEAD_MOVED"),
                ("lib", "ARCHIVED"),
                ("lib", "HEAD_MOVED"),
                ("lib", "LICENSE_CHANGED"),
                ("lib", "LICENSE_MISMATCH"),
                ("lib", "NEW_RELEASE"),
                ("lib", "RENAMED"),
            ],
        )

    def test_a_missing_repository_is_reported_and_not_fatal(self):
        new = self.take({"up/base": node(license="Apache-2.0")})
        self.assertIn(("lib", "MISSING"), kinds(watch.diff(UPSTREAMS, None, new)))

    def test_a_repository_that_the_registry_calls_gone_is_no_event_until_it_is_back(self):
        upstreams = [upstream("lib", "up/lib", gone="2026-12-24")]
        away, back = (watch.snapshot(upstreams, FakeForge(nodes), "t") for nodes in ({}, {"up/lib": node()}))
        self.assertEqual(watch.diff(upstreams, back, away), [])
        self.assertIn("| lib | up/lib | gone, seen on 2026-12-24 |", watch.render_markdown(upstreams, away, []))
        self.assertEqual(kinds(watch.diff(upstreams, back, back)), [("lib", "BACK")])

    def test_an_unclassified_licence_is_not_a_mismatch(self):
        nodes = {"up/base": node(license="Apache-2.0"), "up/lib": node(license="NOASSERTION")}
        self.assertEqual(watch.diff(UPSTREAMS, self.take(nodes), self.take(nodes)), [])

    def test_the_report_lists_events_and_state(self):
        new = self.take({"up/base": node(head="b" * 40, license="Apache-2.0"), "up/lib": node()})
        report = watch.render_markdown(UPSTREAMS, new, watch.diff(UPSTREAMS, None, new))
        self.assertIn("| base | BASE_MOVED |", report)
        self.assertIn("| lib | up/lib | aaaaaaaaaaaa |", report)

    def test_the_query_quotes_names(self):
        self.assertIn('repository(owner: "a", name: "b.c")', watch.build_query(["a/b.c"]))


if __name__ == "__main__":
    unittest.main()
