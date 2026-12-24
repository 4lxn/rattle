#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Shows that the corrections of the compiler are corrections: without them their tests fail, each of
# them by its fault, and with them every test passes. guizo/registry/corrections.toml names the tests,
# and what each has to say when it fails. guizo/docs/DECISIONS/0006-upstream-corrections.md asks for
# that before the fork takes a correction.
#
# One build of the compiler from nothing took more than four hours on a free machine, and another
# ran out of its time. So stage 1 is built here by a compiler that an earlier run of this fork built
# from nothing, as in upstream's `./bootstrap.sh COMPILER`. That compiler is then trusted, and it is
# used only when its sha256 is the one in RECORD, which is this fork's record of it.
#
# Each half lays its sources in the working tree and asks a compiler:
#   control  builds the compiler from the sources of the base. What comes out has to be the given
#            compiler, byte for byte. It runs no test.
#   without  runs the tests with the given compiler over the sources of the base, where only what
#            stands in a folder named `tests` is as in this commit. It builds no compiler: `control`
#            shows that these sources give this one.
#   with     builds the compiler from this commit, runs the tests with it, and each has to pass.
# The proofs of the crates that a correction changes are not run here. They are the part `proved` of
# guizo/ci/original-tests.sh.
#
# Usage: compiler-correction.sh control|without|with PATH_TO_COMPILER OUTPUT_FOLDER [RECORD]
# It changes the sources in the working tree, so it runs only where CI=true.
set -euo pipefail

usage="usage: compiler-correction.sh control|without|with PATH_TO_COMPILER OUTPUT_FOLDER [RECORD]"
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../.." && pwd)
rattle=$root/rattle
half=${1:?$usage}
case $half in control | without | with) ;; *) echo "$usage" >&2 && exit 2 ;; esac
[ "${CI:-}" = true ] || { echo "error: this changes the sources in the working tree, so it runs only where CI=true" >&2; exit 2; }
compiler=$(realpath "${2:?$usage}")
mkdir -p "${3:?$usage}"
out=$(realpath "$3")
record=$(realpath "${4:-$here/../measurements/bootstrap-run-50748933656.json}")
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

# lay REVISION PATH...: puts these paths of a revision in the working tree and in the index, and
# takes out what the revision does not have there.
lay() { git -C "$root" restore --source="$1" --staged --worktree -- "${@:2}"; }

