"""Render the support grid from site/support.json into the site and the README.

One data file, two readers. The site has every table as real text (selectable,
searchable, read by screen readers). The README has the same tables drawn by
table_svg.py into site/tables/, because GitHub puts a sideways scroll bar under
a wide text table and the owner wants none; each drawing links to its text on
the site. No table is folded away behind a click, on either. Each grid is ONE
table with every row and column in it, like a spreadsheet, in the README and
on the web page at every width: its columns are never split over smaller
tables, never lists or cards (the owner, twice: site-grid-turned-into-cards in
MISTAKES.yaml). A long grid is several full tables, one for each topic, with
no scroll box (the owner, 22 Dec 2026: "breakup into many table").
Besides the hand-made grids, three kinds are made from the checklist, so no
feature is ever only a number in "86 of 120": "platforms" (one row for each UI
feature, one column for each platform), "list" (every feature of one area,
with its test or what is missing) and "areas" (the totals).
With --check it only reports drift, so CI fails when someone edits one copy
by hand.

Usage: support_matrix.py [--check]
"""
import html
import json
import sys
from pathlib import Path

import functionality_checklist
import table_svg

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "site/support.json"
ISSUES = "https://github.com/openrattleorg/rattle/issues/"
START, END = "<!-- support:start -->", "<!-- support:end -->"
TARGETS = {"site/index.html": "html", "README.md": "md"}
NOT_PLANNED = "Not planned"
NOT_APPLICABLE = "n/a"
PICTURES = "site/tables"  # the README's tables, drawn; nothing else is kept there
PAGE = "https://openrattle.org/"
# A drawing is narrow, so a README grid with more columns than this lies on its
# side: its columns go down and its capabilities across. It is still one table.
README_COLUMNS = 6
# The widths of the drawn columns, for each kind of table made from the checklist.
WIDTHS = {"platforms": [170] + [90] * 7, "list": [272, 112, 256, 94, 66], "areas": [320, 120, 120, 120, 120]}
BLOB = "https://github.com/openrattleorg/rattle/blob/main/"
WORDS = {"yes": "Done", "dev": "In dev", "plan": "Roadmap", "no": "Not planned", "na": "n/a"}
PARTS = {"yes": "Done", "dev": "In development", "plan": "On the roadmap", "no": "Not planned"}  # a list's tables
DESKTOP, MOBILE = 261, 262  # the issues of the native renderers
# How a UI feature reaches each platform: its state in the shared code, the
# web, macOS, Windows, Linux, iOS and Android. "own" is the state of the
# feature's checklist row, "wait" is on the roadmap until that platform has a
# renderer, "mac" the same where the first native window is being built.
KINDS = {
    "everywhere": ("own", "own", "mac", "wait", "wait", "wait", "wait"),
    # done and tested in the shared code, not yet carried by the browser host
    "events": ("own", "next", "mac", "wait", "wait", "wait", "wait"),
    "missing": ("own", "own", "wait", "wait", "wait", "wait", "wait"),
    "web": ("own", "own", "na", "na", "na", "na", "na"),
    # what the systems themselves offer, from their own documentation (Dec 2026:
    # the "sources" in site/support.json). Mice work on iPads and Android, touch
    # on Macs with a touch display; no phone lets an app take global shortcuts.
    "gesture": ("na", "own", "own", "own", "own", "own", "own"),
    "haptic": ("na", "own", "own", "own", "na", "own", "own"),
    "menu-bar": ("na", "na", "own", "own", "own", "own", "na"),
    "native": ("na", "na", "own", "own", "own", "own", "own"),
    "desktop": ("na", "na", "own", "own", "own", "na", "na"),
    "mobile": ("na", "na", "na", "na", "na", "own", "own"),
    "terminal": ("own", "na", "own", "own", "own", "na", "na"),
    "tool": ("own", "na", "na", "na", "na", "na", "na"),
}


def done_of(rows):
    """How many of the checklist rows are not open: Yes, or an owner ruling."""
    return sum(r.get("openrattle") != "No" for r in rows)


