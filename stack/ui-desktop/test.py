# Copyright 2026 Open Rattle contributors
# SPDX-License-Identifier: Apache-2.0
"""Open a real window with examples/check.rs on macOS, off the screen, and let its page check itself. Then ask
for files with examples/dialog.rs: a stand-in for the user answers and cancels, and real panels are made, never seen,
and cancelled.

    python3 -B stack/ui-desktop/test.py          # nothing appears
    python3 -B stack/ui-desktop/test.py --show   # the window comes up for a second
"""

from pathlib import Path
import os
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent

# (folder, crate name), each built on the ones before it.
CRATES = [("foreign", "foreign"), ("ui", "ui"), ("ui-state", "ui_state"), ("json", "json"), ("ui-web", "ui_web"),
          ("ui-desktop", "ui_desktop")]


def build(directory):
    flags = ["rustc", "--edition=2024", "-Dwarnings", "-L", str(directory)]
    for folder, name in CRATES:
        target = directory / f"lib{name}.rlib"
        subprocess.run([*flags, "--crate-type=rlib", "--crate-name", name, HERE.parent / folder / "src/lib.rs",
                        "-o", target], check=True)
        flags.extend(["--extern", f"{name}={target}"])
    for example in ("counter", "check", "native", "dialog"):
        subprocess.run([*flags, HERE / f"examples/{example}.rs", "-o", directory / example], check=True)
    return directory / "check"


def dialogs(work, home):
    chosen = r'Some(["/tmp/a \"b\" \\ é\u{2028}.png", "/tmp/日本.jpg"])'
    for user, opened in (("double", chosen), ("panel", "Some([])")):
        done = subprocess.run([work / "dialog", user], capture_output=True, text=True, timeout=60, env=home)
        shown = f"Ok(Ok(())), then opened {opened}"
        # The stand-in is done with the first of two before the app asks for the second.
        twice = f"Ok(Ok(())) Ok(Ok(())), then opened {opened}, then opened {opened}" if user == "double" else \
            f"Ok(Ok(())) Ok(Err(AlreadyOpen)), then opened {opened}"
        expected = [f"open: {shown}", f"folder: {shown}", "save: Ok(Ok(())), then saved Some([])", f"twice: {twice}",
                    "misnamed: Ok(Err(BadEvent))", "window: true, then closed", f"open: {shown}"]
        # The second window hears of its own panel, the first does not, and one that closes takes its panel with it.
        if done.returncode or done.stdout.splitlines() != [f"second: {shown}", " | ".join(expected)]:
            raise SystemExit(f"{user}: exit {done.returncode}\n{done.stdout}{done.stderr}")
    print("desktop panels: a stand-in for the user chose and cancelled, real panels of two windows were made and cancelled")


def main():
    if sys.platform != "darwin":
        raise SystemExit("ui-desktop: the window is macOS only for now")
    with tempfile.TemporaryDirectory() as work:
        try:
            # The web view keeps its caches under the home folder; this one goes with the test.
            home = {**os.environ, "CFFIXED_USER_HOME": work}
            done = subprocess.run([build(Path(work)), *sys.argv[1:]], capture_output=True, text=True, timeout=60, env=home)
            dialogs(Path(work), home)
        except subprocess.TimeoutExpired as late:
            raise SystemExit(f"no result within 60 seconds: {late.stdout} {late.stderr}")
    lines = done.stdout.splitlines()
    # The first page opens a second window and closes it. The first window shows three pages, and each starts the app again and drops the state before it.
    passed = [line for line in lines if line.startswith("passed")]
    if done.returncode or len(passed) != 1 or lines != ["panel dropped", "dropped", "dropped", passed[0], "dropped", "closed 1"]:
        raise SystemExit(f"exit {done.returncode}\n{done.stdout}{done.stderr}")
    print(f"desktop window: {passed[0]}")


if __name__ == "__main__":
    main()
