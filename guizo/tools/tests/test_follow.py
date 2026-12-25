# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

import contextlib
import copy
import functools
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from guizo_tools import cli, follow, registry  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
NOW = "2026-12-24T08:00:00Z"
A, B, C, D, E = (letter * 40 for letter in "abcde")
DOCUMENT = {
    "schema": 1,
    "taken_in": ["taken.toml"],
    "quiet": ["*.md", "docs/"],
    "areas": ["src/"],
    "base": {"repo": "up/base", "commit": A, "forks": True, "tracker": True},
    "followed": [{"repo": "rival/one", "why": "It mends the same base."}],
    "owner": [{"login": "rival"}],
    "left": [{"repo": "rival/one", "commit": B, "patch_id": C, "verdict": "later", "why": "Big.", "read_on": "2026-12-24"}],
}


def plan_of(**changes):
    plan, errors = follow.parse({**copy.deepcopy(DOCUMENT), **changes})
    if errors:
        raise AssertionError(errors)
    return plan


def commit(number, repo="rival/one", text="A change", files=("src/a.rs",), parents=1):
    return follow.Commit(number, repo, parents, "2026-12-24", text, tuple(files), 3)


def page(nodes, following=""):
    return {"pageInfo": {"hasNextPage": bool(following), "endCursor": following}, "nodes": nodes}


def fork(name, head, pushed="2026-12-25T00:00:00Z", licence="Apache-2.0"):
    return {"nameWithOwner": name, "pushedAt": pushed, "licenseInfo": {"spdxId": licence}, "branch": {"name": "main", "target": {"oid": head}}}


def item(number, title="A fault", **more):
    return {"number": number, "title": title, "createdAt": "2026-12-23T00:00:00Z", "state": "OPEN", **more}


class Forge:
    """Answers from tables, a page at a time, and keeps the queries."""

    def __init__(self, repositories=None, owners=None, **lists):
        self.repositories = repositories or {}
        self.owners = owners or {}
        self.lists = {"forks": [page([])], "issues": [page([])], "pulls": [page([])], **lists}
        self.queries = []

    def __call__(self, query):
        self.queries.append(query)
        data = {}
        for alias, owner, name in re.findall(r'(f\d+): repository\(owner: "([^"]+)", name: "([^"]+)"\)', query):
            data[alias] = self.repositories.get(f"{owner}/{name}")
        for alias, login in re.findall(r'(o\d+): repositoryOwner\(login: "([^"]+)"\)', query):
            listed = self.owners.get(login)
            data[alias] = None if listed is None else {"repositories": {"nodes": [{"name": one, "description": None} for one in listed]}}
        if "base: repository" in query:
            data["base"] = {which: pages.pop(0) for which, pages in self.lists.items() if f"{which}: " in query}
        return {"data": data}


def head(number, tag="", licence="Apache-2.0"):
    return {"nameWithOwner": "x/y", "licenseInfo": {"spdxId": licence}, "releases": {"nodes": [{"tagName": tag}] if tag else []},
            "branch": {"name": "main", "target": {"oid": number}}}


