#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Proves the example guizo/examples/installments with a compiler that an earlier run of this fork
# built, runs it, and requires that the same program with one mistake is refused. small-program.sh
# does this for a program of upstream, and says what the compiler is and where the verdict comes from.
#
# It takes these steps, and goes on after one that goes wrong, so that one run shows all:
#   run       proves the program and splits 100.00 in three, which must give 33.34, 33.33 and 33.33.
#   accepted  proves the program with harmless.diff, which keeps its meaning. It must be accepted,
#             or the refusal below could come from the place of the copy and not from the mistake.
#   refused   asks for a proof of the program with mistake.diff, which takes the price to divide
#             exactly. The build must fail, and the first error must name the promise that breaks.
#   unproved  builds the program with the mistake without asking for a proof, and runs it. It must
#             split 100.00 in four as the proved program does, and lose a cent of 100.00 in three.
#
# Usage: installments.sh PATH_TO_COMPILER OUTPUT_FOLDER [EXAMPLES_FOLDER [RECORD]]
set -euo pipefail

usage="usage: installments.sh PATH_TO_COMPILER OUTPUT_FOLDER [EXAMPLES_FOLDER [RECORD]]"
here=$(cd "$(dirname "$0")" && pwd)
compiler=$(realpath "${1:?$usage}")
mkdir -p "${2:?$usage}"
out=$(realpath "$2")
examples=$(realpath "${3:-$here/../examples}")
rattle=$(realpath "$examples/../../rattle")
record=$(realpath "${4:-$here/../measurements/compiler-correction-run-51764204472.json}")
work=$(mktemp -d)
failures=0

# What the first error of the program with the mistake must say: that nothing_is_lost, the promise
# that the installments add up to the price, was not proved.
reason='goal returns-clause-nothing_is_lost,'

