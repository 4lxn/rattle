# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

import copy
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from guizo_tools import features, ports, records, registry  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
AREAS = [
    {"id": "words", "name": "Words and `signs`", "there": "Loops", "missing": "Jumps"},
    {"id": "reach", "name": "Reach", "there": "", "missing": "The moon"},
]
LOOP = {
    "area": "words",
    "name": "Loops",
    "state": "works",
    "origin": "rattle",
    "run": "original-tests",
    "test": "//tests/loops:loops_test",
    "file": "rattle/tests/loops/src/main.rt",
    "shows": "loop {",
}
JUMP = {"area": "words", "name": "Jumps", "state": "partly", "origin": "guizo", "file": "guizo/docs/JUMPS.md", "shows": "short jumps", "note": "Short ones."}
MOON = {"area": "reach", "name": "The moon", "state": "not yet", "issue": 7}
PORT = SimpleNamespace(name="hash", origin="some-hash", paths=["guizo/programs/hash"])
RAN = {
    "original-tests": features.Run("original-tests-run-9.json", "https://example.org/9", frozenset({"//tests/loops:loops_test"})),
    "antt-suite": features.Run("antt-suite-run-8.json", "https://example.org/8", None),
    "programs": features.Run("programs-run-7.json", "https://example.org/7", frozenset({"prove"})),
    "toolchain": features.Run("toolchain-run-6.json", "https://example.org/6", frozenset({"run"})),
}


class Folder(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def write(self, name: str, text: str) -> None:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="")