class RegistryTest(unittest.TestCase):
    def refused(self, words, **changes):
        _, errors = follow.parse({**copy.deepcopy(DOCUMENT), **changes})
        self.assertIn(words, "; ".join(errors))

    def test_a_sound_registry_is_taken_whole(self):
        plan = plan_of()
        self.assertEqual((plan.base, plan.followed, plan.owners, plan.left[0].verdict), ("up/base", {"rival/one": ""}, ("rival",), "later"))

    def test_what_is_wrong_is_said(self):
        entry = DOCUMENT["left"][0]
        self.refused("schema must be 1", schema=2)
        self.refused("unknown keys: folowed", folowed=[])
        self.refused("in 40 digits", base={"repo": "up/base", "commit": "abc"})
        self.refused("stands once", followed=DOCUMENT["followed"] * 2)
        self.refused("needs repo, why", followed=[{"repo": "rival/one"}])
        self.refused("written whole", left=[{**entry, "commit": "abc1234"}])
        self.refused("the verdict is one of later, declined", left=[{**entry, "verdict": "bad"}])
        self.refused("stands twice", left=[entry, entry])
        self.refused("https://", index={"url": "http://example.org"})
        self.refused("a number of days", read_within_days=-1)
        self.refused("quiet is a list of texts", quiet="*.md")
        self.refused("rival/one: gone is a day", followed=[{**DOCUMENT["followed"][0], "gone": "yesterday"}])
        self.refused("rival: gone is a day", owner=[{"login": "rival", "gone": "2026-13-01"}])

    def test_the_registry_of_the_fork_fits_that_of_the_upstreams(self):
        plan = follow.load(ROOT / follow.REGISTRY)
        upstreams, errors = registry.load(ROOT / "guizo/registry/upstreams.toml", require_base=True)
        self.assertEqual((errors, follow.check(plan, upstreams)), ([], []))
        self.assertEqual(plan.base, next(one.repo for one in upstreams if one.relation == "base"))

    def test_the_two_registries_say_the_same_of_the_base_and_of_what_is_gone(self):
        def upstream(repo, **more):
            return registry.Upstream(**{**dict.fromkeys(registry.REQUIRED, "x"), "repo": repo, **more})

        followed = DOCUMENT["followed"][0]
        base, other = (upstream("up/base", relation="base", base_commit=number) for number in (A, B))
        there, away = upstream("rival/one"), upstream("rival/one", gone="2026-12-24")
        self.assertEqual(follow.check(plan_of(), [base, there]), [])
        self.assertIn("the base is", "; ".join(follow.check(plan_of(), [other])))
        self.assertEqual(follow.check(plan_of(followed=[{**followed, "gone": "2026-12-24"}]), [base, away]), [])
        for changes, entry in (({}, away), ({"followed": [{**followed, "gone": "2026-12-23"}]}, away), ({"followed": [{**followed, "gone": "2026-12-24"}]}, there)):
            self.assertIn("followed rival/one: gone is", "; ".join(follow.check(plan_of(**changes), [entry])))

    def test_marks_that_cannot_be_read_are_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "marks.json"
            self.assertEqual(follow.load_marks(path), {})
            for text in ("{", '{"schema": 1}', '{"schema": 2, "heads": {}}'):
                path.write_text(text, encoding="utf-8")
                with self.assertRaises(follow.Unfit):
                    follow.load_marks(path)