# The changed copies stand beside the program for as long as the script runs.
clean() {
  rm -rf "${examples:?}/installments_accepted" "${examples:?}/installments_refused" \
    "${examples:?}/installments_unproved" "$work"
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

# step NAME COMMAND...: runs the command in the folder of the examples, and ends with its exit
# status. What it printed goes to NAME.out and NAME.log, and its seconds and exit status to steps.tsv.
step() {
  local step=$1 status=0 began
  shift
  echo "== $step: $*"
  began=$(date +%s)
  (cd "$examples" && "$@") > "$out/$step.out" 2> "$out/$step.log" || status=$?
  printf '%s\t%s\t%s\n' "$step" "$(($(date +%s) - began))" "$status" >> "$out/steps.tsv"
  tail -n 60 "$out/$step.log"
  echo "== $step: exit status $status"
  return "$status"
}

# copy STEP CHANGE: lays a copy of the program beside it for the step, with the change applied.
copy() {
  rm -rf "$examples/installments_$1"
  cp -r "$examples/installments" "$examples/installments_$1"
  patch --fuzz=0 --no-backup-if-mismatch -p1 -d "$examples/installments_$1" < "$examples/installments/$2"
}

# prints PROGRAM ARGUMENTS WANTED STATUS: the program must print the wanted amounts, one on each
# line, and end with the exit status. outputs.tsv gets a line with what it did.
prints() {
  local arguments said status=0
  read -ra arguments <<< "$2"
  said=$("$work/$1" "${arguments[@]}" 2> /dev/null) || status=$?
  said=${said//$'\n'/ }
  printf '%s\t%s\t%s\t%s\n' "$1" "$2" "$said" "$status" >> "$out/outputs.tsv"
  [ "$said, $status" = "$3, $4" ] ||
    fail "the $1 program must answer '$2' with '$3' and the exit status $4, and it gave '$said' and $status"
}

# first_error LOG: prints the first error of the compiler in what Bazel printed.
first_error() {
  awk '/^error/ { count++ } count && /^(ERROR|INFO|WARNING|Target|Use )/ { exit } count == 1' "$1"
}

steps() {
  local status=0
  if step run bazel run //installments -- 10000 3; then
    printf '%s\n' 33.34 33.33 33.33 | cmp -s - "$out/run.out" || fail "the program did not split 100.00 in three"
    install -m 755 "$examples/bazel-bin/installments/installments" "$work/proved"
    prints proved '10000 3' '33.34 33.33 33.33' 0
    prints proved '10000 4' '25.00 25.00 25.00 25.00' 0
    prints proved '1 2' '0.01 0.00' 0
    prints proved '10000 0' '' 2
    prints proved '10000' '' 2
  else
    fail "the program was not proved, or did not run"
  fi

  copy accepted harmless.diff
  step accepted bazel build //installments_accepted:installments ||
    fail "the program was refused with a change that keeps its meaning"

  copy refused mistake.diff
  step refused bazel build //installments_refused:installments || status=$?
  first_error "$out/refused.log" > "$out/first-error.txt"
  if [ "$status" -ne 1 ]; then
    fail "a refusal ends the build with the exit status 1, and the build of the program with the mistake ended with $status"
  elif ! grep -qF "$reason" "$out/first-error.txt"; then
    fail "the program with the mistake was refused, and the first error does not say: $reason"
  fi

  copy unproved mistake.diff
  sed -i 's/^    deps = /    proved = False,\n&/' "$examples/installments_unproved/BUILD.bazel"
  if step unproved bazel build //installments_unproved:installments; then
    install -m 755 "$examples/bazel-bin/installments_unproved/installments" "$work/unproved"
    prints unproved '10000 4' '25.00 25.00 25.00 25.00' 0
    prints unproved '10000 3' '33.33 33.33 33.33' 0
  else
    fail "the program with the mistake was not built without a proof"
  fi
}

# fenced LANGUAGE: puts what it reads in a block of code.
fenced() {
  printf '```%s\n' "$1"
  cat
  printf '```\n\n'
}

# The first error without the lines that list what the compiler knew, which are most of it.
short_error() {
  awk '/^    (given|if) / { skip = 1 } /^    goal / { skip = 0 } !skip' "$out/first-error.txt" | head -n 40
}

# The page of the run, for someone who reads nothing else. It claims only what every check bore out.
summary() {
  echo "### A program that splits a price into installments, with its proof and with one mistake"
  echo
  if [ "$failures" -gt 0 ]; then
    echo "This run did not show what it had to:"
    echo
    sed 's/^/- /' "$out/failures.txt"
    echo
  else
    echo "**The program was proved, and it runs.** The proof says that the installments add up to the price. It was asked to split 100.00 in three, and printed:"
    echo
    fenced text < "$out/run.out"
    echo "**The same program with one mistake was refused.** This change takes the price to divide exactly, and forgets the cents that are left:"
    echo
    sed '1,/^$/d' "$examples/installments/mistake.diff" | fenced diff
    echo "The compiler could not prove \`nothing_is_lost\`, the promise that the installments add up to the price. Its first error, without the list of what it knew:"
    echo
    short_error | fenced text
    echo "**A test can miss the mistake.** The program with the mistake, built without a proof, splits 100.00 in four as the proved program does. In three it gives 33.33 three times, which is 99.99."
    echo
  fi
  if [ -f "$out/outputs.tsv" ]; then
    echo "| Program | Cents and count | It printed | Exit status |"
    echo "|---|---|---|---|"
    awk -F '\t' '{ printf "| %s | `%s` | %s | %s |\n", $1, $2, $3, $4 }' "$out/outputs.tsv"
    echo
  fi
  echo "| Step | What it does | Seconds | Exit status |"
  echo "|---|---|---|---|"
  awk -F '\t' '
    BEGIN {
      does["run"] = "proves the standard library and the program, and runs it"
      does["accepted"] = "proves the program with a change that keeps its meaning"
      does["refused"] = "asks for a proof of the program with the mistake, and must end with 1"
      does["unproved"] = "builds the program with the mistake, without a proof"
    }
    { printf "| %s | %s | %s | %s |\n", $1, does[$1], $2, $3 }' "$out/steps.tsv"
  echo
  echo "The verdicts are those of a compiler that an earlier run of this fork built. Its sha256 is \`$sum\`, as in the record of that compiler, \`guizo/measurements/$(basename "$record")\`."
}

rm -f "$out"/*.tsv "$out"/*.txt "$out"/*.md "$out"/*.out "$out"/*.log
wanted=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["compiler"]["sha256"])' "$record")
sum=$(sha256sum "$compiler" | cut -d' ' -f1)
if [ "$sum" != "$wanted" ]; then
  echo "error: the compiler has the sha256 $sum, and the record of the compiler says $wanted" >&2
  exit 1
fi
install -D -m 755 "$compiler" "$rattle/build/rattle"
fact commit "$(git -C "$examples" rev-parse HEAD 2> /dev/null || echo -)"
fact examples_tree "$(git -C "$examples" rev-parse HEAD:./ 2> /dev/null || echo -)"
fact rattle_tree "$(git -C "$rattle" rev-parse HEAD:./ 2> /dev/null || echo -)"
fact compiler_sha256 "$sum"
fact bazel "$(cd "$examples" && bazel --version)"

steps
summary > "$out/summary.md"
if [ "$failures" -gt 0 ]; then
  echo "error: this run did not show what it had to, in $failures places" >&2
  exit 1
fi
echo "installments: ok"