def state_of(row, started):
    """yes, dev, plan or no: the state of one checklist row.

    An open row is in development when site/support.json names it under
    "started" (part of it works, or a pull request is open), else on the roadmap.
    """
    if row["openrattle"] == "No":
        return "dev" if row["id"] in started else "plan"
    return "no" if row["openrattle"] in ("Owner don't need it", "Others") else "yes"


def platform_rows(grid, rows, started):
    """The UI table: a (section, None) line, then (name, cells) for each feature.

    A checklist row that no section names still shows, under "More", so a
    pull request that adds a feature never has to touch the site.
    """
    left = {r["id"]: r for r in rows if r["area"] == grid["area"]}
    wrong = sorted({k for s in grid["sections"] for k in s} - {"title", "note", "sources"} - set(KINDS))
    if wrong:
        raise ValueError(f"{grid['id']}: unknown kinds {wrong}")
    out = []
    sections = [(s["title"], [(k, i) for k in s if k in KINDS for i in s[k]]) for s in grid["sections"]]
    named = [i for _, pairs in sections for _, i in pairs]
    unknown = sorted(set(named) - set(left)) + sorted({i for i in named if named.count(i) > 1})
    if unknown:
        raise ValueError(f"{grid['id']}: not in the checklist, or named twice: {unknown}")
    sections.append(("More", [("events", i) for i in left if i not in named]))
    for title, pairs in sections:
        if pairs:
            out.append((title, None))
        # what is done first, then what is being built, then the rest
        order = {"yes": 0, "dev": 1, "plan": 2, "no": 3}
        for kind, rid in sorted(pairs, key=lambda p: order[state_of(left[p[1]], started)]):
            row = left[rid]
            own, issue = state_of(row, started), row.get("issue") or 0
            cells = []
            for place, rule in enumerate(KINDS[kind]):
                native = 0 if place < 2 else DESKTOP if place < 5 else MOBILE
                state = {"own": own, "na": "na", "no": "no", "wait": "plan",
                         "next": "dev" if own == "yes" else own,
                         "mac": "dev" if own == "yes" else "plan"}[rule]
                cells.append((state, 0 if state in ("na", "no", "yes") else native or issue or 56))
            out.append((row["feature"], cells))
    return out


def list_rows(grid, rows, started):
    """(feature, state, proof or gap, its file, date, issue) for every row of one area."""
    out = []
    for r in rows:
        if r["area"] != grid["area"]:
            continue
        state = state_of(r, started)
        if state == "yes":
            path = r.get("test_file") or next(iter(r.get("evidence") or []), "")
            words = r["test_name"] if r.get("test_name") else "Rattle's own test suite" if r.get("origin") == "upstream" else "see the code"
        else:
            words, path = r.get("reason") or r.get("owner_decision") or "Not finished", ""
        out.append((r["feature"], state, str(words), path, str(r.get("achieved_at") or ""), r.get("issue") or 0))
    order = {"yes": 0, "dev": 1, "plan": 2, "no": 3}
    return sorted(out, key=lambda line: order[line[1]])


def area_rows(grid, rows, started):
    """(name, issue, done, in development, on the roadmap, all) for each area; rows not wanted count in none."""
    out = []
    for line in grid["rows"]:
        states = [state_of(r, started) for r in rows if r["area"] == line["area"]]
        if not states:
            raise ValueError(f"{grid['id']}: no checklist rows in area {line['area']!r}")
        counts = [states.count(s) for s in ("yes", "dev", "plan")]
        out.append((line["capability"], line["issue"], *counts, sum(counts)))
    return out


def prose(text):
    """Text for a line of Markdown, with nothing in it that GitHub would format."""
    return html.escape(text, quote=False).replace("*", "\\*").replace("_", "\\_")


def picture(files, name, title, heads, rows, widths=None, anchor="support"):
    """Draw one table into files and return the README's line for it: the drawing, linked to its text on the site."""
    path = f"{PICTURES}/{name}.svg"
    if path in files:
        raise ValueError(f"two tables are called {name}")
    files[path] = table_svg.draw(title, heads, rows, widths)
    alt = f"Table: {title}. {len(rows)} rows by {len(heads) - 1} columns; click for the text version."
    return f"[![{prose(alt)}]({path})]({PAGE}#{anchor})"


