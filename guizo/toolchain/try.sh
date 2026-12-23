#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Asks of an installed toolchain what its README says that it does: it builds a program, proves one, and
# refuses the same program with a mistake. Each command runs with nothing of the caller in its
# environment but a folder for its files and the path of the system's own programs.
#
# package.sh runs this on what it packs, and the workflow `toolchain` on what guizo/toolchain/install.sh
# installed on another machine.
#
# Usage: try.sh TOOLCHAIN OUTPUT_FOLDER
set -euo pipefail

usage="usage: try.sh TOOLCHAIN OUTPUT_FOLDER"
home=$(realpath "${1:?$usage}")
mkdir -p "${2:?$usage}"
out=$(realpath "$2")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
failures=0
rm -f "$out/tried.tsv" "$out/failures.txt"
sed -n 's/^PRETTY_NAME="\{0,1\}\([^"]*\)"\{0,1\}$/\1/p' /etc/os-release > "$out/system.txt" 2> /dev/null || uname -sr > "$out/system.txt"

# What the first error of the program with the mistake must say: that nothing_is_lost, the promise that
# the installments add up to the price, was not proved.
reason='goal returns-clause-nothing_is_lost,'

fail() {
  echo "error: $1" >&2
  echo "$1" >> "$out/failures.txt"
  failures=$((failures + 1))
}

# guizo NAME WORD...: runs the command, and ends with its exit status. What it printed goes to NAME.out
# and NAME.log, and tried.tsv gets a line with its name, its seconds and its exit status.
guizo() {
  local name=$1 status=0 began
  shift
  echo "== $name: guizo $*"
  began=$(date +%s)
  env -i HOME="$work/home" PATH=/usr/bin:/bin "$home/bin/guizo" "$@" > "$out/$name.out" 2> "$out/$name.log" || status=$?
  printf '%s\t%s\t%s\n' "$name" "$(($(date +%s) - began))" "$status" >> "$out/tried.tsv"
  tail -n 25 "$out/$name.log"
  echo "== $name: exit status $status"
  return "$status"
}

# answers NAME WANTED STATUS WORD...: the command must print the wanted lines and end with the status.
answers() {
  local name=$1 wanted=$2 ends=$3 status=0 said
  shift 3
  guizo "$name" "$@" || status=$?
  said=$(cat "$out/$name.out")
  [ "$status $said" = "$ends $wanted" ] ||
    fail "guizo $* must print '$wanted' and end with $ends, and it printed '$said' and ended with $status"
}

# with_change NAME DIFF: lays a copy of the example with a change, under that name.
with_change() {
  cp -r "$home/examples/installments" "$work/$1"
  chmod -R u+w "$work/$1"
  patch --fuzz=0 --no-backup-if-mismatch -s -p1 -d "$work/$1" < "$home/examples/installments/$2"
}

mkdir "$work/home"
three=$'33.34\n33.33\n33.33'

answers version "$(cat "$home/BUILD-INFO")" 0 version
answers run hello 0 run "$home/examples/hello.rt"
grep -q 'none of its proofs was checked' "$out/run.log" || fail "a build without proofs must say that it is one"
answers run-release hello 0 run --release "$home/examples/hello.rt"
answers run-proved hello 0 run --proved "$home/examples/hello.rt"
answers run-status "" 2 run "$home/examples/installments" 10000 0
answers run-proved-crate "$three" 0 run --proved --release "$home/examples/installments" 10000 3

# The program is written only after its proofs.
if guizo prove prove -o "$work/split" "$home/examples/installments"; then
  [ "$("$work/split" 10000 3)" = "$three" ] || fail "the proved program did not split 100.00 in three"
  [ "$("$work/split" 1 2)" = $'0.01\n0.00' ] || fail "the proved program did not split a cent in two"
else
  fail "the example was not proved"
fi

# A change that keeps the meaning is taken. Without this, the refusal below could come from the copy.
with_change harmless harmless.diff
guizo harmless prove --name installments "$work/harmless" ||
  fail "the example was refused with a change that keeps its meaning"

with_change mistake mistake.diff
if guizo mistake prove --name installments -o "$work/lossy" "$work/mistake"; then
  fail "the example was proved with a mistake in it"
elif [ -e "$work/lossy" ]; then
  fail "the example with a mistake was refused, and its program was written"
elif ! awk '/^error/ { count++ } count == 1' "$out/mistake.log" | grep -qF "$reason"; then
  fail "the example with a mistake was refused, and the first error does not say: $reason"
fi
# Nobody checks it here, so the mistake shows only when it runs: a cent is lost.
answers mistake-unproved $'33.33\n33.33\n33.33' 0 run --name installments "$work/mistake" 10000 3

if [ "$failures" -gt 0 ]; then
  echo "$failures thing(s) went wrong:"
  cat "$out/failures.txt"
  exit 1
fi
echo "The toolchain in $home does what it says."
