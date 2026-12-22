from pathlib import Path
import html
import json
import re
import unittest
from xml.etree import ElementTree

import support_matrix as sm
import table_svg

LEGEND = {"yes": ["Y", "Works"], "plan": ["P", "Planned"]}


def data(cells):
    return {"legend": LEGEND, "grids": [{"id": "g", "title": "T", "columns": ["A", "B"],
                                         "rows": [{"capability": "Runs", "cells": cells}]}]}


def words_of(svg):
    """Every word a drawing shows, without the spaces, so that a wrapped name is still found."""
    return re.sub(r"\s", "", html.unescape("".join(re.findall(r"<text[^>]*>(.*?)</text>", svg))))


class SupportMatrix(unittest.TestCase):
    def test_the_page_gets_text_and_the_readme_a_drawing_of_the_same_table(self):
        d = data([["yes", "native", 15, "4 of 8 features"], ["plan", "", 0, "0 of 8 features"]])
        files = {}
        md, page = sm.render(d, "md", files), sm.render(d, "html")
        self.assertEqual(list(files), ["site/tables/g.svg"])
        self.assertIn("\n[![Table: T. 1 rows by 2 columns; click for the text version.](site/tables/g.svg)]"
                      "(https://openrattle.org/#support)\n", md)
        svg = files["site/tables/g.svg"]
        # The count is full size and the unit, the note and the issue small under it.
        self.assertRegex(svg, r'<circle class="yes"[^>]*/>\n<text class="t" [^>]*>4 of 8</text>\n<text class="s"[^>]*>features · native\xa0·')
        self.assertEqual(words_of(svg), "ABRuns4of8features·native·#150of8features")
        wide = ('<td class="s-yes" data-label="A"><a href="https://github.com/openrattleorg/rattle/issues/15">'
                'Y 4 of 8 features, native</a></td><td class="s-plan" data-label="B">P 0 of 8 features</td>')
        self.assertIn(wide, page)

    def test_the_site_has_text_and_the_readme_only_drawings(self):
        # The owner, 22 Dec 2026, of the site: "why are you using screenshot
        # [...] instead of text, for the table?"; and of GitHub, which scrolls
        # a wide text table: "i also refuse left right scroll, use image if
        # needed". So the site is text and the README's tables are drawings.
        d = data([["yes", "native", 15, "4 of 8 features"], ["plan", "", 0, "0 of 8 features"]])
        self.assertNotRegex(sm.render(d, "html"), r"<img|<svg|\.svg|\.png|<picture|<canvas")
        root = Path(__file__).resolve().parents[2]
        if not (root / "site" / "index.html").is_file():
            self.skipTest("a copy of .github alone (ci_controls); the checkout's CI runs this")
        blocks = {}
        for rel in ("README.md", "site/index.html"):
            text = (root / rel).read_text(encoding="utf-8")
            blocks[rel] = text[text.index(sm.START):text.index(sm.END)]
        self.assertNotRegex(blocks["site/index.html"], r"<img|<svg|\.svg|<picture|<canvas")
        self.assertIn("<table", blocks["site/index.html"])
        self.assertNotRegex(blocks["README.md"], r"(?m)^\s*\||<table")
        shown = re.findall(r"\]\((site/tables/[a-z0-9-]+\.svg)\)\]\(https://openrattle\.org/#([a-z0-9-]+)\)", blocks["README.md"])
        self.assertEqual(sorted(p for p, _ in shown), sorted(f"site/tables/{p.name}" for p in (root / sm.PICTURES).iterdir()))
        for _, anchor in shown:  # a click on a drawing lands on its text
            self.assertIn(f' id="{anchor}"', (root / "site" / "index.html").read_text(encoding="utf-8"))

    def test_no_table_is_hidden_behind_a_click(self):
        # The owner, 22 Dec 2026: "stop hiding table in click to open menu! ban it!"
        rows = [{"id": "a", "area": "cloud", "feature": "Logs", "openrattle": "Yes"}]
        d = {**data([["yes", "", 0, "1 of 1 features"]] * 2), "checklist": rows}
        d["grids"].append({"id": "l", "kind": "list", "area": "cloud", "title": "Cloud", "columns": ["S", "W", "D", "I"]})
        texts = [sm.render(d, "md"), sm.render(d, "html")]
        root = Path(__file__).resolve().parents[2]
        if (root / "site" / "index.html").is_file():
            texts += [(root / rel).read_text(encoding="utf-8") for rel in ("README.md", "site/index.html")]
        for text in texts:
            self.assertNotRegex(text, r"<details|<summary|\bhidden\b[^<]*><table")

    def test_a_drawing_shrinks_with_the_page_and_holds_its_words(self):
        root = Path(__file__).resolve().parents[2]
        svgs = {p.name: p.read_text(encoding="utf-8") for p in (root / sm.PICTURES).glob("*.svg")}
        svgs["made"] = table_svg.draw("a <b> & c", ["", "Roadmap <x>"], [[("", "row & <script>", ""), ("yes", "w" * 400, "n" * 90)]])
        self.assertIn("row &amp;", svgs["made"])
        for name, svg in svgs.items():
            size = re.match(r'<svg xmlns="http://www.w3.org/2000/svg" width="(\d+)" height="(\d+)" viewBox="0 0 (\d+) (\d+)"', svg)
            self.assertEqual(size.groups()[:2], size.groups()[2:], name)
            self.assertLessEqual(int(size[1]), 838, name)  # GitHub's page
            ElementTree.fromstring(svg)
            self.assertNotRegex(svg, r"<script|<a |href=|<image|<foreignObject|url\(", name)
            self.assertIn("prefers-color-scheme:dark", svg)
            for x, words in re.findall(r'<text class="[^"]*"[^>]* x="([\d.]+)" y="\d+">(.*?)</text>', svg):
                self.assertLessEqual(float(x) + .88 * table_svg.width(html.unescape(words), 12), int(size[1]), f"{name}: {words}")
            if name != "made":  # a state is one word on one line, never "Roadm" over "ap"
                self.assertNotRegex(svg, r">(Roadm?|Roadma|Windo?w?|Androi|Not)</text>", name)
        self.assertEqual(table_svg.wrap("one two", 1000), ["one two"])
        self.assertEqual("".join(table_svg.wrap("a_long_name_that_breaks", 60)), "a_long_name_that_breaks")
        for bad in ([[("", "a", "")]], [[("", "a", ""), ("maybe", "b", "")]]):
            with self.assertRaises(ValueError):
                table_svg.draw("T", ["", "B"], bad)

    def test_each_grid_is_one_table_like_a_spreadsheet(self):
        # The owner, 22 Dec 2026: "why our website the table become bullet
        # point again, i want the excel like table". A grid had been split
        # into two-column tables for phones, which read as lists.
        d = data([["yes", "", 0, "1 of 2 features"], ["plan", "", 0, "0 of 2 checks"]])
        grid = d["grids"][0]
        grid["rows"] += [{"capability": f"Cap {n}", "cells": grid["rows"][0]["cells"]} for n in "234"]
        page = sm.render(d, "html")
        self.assertEqual(page.count("<table"), 1)
        self.assertEqual(page.count("<td"), 8)
        self.assertNotIn("narrow", page)
        files = {}
        self.assertEqual(sm.render(d, "md", files).count(".svg"), 1)
        self.assertIn("ABRuns1of2", words_of(files["site/tables/g.svg"]))
        # more columns than the drawing holds: the same one table on its side
        grid["columns"] = ["Web (WebAssembly)"] + [f"P{n}" for n in range(sm.README_COLUMNS)]
        for row in grid["rows"]:
            row["cells"] = [["yes", "", 0, "1 of 2 features"]] * len(grid["columns"])
        files = {}
        self.assertEqual(sm.render(d, "md", files).count(".svg"), 1)
        shown = words_of(files["site/tables/g.svg"])
        self.assertTrue(shown.startswith("RunsCap2Cap3Cap4Web(WebAssembly)1of2features"), shown)
        self.assertEqual(shown.count("1of2"), 4 * len(grid["columns"]))

    def test_the_infra_grid_names_every_provider(self):
        root = Path(__file__).resolve().parents[2]
        if not (root / "site" / "support.json").is_file():
            self.skipTest("a copy of .github alone (ci_controls); the checkout's CI runs this")
        grids = {g["id"]: g for g in json.loads((root / "site" / "support.json").read_text(encoding="utf-8"))["grids"]}
        self.assertEqual(grids["infra"]["columns"],
                         ["Google Cloud", "AWS", "Azure", "Oracle Cloud", "Backblaze", "GitHub"])

    def test_every_feature_has_its_own_row_and_no_grid_is_one_line(self):
        # The owner, 22 Dec 2026: "why only column, where row", "why ui table
        # 86 of 120? why dont we go into more detailed, to know what in
        # development and what is done". A count is never the only answer.
        root = Path(__file__).resolve().parents[2]
        if not (root / "site" / "support.json").is_file():
            self.skipTest("a copy of .github alone (ci_controls); the checkout's CI runs this")
        data = json.loads((root / "site" / "support.json").read_text(encoding="utf-8"))
        grids = {g["id"]: g for g in data["grids"]}
        for grid in grids.values():
            if "rows" in grid:
                self.assertGreaterEqual(len(grid["rows"]), 5, grid["id"])
        self.assertEqual(grids["ui"]["columns"], ["Shared code", "Web", "macOS", "Windows", "Linux", "iOS", "Android"])
        text = (root / sm.functionality_checklist.NAME).read_text(encoding="utf-8")
        rows = sm.functionality_checklist.parse(text)[1]
        page = (root / "site" / "index.html").read_text(encoding="utf-8")
        readme = (root / "README.md").read_text(encoding="utf-8")
        shown = {g["area"] for g in grids.values() if g.get("kind") in ("platforms", "list")}
        self.assertEqual({r["area"] for r in rows} - shown, {"platform"})  # that one is the first grid
        for row in rows:
            if row["area"] in shown:
                self.assertTrue(f'<th scope="row">{html.escape(row["feature"])}</th>' in page, row["id"])
        drawn = {p.name: words_of(p.read_text(encoding="utf-8")) for p in (root / sm.PICTURES).iterdir()}
        for grid in grids.values():  # and the README's drawings show the same rows
            mine = "".join(w for n, w in drawn.items() if re.fullmatch(re.escape(grid["id"]) + r"(-\d+)?\.svg", n))
            for name in [r["capability"] for r in grid.get("rows", [])] + [r["feature"] for r in rows if r["area"] == grid.get("area")]:
                self.assertIn(re.sub(r"\s", "", name), mine, grid["id"])
        for text in (page, readme):
            self.assertIn("while another app is in front", text)
            self.assertIn("https://developer.apple.com/documentation/uikit/uikeycommand", text)

    def test_the_ui_table_says_where_each_feature_works(self):
        rows = [{"id": "a", "area": "frontend", "feature": "Left click", "openrattle": "Yes"},
                {"id": "b", "area": "frontend", "feature": "Right click", "openrattle": "Yes"},
                {"id": "c", "area": "frontend", "feature": "Scroll bar", "openrattle": "No", "issue": 5},
                {"id": "d", "area": "frontend", "feature": "New here", "openrattle": "No", "issue": 6}]
        grid = {"id": "ui", "area": "frontend", "sections": [
            {"title": "Mouse", "everywhere": ["a"], "events": ["b"]}, {"title": "Layout", "missing": ["c"]}]}
        lines = dict(sm.platform_rows(grid, rows, {"c"}))
        self.assertEqual([s for s, _ in lines["Left click"]], ["yes", "yes", "dev", "plan", "plan", "plan", "plan"])
        self.assertEqual([s for s, _ in lines["Right click"]][:2], ["yes", "dev"])
        self.assertEqual([s for s, _ in lines["Scroll bar"]][:3], ["dev", "dev", "plan"])
        # Phones and tablets have mice and keyboards, and Macs have touch
        # displays; only a system with no such thing at all says n/a.
        apps = {**grid, "sections": [{"title": "Apps", "desktop": ["a"], "menu-bar": ["b"], "note": "No phone has it.",
                                      "sources": [["Docs", "https://example.org/a"]]}]}
        lines2 = dict(sm.platform_rows(apps, rows, set()))
        self.assertEqual([s for s, _ in lines2["Left click"]][5:], ["na", "na"])
        self.assertEqual([s for s, _ in lines2["Right click"]][5:], ["yes", "na"])
        with self.assertRaises(ValueError):
            sm.platform_rows({**grid, "sections": [{"title": "X", "mouze": ["a"]}]}, rows, set())
        self.assertIsNone(lines["More"])  # a row no section names is still shown
        self.assertEqual(lines["New here"][0], ("plan", 6))
        with self.assertRaises(ValueError):
            sm.platform_rows({**grid, "sections": [{"title": "X", "web": ["gone"]}]}, rows, set())

    def test_a_cell_cannot_disagree_with_its_checklist_row(self):
        rows = [{"id": "a", "area": "cloud", "openrattle": "Yes"}, {"id": "b", "area": "cloud", "openrattle": "No"}]
        for status, rid in (("yes", "b"), ("dev", "a"), ("plan", "a")):
            with self.assertRaises(ValueError):
                sm.from_checklist(data([[status, "", 0, {"rows": [rid]}], ["na", "", 0]]), rows)

    def test_a_row_with_the_wrong_width_or_an_unknown_status_is_refused(self):
        with self.assertRaises(ValueError):
            sm.render(data([["yes", "", 0, "1 of 1 features"]]), "md")
        with self.assertRaises(ValueError):
            sm.render(data([["yes", "", 0, "1 of 1 features"], ["maybe", "", 0, "0 of 1 features"]]), "html")

    def test_a_checklist_cell_counts_its_areas_open_rows(self):
        d = data([["checklist", "backend", 69], ["checklist", "cloud", 70]])
        d["legend"] = {"yes": ["Y", "Works"], "dev": ["D", "Dev"], "plan": ["P", "Planned"]}
        rows = [{"area": "backend", "openrattle": "Yes"}, {"area": "backend", "openrattle": "No"},
                {"area": "backend", "openrattle": "Owner don't need it"}, {"area": "cloud", "openrattle": "No"}]
        cells = sm.from_checklist(d, rows)["grids"][0]["rows"][0]["cells"]
        self.assertEqual(cells, [["dev", "", 69, "2 of 3 features"], ["plan", "", 70, "0 of 1 features"]])
        rows[1]["openrattle"] = "Yes"
        cells = sm.from_checklist(d, rows)["grids"][0]["rows"][0]["cells"]
        self.assertEqual(cells[0], ["yes", "", 69, "3 of 3 features"])
        with self.assertRaises(ValueError):
            sm.from_checklist(data([["checklist", "nowhere", 1], ["yes", "", 0, {"areas": ["backend"]}]]), rows)

    def test_every_cell_shows_n_of_m_and_m_grows_with_the_checklist(self):
        # The owner: every cell shows its progress as "182 of 520", and the
        # 520 grows when rows are added. A platform cell counts its areas'
        # rows done only where Rattle runs there (status yes).
        rows = [{"id": "a", "area": "proofs", "openrattle": "Yes"},
                {"id": "b", "area": "proofs", "openrattle": "No"}]
        d = data([["yes", "native", 1, {"areas": ["proofs"]}], ["plan", "", 2, {"areas": ["proofs"]}]])
        d["grids"][0]["rows"].append({"capability": "CI", "checks": ["build", "test", "lint"],
                                       "cells": [["yes", "", 3, {"checks": ["build", "test"]}],
                                                 ["plan", "", 4, {"rows": ["a", "b"]}]]})
        grid = sm.from_checklist(d, rows)["grids"][0]["rows"]
        self.assertEqual([c[3] for c in grid[0]["cells"]], ["1 of 2 features", "0 of 2 features"])
        self.assertEqual([c[3] for c in grid[1]["cells"]], ["2 of 3 checks", "1 of 2 features"])
        rows.append({"id": "c", "area": "proofs", "openrattle": "No"})
        grid = sm.from_checklist(d, rows)["grids"][0]["rows"]
        self.assertEqual(grid[0]["cells"][0][3], "1 of 3 features")
        for bad in ([["yes", "", 0]], [["yes", "", 0, {"rows": ["zz"]}]],
                    [["yes", "", 0, {"areas": ["nowhere"]}]]):
            with self.assertRaises(ValueError):
                sm.from_checklist(data(bad), rows)

    def test_the_published_grid_has_a_count_in_every_cell_and_no_proof_level_codes(self):
        if not (Path(__file__).resolve().parents[2] / "site" / "index.html").is_file():
            self.skipTest("a copy of .github alone (ci_controls); the checkout's CI runs this")
        # "dont just write a2 etc in the cell": the A1-A3 codes stay in the
        # roadmap, never as a cell's words.
        root = Path(__file__).resolve().parents[2]
        page = (root / "site" / "index.html").read_text()
        block = page[page.index(sm.START):page.index(sm.END)]
        cells = re.findall(r'<td class="s-[a-z]+"[^>]*>(.*?)</td>', block)
        self.assertGreater(len(cells), 1000)
        states = "|".join(sm.WORDS.values())
        for cell in cells:
            words = re.sub(r"<[^>]+>", "", cell)
            self.assertRegex(words, rf"\d+ of \d+ (features|checks)|^\S+ (\d+$|{states})")
            self.assertNotRegex(words, r"\bA[1-3]\b")

    def test_a_not_planned_cell_says_so_and_counts_nothing(self):
        d = data([["no", "compile on a computer", 0], ["yes", "", 0, {"areas": ["backend"]}]])
        d["legend"] = {**LEGEND, "no": ["🔴", "Not planned"]}
        cells = sm.from_checklist(d, [{"area": "backend", "openrattle": "Yes"}])["grids"][0]["rows"][0]["cells"]
        self.assertEqual(cells[0], ["no", "compile on a computer", 0, "Not planned"])
        self.assertIn("🔴 Not planned, compile on a computer", sm.render(sm.from_checklist(d, [{"area": "backend", "openrattle": "Yes"}]), "html"))

    def test_splice_keeps_text_outside_the_markers(self):
        out = sm.splice(f"a {sm.START}old{sm.END} b", f"{sm.START}new{sm.END}")
        self.assertEqual(out, f"a {sm.START}new{sm.END} b")

    def test_the_site_table_stays_a_grid_on_a_phone(self):
        if not (Path(__file__).resolve().parents[2] / "site" / "index.html").is_file():
            self.skipTest("a copy of .github alone (ci_controls); the checkout's CI runs this")
        # The owner wants the support tables as one row-and-column grid at
        # every width, like a spreadsheet: never stacked cards, never split
        # into short lists, never words split letter by letter. Small text on
        # a phone is fine.
        root = Path(__file__).resolve().parents[2]
        css = (root / "site" / "style.css").read_text(encoding="utf-8")
        support = "\n".join(line for line in css.splitlines() if "table.support" in line)
        self.assertNotIn("display:", support)  # a table stays a table
        self.assertNotIn("attr(data-label)", css)
        # Only the reason column, which holds long file paths, may break a word.
        self.assertNotIn("anywhere", support.replace("table.support .why { overflow-wrap: anywhere; }", ""))
        # A long grid is several tables, never one in a box that scrolls (the
        # owner, 22 Dec 2026: "breakup into many table, dont squeeze into 1").
        self.assertNotRegex(css, r"max-height: *\d+vh|overflow-y: *(auto|scroll)")
        self.assertNotIn("break-all", css)
        self.assertNotRegex(css, r"\.scroll[^{]*\{[^}]*display:")  # no copy hidden at some width
        page = (root / "site" / "index.html").read_text(encoding="utf-8")
        block = page[page.index(sm.START):page.index(sm.END)]
        grids = json.loads((root / "site" / "support.json").read_text(encoding="utf-8"))["grids"]
        tables = block.count("<table")
        self.assertGreaterEqual(tables, len(grids) - 1 + len(next(g for g in grids if g["id"] == "ui")["sections"]))
        for table in block.split("<table")[1:]:
            rows = table[:table.index("</table>")].count("<tr>") - 1
            if "by-platforms" in table[:60]:
                self.assertLessEqual(rows, 20, table[:200])
        readme = (root / "README.md").read_text(encoding="utf-8")
        block = readme[readme.index(sm.START):readme.index(sm.END)]
        self.assertEqual(block.count(".svg)"), tables)
        # On a phone the whole grid is the desktop one zoomed out, headers
        # included (the generic 14px spaced-out th rule split "COMPILER").
        phone = css[css.index("@media (max-width: 960px)"):]
        phone = phone[:phone.index("\n}\n")]
        self.assertRegex(phone, r"table\.support \{ font-size: [\d.]+vw; \}")
        self.assertIn("font-size: 1em; letter-spacing: 0", phone)


if __name__ == "__main__":
    unittest.main()
