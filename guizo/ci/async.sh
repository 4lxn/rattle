#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0
#
# The steps of `compile` and `program`, and how a test is run and judged, follow stack/rattle.sh of Open Rattle
# (https://github.com/openrattleorg/rattle) at commit a0582d826dd6f805ca2345c12ac156852eceab3c, Copyright 2026
# Open Rattle contributors, under Apache-2.0. Modified by the Guizo project: it is about one crate, it reads the
# library from the toolchain that Guizo publishes, and it asks rustc the same.

# Builds and tests guizo/stack/runtime, the async runtime, with the compiler that Guizo publishes.
#
#   crate     builds the library, and runs each of its tests in a process of its own. rustc builds the same
#             sources and runs the same tests. A test that fails with one of them and is not in KNOWN is an
#             error, and so is one of KNOWN that passes.
#   programs  builds each program of examples/ with both compilers, runs it under a limit of time, and
#             compares what it prints with the file expected.txt beside it.
#
# Nothing here is proved: each of these builds is one without proofs.
#
# Usage: async.sh OUTPUT_FOLDER
#   The folder has to be new or empty.
#   GUIZO_HOME  the folder of the installed compiler (~/.guizo)
#   LIMIT       the seconds that one test or program may take (60)
set -euo pipefail

mkdir -p "${1:?usage: async.sh OUTPUT_FOLDER}"
out=$(cd "$1" && pwd)
[ -z "$(ls -A "$out")" ] || { echo "error: $out has files, and the output folder has to be new or empty" >&2; exit 2; }
root=$(cd "$(dirname "$0")/../.." && pwd)
home=${GUIZO_HOME:-$HOME/.guizo}
limit=${LIMIT:-60}
crate=$root/guizo/stack/runtime
rattle=$home/bin/rattle
work=$(mktemp -d)
trap 'rm -rf "${work:?}"' EXIT

# What does not pass: "WHO TEST|REASON". WHO is guizo or rustc.
KNOWN=(
  "guizo runtime::tests::executor::a_panic_fails_only_its_task|A panic ends the whole program under Guizo, so catch_unwind catches none."
)

layout() { sed -n "s/^$1=//p" "$home/toolchain/steps/layout"; }
std=$home/toolchain/root/$(layout BIN)/library
libraries=$(layout LIBRARY)
failures=0
mkdir -p "$out/log" "$work"/{lib,tests,programs,harness}
touch "$out/results.tsv" "$out/programs.tsv"

fail() {
  echo "error: $1" >&2
  echo "$1" >> "$out/failures.txt"
  failures=$((failures + 1))
}

