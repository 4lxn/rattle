from pathlib import Path
import re
import unittest

import support_matrix as sm

LEGEND = {"yes": ["Y", "Works"], "plan": ["P", "Planned"]}


def data(cells):
    return {"legend": LEGEND, "grids": [{"id": "g", "title": "T", "columns": ["A", "B"],
                                         "rows": [{"capability": "Runs", "cells": cells}]}]}


class SupportMatrix(unittest.TestCase):
    def test_the_page_links_every_cell_and_the_readme_shows_the_image_unfolded(self):
        d = data([["yes", "native", 15], ["plan", "", 0]])
        md, page = sm.render(d, "md"), sm.render(d, "html")
        # The README shows the grid as an image that fits the page: no table
        # that scrolls sideways, and nothing folded away behind a click.
        self.assertIn('<img src="site/support-g.svg" alt="T" width="100%">', md)
        self.assertNotIn("<details", md)
        self.assertNotIn("| **Runs** |", md)
        self.assertIn('<td class="s-yes" data-label="A"><a href="https://github.com/openrattleorg/rattle/issues/15">Y native</a></td><td class="s-plan" data-label="B">P</td>', page)

    def test_a_row_with_the_wrong_width_or_an_unknown_status_is_refused(self):
        with self.assertRaises(ValueError):
            sm.render(data([["yes", "", 0]]), "md")
        with self.assertRaises(ValueError):
            sm.render(data([["yes", "", 0], ["maybe", "", 0]]), "html")

    def test_a_checklist_cell_counts_its_areas_open_rows(self):
        d = data([["checklist", "backend", 69], ["checklist", "cloud", 70]])
        d["legend"] = {"yes": ["Y", "Works"], "dev": ["D", "Dev"], "plan": ["P", "Planned"]}
        rows = [{"area": "backend", "openrattle": "Yes"}, {"area": "backend", "openrattle": "No"},
                {"area": "backend", "openrattle": "Owner don't need it"}, {"area": "cloud", "openrattle": "No"}]
        cells = sm.from_checklist(d, rows)["grids"][0]["rows"][0]["cells"]
        self.assertEqual(cells, [["dev", "2 of 3 features", 69], ["plan", "0 of 1 features", 70]])
        rows[1]["openrattle"] = "Yes"
        cells = sm.from_checklist(d, rows)["grids"][0]["rows"][0]["cells"]
        self.assertEqual(cells[0], ["yes", "3 of 3 features", 69])
        with self.assertRaises(ValueError):
            sm.from_checklist(data([["checklist", "nowhere", 1], ["yes", "", 0]]), rows)

    def test_splice_keeps_text_outside_the_markers(self):
        out = sm.splice(f"a {sm.START}old{sm.END} b", f"{sm.START}new{sm.END}")
        self.assertEqual(out, f"a {sm.START}new{sm.END} b")

    def test_the_site_table_stays_a_grid_on_a_phone(self):
        # The owner wants the support tables as a row-and-column grid at
        # every width (small text on a phone is fine), never stacked cards,
        # and never words split letter by letter.
        css = (Path(__file__).resolve().parents[2] / "site" / "style.css").read_text()
        support = "\n".join(line for line in css.splitlines() if "table.support" in line)
        self.assertNotIn("display: block", support)
        self.assertNotIn("display: none", support)
        self.assertNotIn("attr(data-label)", css)
        self.assertNotIn("anywhere", support)
        self.assertNotIn("break-all", css)


if __name__ == "__main__":
    unittest.main()
