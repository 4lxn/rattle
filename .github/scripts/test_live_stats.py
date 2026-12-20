"""site/live-stats.js updates the fork table's star counts and nothing else.

The script is run in node against the rows of the real page and a made-up
GitHub answer: the counts change, the rank and the other columns never do,
and a refused, failed or malformed answer leaves the built numbers.
"""
import json
import os
import plistlib
import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "site"
SCRIPT = SITE / "live-stats.js"
OURS = "openrattleorg/rattle"

# A table made of plain objects: just what the script reads and writes.
# Setting HTML on a cell throws, so only textContent can change it.
HARNESS = r"""
const { URL, run } = require(process.argv.at(-1));
const job = JSON.parse(require("fs").readFileSync(0, "utf8"));
const cell = (text) => {
  const c = { textContent: text };
  for (const k of ["innerHTML", "outerHTML"]) {
    Object.defineProperty(c, k, { set() { throw new Error("HTML written"); } });
  }
  return c;
};
const heads = job.heads.map(cell);
const rows = job.rows.map((r) => {
  const cells = r.map(cell), link = cell(r[1]);
  return { cells, querySelector: (q) => (q === "a" ? link : null), querySelectorAll: (q) => (q === "td" ? cells : []) };
});
const table = { querySelectorAll: (q) => (q === "thead th" ? heads : q === "tbody tr" ? rows : []) };
const doc = { querySelector: (q) => (q === "table.forks" && !job.no_table ? table : null) };
const asked = [];
const get = async (url, opts) => {
  asked.push({ url, opts });
  if (job.answer.throws) throw new Error("no network");
  return {
    ok: job.answer.status === 200,
    status: job.answer.status,
    json: async () => JSON.parse(job.answer.body),
  };
};
run(doc, get).then((changed) => {
  console.log(JSON.stringify({ changed, asked, expected_url: URL, rows: rows.map((r) => r.cells.map((c) => c.textContent)) }));
});
"""


def page_rows():
    page = (SITE / "index.html").read_text(encoding="utf-8")
    table = page[page.index("<!-- forks:start -->"):page.index("<!-- forks:end -->")]
    heads = re.findall(r"<th>([^<]*)</th>", table)
    rows = [[re.sub(r"<[^>]+>", "", td) for td in re.findall(r"<td>(.*?)</td>", tr)]
            for tr in re.findall(r"<tr[^>]*><td>.*?</tr>", table)]
    return heads, rows


def fork(name, stars):
    return {"full_name": name, "stargazers_count": stars}


