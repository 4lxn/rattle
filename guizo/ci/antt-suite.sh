#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Runs every test that the sources of AnTT hold, on a copy that is taken out of a commit, and keeps
# what cargo printed.
#
# It ends with 0 only when cargo ends with 0, no test failed, and at least as many passed as RECORD
# says of the same sources, which is the last record of them where none is given. So a test that is
# gone is noticed too, and not only one that fails. A test
# that upstream marks as ignored does not run: those are slow, and the record lists them.
#
# The tests run programs that nobody proved, so this belongs on a machine that is thrown away.
#
# Usage: antt-suite.sh fork|base OUTPUT_FOLDER [RECORD]
#   fork   the sources of the commit that is checked out
#   base   the sources of the base of the fork
set -euo pipefail

usage="usage: antt-suite.sh fork|base OUTPUT_FOLDER [RECORD]"
root=$(cd "$(dirname "$0")/../.." && pwd)
name=${1:?$usage}
case $name in
  fork) commit=HEAD ;;
  base) commit=rattle-base-3237c149 ;;
  *) echo "$usage" >&2; exit 2 ;;
esac
mkdir -p "${2:?$usage}"
out=$(cd "$2" && pwd)
record=${3:-$root/$(python3 "$root/guizo/tools/run.py" newest antt-suite --has "suites.$name")}
least=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["suites"][sys.argv[2]]["passed"])' \
  "$record" "$name")
rm -f "$out/facts.tsv" "$out/build.log" "$out/tests.log"

fact() { printf '%s\t%s\n' "$1" "$2" | tee -a "$out/facts.tsv"; }

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git -C "$root" archive "$commit" antt | tar -x -C "$work"
cd "$work/antt"
channel=$(sed -n 's/^channel = "\(.*\)"$/\1/p' rust-toolchain.toml)
rustup toolchain install "$channel" --profile minimal >&2

fact suite "$name"
fact commit "$(git -C "$root" rev-parse "$commit^{commit}")"
fact antt_tree "$(git -C "$root" rev-parse "$commit:antt")"
fact toolchain "$(rustc --version)"

SECONDS=0
status=0
cargo test --locked --no-run --workspace > "$out/build.log" 2>&1 || status=$?
fact build_seconds "$SECONDS"
if [ "$status" != 0 ]; then
  tail -40 "$out/build.log"
  echo "error: the tests did not build" >&2
  exit 1
fi

SECONDS=0
timeout --kill-after=30 "${ANTT_SUITE_LIMIT:-300m}" \
  cargo test --locked --no-fail-fast --workspace > "$out/tests.log" 2>&1 || status=$?
fact tests_seconds "$SECONDS"
fact tests_status "$status"
# One line for each program of tests, such as: test result: ok. 9 passed; 0 failed; 1 ignored; ...
awk '/^test result: / { programs++; passed += $4; failed += $6; ignored += $8 }
     END { printf "programs\t%d\npassed\t%d\nfailed\t%d\nignored\t%d\n", programs, passed, failed, ignored }' \
  "$out/tests.log" | tee -a "$out/facts.tsv"

if [ "$status" != 0 ]; then
  grep -E '^test .* \.\.\. FAILED$|^error: test failed|has overflowed its stack|signal: ' "$out/tests.log" || true
  echo "error: cargo ended with $status" >&2
  exit 1
fi
if grep -q '^failed'$'\t''[1-9]' "$out/facts.tsv"; then
  echo "error: a test failed, and cargo ended with 0" >&2
  exit 1
fi
passed=$(sed -n 's/^passed\t//p' "$out/facts.tsv")
if [ "$passed" -lt "$least" ]; then
  echo "error: $passed tests passed, and the record has $least" >&2
  exit 1
fi
echo "every test passed: $passed, and the record has $least"
