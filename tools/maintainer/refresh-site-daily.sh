#!/usr/bin/env bash
# Rebuilds the web page from origin/main and publishes it, so the fork table
# (rank, commits ahead, contributors, stars) is never more than a day old.
# The Cloudflare login stays on the maintainer's Mac: GitHub holds no deploy
# key, so the pages workflow builds the page but cannot publish it.
# org.openrattle.refresh-site.plist runs this once a day; it can be run by hand.
#
# Needs what deploy-site.sh needs: a logged-in wrangler and gh on PATH. It
# reads no key itself and prints none.
#
# It publishes only with main's own build scripts. The one checkout is often
# on a pull request's branch, and this job holds the deploy login, so it stops
# when a script it would run differs from origin/main. The launchd job reads
# this file from origin/main for the same reason.
set -euo pipefail

if [ ! -t 1 ]; then
  log="$HOME/Library/Logs/openrattle-refresh-site.log"
  mkdir -p "$(dirname "$log")"
  exec >>"$log" 2>&1
fi
echo "== refresh-site $(date -u +%Y-%m-%dT%H:%M:%SZ)"

root=$(git rev-parse --show-toplevel)
cd "$root"
git fetch -q origin main

runs=(tools/maintainer/deploy-site.sh .github/scripts/build_site.sh .github/scripts/fork_table.py)
if ! git diff --quiet origin/main -- "${runs[@]}"; then
  echo "refresh-site: the checkout's build scripts differ from origin/main; not publishing" >&2
  exit 1
fi

tools/maintainer/deploy-site.sh
echo "refresh-site: published $(git rev-parse --short origin/main)"