class ForgeTest(unittest.TestCase):
    MARKS = {"schema": 1, "read_on": "2026-12-22T00:00:00Z", "heads": {}, "item": 10}

    def test_one_request_covers_everything(self):
        forge = Forge({"rival/one": head(D, "v2")}, {"rival": ["one", "two"]},
                      forks=[page([fork("x/base", E), fork("y/base", A), fork("z/base", D, pushed="2026-12-21T00:00:00Z")], "more")],
                      issues=[page([item(12), item(10)], "more")], pulls=[page([item(11, headRefOid=E)])])
        seen = follow.ask(plan_of(), self.MARKS, forge)
        self.assertEqual((seen.requests, len(forge.queries), seen.problems), (1, 1, []))
        self.assertEqual(seen.heads, {"rival/one": D})
        self.assertEqual(seen.releases, {"rival/one": "v2"})
        self.assertEqual(seen.forks, {"x/base": E})
        self.assertEqual([(one["number"], one["kind"]) for one in seen.items], [(12, "issue"), (11, "pull request")])
        self.assertEqual(seen.repositories, {"rival": {"one": "", "two": ""}})

    def test_only_a_list_that_goes_on_is_asked_again(self):
        forge = Forge({"rival/one": head(D)}, {"rival": []}, forks=[page([fork("x/base", E)], "next"), page([fork("w/base", C)])],
                      issues=[page([item(12)])])
        seen = follow.ask(plan_of(), self.MARKS, forge)
        self.assertEqual(seen.requests, 2)
        self.assertEqual(sorted(seen.forks), ["w/base", "x/base"])
        self.assertIn('after: "next"', forge.queries[1])
        self.assertNotIn("issues", forge.queries[1])
        self.assertNotIn("rival", forge.queries[1])

    def test_what_the_forge_does_not_answer_is_a_problem(self):
        seen = follow.ask(plan_of(), self.MARKS, lambda query: {"data": None, "errors": [{"message": "too much"}]})
        self.assertEqual(len(seen.problems), 5)
        self.assertIn("too much", seen.problems[-1])

    def test_a_list_without_an_end_is_cut_and_said(self):
        with mock.patch.object(follow, "PAGES", 3):
            endless = [page([fork(f"x{index}/base", E)], "next") for index in range(9)]
            seen = follow.ask(plan_of(), self.MARKS, Forge({"rival/one": head(D)}, {"rival": []}, forks=endless))
        self.assertEqual(seen.requests, 3)
        self.assertIn("more than 3 pages of forks", "; ".join(seen.problems))

    def test_a_connection_is_tried_once_more_and_a_refusal_is_not(self):
        for said, tries in (("no connection", 2), ("rate limit (HTTP 403)", 1)):
            transport = mock.Mock(side_effect=RuntimeError(said))
            with self.assertRaises(RuntimeError):
                follow.ask(plan_of(), self.MARKS, transport)
            self.assertEqual(transport.call_count, tries)

    def test_what_the_registry_calls_gone_is_no_problem_until_it_is_back(self):
        plan = plan_of(base={}, followed=[{**DOCUMENT["followed"][0], "gone": "2026-12-24"}], owner=[{"login": "rival", "gone": "2026-12-23"}])
        away = follow.ask(plan, self.MARKS, Forge())
        self.assertEqual((away.problems, away.back), ([], []))
        self.assertEqual(away.gone, ["rival/one, seen on 2026-12-24", "rival, seen on 2026-12-23"])
        back = follow.ask(plan, self.MARKS, Forge({"rival/one": head(D)}, {"rival": ["one"]}))
        self.assertEqual((back.problems, back.gone, back.heads), ([], [], {"rival/one": D}))
        self.assertIn("rival/one resolves again, and the registry says that it was gone on 2026-12-24", back.back)
        self.assertEqual(len(back.back), 2)

    def test_names_are_quoted_and_a_branch_is_asked_for(self):
        query = follow.build_query(plan_of(followed=[{"repo": "a/b.c", "branch": "dev", "why": "w"}]), {})
        self.assertIn('repository(owner: "a", name: "b.c")', query)
        self.assertIn('ref(qualifiedName: "refs/heads/dev")', query)

    def test_an_index_that_cannot_be_read_is_a_problem(self):
        plan = plan_of(index={"url": "https://example.org/index.json"})
        for answer, projects, problems in ((b'{"entries": [{"id": "a"}, {"no": 1}]}', 1, 0), (b"<html>", 0, 1), (b"{}", 0, 1)):
            seen = follow.Seen()
            follow.read_index(plan, lambda address, answer=answer: answer, seen)
            self.assertEqual((len(seen.projects), len(seen.problems)), (projects, problems))

    def test_an_entry_of_the_index_can_hold_anything(self):
        entries = [{"id": "a", "name": 7, "license": ["MIT"], "stars": "many", "description": "\ud800 half"}, {"id": 3}, {"id": ""}, "b", None]
        seen = follow.Seen()
        follow.read_index(plan_of(index={"url": "https://example.org/index.json"}), lambda address: json.dumps({"entries": entries}).encode(), seen)
        self.assertEqual((seen.projects, seen.problems), ([{"id": "a", "description": "? half", "stars": 0}], []))
        follow.read_index(plan_of(index={"url": "https://example.org/index.json"}), lambda address: b"[" * 200000, seen)
        self.assertIn("could not be read: RecursionError", "; ".join(seen.problems))

    def test_an_answer_without_an_end_is_not_read_to_its_end(self):
        self.assertEqual(follow.MOST_BYTES, 64 * 1024 * 1024)
        asked = []

        def answer_of(size):
            answer = mock.MagicMock()
            answer.__enter__.return_value.read.side_effect = lambda most: asked.append(most) or b"x" * min(size, most)
            return answer

        with mock.patch.object(follow, "MOST_BYTES", 8), mock.patch.object(follow.urllib.request, "urlopen", side_effect=lambda *_, **__: answer_of(size)):
            size = 8
            self.assertEqual(follow.https_reader("https://example.org/index.json"), b"x" * 8)
            size = 5000
            seen = follow.Seen()
            follow.read_index(plan_of(index={"url": "https://example.org/index.json"}), follow.https_reader, seen)
        self.assertEqual(asked, [9, 9])
        self.assertEqual(seen.problems, ["the index https://example.org/index.json could not be read: it is longer than 8 bytes"])


