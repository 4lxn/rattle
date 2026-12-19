#!/usr/bin/env bash
# Land a pull request the way CLAUDE.md says, keeping the author's credit:
#   1. bring main into the PR branch with a merge (never a rebase), and keep
#      both sides of any FORK-CHANGES.md table conflict;
#   2. regenerate REDTEST-CHECKLIST.yaml so main never holds a stale one;
#   3. run the offline repo checks;
#   4. push to the PR branch (the author's fork when maintainers may edit it)
#      and merge with a merge commit.
# Any other conflict stops the script for a person to resolve.
#
# Usage: tools/maintainer/land-pr.sh PR_NUMBER [--no-merge]
set -euo pipefail
pr=${1:?usage: land-pr.sh PR_NUMBER [--no-merge]}
repo=openrattles/rattle
top=$(git rev-parse --show-toplevel); cd "$top"
[ -z "$(git status --porcelain --untracked-files=no)" ] || { echo "land-pr: the checkout has changes; commit or stash them" >&2; exit 1; }

info=$(gh pr view "$pr" -R "$repo" --json headRefName,headRepositoryOwner,headRepository,state \
  --jq '"\(.state) \(.headRepositoryOwner.login) \(.headRepository.name) \(.headRefName)"')
read -r state owner name ref <<<"$info"
[ "$state" = OPEN ] || { echo "land-pr: #$pr is $state" >&2; exit 1; }

git fetch -q origin main
git fetch -q https://github.com/anthropics/rattle.git main:refs/upstream/main
git switch -q main && git merge -q --ff-only origin/main
git branch -D "land-$pr" >/dev/null 2>&1 || true
git fetch -q "https://github.com/$owner/$name.git" "$ref:land-$pr"
git switch -q "land-$pr"
before=$(git rev-parse HEAD)

if ! git merge -q --no-edit origin/main; then
  conflicted=$(git diff --name-only --diff-filter=U)
  if [ "$conflicted" != FORK-CHANGES.md ]; then
    echo "land-pr: resolve these by hand, then commit and rerun:" >&2; echo "$conflicted" >&2; exit 1
  fi
  python3 -B - <<'PY'
import re
p = "FORK-CHANGES.md"
s = open(p, encoding="utf-8").read()
def keep_both(m):
    ours = m.group(1)
    return ours + "".join(l for l in m.group(2).splitlines(True) if l not in ours)
s = re.sub(r"<<<<<<< [^\n]*\n(.*?)=======\n(.*?)>>>>>>> [^\n]*\n", keep_both, s, flags=re.S)
open(p, "w", encoding="utf-8").write(s)
PY
  git add FORK-CHANGES.md && git commit -q --no-edit
fi

python3 -B .github/scripts/redtest_checklist.py >/dev/null
if ! git diff --quiet REDTEST-CHECKLIST.yaml; then
  git commit -q -m "REDTEST-CHECKLIST.yaml: regenerate for #$pr" -m "No-lesson: routine reconcile when landing a PR" REDTEST-CHECKLIST.yaml
fi

python3 -B .github/scripts/windows_paths.py >/dev/null
python3 -B .github/scripts/fork_changes.py refs/upstream/main
python3 -B .github/scripts/md_links.py >/dev/null
python3 -B .github/scripts/mistakes.py >/dev/null
python3 -B .github/scripts/redtest_checklist.py --check >/dev/null
[ ! -f antt/tools/american/american.py ] || python3 -B antt/tools/american/american.py --check >/dev/null

if [ "$(git rev-parse HEAD)" != "$before" ]; then
  git push -q --no-verify "https://github.com/$owner/$name.git" "HEAD:$ref"
fi
git switch -q main
[ "${2:-}" = --no-merge ] && { echo "land-pr: #$pr is ready"; exit 0; }
sleep 5
gh pr merge "$pr" -R "$repo" --merge --admin --delete-branch
git merge -q --ff-only origin/main 2>/dev/null || git pull -q --ff-only
git branch -D "land-$pr" >/dev/null
echo "land-pr: #$pr merged"