def made_grid(data, grid, fmt, files):
    """One grid of a kind that is made from the checklist, as lines of HTML or Markdown."""
    legend, rows, started = data["legend"], data["checklist"], set(data.get("started", ()))
    page = fmt == "html"

    def link(text, address):
        return f'<a href="{html.escape(address)}">{text}</a>' if page else text

    def words(text):
        return html.escape(text) if page else text  # table_svg escapes what it draws

    def sign(name):
        return f"{legend[name][0]} " if page else ""  # a drawing has its own dots

    def state(name, issue=0):
        text = sign(name) + WORDS[name]
        return link(text, f"{ISSUES}{issue}") if issue else text

    lines = []  # (heading, [(css class, content)]) or (heading, None) for a section
    if grid["kind"] == "platforms":
        for name, cells in platform_rows(grid, rows, started):
            lines.append((words(name), cells and [(f"s-{s}", state(s, i)) for s, i in cells]))
        first = "Feature"
    elif grid["kind"] == "list":
        last = None
        for name, s, why, path, when, issue in list_rows(grid, rows, started):
            if s != last:
                lines.append((words(PARTS[s]), None))
                last = s
            lines.append((words(name), [
                (f"s-{s}", state(s)), ("why", link(words(why), BLOB + path) if path else words(why)),
                ("when", when), ("when", link(f"#{issue}", f"{ISSUES}{issue}") if issue else "")]))
        first = "Feature"
    elif grid["kind"] == "areas":
        for name, issue, done, dev, plan, total in area_rows(grid, rows, started):
            title = link(words(name), f"{ISSUES}{issue}") if issue else words(name)
            lines.append((title, [("s-yes", f"{sign('yes')}{done}"), ("s-dev", f"{sign('dev')}{dev}"),
                                  ("s-plan", f"{sign('plan')}{plan}"), ("when", str(total))]))
        first = "Part"
    else:
        raise ValueError(f"{grid['id']}: unknown kind {grid['kind']!r}")
    columns, count = grid["columns"], sum(cells is not None for _, cells in lines)
    parts = []  # one table for each part, never one long one (the owner, 22 Dec 2026)
    for name, cells in lines:
        if cells is None:
            parts.append((name, []))
        else:
            if not parts:
                parts.append(("", []))
            parts[-1][1].append((name, cells))
    notes = {}  # part -> what the systems' own documentation says, with links
    for s in grid.get("sections", ()):
        if s.get("note"):
            links = ", ".join(link(words(name), address) if page else f"[{prose(name)}]({address})" for name, address in s.get("sources", ()))
            notes[words(s["title"])] = (words if page else prose)(s["note"]) + (f" Sources: {links}." if links else "")
    # Every table stands open: the owner, 22 Dec 2026, "stop hiding table in click to open menu! ban it!"
    title = grid["title"] + (f" ({count})" if grid["kind"] == "list" else "")
    if page:
        out = [f"<h3>{html.escape(title)}</h3>"]
        if len(parts) > 1:
            out.append('<p class="jump">' + " · ".join(
                f'<a href="#{grid["id"]}-{k}">{name}</a>' for k, (name, _) in enumerate(parts, 1)) + "</p>")
        for k, (part, part_lines) in enumerate(parts, 1):
            if part:
                out.append(f'<h4 id="{grid["id"]}-{k}">{part}</h4>')
            out.append(f'<div class="scroll"><table class="support by-{grid["kind"]}">')
            out.append(f'<thead><tr><th scope="col">{first}</th>' + "".join(f'<th scope="col">{html.escape(c)}</th>' for c in columns)
                       + "</tr></thead><tbody>")
            for name, cells in part_lines:
                out.append(f'<tr><th scope="row">{name}</th>' + "".join(f'<td class="{c}">{t}</td>' for c, t in cells) + "</tr>")
            out.append("</tbody></table></div>")
            if part in notes:
                out.append(f'<p class="note">{notes[part]}</p>')
        return out
    out = ["", f"**{prose(title)}**"]
    for k, (part, part_lines) in enumerate(parts, 1):
        if part:
            out += ["", f"**{prose(part)}**"]
        rows = [[("", name, ""), *((c[2:] if c.startswith("s-") else "", t, "") for c, t in cells)] for name, cells in part_lines]
        out += ["", picture(files, f"{grid['id']}-{k}", f"{grid['title']}, {part}" if part else grid["title"], [first, *columns], rows,
                            WIDTHS[grid["kind"]], f"{grid['id']}-{k}" if part else "support")]
        if part in notes:
            out += ["", notes[part]]
    return out


