# The stats job for openrattle.org

The web page shows numbers from GitHub: stars, contributors, commits ahead of upstream, merged pull requests, and the fork table. This Worker keeps them current.

| Part | What it does |
|---|---|
| `src/worker.js` | Runs on a timer, every five minutes. Reads the last `stats.json` from the R2 bucket, asks GitHub, writes the new file |
| `src/stats.js` | All the logic: which GitHub calls to make, how to check the answers, what the file looks like |
| `wrangler.toml` | The Worker's settings. No secret and no account id |
| `cors.json` | Lets only `https://openrattle.org` read the file from a browser |
| [`site/live-stats.js`](../../site/live-stats.js) | The page's side: reads `https://stats.openrattle.org/stats.json` and writes the numbers into the page |

## Rules it keeps

- **A page view runs no Worker.** The Worker has no `fetch` handler, no route and no `workers.dev` address. Visitors read a file from a storage bucket behind Cloudflare's CDN. Only the timer runs the Worker: 288 runs a day.
- **A GitHub failure writes nothing.** No answer, a rate limit, a 5xx or an answer in another shape stops the run, and the last good file stays in the bucket. The file's `as_of` date then gets older, and the page says so ("updated 40 min ago").
- **Each run stays small.** At most 38 GitHub calls with a token and 4 without, plus one search call and two R2 calls: under the 50 subrequests of a free Worker. Answers are small (the fork list is read 50 forks a page, the compare call asks for an empty page), so little CPU time is spent parsing.
- **The token is optional and read-only.** With no token the job still works: it spends at most 48 of the 60 calls an hour GitHub gives an address, so it looks at one or two forks a run and the first full table takes longer.
- **No email address is kept.** People without a GitHub account are counted, never stored.

## The file

```json
{
  "version": 1,
  "updated": "2026-12-20T12:10:00Z",
  "as_of": "2026-12-20T12:10:00Z",
  "repo": {"name": "openrattleorg/rattle", "stars": 24, "forks": 17, "ahead": 1028, "contributors": 22, "merged_prs": 433},
  "forks": {"complete": true, "rows": [{"name": "openrattleorg/rattle", "ahead": 1028, "contributors": 22, "stars": 24}]},
  "state": {}
}
```

| Field | Meaning |
|---|---|
| `updated` | When the file was written |
| `as_of` | The oldest check behind any number in it. The page's "updated N min ago" uses this one |
| `repo` | Our own numbers. `null` until the first measure is done |
| `forks.rows` | The top ten forks in rank order: most commits ahead, then contributors, then stars, then name |
| `forks.complete` | `true` once every fork of upstream has been looked at. The page rewrites its table only then |
| `state` | The Worker's own notes for its next run: the forks it tracks, where the sweep is. The page ignores it |

Contributors are the people with commits on a fork's default branch who have none on upstream's, bots left out. Commits ahead is GitHub's `ahead_by` for upstream's default branch against the fork's.

## Tests

```sh
python3 -B -m unittest discover -s .github/scripts -p 'test_site_worker.py'
python3 -B -m unittest discover -s .github/scripts -p 'test_live_stats.py'
```

Both need `node`. They run the real code against a made-up GitHub and a made-up page.

## Deploying (maintainers)

Landing a pull request does not deploy the Worker. Run these once, from `tools/site-worker/`, with a `wrangler` that is logged in to the account that owns `openrattle.org`. `CLOUDFLARE_ACCOUNT_ID` must be set if the login has more than one account.

| Step | Command |
|---|---|
| 1. Make the bucket | `wrangler r2 bucket create openrattle-stats` |
| 2. Serve it at the subdomain | `wrangler r2 bucket domain add openrattle-stats --domain stats.openrattle.org --zone-id ZONE_ID` |
| 3. Let only our page read it | `wrangler r2 bucket cors set openrattle-stats --file cors.json` |
| 4. Store the GitHub token (optional) | `wrangler secret put GITHUB_TOKEN` |
| 5. Deploy the Worker and its timer | `wrangler deploy` |
| 6. Check the file | `curl -sI -H 'Origin: https://openrattle.org' https://stats.openrattle.org/stats.json` |

`ZONE_ID` is the zone id of `openrattle.org`, shown on its overview page in the Cloudflare dashboard. Leave the bucket's `r2.dev` address off.

In step 6, wait for the first timer tick, then look for `cache-control: public, max-age=60`, `access-control-allow-origin: https://openrattle.org` and, on a second request, `cf-cache-status: HIT`. If the cache status stays `DYNAMIC`, add a cache rule in the dashboard for the host `stats.openrattle.org` that makes its answers eligible for cache and keeps the origin's cache time. Without it every page view is one R2 read: that is still no Worker run, but it spends the bucket's free reads.

### The GitHub token

Create a fine-grained personal access token on GitHub with:

| Setting | Value |
|---|---|
| Repository access | Public repositories (read-only) |
| Permissions | None added |
| Expiration | A date, 90 days or less |

It can read only what anyone can read; it just raises the limit from 60 calls an hour to 5,000. Paste it when step 4 asks. It is stored only as a Cloudflare secret: never put it in this repository, in a GitHub secret or in `wrangler.toml`. When it expires the Worker's calls fail and the page shows older numbers; make a new token and run step 4 again.

### Turning it off

`wrangler delete` removes the Worker and its timer. The last file stays in the bucket and the page keeps showing it with its true age; once the file is older than the page's last build, the page shows its built numbers.
