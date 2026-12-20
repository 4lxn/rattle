#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Checks every proof project of the fork with a built checker. A project is a folder of
# guizo/proofs that holds an antt-project.json. Each one must be accepted, and each one must come
# with a false twin: a second project, in its folder false-twin, that states something false about
# the same definitions. The twin must be refused, and the refusal must contain the first line of
# false-twin/EXPECT, which names the false statement. A checker that accepts everything would
# accept the proofs too, so a proof without a refused twin is not counted.
#
# A project that declares axioms is refused here. This gate does not print them yet, and a proof
# is counted only with the axioms it rests on in view.
#
# Every run passes --no-cache, for the reason given in antt-smoke.sh.
#
# Usage: antt-proofs.sh PATH_TO_ANTT [PROOFS_FOLDER]
set -euo pipefail

antt=$(realpath "${1:?usage: antt-proofs.sh PATH_TO_ANTT [PROOFS_FOLDER]}")
here=$(cd "$(dirname "$0")" && pwd)
proofs=$(realpath "${2:-$here/../proofs}")
ANTT_CACHE_DIR=$(mktemp -d)
export ANTT_CACHE_DIR

count=0
for file in "$proofs"/*/antt-project.json; do
  [ -f "$file" ] || continue
  project=$(dirname "$file")
  name=$(basename "$project")
  count=$((count + 1))

  if grep -q '"axioms"' "$file"; then
    echo "error: $name declares axioms, and this gate does not print them yet" >&2
    exit 1
  fi

  echo "$name: the checker must exit 0"
  (cd "$project" && "$antt" check --no-cache src)

  twin=$project/false-twin
  if [ ! -f "$twin/antt-project.json" ] || [ ! -s "$twin/EXPECT" ]; then
    echo "error: $name has no false twin with an EXPECT line" >&2
    exit 1
  fi
  if grep -q '"axioms"' "$twin/antt-project.json"; then
    echo "error: the false twin of $name declares axioms" >&2
    exit 1
  fi
  expected=$(head -n 1 "$twin/EXPECT")
  echo "$name/false-twin: the checker must exit 1 and say: $expected"
  status=0
  said=$(cd "$twin" && "$antt" check --no-cache src 2>&1) || status=$?
  printf '%s\n' "$said"
  if [ "$status" != 1 ]; then
    echo "error: the false twin of $name got exit status $status, and 1 (refused) was expected" >&2
    exit 1
  fi
  case $said in
    *"$expected"*) ;;
    *)
      echo "error: the false twin of $name was refused, but not because of the false statement" >&2
      exit 1
      ;;
  esac
done

if [ "$count" = 0 ]; then
  echo "error: no proof project was found in $proofs" >&2
  exit 1
fi
echo "proofs: ok, $count project(s)"
