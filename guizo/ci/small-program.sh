#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Proves one small program with a compiler that an earlier run of this fork built, runs it, and
# requires that the same program with one mistake is refused. The program is
# rattle/tests/programs/cat, which copies its input to its output. The program, its contract, its
# proof and the mistake are upstream's: rattle/tests/programs/variants.sh has the mistake.
#
# Nothing here builds the compiler. The script takes it as a file, and uses it only when its sha256
# is the one in RECORD, which is this fork's record of that compiler. The verdict comes from the
# checker inside it, and not from the sources of antt/ at this commit.
#
# `program` takes these steps, and goes on after one that goes wrong, so that one run shows all:
#   run       proves the program and runs it on the text `hello`, which it must print.
#   copy      has the program copy a large file, byte for byte.
#   accepted  proves the program with a change that keeps its meaning. It must be accepted, or the
#             refusal below could come from the place of the copy and not from the mistake.
#   refused   asks for a proof of the program with the mistake, which is that it ignores how much
#             of its data a write took. The build must fail, and the first error must be the one
#             that upstream's own test asks for.
#   unproved  builds the program with the mistake without asking for a proof, and runs it. It must
#             copy a small file well. Where the system takes only a part of a write, it must lose
#             the rest and report success, and the proved program must report a failure.
# `variants` runs upstream's own test of such changes for this program and its sibling cat/vectored
# alone, and requires that it tried every change that the file of the test has for them.
#
# Usage: small-program.sh program|variants PATH_TO_COMPILER OUTPUT_FOLDER [RATTLE_FOLDER [RECORD]]
set -euo pipefail

usage="usage: small-program.sh program|variants PATH_TO_COMPILER OUTPUT_FOLDER [RATTLE_FOLDER [RECORD]]"
here=$(cd "$(dirname "$0")" && pwd)
name=${1:?$usage}
case $name in program | variants) ;; *) echo "$usage" >&2 && exit 2 ;; esac
compiler=$(realpath "${2:?$usage}")
mkdir -p "${3:?$usage}"
out=$(realpath "$3")
rattle=$(realpath "${4:-$here/../../rattle}")
record=$(realpath "${5:-$here/../measurements/compiler-correction-run-51764204472.json}")
programs=$rattle/tests/programs
work=$(mktemp -d)
failures=0

# The mistake, and what upstream's test requires of the first error that it gives.
right='split_at(written)'
wrong='split_at(bytes.len())'
reason='do not join `drop count'

# The changed copies stand beside the program for as long as the script runs.
clean() {
  rm -rf "${programs:?}/guizo_cat_accepted" "${programs:?}/guizo_cat_refused" "${programs:?}/guizo_cat_unproved" "$work"
}
trap clean EXIT

# fact NAME VALUE
fact() { printf '%s\t%s\n' "$1" "$2" >> "$out/facts.tsv"; }

# fail TEXT
fail() {
  echo "error: $1" >&2
  echo "$1" >> "$out/failures.txt"
  failures=$((failures + 1))
}

