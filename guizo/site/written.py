# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Writes the files that say what other files of the repository say first.

`python3 guizo/tools/run.py refresh` writes them, and `docs-check` finds one that fell behind. They are:

- `.github/README.md`, the page of the repository, from pages/repository.txt. Its commands, its promise and its error
  are those that the site shows, and its numbers are those of guizo/registry/figures.toml.
- the pictures of that page, from banner.py.
- the table of guizo/docs/STATUS.md that says what was measured last, from evidence.toml.
- the table of guizo/docs/TRUSTED_COMPUTING_BASE.md that says how large that base is, by counting its lines.
- the numbers in the pages of guizo/docs that figures.toml names.
- guizo/docs/FEATURES.md, which says what works and what does not, from guizo/registry/features.toml.

So a correction, a record or a release changes them all without an edit by hand, and the page of the repository and
the site cannot say two things.
"""

from __future__ import annotations

import sys
from pathlib import Path

SITE = Path(__file__).resolve().parent
sys.path[:0] = [str(SITE), str(SITE.parent / "tools")]

import banner  # noqa: E402
import build  # noqa: E402
from guizo_tools import corrections, features, figures, ports, records, registry, trusted_base  # noqa: E402

PAGE = ".github/README.md"
STATUS = "guizo/docs/STATUS.md"
BEGIN = "<!-- Written by `python3 guizo/tools/run.py refresh` from guizo/site/evidence.toml and the last records. -->\n"
END = "<!-- End of what is written. -->\n"
BASE = "guizo/docs/TRUSTED_COMPUTING_BASE.md"
COUNTED = f"<!-- Written by `python3 guizo/tools/run.py refresh` from {trusted_base.FILE}. -->\n"
# A bar that ends no cell of a table.
BAR = "\\|"


def newest_correction(root: Path) -> str:
    """The day on which the last correction came into the fork."""
    return max([*corrections.days(root).values(), *(it["date"] for it in records.load(root / corrections.EARLIER)["fault"])])


def refusal(root: Path) -> str:
    """The error of the example with its mistake: what broke, and the promise. The rest of the goal is left out."""
    refused = records.released(root)["refused"]
    promise, mark, _ = refused["goal"].partition("⟧")
    if not mark:
        raise build.Unfit("the goal that was refused does not name a promise")
    return f"{refused['error']}\n...\n    {promise}{mark} ..."


def listed(root: Path) -> tuple[list[features.Area], list[features.Feature], list[ports.Port], dict[str, str]]:
    """What works and what does not, the ports, and the address of each project that something came from."""
    upstreams, wrong = registry.load(root / "guizo/registry/upstreams.toml", require_base=True)
    taken, problems = ports.load(root / "guizo/registry/ports.toml", upstreams, root)
    areas, rows, more = features.load(root, taken)
    if wrong := [*wrong, *problems, *more]:
        raise build.Unfit(f"{features.FILE}: {'; '.join(wrong)}")
    return areas, rows, taken, {it.id: it.url for it in upstreams}


def page(root: Path) -> str:
    """The page that the forge shows for the repository."""
    areas, rows, *_ = listed(root)
    values = build.plain(root) | {
        "promise": "\n".join(next(it for it in build.programs.demos(root) if it.id == "cent").lines).partition("\n{\n")[0],
        "refusal": refusal(root),
        "newest_correction": build.day(newest_correction(root)),
        "forge": build.FORGE,
        "address": build.ADDRESS,
        "features": features.summary(areas, rows),
        "features_all": str(len(rows)),
    }
    return build.fill((SITE / "pages/repository.txt").read_text(encoding="utf-8"), values, "repository.txt")


def table(root: Path) -> str:
    """What was measured last, as a table of Markdown."""
    rows = ["| What | What was found | Label | Evidence |", "|---|---|---|---|"]
    for it in build.evidence(root):
        runs = [f"[run {run}]({build.FORGE}/actions/runs/{run})" for run in it["runs"]]
        kept = [f"[{'record' if len(it['records']) == 1 else f'record {k}'}](../measurements/{name})" for k, name in enumerate(it["records"], 1)]
        cells = [it["name"], it["text"], f"{it['label']} on {it['date']}", ", ".join([*runs, *kept])]
        rows.append(f"| {' | '.join(cell.replace('|', BAR) for cell in cells)} |")
    return "\n".join(rows) + "\n"


def with_table(text: str, written: str, first: str = BEGIN, name: str = STATUS) -> str:
    """The page with the table in its place, which two comments mark."""
    before, begin, rest = text.partition(first)
    _, end, after = rest.partition(END)
    if not begin or not end:
        raise build.Unfit(f"{name} has no place for the table: a line with {first.strip()} and one with {END.strip()}")
    return before + begin + written + end + after


def files(root: Path) -> dict[str, str]:
    """Each of the files as it has to be, by its path."""
    found = figures.refreshed(root, figures.load(root))
    status = found.get(STATUS) or (root / STATUS).read_text(encoding="utf-8")
    base = found.get(BASE) or (root / BASE).read_text(encoding="utf-8")
    areas, rows, taken, addresses = listed(root)
    found |= {PAGE: page(root), features.PAGE: features.page(areas, rows, features.runs(root), taken, addresses), STATUS: with_table(status, table(root)), BASE: with_table(base, trusted_base.table(root), COUNTED, BASE)}
    return found | {f".github/{name}": drawn for name, drawn in banner.pictures().items()}


def behind(root: Path) -> dict[str, str]:
    """Those that are not as they have to be."""
    return {name: text for name, text in files(root).items() if not (root / name).is_file() or (root / name).read_bytes() != text.encode("utf-8")}


def write(root: Path) -> list[str]:
    changed = behind(root)
    for name, text in changed.items():
        (root / name).write_text(text, encoding="utf-8", newline="\n")
    return sorted(changed)