class Rows(Folder):
    def setUp(self) -> None:
        super().setUp()
        self.write("rattle/tests/loops/src/main.rt", "fn main() {\n    loop {\n        break;\n    }\n}\n")
        self.write("guizo/docs/JUMPS.md", "There are short jumps.\n")
        self.write("guizo/programs/hash/src/lib.rt", "pub fn hash() {}\n")

    def problems(self, *rows: dict, areas: list | None = None, **more: object) -> list[str]:
        document = {"schema": 1, "area": AREAS if areas is None else areas, "feature": [*rows], **more}
        return features.validate(document, RAN, [PORT], self.root)[2]

    def with_row(self, row: dict, **changes: object) -> list[str]:
        """What is wrong when one row has these values. One that is None is left out."""
        changed = {key: value for key, value in (row | changes).items() if value is not None}
        return self.problems(*(changed if it is row else it for it in (LOOP, JUMP, MOON)))

    def refused(self, row: dict, reason: str, **changes: object) -> None:
        found = self.with_row(row, **changes)
        self.assertTrue(any(reason in it for it in found), found)

    def test_a_good_list(self) -> None:
        areas, rows, errors = features.validate({"schema": 1, "area": AREAS, "feature": [LOOP, JUMP, MOON]}, RAN, [PORT], self.root)
        self.assertEqual(errors, [])
        self.assertEqual([it.name for it in areas], ["Words and `signs`", "Reach"])
        self.assertEqual([it.state for it in rows], ["works", "partly", "not yet"])

    def test_a_file_that_is_gone(self) -> None:
        (self.root / LOOP["file"]).unlink()
        self.assertIn("is not a file of this repository", self.with_row(LOOP)[0])

    def test_a_file_that_lost_what_it_shows(self) -> None:
        self.write(LOOP["file"], "fn main() {}\n")
        self.assertIn("does not have the text 'loop {'", self.with_row(LOOP)[0])

    def test_a_test_that_did_not_pass(self) -> None:
        self.refused(LOOP, "is not among what passed in original-tests-run-9.json", test="//tests/loops:other_test")

    def test_a_file_that_the_test_does_not_use(self) -> None:
        self.write("rattle/tests/loops_and_more/main.rt", "loop {")
        self.refused(LOOP, "is not in the folder of //tests/loops:loops_test", file="rattle/tests/loops_and_more/main.rt")

    def test_a_test_of_the_checker_that_vanished(self) -> None:
        """The record of the checker's tests only counts them, so the file has to have the test."""
        self.write("antt/tests/loops.rs", "// loop {\nfn a_loop_ends() {}\n")
        changes = {"run": "antt-suite", "file": "antt/tests/loops.rs"}
        self.assertEqual(self.with_row(LOOP, **changes, test="a_loop_ends"), [])
        self.refused(LOOP, "has no test a_loop", **changes, test="a_loop")

    def test_a_link_that_git_wrote_as_a_text(self) -> None:
        self.write("rattle/tests/loops/linked.rt", "../../tests/loops/src/main.rt")
        self.assertEqual(self.with_row(LOOP, file="rattle/tests/loops/linked.rt"), [])

    def test_what_works_needs_a_test(self) -> None:
        self.refused(LOOP, "needs a test that passed", run=None, test=None)
        self.refused(LOOP, "run and test go together", test=None)
        self.refused(LOOP, "a test needs its file", file=None, shows=None)
        self.refused(LOOP, "file and shows go together", shows=None)
        self.refused(LOOP, "has no issue", issue=7)
        self.refused(LOOP, "is not one of original-tests", run="a-friend")
        self.refused(LOOP, "run 'stack' has no record", run="stack")

    def test_what_works_in_part_says_which_part(self) -> None:
        self.refused(JUMP, "a note that says which part", note=None)
        self.refused(JUMP, "needs a file", file=None, shows=None)

    def test_what_is_not_there_says_how_that_is_known(self) -> None:
        self.refused(MOON, "needs an issue, a page that says so, or paths", issue=None)
        self.refused(MOON, "comes from nobody", origin="guizo")
        self.assertEqual(self.with_row(MOON, issue=None, file="guizo/docs/JUMPS.md", shows="short jumps"), [])

    def test_what_was_missing_and_came_in(self) -> None:
        self.assertEqual(self.with_row(MOON, issue=None, absent=["guizo/moon", "guizo/moon-*/*.rt"]), [])
        self.write("guizo/moon-lander/main.rt", "")
        self.refused(MOON, "guizo/moon-lander/main.rt exists now", issue=None, absent=["guizo/moon", "guizo/moon-*/*.rt"])

    def test_a_path_that_leads_out(self) -> None:
        for name in ("../secret", "/etc/passwd", "C:/secret", "guizo\\docs"):
            with self.subTest(name):
                self.refused(MOON, "is not a path of this repository", absent=[name])
                self.refused(MOON, "is not a file of this repository", file=name, shows="a")

    def test_the_work_of_others_is_not_called_ours(self) -> None:
        self.refused(LOOP, "came from rattle, and not from guizo", origin="guizo")
        self.refused(JUMP, "came from guizo, and not from rattle", origin="rattle")
        self.refused(JUMP, "came from hash, and not from guizo", file="guizo/programs/hash/src/lib.rt", shows="hash")
        self.assertEqual(self.with_row(JUMP, origin="hash", file="guizo/programs/hash/src/lib.rt", shows="hash"), [])
        self.refused(JUMP, "is not rattle, guizo or a port", origin="a friend")
        self.refused(LOOP, "is not rattle, guizo or a port", origin=None)

    def test_a_row_that_is_not_well_formed(self) -> None:
        self.refused(LOOP, "missing key state", state=None)
        self.refused(LOOP, "unknown key proof", proof="yes")
        self.refused(LOOP, "note must be a text that is not empty", note=" ")
        self.refused(LOOP, "state 'mostly' is not one of", state="mostly")
        self.refused(LOOP, "area 'other' is not in the list", area="other")
        self.refused(MOON, "issue must be the number of an issue", issue=True)
        self.refused(MOON, "absent must be a list of paths", absent="guizo/moon")
        self.assertIn("the name is in a row before this one", self.problems(LOOP, LOOP, JUMP, MOON)[0])

    def test_the_words_of_an_area_fit_its_rows(self) -> None:
        changed = copy.deepcopy(AREAS)
        changed[0]["missing"] = ""
        self.assertIn("area words: `missing`", self.problems(LOOP, JUMP, MOON, areas=changed)[0])
        changed = copy.deepcopy(AREAS)
        changed[1]["there"] = "The sky"
        self.assertIn("area reach: `there`", self.problems(LOOP, JUMP, MOON, areas=changed)[0])
        self.assertIn("area reach: it has no row", self.problems(LOOP, JUMP))

    def test_a_list_that_is_not_well_formed(self) -> None:
        self.assertIn("schema must be 1", self.problems(LOOP, JUMP, MOON, schema=2))
        self.assertIn("unknown top level keys: more", self.problems(LOOP, JUMP, MOON, more=1))
        self.assertIn("there is no [[feature]] entry", self.problems())
        self.assertIn("there is no [[area]] entry", self.problems(LOOP, areas=[]))
        self.assertIn("words is in the list before this one", self.problems(LOOP, areas=[AREAS[0], AREAS[0]])[0])
        self.assertIn("it must have the texts", self.problems(LOOP, areas=[{"id": "words"}])[0])
        self.assertEqual(features.validate([], RAN, [], self.root)[2], ["the list is not a TOML table"])

    def test_the_table_of_the_page_of_the_repository(self) -> None:
        areas, rows, _ = features.validate({"schema": 1, "area": AREAS, "feature": [LOOP, JUMP, MOON]}, RAN, [PORT], self.root)
        self.assertEqual(features.summary(areas, rows).splitlines()[2:], [
            "| [**Words and `signs`**](../guizo/docs/FEATURES.md#words-and-signs) | Loops | Jumps | 1 of 2 |",
            "| [**Reach**](../guizo/docs/FEATURES.md#reach) | Nothing yet | The moon | 0 of 1 |",
        ])

    def test_the_page(self) -> None:
        areas, rows, _ = features.validate({"schema": 1, "area": AREAS, "feature": [JUMP, LOOP | {"name": "a | b"}, MOON]}, RAN, [PORT], self.root)
        page = features.page(areas, rows, RAN, [PORT], {"rattle": "https://example.org/base", "some-hash": "https://example.org/hash"})
        self.assertIn("3 things that you may look for in a language. 1 work, 1 work in part, and 1 are not there yet.", page)
        self.assertEqual(re.findall(r"^\| \[([a-z-]+)\]\(", page, re.M), ["original-tests"], "only the runs that a row names")
        self.assertIn("Of the 1 that work, 1 came with Rattle, which Anthropic wrote, 0 were made here, and 0 came from other projects.", page)
        self.assertEqual([it for it in page.splitlines() if it.startswith(("| a ", "| Jumps", "| The moon"))], [
            r"| a \| b | works | [`//tests/loops:loops_test`](../../rattle/tests/loops/src/main.rt) | [Rattle](https://example.org/base) | |",
            "| Jumps | partly | [JUMPS.md](../../guizo/docs/JUMPS.md) | Guizo | Short ones. |",
            "| The moon | not yet | [issue 7](https://github.com/cfigueiroa/guizo/issues/7) | | |",
        ])