# watch_memory FILE keeps in FILE the least memory available and the most swap in use since it was
# started, in kB. It runs beside a step and is stopped when the step ends.
watch_memory() {
  local low="" high=0 available used
  while :; do
    read -r available used < <(awk '/^MemAvailable:/ { a = $2 } /^SwapTotal:/ { t = $2 } /^SwapFree:/ { f = $2 }
      END { print a + 0, t - f }' /proc/meminfo)
    if [ -z "$low" ] || [ "$available" -lt "$low" ]; then low=$available; fi
    if [ "$used" -gt "$high" ]; then high=$used; fi
    printf '%s\t%s\n' "$low" "$high" > "$1.new"
    mv "$1.new" "$1"
    sleep 5
  done
}

# step NAME COMMAND...: runs the command in the Rattle folder, and ends with its exit status. What it
# printed goes to NAME.out and NAME.log. steps.tsv gets a line with the seconds that it took, its
# exit status, and the two numbers of watch_memory.
step() {
  local step=$1 status=0 low=- high=- began watcher
  shift
  echo "== $step: $*"
  rm -f "$work/memory"
  watch_memory "$work/memory" > /dev/null 2>&1 &
  watcher=$!
  began=$(date +%s)
  (cd "$rattle" && "$@") > "$out/$step.out" 2> "$out/$step.log" || status=$?
  kill "$watcher"
  wait "$watcher" 2> /dev/null || true
  if [ -f "$work/memory" ]; then read -r low high < "$work/memory"; fi
  printf '%s\t%s\t%s\t%s\t%s\n' "$step" "$(($(date +%s) - began))" "$status" "$low" "$high" >> "$out/steps.tsv"
  tail -n 60 "$out/$step.log"
  echo "== $step: exit status $status"
  return "$status"
}

# change COPY FROM TO: lays a copy of the program beside it, in which TO stands in the place of FROM.
# The text FROM must stand exactly once in the program.
change() {
  local copy=$programs/$1 text rest
  rm -rf "$copy"
  mkdir "$copy"
  cp -r "$programs/cat/BUILD.bazel" "$programs/cat/src" "$programs/cat/specs" "$programs/cat/proofs" "$copy/"
  text=$(< "$copy/src/main.rt")
  rest=${text#*"$2"}
  if [ "$rest" = "$text" ] || [[ $rest == *"$2"* ]]; then
    echo "error: the program must have this text exactly once: $2" >&2
    exit 1
  fi
  printf '%s\n' "${text/"$2"/"$3"}" > "$copy/src/main.rt"
  diff -U 2 --label cat/src/main.rt --label cat/src/main.rt "$programs/cat/src/main.rt" "$copy/src/main.rt" > "$out/$1.diff" || true
}

# cut_short PROGRAM: has the program copy a file of 3,000 bytes to one that may hold 1,024. So the
# system takes 1,024 bytes of the first write, and refuses the next one. Prints the exit status and
# the size of the copy.
cut_short() {
  local status=0
  (trap '' XFSZ && ulimit -f 1 && "$1" < "$work/small" > "$work/cut") 2> /dev/null || status=$?
  echo "$status $(stat -c %s "$work/cut")"
}

# first_error LOG: prints the first error of the compiler in what Bazel printed.
first_error() {
  awk '/^error/ { count++ } count && /^(ERROR|INFO|WARNING|Target|Use )/ { exit } count == 1' "$1"
}

program() {
  local status=0 told
  echo hello > "$work/hello"
  if step run bazel run --profile="$out/run.profile.gz" //tests/programs/cat < "$work/hello"; then
    cmp -s "$work/hello" "$out/run.out" || fail "the program did not print the text that it was given"
    install -m 755 "$rattle/bazel-bin/tests/programs/cat/cat" "$work/proved"
    if ! step copy bash -c '"$0" < "$1" > "$2"' "$work/proved" "$compiler" "$work/copy" ||
      ! cmp -s "$compiler" "$work/copy"; then
      fail "the program did not copy a large file byte for byte"
    fi
  else
    fail "the program was not proved, or did not run"
  fi

  change guizo_cat_accepted 'bytes = bytes.split_at' 'let _all = bytes.len(); bytes = bytes.split_at'
  step accepted bazel build --profile="$out/accepted.profile.gz" //tests/programs/guizo_cat_accepted:cat ||
    fail "the program was refused with a change that keeps its meaning"

  change guizo_cat_refused "$right" "$wrong"
  step refused bazel build --profile="$out/refused.profile.gz" //tests/programs/guizo_cat_refused:cat || status=$?
  first_error "$out/refused.log" > "$out/first-error.txt"
  if [ "$status" -ne 1 ]; then
    fail "a refusal ends the build with the exit status 1, and the build of the program with the mistake ended with $status"
  elif ! grep -qF "$reason" "$out/first-error.txt"; then
    fail "the program with the mistake was refused, and the first error does not say: $reason"
  fi

  change guizo_cat_unproved "$right" "$wrong"
  printf '%s\n' 'load("//bazel:rules.bzl", "rattle_binary")' '' \
    'rattle_binary(name = "cat", proved = False, deps = ["//library/std"])' > "$programs/guizo_cat_unproved/BUILD.bazel"
  if ! step unproved bazel build --profile="$out/unproved.profile.gz" //tests/programs/guizo_cat_unproved:cat; then
    fail "the program with the mistake was not built without a proof"
    return
  fi
  install -m 755 "$rattle/bazel-bin/tests/programs/guizo_cat_unproved/cat" "$work/unproved"
  head -c 3000 "$compiler" > "$work/small"
  if ! "$work/unproved" < "$work/small" > "$work/copy" || ! cmp -s "$work/small" "$work/copy"; then
    fail "the program with the mistake did not copy a small file, so a plain test of it would have found the mistake"
  fi
  told=$(cut_short "$work/unproved")
  fact unproved_after_a_short_write "$told"
  [ "$told" = "0 1024" ] ||
    fail "after a short write the program with the mistake must end with status 0 and 1024 bytes, and it gave: $told"
  if [ -x "$work/proved" ]; then
    told=$(cut_short "$work/proved")
    fact proved_after_a_short_write "$told"
    [ "$told" = "1 1024" ] ||
      fail "after a short write that nothing can follow, the proved program must end with status 1 and 1024 bytes, and it gave: $told"
  fi
}

variants() {
  local log=$rattle/bazel-testlogs/tests/programs/variants_test/test.log wanted tried
  wanted=$(awk '/^check_cat\(\)/, /^}/' "$programs/variants.sh" | grep -cE '^ *(proves|fails) ' || true)
  [ "$wanted" -gt 0 ] || fail "the test of upstream has no change for the program"
  step variants bazel test --profile="$out/variants.profile.gz" --test_env=VARIANTS=cat //tests/programs:variants_test ||
    fail "the test of upstream did not pass"
  if [ -f "$log" ]; then cp "$log" "$out/variants-test.log"; else : > "$out/variants-test.log"; fi
  tried=$(grep -cE '^cat(/[a-z]+)? (proves|fails): ' "$out/variants-test.log" || true)
  fact changes_tried "$tried of $wanted"
  [ "$tried" -eq "$wanted" ] || fail "the test tried $tried changes, and its file has $wanted for the program"
}

# fenced LANGUAGE FILE
fenced() {
  printf '```%s\n' "$1"
  head -n 60 "$2"
  printf '```\n\n'
}

# The page of the run, for someone who reads nothing else. It claims only what every check bore out.
summary() {
  echo "### A small program, with its proof and with one mistake: $name"
  echo
  if [ "$failures" -gt 0 ]; then
    echo "This run did not show what it had to:"
    echo
    sed 's/^/- /' "$out/failures.txt"
    echo
  elif [ "$name" = program ]; then
    echo "**The program was proved, and it runs.** It copies its input to its output. It was given the text \`hello\`, and printed:"
    echo
    fenced text "$out/run.out"
    echo "**The same program with one mistake was refused.** The system may take only a part of a write. With this change the program takes every write for whole:"
    echo
    fenced diff "$out/guizo_cat_refused.diff"
    echo "The first error of the compiler:"
    echo
    fenced text "$out/first-error.txt"
    echo "**A plain test does not see the mistake.** The program with the mistake, built without a proof, copies a small file well. When the system took 1,024 bytes of 3,000, it lost the rest and reported success. The proved program reported a failure."
    echo
  else
    echo "Upstream's own test tried $(awk -F '\t' '$1 == "changes_tried" { print $2 }' "$out/facts.tsv") changes to the program and to its sibling \`cat/vectored\`. Each was accepted or refused as the test says."
    echo
    fenced text "$out/variants-test.log"
  fi
  echo "| Step | What it does | Seconds | Exit status | Least memory available | Most swap in use |"
  echo "|---|---|---|---|---|---|"
  awk -F '\t' '
    BEGIN {
      does["run"] = "proves the program and runs it"
      does["copy"] = "has the program copy the compiler, which is a large file"
      does["accepted"] = "proves the program with a change that keeps its meaning"
      does["refused"] = "asks for a proof of the program with the mistake, and must end with 1"
      does["unproved"] = "builds the program with the mistake, without a proof"
      does["variants"] = "runs the test of upstream for this program and its sibling"
    }
    function gib(kb) { return kb == "-" ? "-" : sprintf("%.1f GiB", kb / 1048576) }
    { printf "| %s | %s | %s | %s | %s | %s |\n", $1, does[$1], $2, $3, gib($4), gib($5) }' "$out/steps.tsv"
  echo
  echo "The verdicts are those of a compiler that an earlier run of this fork built. Its sha256 is \`$sum\`, as in the record of that compiler, \`guizo/measurements/$(basename "$record")\`."
}

rm -f "$out"/*.tsv "$out"/*.txt "$out"/*.md "$out"/*.out "$out"/*.log "$out"/*.diff
wanted=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["compiler"]["sha256"])' "$record")
sum=$(sha256sum "$compiler" | cut -d' ' -f1)
if [ "$sum" != "$wanted" ]; then
  echo "error: the compiler has the sha256 $sum, and the record of the compiler says $wanted" >&2
  exit 1
fi
install -D -m 755 "$compiler" "$rattle/build/rattle"
fact case "$name"
fact commit "$(git -C "$rattle" rev-parse HEAD 2> /dev/null || echo -)"
fact rattle_tree "$(git -C "$rattle" rev-parse HEAD:./ 2> /dev/null || echo -)"
fact compiler_sha256 "$sum"
fact bazel "$(cd "$rattle" && bazel --version)"

"$name"
summary > "$out/summary.md"
if [ "$failures" -gt 0 ]; then
  echo "error: this run did not show what it had to, in $failures places" >&2
  exit 1
fi
echo "small-program: ok"
