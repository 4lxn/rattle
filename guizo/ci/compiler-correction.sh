#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Runs the test of a correction of the compiler without the correction and with it, each time with a
# compiler built from the sources under test. guizo/docs/DECISIONS/0006-upstream-corrections.md asks
# for that before the fork takes a correction: without it the test has to fail because of the defect,
# and with it the test has to pass.
#
# One build of the compiler from nothing took more than four hours on a free machine, and another
# ran out of its time. So stage 1 is built here by a compiler that an earlier run of this fork built
# from nothing, as in upstream's `./bootstrap.sh COMPILER`. That compiler is then trusted, and it is
# used only when its sha256 is the one in RECORD, which is this fork's record of it. The tests are
# run by the compiler that comes out of stage 5.
#
# Each half lays its sources in the working tree, builds the compiler from them, and asks it:
#   control  takes the sources that the given compiler was built from. What comes out has to be the
#            given compiler, byte for byte. It runs no test.
#   without  takes this commit with the test of the correction and without its code. The compiler
#            has to refuse the test. Its first error has to be the defect, at the line that the
#            correction adds to the test.
#   with     takes this commit with the code and the test of the correction. The test has to pass,
#            and so has the proof of the crate that the correction changes.
# The code and the test come from the base or from the correction and never from this commit, so the
# halves mean the same before the correction is merged and after. If this commit has a third version
# of one of the two files, the script stops.
#
# Usage: compiler-correction.sh ITEM control|without|with PATH_TO_COMPILER OUTPUT_FOLDER [RECORD]
#   ITEM is the item of upstream that the correction comes from. So far pull-21 is the only one.
# It changes the sources in the working tree, so it runs only where CI=true.
set -euo pipefail

usage="usage: compiler-correction.sh pull-21 control|without|with PATH_TO_COMPILER OUTPUT_FOLDER [RECORD]"
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../.." && pwd)
rattle=$root/rattle
item=${1:?$usage}
half=${2:?$usage}
case $half in control | without | with) ;; *) echo "$usage" >&2 && exit 2 ;; esac
case $item in
  pull-21)
    # The commit that brings it to this fork. The test of this script puts one of its own here.
    commit=${CORRECTION_COMMIT:-15451a84dc1f82f6848791040a7c2783bc530608}
    code_file=rattle/compiler/syntax/expand/src/splice/eager.rt
    test_file=rattle/tests/dialect/scopes/src/literals.rs
    # What the correction adds to the test, and what the compiler says of it without the correction.
    added='concat!(0007f64,'
    refusal='error: `concat!` takes strings, characters, numbers and booleans, as literals'
    test_target=//tests/dialect/scopes:scopes_test
    proof_target=//compiler/syntax/expand:expansion_test ;;
  *) echo "$usage" >&2 && exit 2 ;;
esac
[ "${CI:-}" = true ] || { echo "error: this changes the sources in the working tree, so it runs only where CI=true" >&2; exit 2; }
compiler=$(realpath "${3:?$usage}")
mkdir -p "${4:?$usage}"
out=$(realpath "$4")
record=$(realpath "${5:-$here/../measurements/bootstrap-run-50748933656.json}")
# The sources that the given compiler was built from.
base="rattle-base-3237c149"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
failures=0
built=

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

# get REVISION REFSPEC: fetches a revision that this copy of the repository lacks. The checkout of a
# workflow has one commit and no tags.
get() {
  git -C "$root" rev-parse --quiet --verify "$1^{commit}" > /dev/null 2>&1 ||
    git -C "$root" fetch --quiet --depth 1 origin "$2"
}

# lay REVISION PATH...: puts these paths of a revision in the working tree and in the index, and
# takes out what the revision does not have there.
lay() { git -C "$root" restore --source="$1" --staged --worktree -- "${@:2}"; }

# Lays the sources of the half, and records the git objects that they make.
sources() {
  local file now tree
  get "$commit" "$commit"
  get "$base" "refs/tags/$base:refs/tags/$base"
  for file in "$code_file" "$test_file"; do
    now=$(git -C "$root" rev-parse "HEAD:$file")
    if [ "$now" != "$(git -C "$root" rev-parse "$base:$file")" ] &&
      [ "$now" != "$(git -C "$root" rev-parse "$commit:$file")" ]; then
      echo "error: $file is neither as in the base nor as in the correction, so this script has to be read again" >&2
      exit 1
    fi
  done
  case $half in
    control) lay "$base" rattle antt x86-model ;;
    without)
      lay "$base" "$code_file"
      lay "$commit" "$test_file" ;;
    with) lay "$commit" "$code_file" "$test_file" ;;
  esac
  if [ "$half" != control ] && ! grep -qF -- "$added" "$root/$test_file"; then
    echo "error: the test of the correction does not have this text: $added" >&2
    exit 1
  fi
  tree=$(git -C "$root" write-tree)
  for file in rattle antt x86-model "$code_file" "$test_file"; do
    fact "git_object_of_$file" "$(git -C "$root" rev-parse "$tree:$file")"
  done
}

# Builds the compiler and leaves its sha256 in "built", which stays empty if there is none.
build() {
  local status=0 began
  began=$(date +%s)
  GIVEN_COMPILER=$compiler "$here/bootstrap-resumable.sh" 2>&1 | tee "$out/build.log" || status=$?
  printf 'build\t%s\t%s\t-\t-\n' "$(($(date +%s) - began))" "$status" >> "$out/steps.tsv"
  if [ -d "$rattle/build/guizo-bootstrap" ]; then cp -r "$rattle/build/guizo-bootstrap" "$out/bootstrap"; fi
  if [ "$status" -ne 0 ]; then
    fail "the compiler was not built: the script of the stages ended with $status"
    return
  fi
  built=$(sha256sum "$rattle/build/rattle" | cut -d' ' -f1)
  fact built_sha256 "$built"
  if [ "$half" = control ]; then
    [ "$built" = "$sum" ] ||
      fail "built from its own sources, the given compiler has to come out again, and what came out has the sha256 $built"
  elif [ "$built" = "$sum" ]; then
    fail "the compiler that was built is the given one, byte for byte, and the sources under test are not those of the given one"
  fi
}