def progress(row, cell, rows):
    """The "N of M" a cell shows, from what its fourth element names.

    {"areas": [...]}: every checklist row of those areas; they count as done
    only where the cell's platform runs them (status yes), since a feature
    works on a platform only once Rattle does. {"rows": [ids]}: those
    checklist rows. {"checks": [...]}: the CI checks run there, out of the
    grid row's "checks".
    """
    status, _, _, src = cell
    if "rows" in src:
        by_id = {r["id"]: r for r in rows}
        done = [by_id[i]["openrattle"] != "No" for i in src["rows"] if i in by_id]
        if status == "yes" and not all(done):
            raise ValueError(f"{row['capability']}: marked as working, but {src['rows']} has an open row")
        if status in ("dev", "plan") and done and all(done):
            raise ValueError(f"{row['capability']}: {src['rows']} is done, so mark the cell yes")
    if "checks" in src:
        unknown = set(src["checks"]) - set(row["checks"])
        if unknown:
            raise ValueError(f"{row['capability']}: checks {sorted(unknown)} not in the row's list")
        return f"{len(src['checks'])} of {len(row['checks'])} checks"
    if "areas" in src:
        picked = [r for r in rows if r.get("area") in src["areas"]]
        done = done_of(picked) if status == "yes" else 0
    else:
        by_id = {r["id"]: r for r in rows}
        missing = [i for i in src["rows"] if i not in by_id]
        if missing:
            raise ValueError(f"{row['capability']}: no checklist rows {missing}")
        picked = [by_id[i] for i in src["rows"]]
        done = done_of(picked)
    if not picked:
        raise ValueError(f"{row['capability']}: no checklist rows for {src}")
    if len(picked) == 1 or ("rows" in src and done == len(picked)):
        return WORDS[status]  # one feature: say its state, not "0 of 1"
    return f"{done} of {len(picked)} features"


def from_checklist(data, rows):
    """`data` with every cell's progress counted from the checklist `rows`.

    A ["checklist", AREA, issue] cell takes its status from its area too, and
    a ["no", note, issue] cell (not planned) shows no count.
    Every cell ends up [status, note, issue, progress].
    """
    grids = []
    for grid in data["grids"]:
        if "kind" in grid:  # made_grid() reads the checklist itself
            grids.append(grid)
            continue
        out_rows = []
        for row in grid["rows"]:
            cells = []
            for cell in row["cells"]:
                status, note, issue = cell[:3]
                if status == "na":
                    cells.append([status, "", 0, NOT_APPLICABLE])
                elif status == "no":
                    # Never coming to that platform: no progress to count.
                    cells.append([status, note, issue, NOT_PLANNED])
                elif status == "checklist":
                    area = [r for r in rows if r.get("area") == note]
                    if not area:
                        raise ValueError(f"{grid['id']}: no checklist rows in area {note!r}")
                    done = done_of(area)
                    status = "yes" if done == len(area) else "dev" if done else "plan"
                    cells.append([status, "", issue, f"{done} of {len(area)} features"])
                elif len(cell) == 4:
                    cells.append([status, note, issue, progress(row, cell, rows)])
                else:
                    raise ValueError(f"{grid['id']}: '{row['capability']}' has a cell with no progress source")
            out_rows.append({**row, "cells": cells})
        grids.append({**grid, "rows": out_rows})
    return {**data, "grids": grids, "checklist": rows}


def cell_words(cell):
    """The progress, then the note: "3 of 8 features, machine code"."""
    _, note, _, count = cell
    return f"{count}, {note}" if note else count


def cell_text(legend, cell):
    status, _, issue, _ = cell
    text = html.escape(f"{legend[status][0]} {cell_words(cell)}")
    return f'<a href="{ISSUES}{issue}">{text}</a>' if issue else text