# Skipped only on a machine without node; CI has it and must run these.
@unittest.skipUnless(shutil.which("node") or os.environ.get("CI"), "node is not installed")
class LiveStars(unittest.TestCase):
    def setUp(self):
        self.heads, self.rows = page_rows()
        self.assertEqual(self.heads[-1], "Stars")
        self.assertEqual(self.rows[0][1], OURS)

    def play(self, body=None, status=200, throws=False, **more):
        job = {"heads": self.heads, "rows": self.rows,
               "answer": {"status": status, "throws": throws,
                          "body": body if isinstance(body, str) else json.dumps(body)}, **more}
        run = subprocess.run(["node", "-e", HARNESS, str(SCRIPT)], input=json.dumps(job),
                             capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads(run.stdout)

    def test_counts_are_updated_and_nothing_else_moves(self):
        second = self.rows[1][1]
        got = self.play([fork(second, 7), fork("someone/not-in-the-table", 99), fork(OURS, 24)])
        self.assertEqual(got["changed"], 2)
        self.assertEqual(got["rows"][0][-1], "24")
        self.assertEqual(got["rows"][1][-1], "7")
        # same order, same rank, same commits ahead, same contributors
        self.assertEqual([r[:-1] for r in got["rows"]], [r[:-1] for r in self.rows])
        # a fork the answer does not list keeps its built number
        self.assertEqual([r[-1] for r in got["rows"][2:]], [r[-1] for r in self.rows[2:]])

    def test_one_request_to_github_and_no_credentials(self):
        got = self.play([fork(OURS, 24)])
        self.assertEqual(len(got["asked"]), 1)
        url = got["asked"][0]["url"]
        self.assertEqual(url, got["expected_url"])
        self.assertTrue(url.startswith("https://api.github.com/repos/anthropics/rattle/forks?"))
        self.assertEqual(got["asked"][0]["opts"]["credentials"], "omit")
        self.assertNotIn("Authorization", got["asked"][0]["opts"]["headers"])

    def test_a_refused_or_failed_answer_leaves_the_built_numbers(self):
        limited = {"message": "API rate limit exceeded for 203.0.113.9.", "documentation_url": "https://docs.github.com/"}
        for case in (dict(body=limited, status=403), dict(body=limited, status=429),
                     dict(body=limited, status=200),  # an object where a list is expected
                     dict(body="<html>bad gateway", status=502), dict(body="not json", status=200),
                     dict(body=[], status=200), dict(body=[fork(OURS, 24)], throws=True)):
            with self.subTest(case=case):
                got = self.play(**case)
                self.assertEqual(got["changed"], 0)
                self.assertEqual(got["rows"], self.rows)

    def test_only_plain_counts_are_written(self):
        names = [r[1] for r in self.rows]
        bad = ["24", "<img src=x onerror=alert(1)>", -1, 1.5, 1e21, None, True, [3], {"n": 3}]
        got = self.play([fork(n, b) for n, b in zip(names, bad)] + [None, 7, {"full_name": 5, "stargazers_count": 1}])
        self.assertEqual(got["changed"], 0)
        self.assertEqual(got["rows"], self.rows)

    def test_a_page_without_the_table_asks_nothing(self):
        got = self.play([fork(OURS, 24)], no_table=True)
        self.assertEqual((got["changed"], got["asked"]), (0, []))


class Page(unittest.TestCase):
    def test_script_writes_text_only(self):
        text = SCRIPT.read_text(encoding="utf-8")
        for word in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "Function(",
                     "createElement", "localStorage", "cookie"):
            self.assertNotIn(word, text)
        self.assertEqual(re.findall(r"https?://[^\s\"']+", text),
                         ["https://api.github.com/repos/anthropics/rattle/forks?per_page=100&sort=stargazers"])

    def test_page_loads_it_from_our_own_origin_with_no_inline_script(self):
        page = (SITE / "index.html").read_text(encoding="utf-8")
        self.assertIn('<script src="/live-stats.js" defer></script>', page)
        for tag, body in re.findall(r"<script\b([^>]*)>(.*?)</script>", page, re.S):
            if "application/ld+json" in tag:
                continue  # data, not code
            self.assertRegex(tag, r'\bsrc="/[^/"][^"]*"')
            self.assertEqual(body.strip(), "")
        self.assertNotIn("rebuilt from the GitHub API each day", page)

    def test_headers_let_scripts_reach_github_api_and_nothing_else_new(self):
        text = (SITE / "_headers").read_text(encoding="utf-8")
        policies = re.findall(r"^\s*Content-Security-Policy:\s*(.*)$", text, re.M)
        self.assertEqual(policies, [
            "default-src 'self'; script-src 'self'; style-src 'self' https://fonts.googleapis.com; "
            "font-src https://fonts.gstatic.com; img-src 'self' data:; "
            "connect-src 'self' https://api.github.com; frame-ancestors 'none'; base-uri 'self'; "
            "form-action 'none'; object-src 'none'"])


class DailyRefresh(unittest.TestCase):
    SH = ROOT / "tools/maintainer/refresh-site-daily.sh"
    PLIST = ROOT / "tools/maintainer/org.openrattle.refresh-site.plist"

    def test_script_parses_and_publishes_only_with_mains_scripts(self):
        self.assertEqual(subprocess.run(["bash", "-n", str(self.SH)]).returncode, 0)
        text = self.SH.read_text(encoding="utf-8")
        guard = text.index("git diff --quiet origin/main --")
        self.assertLess(text.index("git fetch -q origin main"), guard)
        self.assertLess(guard, text.index("\ntools/maintainer/deploy-site.sh"))
        for path in ("tools/maintainer/deploy-site.sh", ".github/scripts/build_site.sh", ".github/scripts/fork_table.py"):
            self.assertIn(path, text[:guard])
        self.assertNotRegex(text, r"(?i)(api_token|account_id|secret|password)\s*=")

    def test_plist_runs_mains_copy_once_a_day_and_holds_no_key(self):
        job = plistlib.loads(self.PLIST.read_bytes())
        self.assertEqual(job["Label"], self.PLIST.stem)
        self.assertEqual(set(job["StartCalendarInterval"]), {"Hour", "Minute"})  # once a day
        self.assertFalse(job["RunAtLoad"])
        self.assertIn("git show origin/main:tools/maintainer/refresh-site-daily.sh", job["ProgramArguments"][-1])
        self.assertEqual(set(job["EnvironmentVariables"]), {"PATH"})


if __name__ == "__main__":
    unittest.main()