class SortTest(unittest.TestCase):
    def states(self, commits, ids=None, taken=(), left=(), before=()):
        """`taken` has the numbers that were taken, and as a table also the project of each."""
        taken = taken if isinstance(taken, dict) else dict.fromkeys(taken, "")
        entries, warnings = follow.sort_out(commits, ids or {}, taken, left, ("*.md", "docs/"), before)
        return [entry.state for entry in entries], warnings, entries

    def test_each_reason_to_leave_the_list(self):
        left = plan_of().left
        commits = [commit(A), commit(B), commit(C), commit(D), commit(E, files=("docs/a.txt", "deep/READ.md")), commit("f" * 40, parents=2)]
        states, _, _ = self.states(commits, {A: "1" * 40, C: "2" * 40, D: "3" * 40}, taken=["1" * 40, C], left=left)
        self.assertEqual(states, ["taken", "left", "taken", "read", "quiet", "merge"])

    def test_the_patch_of_a_commit_that_was_left_is_known_in_another_fork(self):
        self.assertEqual(self.states([commit(D, "other/fork")], {D: C}, left=plan_of().left)[0], ["left"])

    def test_the_same_patch_is_read_once(self):
        states, _, entries = self.states([commit(A), commit(B, "other/fork"), commit(D)], {A: E, B: E, D: "1" * 40}, before=["1" * 40])
        self.assertEqual((states, entries[0].also), (["read", "same", "same"], ["other/fork"]))

    def test_what_its_authors_took_back_is_not_read(self):
        back = commit(B, text=f"Undo\n\nThis reverts commit {A[:12]}.")
        self.assertEqual(self.states([back, commit(A)])[0], ["undone", "undone"])
        again = commit(C, text=f"Again\n\nThis reverts commit {B}.")
        self.assertEqual(self.states([again, back, commit(A)])[0], ["undone", "undone", "read"])

    def test_nobody_takes_back_a_commit_of_another_project(self):
        words = commit(B, "other/fork", text=f"This reverts commit {A}.")
        self.assertEqual(self.states([words, commit(A)])[0], ["read", "read"])

    def test_a_commit_taken_here_and_taken_back_there_is_said_first(self):
        back = [commit(B, text=f"This reverts commit {A}.")]
        states, warnings, _ = self.states(back, taken={A: "Rival/One"})
        self.assertEqual(states, ["read"])
        self.assertIn("was taken here, and rival/one took it back", "; ".join(warnings))
        for project in ("other/fork", ""):
            self.assertEqual(self.states(back, taken={A: project})[1], [])

    def test_what_the_files_name_was_taken(self):
        with tempfile.TemporaryDirectory() as folder:
            for name, text in (("a.toml", f"from {A}"), ("b.toml", f"{B}, and {C[:12]}"), ("c.md", f"{D}, https://github.com/rival/one/commit/{E}")):
                (Path(folder) / name).write_text(text, encoding="utf-8")
            self.assertEqual(follow.taken_numbers(Path(folder), ["*.toml"]), {A: "", B: ""})
            self.assertEqual(follow.taken_numbers(Path(folder), ["c.md"]), {D: "", E: "rival/one"})

    def test_a_quiet_folder_is_one_at_the_root(self):
        self.assertTrue(follow.is_quiet("docs/a.rs", ["docs/"]))
        self.assertFalse(follow.is_quiet("src/docs/a.rs", ["docs/"]))
        self.assertTrue(follow.is_quiet("src/deep/a.md", ["*.md"]))


