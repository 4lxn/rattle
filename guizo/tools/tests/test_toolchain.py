# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Tests of what the installed toolchain is made of. No compiler runs here: the commands are only read."""

from __future__ import annotations

import contextlib
import copy
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))

from guizo_tools import cli, toolchain  # noqa: E402

BIN = "bazel-out/k8-fastbuild/bin"
LIBRARY = f"{BIN}/library"
OUT = f"{BIN}/probes/probe"
LOGIC = ["--logic-hashes", f"{BIN}/bazel/logic.hashes", "--logic", "std=antt/lib/src", "--checked-logic", f"{BIN}/bazel/checked_logic"]
COMMANDS = {
    "RattleBodies": ["rattle", "bodies", "--crate-name", "probe", "--output", f"{OUT}.rtb", "--threads", "1",
                     f"{LIBRARY}/core/core.rti", f"{LIBRARY}/std/std.rti", "probes/src/main.rt"],
    "RattleTheorem": ["rattle", "theorem", "--crate-name", "probe", "--output", f"{OUT}.theorem", "--threads", "4", *LOGIC,
                      "--contracts", f"{LIBRARY}/core/core.contracts", "--untracked", "probes/src/main.rt"],
    "RattleVerdict": ["rattle", "verdict", "--crate-name", "probe", "--output", f"{OUT}.verdict", "--threads", "4", *LOGIC,
                      f"{LIBRARY}/core/core.theorem", f"{OUT}.theorem"],
}
FOLDERS = ("antt/lib/src", f"{BIN}/bazel/checked_logic")
READ = {
    "RattleBodies": [f"{BIN}/rattle", f"{LIBRARY}/core/core.rti", f"{LIBRARY}/std/std.rti", "probes/src/main.rt"],
    "RattleTheorem": [f"{BIN}/rattle", *FOLDERS, f"{BIN}/bazel/logic.hashes", f"{LIBRARY}/core/core.contracts",
                      f"{LIBRARY}/core/core.contracts.below", f"{OUT}.rtb"],
    "RattleVerdict": [f"{BIN}/rattle", *FOLDERS, f"{BIN}/bazel/logic.hashes", f"{LIBRARY}/core/core.theorem", f"{OUT}.theorem"],
}


def said(commands: dict[str, list[str]] = COMMANDS) -> dict:
    """What Bazel says of the three actions, in its own shape: paths as chains of parts, files in sets."""
    parts: dict[tuple[str, ...], int] = {}
    files: dict[str, int] = {}
    data: dict = {"pathFragments": [], "artifacts": [], "depSetOfFiles": [], "actions": [],
                  "targets": [{"id": 1, "label": "//probes:probe"}, {"id": 2, "label": "//library/core:core"}]}

    def part(path: tuple[str, ...]) -> int:
        if path not in parts:
            above = part(path[:-1]) if len(path) > 1 else None
            parts[path] = len(parts) + 1
            data["pathFragments"].append({"id": parts[path], "label": path[-1]} | ({"parentId": above} if above else {}))
        return parts[path]

    def file(path: str) -> int:
        if path not in files:
            files[path] = len(files) + 1
            data["artifacts"].append({"id": files[path], "pathFragmentId": part(tuple(path.split("/")))})
        return files[path]

    for mnemonic, arguments in commands.items():
        first, second = len(data["depSetOfFiles"]) + 1, len(data["depSetOfFiles"]) + 2
        read = [file(path) for path in READ[mnemonic]]
        # The second set holds the first, and the first one more time a file of the second.
        data["depSetOfFiles"] += [{"id": first, "directArtifactIds": read[:2]},
                                  {"id": second, "directArtifactIds": read[1:], "transitiveDepSetIds": [first]}]
        data["actions"].append({"mnemonic": mnemonic, "targetId": 1, "arguments": arguments, "inputDepSetIds": [second],
                                "outputIds": [file(f"{OUT}.{arguments[5].rsplit('.', 1)[1]}")]})
    data["actions"].append({"mnemonic": "RattleBodies", "targetId": 2, "arguments": ["rattle", "bodies"]})
    return data


def links_work(folder: Path) -> bool:
    try:
        (folder / "link").symlink_to("nothing")
    except OSError:
        return False
    (folder / "link").unlink()
    return True


