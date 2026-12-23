#!/bin/bash
# Copyright 2026 Open Rattle contributors
# SPDX-License-Identifier: Apache-2.0
#
# rattle-compiler.sh FOLDER: puts into the new FOLDER the Rattle compiler that stack/ is checked with, and its standard
# library, for rattle.sh. It needs x86-64 Linux, git, and gh with a login (GitHub gives artifacts to nobody without one).
#
# The compiler is the one that .github/workflows/bootstrap.yml built from source on main, at the commit below. It is
# named here, and not "the newest", so that a new compiler comes in with a pull request of its own: a test that it makes
# pass is still listed in rattle.sh, and would fail everybody's pull request. To take a newer one, change both lines and
# the lists in rattle.sh. GitHub keeps the artifact for 90 days, so that has to happen at least that often.
set -euo pipefail

commit=PIN_COMMIT
sha256=PIN_SHA256

if [ $# -ne 1 ] || [ -e "$1" ]; then echo "usage: rattle-compiler.sh FOLDER   (a new one)" >&2; exit 2; fi
repo=openrattleorg/rattle
mkdir -p "$1"
folder=$(cd "$1" && pwd)

# Anyone's pull request can upload an artifact of any name: only a run on main counts, and only these bytes.
run=$(gh api "repos/$repo/actions/artifacts?name=rattle-$commit&per_page=100" --jq \
  '[.artifacts[] | select(.expired | not) | .workflow_run | select(.head_branch == "main" and .head_repository_id == .repository_id)][0].id // empty')
if [ -z "$run" ]; then
  echo "rattle-compiler.sh: GitHub no longer has the compiler of $commit. Name a newer run of bootstrap.yml in this script." >&2
  exit 1
fi
gh run download "$run" -R "$repo" -n "rattle-$commit" -D "$folder/download"
echo "$sha256  $folder/download/rattle" | sha256sum --check --quiet
chmod 755 "$folder/download/rattle"

# The library's sources, of the same commit
git init -q "$folder/sources"
git -C "$folder/sources" fetch -q --depth 1 --filter=blob:none "https://github.com/$repo.git" "$commit"
git -C "$folder/sources" sparse-checkout set rattle/library
git -C "$folder/sources" -c advice.detachedHead=false checkout -q FETCH_HEAD
"$(dirname "$0")/rattle-std.sh" "$folder/download/rattle" "$folder/sources/rattle" "$folder/package"
echo "rattle-compiler.sh: now run stack/rattle.sh $folder/package"
