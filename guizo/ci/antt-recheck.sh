#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0
#
# Checks AnTT's standard library into an empty cache with `antt`, then has `antt-core` check every item
# of that cache again with the proved kernel, as antt/README.md and antt/docs/core-checker.md recommend.
# Then a negative control: the same recheck over a copy of the cache without the files that name the
# theorem it is asked to show must not pass.
#
# The two first steps come from the workflow slow-kernel.yml of Open Rattle, a modified version of Rattle
# maintained by the Open Rattle contributors (https://github.com/openrattleorg/rattle), at commit
# f7c66e8029974d9a5f1cba52d4cc9acd2c7f9002, under Apache-2.0. The Guizo project made them a script,
# and added the control, the timings and the record.
#
# Usage: guizo/ci/antt-recheck.sh BIN OUT
#   BIN holds antt and antt-core, as guizo/ci/antt-build.sh leaves them. OUT receives the logs and
#   summary.md. The script fails unless the proved kernel passes the library and refuses the control.
set -euo pipefail

[ $# -eq 2 ] || { echo "usage: $0 BIN OUT" >&2; exit 2; }
bin=$(cd "$1" && pwd)
mkdir -p "$2"
out=$(cd "$2" && pwd)
root=$(git rev-parse --show-toplevel)
shown=std.Nat.add_comm
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cache="$work/cache"
broken="$work/broken"
mkdir "$cache"
threads=$(nproc)

cd "$root/antt"

started=$(date +%s)
status=0
ANTT_CACHE_DIR="$cache" "$bin/antt" check lib > "$out/check.log" 2>&1 || status=$?
check_seconds=$(($(date +%s) - started))
if [ "$status" -ne 0 ]; then
  echo "error: antt check lib ended with status $status" >&2
  tail -n 20 "$out/check.log" >&2
  exit 1
fi
files=$(find "$cache" -type f | wc -l)
bytes=$(du -sb "$cache" | cut -f1)

started=$(date +%s)
status=0
"$bin/antt-core" -j "$threads" --show "$shown" "$cache" > "$out/recheck.log" 2>&1 || status=$?
recheck_seconds=$(($(date +%s) - started))
last=$(tail -n 1 "$out/recheck.log")
if [ "$status" -ne 0 ] || [ "$last" != passed ]; then
  echo "error: the proved kernel did not pass the library: status $status, last line: $last" >&2
  tail -n 20 "$out/recheck.log" >&2
  exit 1
fi

# The control. Every file of the cache that holds the name's last part goes, and the recheck asked to
# show the name must then fail: a recheck that passes this would pass over a cache that lacks the theorem.
cp -a "$cache" "$broken"
grep -rl --binary-files=text -F "${shown##*.}" "$broken" | sort > "$work/removed" || true
removed=$(wc -l < "$work/removed")
if [ "$removed" -eq 0 ]; then
  echo "error: no file of the cache holds ${shown##*.}, so the control could not be set up" >&2
  exit 1
fi
xargs -d '\n' rm -f < "$work/removed"
sed "s|^$broken/||" "$work/removed" > "$out/control-removed.txt"
control=0
"$bin/antt-core" -j "$threads" --show "$shown" "$broken" > "$out/control.log" 2>&1 || control=$?
control_last=$(tail -n 1 "$out/control.log")
if [ "$control" -eq 0 ] || [ "$control_last" = passed ]; then
  echo "error: the recheck passed a cache without the files of $shown: status $control" >&2
  exit 1
fi

cat > "$out/summary.md" << END
### AnTT's library checked again by the proved kernel

| Fact | Value |
|---|---|
| Commit | \`$(git -C "$root" rev-parse HEAD)\` |
| Tree of \`antt\` | \`$(git -C "$root" rev-parse HEAD:antt)\` |
| \`antt check lib\` into an empty cache | status 0, $check_seconds s |
| Files in the cache | $files, $bytes bytes |
| \`antt-core -j $threads --show $shown\` | status 0, last line \`passed\`, $recheck_seconds s |
| Control: the same without the $removed file(s) that hold \`${shown##*.}\` | status $control, last line \`$control_last\` |
END
cat "$out/summary.md"