class Runs(Folder):
    """What passed, as the records say it."""

    def setUp(self) -> None:
        super().setUp()
        self.kept = {
            "original-tests-run-1.json": {"parts": [{"facts": {"compiler_sha256": "offered"}, "tests": {"PASSED": ["//a:b"], "FAILED": ["//a:c"]}},
                                                    {"facts": {"compiler_sha256": "offered"}, "tests": {}}]},
            "original-tests-run-2.json": {"parts": [{"facts": {"compiler_sha256": "newer"}, "tests": {"PASSED": ["//a:d"]}}]},
            "antt-suite-run-3.json": {"suites": {"fork": {"failed": 0, "exit_status": 0}}},
            "programs-run-4.json": {"steps": [{"step": "prove", "exit_status": 0}, {"step": "vectors", "exit_status": 1}]},
            "toolchain-run-5.json": {"build_info": {"compiler_sha256": "offered"},
                                     "tried": [{"commands": [{"command": "run"}, {"command": "check"}]}, {"commands": [{"command": "run"}]}]},
        }
        self.write(records.RELEASED, 'record = "toolchain-run-5.json"\n')

    def read(self) -> dict[str, features.Run]:
        for name, record in self.kept.items():
            self.write(f"{records.FOLDER}/{name}", json.dumps({"run": {"url": f"https://example.org/{name}", "conclusion": "success"}, **record}))
        return features.runs(self.root)

    def test_only_what_passed(self) -> None:
        found = self.read()
        self.assertEqual(set(found), {"original-tests", "antt-suite", "programs", "toolchain"})
        self.assertEqual(found["original-tests"], features.Run("original-tests-run-1.json", "https://example.org/original-tests-run-1.json", frozenset({"//a:b"})))
        self.assertEqual(found["programs"].tests, {"prove"})
        self.assertEqual(found["toolchain"].tests, {"run"}, "a command counts when every system was asked")
        self.assertIsNone(found["antt-suite"].tests)

    def test_a_record_that_lists_what_passed(self) -> None:
        self.kept |= {"stack-run-6.json": {"passed": ["json", "csv"]}, "stack-run-7.json": {"passed": ["json"]}}
        self.assertEqual(self.read()["stack"], features.Run("stack-run-7.json", "https://example.org/stack-run-7.json", frozenset({"json"})))

    def test_a_test_of_the_checker_failed(self) -> None:
        self.kept["antt-suite-run-3.json"]["suites"]["fork"]["failed"] = 1
        with self.assertRaisesRegex(ValueError, "a test of the checker failed"):
            self.read()

    def test_the_compiler_that_is_offered_did_not_pass(self) -> None:
        self.kept["toolchain-run-5.json"]["run"] = {"url": "", "conclusion": "failure"}
        with self.assertRaisesRegex(ValueError, "did not succeed"):
            self.read()


class Repository(unittest.TestCase):
    """The list as it is kept."""

    @classmethod
    def setUpClass(cls) -> None:
        upstreams, _ = registry.load(ROOT / "guizo/registry/upstreams.toml", require_base=True)
        taken, _ = ports.load(ROOT / "guizo/registry/ports.toml", upstreams, ROOT)
        cls.areas, cls.rows, cls.errors = features.load(ROOT, taken)

    def test_every_row_has_its_file_and_its_test(self) -> None:
        self.assertEqual(self.errors, [])

    def test_the_page_of_the_repository_stays_short(self) -> None:
        self.assertIn(len(self.areas), range(8, 13))

    def test_the_link_of_each_area_leads_to_its_heading(self) -> None:
        headings = re.findall(r"^## (.+)$", (ROOT / features.PAGE).read_text(encoding="utf-8"), re.M)
        self.assertEqual(headings, [it.name for it in self.areas])
        self.assertEqual(len({features.anchor(it) for it in headings}), len(headings))


if __name__ == "__main__":
    unittest.main()
