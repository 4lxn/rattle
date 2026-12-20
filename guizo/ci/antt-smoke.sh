#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Runs a built checker on two tiny projects. The first has true statements and must be accepted.
# The second states that 2 + 2 is 5 and must be refused: a checker that accepts everything is
# worse than none, so the gate tests the refusal as well.
# Usage: antt-smoke.sh PATH_TO_ANTT
set -euo pipefail

antt=$(realpath "${1:?usage: antt-smoke.sh PATH_TO_ANTT}")
here=$(cd "$(dirname "$0")" && pwd)
ANTT_CACHE_DIR=$(mktemp -d)
export ANTT_CACHE_DIR

echo "accept: the checker must exit 0"
(cd "$here/smoke/accept" && "$antt" check src)

echo "reject: the checker must exit 1"
status=0
(cd "$here/smoke/reject" && "$antt" check src) || status=$?
if [ "$status" != 1 ]; then
  echo "error: the false statement got exit status $status, and 1 (refused) was expected" >&2
  exit 1
fi
echo "smoke: ok"