# interfaces [FOLDER CRATE]: the options that name the interfaces of the library, and that of a crate in FOLDER.
interfaces() {
  local dep
  for dep in core alloc std; do
    printf '%s\n' --interface "$std/$dep/$dep.rti" --codegen-interface "$std/$dep/$dep.rtc"
  done
  [ $# = 0 ] || printf '%s\n' --interface "$1/$2.rti" --codegen-interface "$1/$2.rtc"
}

# compile NAME ROOT INTO [OPTION]...: the interface, the bodies and the object of a crate, in INTO. When $below
# names a folder, the crate uses the runtime that is there.
below=
compile() {
  local name=$1 source=$2 into=$3 lib common options exports=()
  shift 3
  common=(--library-crates "$libraries" --crate-name "$name" "$@")
  mapfile -t options < <(interfaces ${below:+"$below" runtime})
  for lib in ${libraries//,/ }; do exports+=("$std/$lib/$lib.rtg"); done
  [ -z "$below" ] || exports+=("$below/runtime.rtg")
  "$rattle" interface "${common[@]}" --output "$into/$name.rti" --codegen-output "$into/$name.rtc" "${options[@]}" "$source" &&
    "$rattle" bodies "${common[@]}" --output "$into/$name.rtb" --export-output "$into/$name.rtg" "${options[@]}" "$source" &&
    "$rattle" object "${common[@]}" --output "$into/$name.rts" "$into/$name.rtb" "${exports[@]}"
}

# program NAME ROOT RUNTIME: a program that uses the runtime in the folder RUNTIME, written to programs/NAME.
program() {
  local name=$1 source=$2 below=$3 lib objects=()
  for lib in ${libraries//,/ }; do objects+=("$std/$lib/$lib.rts"); done
  compile "$name" "$source" "$work/programs" &&
    "$rattle" link --unproved --library-crates "$libraries" --crate-name "$name" --output "$work/programs/$name" \
      "${objects[@]}" "$below/runtime.rts" "$work/programs/$name.rts"
}

# build NAME COMMAND...: runs a build, keeps what it says in log/NAME, and ends as it did.
build() {
  local name=$1 began status=0
  shift
  began=$(date +%s)
  "$@" > "$out/log/$name" 2>&1 || status=$?
  echo "== $name: exit status $status, $(($(date +%s) - began)) s"
  [ "$status" = 0 ] || head -n 80 "$out/log/$name"
  return "$status"
}

# log WHO TEST: the file for what a test says. An artifact of GitHub takes no colon in a name.
log() { echo "$out/log/$1-${2//::/.}"; }

# result WHO TEST REASON: a line of the table. An empty reason says that the test passed.
result() {
  local entry known=
  printf '%s\t%s\t%s\n' "$1" "$2" "${3:-ok}" >> "$out/results.tsv"
  for entry in ${KNOWN[@]+"${KNOWN[@]}"}; do
    [ "${entry%%|*}" != "$1 $2" ] || known=${entry#*|}
  done
  if [ -n "$3" ] && [ -z "$known" ]; then
    fail "$1: $2: $3"
    tail -n 8 "$(log "$1" "$2")" 2> /dev/null || true
  elif [ -z "$3" ] && [ -n "$known" ]; then
    fail "$1: $2 passes now, and it is in KNOWN"
  fi
}

# text HEX: the text that a test has to panic with, which the list of tests has in hexadecimal.
text() { printf '%b' "$(sed 's/../\\x&/g' <<< "$1")"; }

test_with_guizo() {
  local id name expected wanted status reason options
  build test-library compile runtime "$crate/src/lib.rs" "$work/tests" --tests || { fail "guizo: the tests do not build"; return; }
  mapfile -t options < <(interfaces)
  build test-list "$rattle" test-list --library-crates "$libraries" --crate-name runtime --tests --output "$out/test-list" \
    "${options[@]}" "$crate/src/lib.rs" || { fail "guizo: the tests cannot be listed"; return; }
  cp "$root/rattle/bazel/harness/plain.rt" "$root/rattle/bazel/harness/protocol.rt" "$work/harness/"
  build harness program runtime_tests "$work/harness/plain.rt" "$work/tests" || { fail "guizo: the harness does not build"; return; }
  while read -r id name expected wanted; do
    if [ "$expected" = ignored ]; then
      result guizo "$name" ignored
      continue
    fi
    status=0
    timeout "$limit" "$work/programs/runtime_tests" "$id" < /dev/null > "$(log guizo "$name")" 2>&1 || status=$?
    case $status in
      50) reason= ;;
      51) reason="returned an error" ;;
      124) reason="took more than $limit s" ;;
      132) reason=panicked ;;
      133) reason="ran out of memory or stack" ;;
      *) reason="ended with $status" ;;
    esac
    if [ "$expected" = panics ]; then
      if [ "$reason" = panicked ] && grep -qF -- "$(text "$wanted")" "$(log guizo "$name")"; then
        reason=
      else
        reason="${reason:-returned}, and it had to panic with a text"
      fi
    fi
    result guizo "$name" "$reason"
  done < "$out/test-list"
}

test_with_rustc() {
  local name status flags=(--edition 2024 --crate-name runtime)
  build rustc-library rustc "${flags[@]}" --crate-type rlib -o "$work/lib/libruntime.rlib" "$crate/src/lib.rs" ||
    { fail "rustc: the library does not build"; return; }
  build rustc-tests rustc "${flags[@]}" --test -o "$work/tests/rustc" "$crate/src/lib.rs" ||
    { fail "rustc: the tests do not build"; return; }
  while read -r name; do
    status=0
    timeout "$limit" "$work/tests/rustc" --exact "$name" > "$(log rustc "runtime::$name")" 2>&1 || status=$?
    if [ "$status" = 0 ]; then result rustc "runtime::$name" ""; else result rustc "runtime::$name" "ended with $status"; fi
  done < <("$work/tests/rustc" --list --format terse | sed -n 's/: test$//p')
}