class WordsTest(unittest.TestCase):
    def test_words_of_others_call_nobody_and_link_nothing(self):
        said = follow.plain("Fix #12 for @someone, see https://example.org/x | a`b <i>\n\x07end")
        self.assertEqual(said, "Fix 12 for someone, see (link) / a'b ‹i› end")
        self.assertEqual(follow.plain("mail a@b"), "mail a@b")
        self.assertEqual(follow.plain("[here](//example.org) or WWW.example.org or ftp://example.org"), "[here] (//example.org) or (link) or (link)")
        self.assertEqual(follow.plain("one\x0btwo\u2028three\u202efour\x1b[31m"), "one two three four [31m")
        self.assertEqual(len(follow.plain("x" * 300, 50)), 50)


class History:
    """A base, a rival beside it and the fork, as folders that git can fetch from."""

    def __init__(self, folder):
        self.folder = Path(folder)
        self.base, self.rival, self.ours = (self.folder / name for name in ("up/base", "rival/one", "ours"))

    def begin(self):
        run = {"check": True, "capture_output": True}
        subprocess.run(["git", "init", "--quiet", "--template=", "-b", "main", str(self.base)], **run)
        self.write(self.base, "src/a.rs", "first line of the file\nsecond line of the file\nthird line of the file\n")
        self.write(self.base, "taken.toml", "")
        self.commit(self.base, "The base")
        for folder in (self.rival, self.ours):
            subprocess.run(["git", "clone", "--quiet", "--template=", str(self.base), str(folder)], **run)

    def git(self, folder, *arguments):
        return subprocess.run(["git", "-C", str(folder), *arguments], check=True, capture_output=True, text=True).stdout.strip()

    def write(self, folder, name, text):
        path = Path(folder) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")

    def commit(self, folder, message):
        self.git(folder, "add", "--all")
        self.git(folder, "commit", "--quiet", "-m", message)
        return self.git(folder, "rev-parse", "HEAD")

    def change(self, folder, message, old, new, name="src/a.rs"):
        text = (Path(folder) / name).read_text(encoding="utf-8")
        self.write(folder, name, text.replace(old, new))
        return self.commit(folder, message)


# Settings for the repositories of these tests, in the place of those of the person who runs them.
SETTINGS = """[user]
name = T
email = t@example.org
[core]
autocrlf = false
[uploadpack]
allowAnySHA1InWant = true
"""


class RunTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scratch = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        cls.addClassCleanup(scratch.cleanup)
        settings = Path(scratch.name) / "settings"
        settings.write_text(SETTINGS, encoding="utf-8", newline="\n")
        alone = mock.patch.dict(os.environ, {"GIT_CONFIG_GLOBAL": str(settings), "GIT_CONFIG_NOSYSTEM": "1"})
        alone.start()
        cls.addClassCleanup(alone.stop)
        cls.first = History(Path(scratch.name) / "first")
        cls.first.begin()
        cls.start = cls.first.git(cls.first.base, "rev-parse", "HEAD")

    def setUp(self):
        scratch = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(scratch.cleanup)
        shutil.copytree(self.first.folder, Path(scratch.name) / "copy")
        self.history = History(Path(scratch.name) / "copy")
        self.objects = Path(scratch.name) / "objects.git"

    def run_list(self, marks=None, forks=(), days=0, **changes):
        history = self.history
        plan = plan_of(base={"repo": "up/base", "commit": self.start, "forks": True}, read_within_days=days, **changes)
        forge = Forge({"rival/one": head(history.git(history.rival, "rev-parse", "HEAD"))}, {"rival": ["one"]},
                      forks=[page([fork(name, number) for name, number in forks])])
        report = follow.run(history.ours, plan, marks or {}, forge, lambda address: b"", self.objects, NOW, source=f"{history.folder.as_posix()}/")
        return plan, report

    def states(self, report):
        return {entry.commit.subject: (entry.state, entry.stands) for entry in report.entries}

    def test_a_patch_is_known_wherever_it_was_applied(self):
        history = self.history
        history.change(history.ours, "Ours, before it", "third line", "third changed line")
        history.change(history.ours, "Mend the first line", "first line", "first mended line")
        history.change(history.rival, "Mend the first line, by them", "first line", "first mended line")
        history.change(history.rival, "Mend the second line", "second line", "second mended line")
        _, report = self.run_list()
        # The third line stands beside both changes, so the patch of the first differs, and its lines tell it.
        self.assertEqual(self.states(report)["Mend the first line, by them"], ("read", "stands here"))
        self.assertEqual(self.states(report)["Mend the second line"], ("read", "fits"))
        self.assertEqual(report.seen.problems, [])

    def test_a_commit_of_the_fork_with_the_same_patch_is_taken(self):
        history = self.history
        for folder in (history.ours, history.rival):
            history.change(folder, "Mend the first line", "first line", "first mended line")
        history.write(history.ours, "src/other.rs", "another file, which moves the head\n")
        history.commit(history.ours, "Another")
        self.assertEqual(self.states(self.run_list()[1]), {"Mend the first line": ("taken", "")})

    def test_a_file_that_names_the_commit_or_its_patch_says_that_it_was_taken(self):
        history = self.history
        number = history.change(history.rival, "Mend the first line", "first line", "first mended line")
        patch = subprocess.run(["git", "patch-id", "--stable"], input=history.git(history.rival, "show", number), capture_output=True,
                               text=True, check=True).stdout.split()[0]
        for text in (number, patch):
            history.write(history.ours, "taken.toml", f'from = "{text}"\n')
            self.assertEqual(self.states(self.run_list()[1]), {"Mend the first line": ("taken", "")})

    def test_a_title_cannot_pass_for_another_commit(self):
        history = self.history
        # The first commit of the base, told once more as a field and a commit in the title of another one.
        forged = "\x1f".join(("Mend the first line", f"\x1e{self.start}", "rival/one", "", "2026-12-24", "Nothing to see"))
        number = history.change(history.rival, forged, "first line", "first mended line")
        entries = self.run_list()[1].entries
        self.assertEqual([(entry.commit.number, entry.commit.subject, entry.commit.files) for entry in entries], [(number, forged, ("src/a.rs",))])

    def test_a_line_of_a_file_cannot_pass_for_a_commit(self):
        history = self.history
        history.change(history.rival, "Mend the first line", "first line of the file", f"first line of the file\x1e{self.start}")
        self.assertEqual(self.states(self.run_list()[1]), {"Mend the first line": ("read", "fits")})

    def test_a_line_ends_only_where_git_ends_it(self):
        history = self.history
        line = "a line that is mended\x0band goes on\u2028and goes on"
        history.write(history.ours, "src/a.rs", f"{line}\nand another line of ours\n")
        history.commit(history.ours, "Ours")
        number = history.change(history.rival, "Mend\x0bthe\u2028first line", "third line of the file\n", f"third line of the file\n{line}\n")
        plan, report = self.run_list()
        self.assertEqual(self.states(report), {"Mend\x0bthe\u2028first line": ("read", "stands here")})
        self.assertIn(f"- `{number[:9]}` rival/one, {report.entries[0].commit.date}: Mend the first line (stands here, 1 line(s) in 1 file(s))\n",
                      follow.render(plan, report, NOW))

    def test_the_name_of_a_file_ends_only_where_git_ends_it(self):
        history = self.history
        history.write(history.rival, "src/a\u2028b.rs", "a file with a strange name\n")
        history.commit(history.rival, "A strange name")
        self.assertEqual([entry.commit.files for entry in self.run_list()[1].entries], [("src/a\u2028b.rs",)])

    def test_forks_come_through_the_base_in_one_fetch(self):
        history = self.history
        history.change(history.rival, "Mend the first line", "first line", "first mended line")
        numbers = []
        for name, old in (("x", "second line"), ("y", "third line")):
            history.git(history.base, "checkout", "--quiet", "-B", name, self.start)
            numbers.append((f"{name}/base", history.change(history.base, f"Mend by {name}", old, f"{old} mended")))
        history.git(history.base, "checkout", "--quiet", "-B", "z", self.start)
        numbers.append(("z/base", history.change(history.base, "Mend the first line, by z", "first line", "first mended line")))
        _, report = self.run_list(forks=numbers)
        self.assertEqual(report.fetches, 2)
        self.assertEqual({name: state for name, (state, _) in self.states(report).items()},
                         {"Mend the first line": "read", "Mend by x": "read", "Mend by y": "read", "Mend the first line, by z": "same"})

    def test_the_fork_does_not_read_its_own_commits(self):
        history = self.history
        history.write(history.ours, "src/own.rs", "")  # a file without a line makes no patch to know it by
        number = history.commit(history.ours, "Our own")
        self.assertEqual(self.states(self.run_list(forks=[("our/fork", number)])[1]), {})

    def test_the_marks_move_and_nothing_is_read_twice(self):
        history = self.history
        history.change(history.rival, "Mend the first line", "first line", "first mended line")
        plan, report = self.run_list()
        self.assertEqual(len(report.entries), 1)
        self.assertEqual((report.marks["read_on"], sorted(report.marks["heads"])), (NOW, ["rival/one"]))
        self.assertEqual(self.run_list(report.marks)[1].entries, [])
        # The same patch in a fork that moves later was read under its other number.
        history.git(history.base, "checkout", "--quiet", "-B", "late", self.start)
        number = history.change(history.base, "The same, later", "first line", "first mended line")
        for _ in range(2):  # the second time from what the scratch repository remembers
            self.assertEqual(self.states(self.run_list(report.marks, [("late/base", number)])[1]), {"The same, later": ("same", "")})

    def test_a_rival_that_wrote_its_history_again_is_listed_from_the_base(self):
        history = self.history
        history.change(history.rival, "Mend the first line", "first line", "first mended line")
        _, report = self.run_list({"schema": 1, "read_on": "2026-12-23T00:00:00Z", "heads": {"rival/one": E}})
        self.assertEqual(len(report.entries), 1)

    def test_what_does_not_come_is_said_and_keeps_its_mark(self):
        history = self.history
        history.change(history.rival, "Mend the first line", "first line", "first mended line")
        marks = {"schema": 1, "read_on": "2026-12-23T00:00:00Z", "heads": {"gone/base": B}, "item": 7}
        _, report = self.run_list(marks, [("gone/base", E)])
        self.assertIn("gone/base: its commits did not come", "; ".join(report.seen.problems))
        self.assertEqual((report.marks["heads"]["gone/base"], report.marks["read_on"]), (B, "2026-12-23T00:00:00Z"))
        self.assertEqual(len(report.entries), 1)

    def test_nothing_enters_the_repository_of_the_fork(self):
        history = self.history
        number = history.change(history.rival, "Mend the first line", "first line", "first mended line")
        self.run_list()
        self.assertNotEqual(subprocess.run(["git", "-C", str(history.ours), "cat-file", "-e", number], capture_output=True).returncode, 0)

    def test_the_lines_of_a_change_are_compared(self):
        history = self.history
        history.change(history.ours, "Ours", "second line of the file", "a second line of our own")
        history.write(history.rival, "src/new.rs", "a file that the fork does not have\n")
        history.commit(history.rival, "A new file")
        history.change(history.rival, "On other lines", "second line of the file", "second line, by the rival")
        history.change(history.rival, "Only adds", "third line of the file\n", "third line of the file\nand a fourth line of the file\n")
        states = self.states(self.run_list()[1])
        self.assertEqual([states[name] for name in ("A new file", "On other lines", "Only adds")], [("apart", ""), ("read", "differs"), ("read", "adds")])

    def test_marks_that_nobody_moves_are_overdue(self):
        self.history.change(self.history.rival, "Mend the first line", "first line", "first mended line")
        marks = {"schema": 1, "read_on": "2026-12-20T00:00:00Z", "heads": {}}
        self.assertEqual([self.run_list(marks, days=days)[1].overdue for days in (0, 3, 5)], [0, 4, 0])

    def test_the_list_for_a_person(self):
        history = self.history
        history.change(history.rival, "Mend #5 for @someone", "first line", "first mended line")
        plan, report = self.run_list({"schema": 1, "read_on": "2026-12-23T00:00:00Z", "heads": {}, "repositories": {"rival": []}, "releases": {}})
        report.seen.items = [{"kind": "issue", "taken": False, **item(9, "Crash in #8 | x")}]
        report.seen.gone, report.seen.back = ["lost/one, seen on 2026-12-20"], ["found/one resolves again"]
        report.new_projects = [{"id": "a", "name": "<b>a</b>", "license": "[x](//example.org) @someone", "description": "Tells #3"}]
        text = follow.render(plan, report, NOW)
        self.assertIn("## Gone from the forge\n\n- lost/one, seen on 2026-12-20\n\n## Back on the forge\n\n- found/one resolves again\n", text)
        self.assertIn("- ‹b›a‹/b› ([x] (//example.org) someone): Tells 3", text)
        self.assertIn("1 commit(s) to read, 1 of them in the followed projects, of 1 new since the marks of 2026-12-23T00:00:00Z", text)
        self.assertIn("### src/ (1)", text)
        self.assertIn("rival/one, ", text)
        self.assertIn("Mend 5 for someone (fits, 2 line(s) in 1 file(s))", text)
        self.assertIn("- issue 9 (2026-12-23, open): Crash in 8 / x", text)
        self.assertIn("## New repositories (1)", text)
        self.assertIn("## Kept for later (1)", text)
        self.assertNotRegex(text, r"#\d|@\w")
        self.assertEqual(follow.as_json(report)["commits"][0]["subject"], "Mend #5 for @someone")

    def test_the_command_writes_the_list_and_the_marks(self):
        history = self.history
        number = history.change(history.rival, "Mend the first line", "first line", "first mended line")
        history.write(history.ours, "followed.toml", 'schema = 1\n[[followed]]\nrepo = "rival/one"\nwhy = "It mends the same base."\n')
        forge = Forge({"rival/one": head(number)})
        command = ["--root", str(history.ours), "follow", "--file", "followed.toml", "--marks", "marks.json", "--via-gh"]

        here = functools.partial(follow.run, source=f"{history.folder.as_posix()}/")

        def run(*more):
            with mock.patch.object(cli.watch, "gh_cli_transport", return_value=forge), mock.patch.object(follow, "run", here), \
                    contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                return cli.main([*command, *more])

        written = history.ours / "list.json"
        self.assertEqual(run("--mark", "--out", str(written)), 0)
        self.assertEqual(json.loads((history.ours / "marks.json").read_text(encoding="utf-8"))["heads"], {"rival/one": number})
        self.assertIn(number, [one["commit"] for one in json.loads(written.read_text(encoding="utf-8"))["commits"]])
        self.assertEqual(run("--out", str(written)), 0)
        self.assertEqual(json.loads(written.read_text(encoding="utf-8"))["commits"], [])
        forge.repositories.clear()
        self.assertEqual(run(), 1)
        (history.ours / "marks.json").write_text("{", encoding="utf-8")
        self.assertEqual(run(), 2)


if __name__ == "__main__":
    unittest.main()
