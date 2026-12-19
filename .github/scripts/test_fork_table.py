import unittest

import fork_table as ft


def row(name, ahead, contributors=1, stars=0):
    return {"name": name, "ahead": ahead, "contributors": contributors, "stars": stars}


class ForkTable(unittest.TestCase):
    def test_rank_puts_most_commits_first_then_contributors_then_stars(self):
        rows = ft.rank([row("a/x", 3), row("b/x", 9), row("c/x", 3, 2), row("d/x", 3, 2, 5)])
        self.assertEqual([r["name"] for r in rows], ["b/x", "d/x", "c/x", "a/x"])

    def test_claim_holds_only_when_we_lead(self):
        self.assertEqual(ft.problems([row(ft.OURS, 70), row("o/x", 23)]), [])
        self.assertTrue(ft.problems(ft.rank([row(ft.OURS, 20), row("o/x", 23)])))
        self.assertTrue(ft.problems([]))

    def test_contributors_count_every_page_and_leave_out_bots(self):
        def c(login, email="x@y", kind="User"):
            return {"author": {"login": login, "type": kind} if login else None,
                    "commit": {"author": {"email": email}}}
        pages = [{"ahead_by": 4, "commits": [c("a"), c("a")]},
                 {"ahead_by": 4, "commits": [c("b"), c(None, "Z@q"), c(None, "z@q"),
                                             c("github-actions[bot]", kind="Bot")]}]
        fork = {"pushed_at": "2", "owner": {"login": "o"}, "name": "r", "default_branch": "main",
                "full_name": "o/r", "stargazers_count": 1}
        real = ft.gh_pages
        ft.gh_pages = lambda path: pages
        try:
            got = ft.measure(fork, "1")
        finally:
            ft.gh_pages = real
        self.assertEqual(got["contributors"], 3)  # a, b and z@q; not the bot
        self.assertEqual(got["ahead"], 4)

    def test_splice_replaces_only_between_markers_and_escapes(self):
        page = f"head {ft.START}old{ft.END} tail"
        out = ft.splice(page, ft.render([row(ft.OURS, 5), row("<b>/x", 1)]))
        self.assertTrue(out.startswith("head ") and out.endswith(" tail"))
        self.assertNotIn("old", out)
        self.assertIn("&lt;b&gt;/x", out)
        self.assertIn('<tr class="ours"><td>1</td>', out)
        self.assertEqual(out.count(ft.START), 1)


if __name__ == "__main__":
    unittest.main()