# run WHO NAME PROGRAM: runs a program of examples/, which has to print expected.txt and end with 0.
run() {
  local status=0 began said=ok
  began=$(date +%s%3N)
  timeout "$limit" "$3" > "$out/log/$1-$2.out" 2> "$out/log/$1-$2.err" < /dev/null || status=$?
  if [ "$status" != 0 ]; then
    said="ended with $status"
  elif ! cmp -s "$out/log/$1-$2.out" "$crate/examples/$2/expected.txt"; then
    said="did not print expected.txt"
  fi
  printf '%s\t%s\t%s\t%s\n' "$1" "$2" "$said" "$(($(date +%s%3N) - began))" >> "$out/programs.tsv"
  echo "== $1 $2: $said"
  cat "$out/log/$1-$2.out" "$out/log/$1-$2.err"
  [ "$said" = ok ] || fail "$1: the program $2 $said"
}

programs() {
  local folder name
  for folder in "$crate"/examples/*/; do
    [ -f "$folder/main.rs" ] || continue
    name=$(basename "$folder")
    if build "guizo-program-$name" program "$name" "$folder/main.rs" "$work/lib"; then
      run guizo "$name" "$work/programs/$name"
    else
      fail "guizo: the program $name does not build"
    fi
    if build "rustc-program-$name" rustc --edition 2024 --crate-name "$name" \
      --extern "runtime=$work/lib/libruntime.rlib" -o "$work/programs/$name-rustc" "$folder/main.rs"; then
      run rustc "$name" "$work/programs/$name-rustc"
    else
      fail "rustc: the program $name does not build"
    fi
  done
}

{
  printf 'commit\t%s\n' "$(git -C "$root" rev-parse HEAD)"
  printf 'version\t%s\n' "$(sed -n 's/^version: //p' "$home/BUILD-INFO")"
  printf 'compiler_sha256\t%s\n' "$(sha256sum "$rattle" | cut -d ' ' -f 1)"
  printf 'rustc\t%s\n' "$(rustc --version)"
  printf 'kernel\t%s\n' "$(uname -sr)"
} | tee "$out/facts.tsv"

if build library compile runtime "$crate/src/lib.rs" "$work/lib"; then
  test_with_guizo
else
  fail "guizo: the library does not build"
fi
test_with_rustc
programs

# Every line of KNOWN has to be about a test that ran.
for entry in ${KNOWN[@]+"${KNOWN[@]}"}; do
  read -r who name <<< "${entry%%|*}"
  grep -qF "$who"$'\t'"$name"$'\t' "$out/results.tsv" || fail "$who: $name is in KNOWN, and no such test ran"
done

{
  echo "### The async runtime"
  echo
  echo "| Compiler | Tests that passed | Tests that did not |"
  echo "|---|---|---|"
  for who in guizo rustc; do
    awk -F '\t' -v who="$who" '$1 == who { if ($3 == "ok") good++; else bad++ }
      END { printf "| %s | %d | %d |\n", who, good, bad }' "$out/results.tsv"
  done
  echo
  echo "| Compiler | Program | Result | Milliseconds |"
  echo "|---|---|---|---|"
  awk -F '\t' '{ printf "| %s | %s | %s | %s |\n", $1, $2, $3, $4 }' "$out/programs.tsv"
  echo
  awk -F '\t' '$3 != "ok" { printf "- %s: `%s`: %s\n", $1, $2, $3 }' "$out/results.tsv"
  if [ -f "$out/failures.txt" ]; then
    echo
    echo "What is wrong:"
    echo
    sed 's/^/- /' "$out/failures.txt"
  fi
} > "$out/summary.md"
cat "$out/summary.md"
[ "$failures" = 0 ]
