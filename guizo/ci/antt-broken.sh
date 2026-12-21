#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Checks that the statements of each proof project notice a broken model. A project of
# guizo/proofs keeps broken versions of itself in its folder `broken`, one folder each, with three
# files. `find` holds a piece of text that stands exactly once in src/Lib.antt. `replace` holds
# the text that takes its place. `EXPECT` holds, one per line, what the refusal must say: each
# line names a declaration that can no longer be proved.
#
# The gate writes the changed project beside the real one and runs the checker on it. The checker
# must refuse it with exit status 1, and the refusal must contain every line of EXPECT.
#
# A broken version that is accepted means that no statement of the project notices that defect:
# the statements say less than they seem to, and the gate fails. It also fails when the text of
# `find` stands in the file no times or more than once, because then the file moved on and the
# broken version has to follow it. And it fails for a project that has no broken version.
#
# Every broken version is tried before the gate gives its verdict, so one run shows them all.
#
# Every run passes --no-cache, for the reason given in antt-smoke.sh.
#
# Usage: antt-broken.sh PATH_TO_ANTT [PROOFS_FOLDER]
set -euo pipefail
# A `&` in the text of `replace` must stay a `&`.
shopt -u patsub_replacement 2> /dev/null || true

antt=$(realpath "${1:?usage: antt-broken.sh PATH_TO_ANTT [PROOFS_FOLDER]}")
here=$(cd "$(dirname "$0")" && pwd)
proofs=$(realpath "${2:-$here/../proofs}")
ANTT_CACHE_DIR=$(mktemp -d)
export ANTT_CACHE_DIR
# The copies stand beside the projects, so that the paths of a project file still lead to the
# libraries. Their names start with a dot, and the gate of the proofs does not see them.
trap 'rm -rf "$ANTT_CACHE_DIR" "$proofs"/.broken.??????' EXIT

projects=0
versions=0
failures=0

# fail TEXT
fail() {
  echo "error: $1" >&2
  failures=$((failures + 1))
}

for file in "$proofs"/*/antt-project.json; do
  [ -f "$file" ] || continue
  project=$(dirname "$file")
  name=$(basename "$project")
  projects=$((projects + 1))
  found=0

  for broken in "$project"/broken/*/; do
    [ -d "$broken" ] || continue
    broken=${broken%/}
    label=$name/broken/$(basename "$broken")
    found=$((found + 1))
    versions=$((versions + 1))

    if [ ! -s "$broken/find" ] || [ ! -f "$broken/replace" ] || [ ! -s "$broken/EXPECT" ]; then
      fail "$label needs the files find, replace and EXPECT"
      continue
    fi
    text=$(< "$project/src/Lib.antt")
    find=$(< "$broken/find")
    replace=$(< "$broken/replace")
    without=${text//"$find"/}
    count=$(((${#text} - ${#without}) / ${#find}))
    if [ "$count" != 1 ]; then
      fail "the text of $label/find stands $count times in src/Lib.antt, and once was expected"
      continue
    fi

    copy=$(mktemp -d "$proofs/.broken.XXXXXX")
    cp "$project/antt-project.json" "$copy/"
    cp -r "$project/src" "$copy/src"
    printf '%s\n' "${text/"$find"/"$replace"}" > "$copy/src/Lib.antt"

    echo "$label: the checker must exit 1 and say every line of EXPECT"
    status=0
    said=$(cd "$copy" && "$antt" check --no-cache src 2>&1) || status=$?
    printf '%s\n' "$said"
    rm -rf "$copy"

    if [ "$status" = 0 ]; then
      fail "$label was accepted, so no statement notices this defect"
      continue
    fi
    if [ "$status" != 1 ]; then
      fail "$label got exit status $status, and 1 (refused) was expected"
      continue
    fi
    while IFS= read -r expected || [ -n "$expected" ]; do
      [ -n "$expected" ] || continue
      case $said in
        *"$expected"*) ;;
        *) fail "$label was refused, but the refusal does not say: $expected" ;;
      esac
    done < "$broken/EXPECT"
  done

  if [ "$found" = 0 ]; then
    fail "$name has no broken version"
  fi
done

if [ "$projects" = 0 ]; then
  echo "error: no proof project was found in $proofs" >&2
  exit 1
fi
if [ "$failures" != 0 ]; then
  echo "error: $failures failure(s) in $versions broken version(s)" >&2
  exit 1
fi
echo "broken versions: ok, $versions in $projects project(s)"