class Toolchain(unittest.TestCase):
    def setUp(self) -> None:
        held = tempfile.TemporaryDirectory()
        self.addCleanup(held.cleanup)
        self.work = Path(held.name)
        self.execroot = self.work / "execroot"
        for crate in toolchain.LIBRARY + toolchain.UNSLICED:
            last = "typing" if crate in toolchain.UNSLICED else "theorem"
            for extension in (*toolchain.CODE, *toolchain.CONTRACTS, last):
                self.write(f"{LIBRARY}/{crate}/{crate}.{extension}", extension if extension != "rts" else "rts of its own")
        for path in (f"{BIN}/rattle", f"{BIN}/bazel/logic.hashes", f"{BIN}/bazel/checked_logic/a/b", "antt/lib/src/Lib.antt",
                     "probes/src/main.rt", f"{OUT}.rtb", f"{OUT}.theorem", f"{LIBRARY}/core/core.rtm"):
            self.write(path, path)
        self.home = self.work / "home"

    def write(self, path: str, text: str) -> None:
        (self.execroot / path).parent.mkdir(parents=True, exist_ok=True)
        (self.execroot / path).write_text(text, encoding="utf-8")

    def freeze(self, data: dict | None = None) -> tuple[int, list[str]]:
        return toolchain.freeze(data or said(), self.execroot, self.home / "toolchain", "probes", "probe")

    def whole(self) -> Path:
        """A toolchain that lacks nothing."""
        self.freeze()
        for name in (*toolchain.TOP, *(f"bin/{name}" for name in toolchain.COMMANDS)):
            (self.home / name).parent.mkdir(parents=True, exist_ok=True)
            (self.home / name).write_text("x", encoding="utf-8")
            (self.home / name).chmod(0o755)
        return self.home


class Freeze(Toolchain):
    def test_what_the_steps_read_is_kept_and_the_probe_is_not(self) -> None:
        count, missing = self.freeze()
        self.assertEqual(missing, [])
        root = self.home / "toolchain" / "root"
        found = {path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()}
        self.assertIn("antt/lib/src/Lib.antt", found)
        self.assertIn(f"{BIN}/bazel/checked_logic/a/b", found)
        self.assertIn(f"{LIBRARY}/core/core.rtm", found)
        self.assertEqual([path for path in found if "probes" in path or path.endswith("bin/rattle")], [])
        # Seven files and folders, and the two that three steps read are one each.
        self.assertEqual(count, 8)

    def test_the_commands_have_blanks_where_the_probe_was(self) -> None:
        self.freeze()
        steps = self.home / "toolchain" / "steps"
        self.assertEqual((steps / "theorem.args").read_text(encoding="utf-8").splitlines(), [
            "theorem", "--crate-name", "@NAME@", "--output", "@OUT@.theorem", "--threads", "4", *LOGIC,
            "--contracts", f"{LIBRARY}/core/core.contracts", "@EXTRA@", "--untracked", "@ROOT@"])
        self.assertEqual((steps / "bodies.args").read_text(encoding="utf-8").splitlines()[-1], "@ROOT@")
        self.assertEqual((steps / "verdict.args").read_text(encoding="utf-8").splitlines()[-1], "@OUT@.theorem")
        self.assertEqual((steps / "layout").read_text(encoding="utf-8"),
                         f"BIN={BIN}\nLIBRARY={','.join(toolchain.LIBRARY)}\nDEPS=core,std\n")

    def test_every_file_that_is_not_there_is_named(self) -> None:
        (self.execroot / f"{BIN}/bazel/logic.hashes").unlink()
        (self.execroot / f"{LIBRARY}/arena/arena.typing").unlink()
        self.assertEqual(self.freeze()[1], [f"{BIN}/bazel/logic.hashes", f"{LIBRARY}/arena/arena.typing"])

    def test_an_action_that_is_missing_or_there_twice_is_an_error(self) -> None:
        data = said()
        with self.assertRaisesRegex(toolchain.Broken, "no theorem and no verdict action for //probes:probe"):
            self.freeze(data | {"actions": data["actions"][:1]})
        with self.assertRaisesRegex(toolchain.Broken, "two bodies actions"):
            self.freeze(data | {"actions": [*data["actions"], data["actions"][0]]})

    def test_a_command_that_cannot_be_filled_in_again_is_an_error(self) -> None:
        for step, change in (("RattleTheorem", lambda it: it[:-2]), ("RattleBodies", lambda it: it[:-1]),
                             ("RattleBodies", lambda it: [*it, "two\nlines"]), ("RattleBodies", lambda it: [*it, "@NAME@"]),
                             ("RattleVerdict", lambda it: ["rattle", "theorem", *it[2:]])):
            commands = copy.deepcopy(COMMANDS)
            commands[step] = change(commands[step])
            with self.subTest(step=step, last=commands[step][-1]), tempfile.TemporaryDirectory() as folder:
                with self.assertRaises(toolchain.Broken):
                    toolchain.freeze(said(commands), self.execroot, Path(folder) / "toolchain", "probes", "probe")

    def test_two_objects_that_are_one_are_kept_once(self) -> None:
        if not links_work(self.work):
            self.skipTest("this system makes no links")
        self.write(f"{LIBRARY}/std/std.rts", "rto")
        self.freeze()
        folder = self.home / "toolchain" / "root" / LIBRARY
        self.assertEqual(os.readlink(folder / "std" / "std.rts"), "std.rto")
        self.assertFalse((folder / "core" / "core.rts").is_symlink())


