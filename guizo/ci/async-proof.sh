#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Proves guizo/stack/runtime/ready, the queue of the executor, with the compiler that Guizo publishes.
#
#   same      the executor uses src/ready.rs, which has to be the proved text without its contracts
#   prove     the program is proved, and prints expected.txt
#   mistakes  each change of mistakes/ is laid on a copy, and the copy has to be refused, for the reason
#             that the file says
#
# Usage: async-proof.sh OUTPUT_FOLDER
#   The folder has to be new or empty.
#   GUIZO_HOME  the folder of the installed compiler (~/.guizo)
set -euo pipefail

mkdir -p "${1:?usage: async-proof.sh OUTPUT_FOLDER}"
out=$(cd "$1" && pwd)
[ -z "$(ls -A "$out")" ] || { echo "error: $out has files, and the output folder has to be new or empty" >&2; exit 2; }
root=$(cd "$(dirname "$0")/../.." && pwd)
guizo=${GUIZO_HOME:-$HOME/.guizo}/bin/guizo
runtime=$root/guizo/stack/runtime
work=$(mktemp -d)
trap 'rm -rf "${work:?}"' EXIT
failures=0

fail() {
  echo "error: $1" >&2
  failures=$((failures + 1))
}

# prove NAME FOLDER: proves the program in FOLDER, and keeps what it says in NAME.log.
prove() {
  local status=0 began
  began=$(date +%s)
  "$guizo" prove -o "$work/$1.program" "$2" > "$out/$1.log" 2>&1 || status=$?
  printf '%s\t%s\t%s\n' "$1" "$status" "$(($(date +%s) - began))" | tee -a "$out/proofs.tsv"
  return "$status"
}

python3 "$runtime/take.py" ready || fail "the executor does not use the text that is proved"

if prove ready "$runtime/ready"; then
  "$work/ready.program" > "$out/ready.out" || fail "the program ended with $?"
  cmp "$out/ready.out" "$runtime/ready/expected.txt" || fail "the program did not print expected.txt"
  cat "$out/ready.out"
else
  fail "it is not proved"
  head -n 200 "$out/ready.log"
fi

for mistake in "$runtime"/ready/mistakes/*.diff; do
  [ -f "$mistake" ] || continue
  name=$(basename "$mistake" .diff)
  mkdir "$work/$name"
  cp -r "$runtime/ready" "$work/$name/ready"
  patch --fuzz=0 --no-backup-if-mismatch -s -p1 -d "$work/$name/ready" < "$mistake"
  wanted=$(sed -n 's/^Refused with: //p' "$mistake")
  status=0
  prove "$name" "$work/$name/ready" || status=$?
  if [ "$status" != 1 ]; then
    fail "$name has to be refused with the exit status 1, and it ended with $status"
  elif [ -z "$wanted" ] || ! grep -qF -- "$wanted" "$out/$name.log"; then
    fail "$name was refused, and not with: $wanted"
    grep -m 3 '^error' "$out/$name.log" || true
  fi
done

{
  echo "### The queue of the executor"
  echo
  echo "| What | Exit status of \`guizo prove\` | Seconds |"
  echo "|---|---|---|"
  awk -F '\t' '{ printf "| %s | %s | %s |\n", $1, $2, $3 }' "$out/proofs.tsv"
} > "$out/summary.md"
cat "$out/summary.md"
[ "$failures" = 0 ]
