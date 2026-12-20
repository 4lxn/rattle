#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Runs a built checker on two tiny projects. The first has true statements and must be accepted.
# The second states that 2 + 2 is 5 and must be refused: a checker that accepts everything is
# worse than none, so the gate tests the refusal as well, and tests that the refusal names the
# false statement. A refusal for any other reason would pass a weaker gate without proving
# anything.
#
# Both runs pass --no-cache. The checker trusts its cache, and a verdict that leans on a cache
# written a moment earlier is not clean evidence.
#
# Usage: antt-smoke.sh PATH_TO_ANTT
set -euo pipefail

antt=$(realpath "${1:?usage: antt-smoke.sh PATH_TO_ANTT}")
here=$(cd "$(dirname "$0")" && pwd)
ANTT_CACHE_DIR=$(mktemp -d)
export ANTT_CACHE_DIR

echo "accept: the checker must exit 0"
(cd "$here/smoke/accept" && "$antt" check --no-cache src)

echo "reject: the checker must exit 1 and name the false statement"
status=0
said=$(cd "$here/smoke/reject" && "$antt" check --no-cache src 2>&1) || status=$?
printf '%s\n' "$said"
if [ "$status" != 1 ]; then
  echo "error: the false statement got exit status $status, and 1 (refused) was expected" >&2
  exit 1
fi
case $said in
  *TypeMismatch*two-plus-two*) ;;
  *)
    echo "error: the project was refused, but not because of the false statement" >&2
    exit 1
    ;;
esac
echo "smoke: ok"