class Check(Toolchain):
    def test_a_whole_toolchain_has_no_problem(self) -> None:
        self.assertEqual(toolchain.problems(self.whole()), [])

    def test_each_thing_that_is_taken_out_is_named(self) -> None:
        home = self.whole()
        root = f"toolchain/root/{BIN}"
        for path, said_of_it in (
            ("bin/guizo", "bin/guizo is missing"), ("NOTICE", "NOTICE is missing"),
            ("toolchain/steps/verdict.args", "toolchain/steps/verdict.args is missing"),
            (f"{root}/bazel/logic.hashes", "theorem.args names"),
            (f"{root}/library/core/core.contracts.below", "theorem.args needs"),
            (f"{root}/library/bump/bump.typing", "library/bump/bump.typing is missing"),
        ):
            with self.subTest(path=path):
                text = (home / path).read_bytes()
                (home / path).unlink()
                found = toolchain.problems(home)
                self.assertTrue(found and any(it.startswith(said_of_it) for it in found), found)
                (home / path).write_bytes(text)
                (home / path).chmod(0o755)

    def test_a_folder_that_a_command_names_has_to_be_there(self) -> None:
        home = self.whole()
        (home / "toolchain/root/antt/lib/src").rename(home / "toolchain/root/antt/lib/other")
        self.assertEqual(toolchain.problems(home), [f"{step}.args names the folder 'antt/lib/src', which is missing"
                                                    for step in ("theorem", "verdict")])

    def test_a_layout_that_leaves_the_toolchain_is_refused(self) -> None:
        home = self.whole()
        for folder in ("", "/tmp", "../root", "bazel-out/other"):
            with self.subTest(folder=folder):
                (home / "toolchain/steps/layout").write_text(f"BIN={folder}\nLIBRARY=core\nDEPS=core\n", encoding="utf-8")
                self.assertIn("gives no folder of the built files", toolchain.problems(home)[-1])

    def test_a_blank_that_a_command_lost_is_named(self) -> None:
        home = self.whole()
        path = home / "toolchain/steps/theorem.args"
        path.write_text(path.read_text(encoding="utf-8").replace("@EXTRA@\n", ""), encoding="utf-8")
        self.assertEqual(toolchain.problems(home), ["theorem.args has no @EXTRA@"])

    def test_a_link_to_nothing_is_named(self) -> None:
        if not links_work(self.work):
            self.skipTest("this system makes no links")
        home = self.whole()
        (home / "examples/gone").symlink_to("nothing")
        self.assertEqual(toolchain.problems(home), ["examples/gone is a link to nothing"])