# first_error LOG: prints the first error of the compiler in what Bazel printed.
first_error() {
  awk '/^error/ { count++ } count && /^(ERROR|INFO|WARNING|Target|Use )/ { exit } count == 1' "$1"
}

# refused STATUS: requires that the compiler refused the test because of the defect.
refused() {
  local line
  line=$(grep -nF -- "$added" "$root/$test_file" | cut -d: -f1)
  first_error "$out/test.log" > "$out/first-error.txt"
  if [ "$1" -ne 1 ]; then
    fail "a refusal ends the build with the exit status 1, and without the correction the test ended with $1"
  elif ! grep -qF -- "$refusal" "$out/first-error.txt"; then
    fail "without the correction the test was refused, and the first error is not the defect"
  elif ! grep -qF -- "--> ${test_file#rattle/}:$line:" "$out/first-error.txt"; then
    fail "without the correction the test was refused, and the first error is not at line $line of ${test_file#rattle/}"
  fi
}

# passed STEP TARGET STATUS: whether the step ended well and Bazel says of the test that it passed.
passed() { [ "$3" -eq 0 ] && grep -qE "^$2 +PASSED" "$out/$1.out" "$out/$1.log"; }

tests() {
  local status=0 targets=("$test_target")
  [ "$half" = without ] || targets+=("$proof_target")
  if ! step plan bazel build --nobuild "${targets[@]}"; then
    fail "Bazel could not plan the tests, so nothing was tested"
    return
  fi
  step test bazel test --profile="$out/test.profile.gz" "$test_target" || status=$?
  if [ "$half" = without ]; then
    refused "$status"
    return
  fi
  passed test "$test_target" "$status" || fail "with the correction the test did not pass"
  status=0
  step proof bazel test --profile="$out/proof.profile.gz" "$proof_target" || status=$?
  passed proof "$proof_target" "$status" || fail "with the correction the proof of the crate did not pass"
}

# fenced FILE
fenced() {
  printf '```text\n'
  head -n 60 "$1"
  printf '```\n\n'
}

# The page of the run, for someone who reads nothing else. It claims only what every check bore out.
summary() {
  echo "### A correction of the compiler: $item, $half"
  echo
  if [ "$failures" -gt 0 ]; then
    echo "This run did not show what it had to:"
    echo
    sed 's/^/- /' "$out/failures.txt"
    echo
  else
    case $half in
      control) echo "**Built from its own sources, the given compiler comes out again, byte for byte.** An earlier run of this fork had built it from nothing." ;;
      without) echo "**Without the correction the compiler refuses the test, because of the defect.**" ;;
      with) echo "**With the correction the test passes, and so does the proof of the crate that the correction changes.**" ;;
    esac
    echo
  fi
  if [ -s "$out/first-error.txt" ]; then
    echo "The first error of the compiler:"
    echo
    fenced "$out/first-error.txt"
  fi
  echo "| Step | What it does | Seconds | Exit status | Least memory available | Most swap in use |"
  echo "|---|---|---|---|---|---|"
  awk -F '\t' '
    BEGIN {
      does["build"] = "builds the compiler from the sources of this half"
      does["plan"] = "has Bazel plan the tests, without building them"
      does["test"] = "runs `'"$test_target"'`"
      does["proof"] = "runs `'"$proof_target"'`"
    }
    function gib(kb) { return kb == "-" ? "-" : sprintf("%.1f GiB", kb / 1048576) }
    { printf "| %s | %s | %s | %s | %s | %s |\n", $1, does[$1], $2, $3, gib($4), gib($5) }' "$out/steps.tsv"
  echo
  if [ -f "$out/bootstrap/timings.tsv" ]; then
    echo "The stages of the build: when, stage, seconds, outcome."
    echo
    fenced "$out/bootstrap/timings.tsv"
  fi
  echo "| Fact | Value |"
  echo "|---|---|"
  awk -F '\t' '{ printf "| %s | `%s` |\n", $1, $2 }' "$out/facts.tsv"
  echo
  echo "Stage 1 was built by a compiler that an earlier run of this fork built from nothing. Its sha256 is \`$sum\`, as in its record, \`guizo/measurements/$(basename "$record")\`."
}

rm -rf "$out/bootstrap"
rm -f "$out"/*.tsv "$out"/*.txt "$out"/*.md "$out"/*.out "$out"/*.log
wanted=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["compiler"]["sha256"])' "$record")
sum=$(sha256sum "$compiler" | cut -d' ' -f1)
if [ "$sum" != "$wanted" ]; then
  echo "error: the given compiler has the sha256 $sum, and its record says $wanted" >&2
  exit 1
fi
fact item "$item"
fact half "$half"
fact commit "$(git -C "$root" rev-parse HEAD)"
fact correction "$commit"
fact given_sha256 "$sum"
fact bazel "$(cd "$rattle" && bazel --version)"

sources
build
if [ -n "$built" ] && [ "$half" != control ]; then tests; fi
summary > "$out/summary.md"
if [ "$failures" -gt 0 ]; then
  echo "error: this run did not show what it had to, in $failures places" >&2
  exit 1
fi
echo "compiler-correction: ok"