# Lays the sources of the half, and records the git objects that they make.
sources() {
  local tree path tests=()
  # The checkout of a workflow has one commit and no tags.
  git -C "$root" rev-parse --quiet --verify "$base^{commit}" > /dev/null 2>&1 ||
    git -C "$root" fetch --quiet --depth 1 origin "refs/tags/$base:refs/tags/$base"
  if [ "$half" = without ]; then
    mapfile -d '' -t tests < <(git -C "$root" diff --name-only --no-renames -z "$base" HEAD -- rattle | grep -z '/tests/')
  fi
  [ "$half" = with ] || lay "$base" rattle antt x86-model
  [ "${#tests[@]}" -eq 0 ] || lay HEAD "${tests[@]}"
  fact tests_laid "${#tests[@]}"
  tree=$(git -C "$root" write-tree)
  for path in rattle antt x86-model; do
    fact "git_object_of_$path" "$(git -C "$root" rev-parse "$tree:$path")"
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

# Runs the tests of the corrections, and has them judged by the registry.
tests() {
  local status=0 expected labels
  mapfile -t labels < <(python3 "$here/../tools/run.py" compiler-corrections)
  if [ -z "${labels[*]}" ]; then
    fail "the registry has no correction of the compiler, so there is nothing to test"
    return
  fi
  if ! step plan bazel build --nobuild "${labels[@]}"; then
    fail "Bazel could not plan the tests, so nothing was tested"
    return
  fi
  step test bazel test --keep_going --test_output=errors --profile="$out/test.profile.gz" \
    --build_event_json_file="$out/events.json" "${labels[@]}" || status=$?
  # Bazel ends with 1 when a target was not built, and with 3 when all were and a test failed.
  if [ "$half" = with ]; then expected=0; else expected='[13]'; fi
  # shellcheck disable=SC2053 # The right side is a pattern.
  [[ $status = $expected ]] || fail "$half the corrections the tests ended with the exit status $status"
  if [ ! -s "$out/events.json" ]; then
    fail "Bazel wrote no events, so how the tests ended is not known"
  elif ! python3 "$here/../tools/run.py" compiler-corrections --half "$half" --events "$out/events.json" \
    --out "$out/corrections.json" --markdown "$out/corrections.md"; then
    fail "the tests do not show what they have to $half the corrections"
  fi
}

# The page of the run, for someone who reads nothing else. It claims only what every check bore out.
summary() {
  echo "### The corrections of the compiler: $half"
  echo
  if [ "$failures" -gt 0 ]; then
    echo "This run did not show what it had to:"
    echo
    sed 's/^/- /' "$out/failures.txt"
    echo
  else
    case $half in
      control) echo "**Built from its own sources, the given compiler comes out again, byte for byte.** An earlier run of this fork had built it from nothing." ;;
      without) echo "**Without the corrections the tests fail, each by the fault that the registry gives, and those that show what must stay accepted pass.**" ;;
      with) echo "**With the corrections every one of their tests passes.**" ;;
    esac
    echo
  fi
  if [ -f "$out/corrections.md" ]; then
    cat "$out/corrections.md"
    echo
  fi
  echo "| Step | What it does | Seconds | Exit status | Least memory available | Most swap in use |"
  echo "|---|---|---|---|---|---|"
  awk -F '\t' '
    BEGIN {
      does["build"] = "builds the compiler from the sources of this half"
      does["plan"] = "has Bazel plan the tests, without building them"
      does["test"] = "runs the tests of the corrections"
    }
    function gib(kb) { return kb == "-" ? "-" : sprintf("%.1f GiB", kb / 1048576) }
    { printf "| %s | %s | %s | %s | %s | %s |\n", $1, does[$1], $2, $3, gib($4), gib($5) }' "$out/steps.tsv"
  echo
  if [ -f "$out/bootstrap/timings.tsv" ]; then
    echo "The stages of the build: when, stage, seconds, outcome."
    echo
    printf '```text\n'
    head -n 60 "$out/bootstrap/timings.tsv"
    printf '```\n\n'
  fi
  echo "| Fact | Value |"
  echo "|---|---|"
  awk -F '\t' '{ printf "| %s | `%s` |\n", $1, $2 }' "$out/facts.tsv"
  echo
  echo "The given compiler was built from nothing by an earlier run of this fork. Its sha256 is \`$sum\`, as in its record, \`guizo/measurements/$(basename "$record")\`."
}

rm -rf "$out/bootstrap"
rm -f "$out"/*.tsv "$out"/*.txt "$out"/*.md "$out"/*.json "$out"/*.out "$out"/*.log
wanted=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["compiler"]["sha256"])' "$record")
sum=$(sha256sum "$compiler" | cut -d' ' -f1)
if [ "$sum" != "$wanted" ]; then
  echo "error: the given compiler has the sha256 $sum, and its record says $wanted" >&2
  exit 1
fi
fact half "$half"
fact commit "$(git -C "$root" rev-parse HEAD)"
fact given_sha256 "$sum"
fact bazel "$(cd "$rattle" && bazel --version)"

sources
if [ "$half" = without ]; then
  mkdir -p "$rattle/build"
  cp "$compiler" "$rattle/build/rattle"
  chmod +x "$rattle/build/rattle"
  tests
else
  build
  if [ -n "$built" ] && [ "$half" = with ]; then tests; fi
fi
summary > "$out/summary.md"
if [ "$failures" -gt 0 ]; then
  echo "error: this run did not show what it had to, in $failures places" >&2
  exit 1
fi
echo "compiler-correction: ok"