class Record(unittest.TestCase):
    RUN = {name: name for name in toolchain.RUN_JSON_FIELDS.split(",")}

    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.package = Path(folder.name) / "package"
        self.other = Path(folder.name) / "other"
        for place, system in ((self.package / "try", "Ubuntu 24.04"), (self.other, "Debian 12")):
            place.mkdir(parents=True)
            (place / "system.txt").write_text(system + "\n", encoding="utf-8")
            (place / "kernel.txt").write_text("Linux 6.1\n", encoding="utf-8")
            (place / "tried.tsv").write_text("prove\t4\t0\nmistake\t2\t1\n", encoding="utf-8")
        (self.other / "image.txt").write_text("debian@sha256:ab\n", encoding="utf-8")
        (self.package / "BUILD-INFO").write_text("version: v0.0.0\nsource: https://example.invalid\n", encoding="utf-8")
        (self.package / "steps.tsv").write_text("proofs\t577\t0\t86737M\n", encoding="utf-8")
        (self.package / "files.tsv").write_text("one.tar.gz\t10\tab12\n", encoding="utf-8")
        (self.package / "sizes.txt").write_text("30\t.\n20\t./bin\n", encoding="utf-8")
        self.refused = self.package / "try/page-mistake.log"
        self.refused.write_text(
            "error: `split` has goals\n  --> /tmp/tmp.1/page/installments/src/main.rt:13:1\n   |\n    goal nothing_is_lost, line 26 : a\n"
            "    goal another, line 27 : b\nerror: and more\n    goal a_third, line 28 : c\n",
            encoding="utf-8",
        )

    def test_a_record_has_the_build_its_files_and_what_was_tried(self) -> None:
        made = toolchain.record(self.package, [self.other], self.RUN)
        self.assertEqual(made["build_info"], {"version": "v0.0.0", "source": "https://example.invalid"})
        self.assertEqual(made["steps"], [{"step": "proofs", "seconds": 577, "exit_status": 0, "free_disk": "86737M"}])
        self.assertEqual(made["files"], [{"file": "one.tar.gz", "bytes": 10, "sha256": "ab12"}])
        self.assertEqual(made["installed_kib"], 30)
        self.assertEqual([(it["system"], it["kernel"], it.get("image")) for it in made["tried"]],
                         [("Ubuntu 24.04", "Linux 6.1", None), ("Debian 12", "Linux 6.1", "debian@sha256:ab")])
        self.assertEqual(made["tried"][1]["commands"][1], {"command": "mistake", "seconds": 2, "exit_status": 1})
        self.assertEqual(made["refused"], {"error": "error: `split` has goals", "place": "installments/src/main.rt:13:1", "goal": "goal nothing_is_lost, line 26 : a"})

    def test_a_refusal_whose_first_error_names_no_goal_is_an_error(self) -> None:
        for said in ("", "error: no\n  --> /tmp/a/src/main.rt:1:1\n", "error: no\n  --> /tmp/a/src/main.rt:1:1\nerror: two\n  --> /tmp/a/src/main.rt:2:1\n    goal one, line 1 : a\n",
                     "error: no\n  --> somewhere\n    goal one, line 1 : a\n"):
            self.refused.write_text(said, encoding="utf-8")
            with self.subTest(said), self.assertRaisesRegex(toolchain.Broken, "the first error does not name a place and a goal"):
                toolchain.record(self.package, [self.other], self.RUN)

    def test_a_system_where_something_went_wrong_has_no_record(self) -> None:
        (self.other / "failures.txt").write_text("the example was not proved\n", encoding="utf-8")
        with self.assertRaisesRegex(toolchain.Broken, "something went wrong on Debian 12"):
            toolchain.record(self.package, [self.other], self.RUN)

    def test_a_line_that_lost_a_field_is_an_error(self) -> None:
        (self.package / "files.tsv").write_text("one.tar.gz\t10\n", encoding="utf-8")
        with self.assertRaisesRegex(toolchain.Broken, "line 1 has 2 field"):
            toolchain.record(self.package, [self.other], self.RUN)

    def test_the_command_writes_the_record(self) -> None:
        run, out = self.package / "run.json", self.package / "record.json"
        run.write_text(json.dumps(self.RUN), encoding="utf-8")
        words = [str(self.package), str(self.other), "--run-json", str(run), "--out", str(out)]
        with contextlib.redirect_stdout(io.StringIO()) as said:
            self.assertEqual(cli.main(["toolchain-record", *words]), 0)
        self.assertIn("v0.0.0, tried on 2 system(s)", said.getvalue())
        self.assertEqual(json.loads(out.read_text(encoding="utf-8"))["schema"], 1)
        (self.other / "system.txt").unlink()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(cli.main(["toolchain-record", *words]), 1)


class Commands(Toolchain):
    def run_cli(self, *words: str) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            status = cli.main([*words])
        return status, out.getvalue()

    def test_the_two_commands_of_the_script(self) -> None:
        actions = self.work / "actions.json"
        actions.write_text(json.dumps(said()), encoding="utf-8")
        words = ("toolchain-freeze", "--actions", str(actions), "--execroot", str(self.execroot), "--package", "probes",
                 "--name", "probe", "--out")
        self.assertEqual(self.run_cli(*words, str(self.home / "toolchain"))[0], 0)
        status, out = self.run_cli("toolchain-check", str(self.home))
        self.assertEqual(status, 1)
        self.assertIn("bin/rattle is missing", out)
        # The folder is there already.
        self.assertEqual(self.run_cli(*words, str(self.home / "toolchain"))[0], 1)
        (self.execroot / "antt/lib/src/Lib.antt").unlink()
        (self.execroot / "antt/lib/src").rmdir()
        status, out = self.run_cli(*words, str(self.work / "second"))
        self.assertEqual((status, "antt/lib/src is named and is not there" in out), (1, True), out)


if __name__ == "__main__":
    unittest.main()
