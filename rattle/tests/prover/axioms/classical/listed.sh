#!/bin/bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# The list of a program's axioms says which executable it is about. refusals.sh, one folder up, checks the hash too.
set -euo pipefail

program=$1 list=$1.verdict.axioms
IFS= read -r first < "$list"
want="executable: $(stat -L -c %s "$program") bytes, hash "
if [[ $first != "$want"* ]]; then
  echo "the list of axioms does not name its executable, and starts with: $first"
  exit 1
fi