def drawn_grid(files, grid):
    """A hand-made grid as one drawing, on its side when it has too many columns."""
    def cell(c):
        status, note, issue, count = c
        unit = next((u for u in ("features", "checks") if count.endswith(" " + u)), "")  # small, after the count
        small = ([unit] if unit else []) + ([note] if note else []) + ([f"#{issue}"] if issue else [])
        return (status, count.removesuffix(" " + unit) if unit else count, " · ".join(small).replace(" · #", "\u00a0· #"))

    cols, rows = grid["columns"], grid["rows"]
    names, cells = [row["capability"] for row in rows], [[cell(c) for c in row["cells"]] for row in rows]
    if len(cols) > README_COLUMNS:
        cols, names, cells = names, cols, [list(line) for line in zip(*cells)]
    return picture(files, grid["id"], grid["title"], ["", *cols], [[("", name, ""), *line] for name, line in zip(names, cells)])


def legend_line(legend, fmt):
    parts = [f"{icon} {words}" for icon, words in legend.values()]
    text = " · ".join(parts)
    return f'<p class="legend">{html.escape(text)}</p>' if fmt == "html" else text


def render(data, fmt, files=None):
    """The block between the markers. For the README, the drawings it shows are put in files: path -> SVG."""
    legend, files = data["legend"], {} if files is None else files
    out = [START]
    if fmt == "md":
        out.append("")
    out.append(legend_line(legend, fmt))
    for grid in data["grids"]:
        if "kind" in grid:
            out += made_grid(data, grid, fmt, files)
            continue
        width = len(grid["columns"])
        for row in grid["rows"]:
            if len(row["cells"]) != width:
                raise ValueError(f"{grid['id']}: '{row['capability']}' has {len(row['cells'])} cells, not {width}")
            for status, *_ in row["cells"]:
                if status not in legend:
                    raise ValueError(f"{grid['id']}: unknown status {status!r}")
        if fmt == "html":
            out.append(f"<h3>{html.escape(grid['title'])}</h3>")
            out.append('<div class="scroll"><table class="support">')
            heads = "".join(f'<th scope="col">{html.escape(c)}</th>' for c in grid["columns"])
            out.append(f"<thead><tr><th></th>{heads}</tr></thead><tbody>")
            for row in grid["rows"]:
                cells = "".join(
                    f'<td class="s-{c[0]}" data-label="{html.escape(col)}">{cell_text(legend, c)}</td>'
                    for col, c in zip(grid["columns"], row["cells"]))
                out.append(f'<tr><th scope="row">{html.escape(row["capability"])}</th>{cells}</tr>')
            out.append("</tbody></table></div>")
        else:
            out += ["", f"**{prose(grid['title'])}**", "", drawn_grid(files, grid)]
    if fmt == "md":
        out.append("")
    out.append(END)
    return "\n".join(out)


def splice(text, block):
    a, b = text.index(START), text.index(END) + len(END)
    return text[:a] + block + text[b:]


def main(argv):
    check = "--check" in argv
    data = json.loads(DATA.read_text(encoding="utf-8"))
    checklist = (ROOT / functionality_checklist.NAME).read_text(encoding="utf-8")
    data = from_checklist(data, functionality_checklist.parse(checklist)[1])
    stale, wanted = [], {}
    for rel, fmt in TARGETS.items():
        wanted[rel] = splice((ROOT / rel).read_text(encoding="utf-8"), render(data, fmt, wanted))
    for path in sorted((ROOT / PICTURES).glob("*")):  # a drawing no table uses any more
        rel = f"{PICTURES}/{path.name}"
        if rel not in wanted:
            stale.append(rel)
            if not check:
                path.unlink()
    for rel, new in wanted.items():
        path = ROOT / rel
        old = path.read_text(encoding="utf-8") if path.exists() else None
        if new != old:
            stale.append(rel)
            if not check:
                path.parent.mkdir(exist_ok=True)
                path.write_text(new, encoding="utf-8")
    if check:
        for rel in stale:
            print(f"::error file={rel}::support grid differs from site/support.json; run .github/scripts/support_matrix.py")
        return 1 if stale else 0
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
