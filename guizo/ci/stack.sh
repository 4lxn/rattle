#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0
#
# Adapted by the Guizo project from `stack/rattle.sh` and `stack/test.sh` of Open Rattle
# (https://github.com/openrattleorg/rattle) at commit a0582d826dd6f805ca2345c12ac156852eceab3c, Copyright 2026
# Open Rattle contributors, under Apache-2.0. The steps that build a crate, its tests and their harness without
# Bazel are theirs. What changed: the library comes from the published toolchain of this fork, each test runs
# under rattle/bazel/run_tests.sh, rustc builds and runs the same sources in the same run, and the two are
# compared test by test. The tests that are known to fail are in the list of the crates, and not here.

# Builds the crates of a folder with the published compiler of Guizo and with rustc, and runs the tests of each
# with both. Nothing is proved: every build here is --unproved.
#
# LIST has one crate on each line, FOLDER:NAME:DEPENDENCY,DEPENDENCY, after the crates that it uses. A line
# `known NAME::path::of::the_test REASON` names a test that does not pass with the compiler of Guizo. That list
# has to stay true: a test that fails and is not in it is an error, and so is one that is in it and passes.
#
# With STACK_MEASURE=1 a failure is written down, and the script ends well. That is for a first look at crates
# that are not in the repository.
#
# Usage: stack.sh TOOLCHAIN CRATES_FOLDER LIST NEW_OUTPUT_FOLDER
# RUSTC names the other compiler (default: rustc). STACK_JOBS is how many crates are tested side by side, and
# STACK_TEST_TIMEOUT the seconds that one test may take.
set -uo pipefail
export LC_ALL=C

usage="usage: stack.sh TOOLCHAIN CRATES_FOLDER LIST NEW_OUTPUT_FOLDER"
here=$(cd "$(dirname "$0")" && pwd)
home=$(realpath -e "${1:?$usage}") || exit 2
crates=$(realpath -e "${2:?$usage}") || exit 2
list=$(realpath -e "${3:?$usage}") || exit 2
[ ! -e "${4:?$usage}" ] || { echo "error: there is something at $4 already" >&2; exit 2; }
mkdir -p "$4/log" || exit 2
out=$(realpath "$4")
read -r -a rustc <<< "${RUSTC:-rustc}"
jobs_limit=${STACK_JOBS:-4}

compiler=$home/bin/rattle
layout() { sed -n "s/^$1=//p" "$home/toolchain/steps/layout"; }
std=$home/toolchain/root/$(layout BIN)/library
libraries=$(layout LIBRARY)
if [ ! -x "$compiler" ] || [ ! -f "$std/std/std.rtg" ]; then
  echo "error: there is no toolchain in $home" >&2
  exit 2
fi
harness=$here/../../rattle/bazel/harness
run_tests=$here/../../rattle/bazel/run_tests.sh

# What is built stays out of the output folder, which is kept.
work=$(mktemp -d)
mkdir -p "$work"/{lib,tests,programs,rust,harness}
cp "$harness/plain.rt" "$harness/protocol.rt" "$work/harness/"

names=()
declare -A folder_of deps_of
while IFS=: read -r folder name deps; do
  names+=("$name")
  folder_of[$name]=$folder
  deps_of[$name]=${deps//,/ }
done < <(grep -E '^[a-z0-9-]+:[a-z0-9_]+:' "$list")
[ ${#names[@]} -gt 0 ] || { echo "error: $list names no crate" >&2; exit 2; }

# below NAME: the crates that one is built on, at any depth and in build order, without it.
walk() {
  local dep
  for dep in ${deps_of[$1]}; do
    seen+="$dep "
    walk "$dep"
  done
}
below() {
  local seen=" " one
  walk "$1"
  for one in "${names[@]}"; do [[ $seen != *" $one "* ]] || echo "$one"; done
}

# place NAME: where the files of a crate are. The one that is under test, $tested, has two builds.
place() { if [ "$1" = "${tested:-}" ]; then echo "$work/tests/$1"; else echo "$work/lib/$1"; fi; }

# interfaces NAME...: adds to `words` what gives a step the library and those crates.
interfaces() {
  local one
  for one in core alloc std; do
    words+=(--interface "$std/$one/$one.rti" --codegen-interface "$std/$one/$one.rtc")
  done
  for one in "$@"; do
    words+=(--interface "$(place "$one").rti" --codegen-interface "$(place "$one").rtc")
  done
}

# compile STEM ROOT NAME BELOW [--tests]: the interface, the bodies and the object of a crate. `words` has its
# interfaces.
compile() {
  local stem=$1 root=$2 name=$3 under=$4 one exports=()
  shift 4
  local common=(--library-crates "$libraries" --crate-name "$name" "$@")
  for one in ${libraries//,/ }; do exports+=("$std/$one/$one.rtg"); done
  for one in $under; do exports+=("$(place "$one").rtg"); done
  "$compiler" interface "${common[@]}" --output "$stem.rti" --codegen-output "$stem.rtc" "${words[@]}" "$root" &&
    "$compiler" bodies "${common[@]}" --output "$stem.rtb" --export-output "$stem.rtg" "${words[@]}" "$root" &&
    "$compiler" object "${common[@]}" --output "$stem.rto" "$stem.rtb" "${exports[@]}"
}

# link STEM NAME BELOW: the program of a crate that `compile` left in STEM.
link() {
  local stem=$1 name=$2 one objects=()
  for one in ${libraries//,/ }; do objects+=("$std/$one/$one.rts"); done
  for one in $3; do objects+=("$(place "$one").rto"); done
  "$compiler" link --unproved --library-crates "$libraries" --crate-name "$name" --output "$stem" "${objects[@]}" "$stem.rto"
}

first_error() { grep -m1 '^error' "$1" | tr '\t|' ' /' | cut -c1-240; }
state() { cat "$out/log/$1" 2> /dev/null; }

# ---- the libraries, in the order of the list ------------------------------------------------------------
build_library() {
  local name=$1 dep began root words=() externs=()
  root=$crates/${folder_of[$name]}/src/lib.rs
  for dep in ${deps_of[$name]}; do
    externs+=(--extern "$dep=$work/rust/lib$dep.rlib")
    [ "$(state "$dep.guizo")" = built ] || echo "needs $dep" > "$out/log/$name.guizo"
    [ "$(state "$dep.rust")" = built ] || echo "needs $dep" > "$out/log/$name.rust"
  done
  began=$(date +%s)
  if [ ! -f "$out/log/$name.guizo" ]; then
    # shellcheck disable=SC2086 # A list of names.
    interfaces ${deps_of[$name]}
    if compile "$work/lib/$name" "$root" "$name" "$(below "$name")" > "$out/log/$name.guizo.log" 2>&1; then
      echo built > "$out/log/$name.guizo"
    else
      echo refused > "$out/log/$name.guizo"
    fi
  fi
  if [ ! -f "$out/log/$name.rust" ]; then
    if "${rustc[@]}" --edition 2024 -L "$work/rust" ${externs[@]+"${externs[@]}"} --crate-type rlib --crate-name "$name" \
      "$root" -o "$work/rust/lib$name.rlib" > "$out/log/$name.rust.log" 2>&1; then
      echo built > "$out/log/$name.rust"
    else
      echo refused > "$out/log/$name.rust"
    fi
  fi
  echo "  $name: guizo $(state "$name.guizo"), rustc $(state "$name.rust"), $(($(date +%s) - began)) s"
}

# ---- the tests of one crate -----------------------------------------------------------------------------
# Each leaves NAME.guizo.results or NAME.rust.results, with a line `ok TEST`, `ignored TEST` or
# `FAILED TEST: REASON` for each test, and in NAME.guizo.tests or NAME.rust.tests how far it came.
test_guizo() {
  local name=$1 root under log=$out/log/$1.guizo tested=$1 words=() program=$work/programs/$1_tests
  root=$crates/${folder_of[$name]}/src/lib.rs
  under=$(below "$name")
  if [ "$(state "$name.guizo")" != built ]; then
    echo "no library" > "$log.tests"
    return
  fi
  # shellcheck disable=SC2086 # A list of names.
  interfaces ${deps_of[$name]}
  if ! compile "$work/tests/$name" "$root" "$name" "$under" --tests > "$log.tests.log" 2>&1; then
    echo refused > "$log.tests"
    return
  fi
  if ! "$compiler" test-list --library-crates "$libraries" --crate-name "$name" --tests --output "$log.list" \
    "${words[@]}" "$root" > "$log.list.log" 2>&1; then
    if grep -qxF "error: \`$name\` has no tests" "$log.list.log"; then
      echo none > "$log.tests"
    else
      echo "not listed" > "$log.tests"
    fi
    return
  fi
  words=()
  interfaces "$name"
  if ! { compile "$program" "$work/harness/plain.rt" "$1_tests" "$under $name" && link "$program" "$1_tests" "$under $name"; } \
    > "$log.harness.log" 2>&1; then
    echo "not linked" > "$log.tests"
    return
  fi
  # What a test prints must not stand among the results.
  mkdir -p "$out/log/$name.printed"
  # shellcheck disable=SC2016 # The dollar is for that script.
  printf '#!/bin/sh\nexec "%s" "$1" > "%s/$1"\n' "$program" "$out/log/$name.printed" > "$program.sh"
  chmod +x "$program.sh"
  (cd "$work" && "$run_tests" "$program.sh" "$program.sh" "$log.list" "${STACK_TEST_TIMEOUT:-60}") > "$log.run" 2> "$log.errors" || true
  sed -E '/^[0-9]+ passed, [0-9]+ failed$/d; s/^(ok|FAILED|ignored) +/\1 /' "$log.run" | sort > "$log.results"
  if [ "$(grep -c . "$log.list")" = "$(grep -cE '^(ok|FAILED|ignored) ' "$log.results")" ]; then
    echo ran > "$log.tests"
  else
    echo "stopped early" > "$log.tests"
  fi
}

test_rust() {
  local name=$1 root dep log=$out/log/$1.rust status=0 externs=()
  root=$crates/${folder_of[$name]}/src/lib.rs
  if [ "$(state "$name.rust")" != built ]; then
    echo "no library" > "$log.tests"
    return
  fi
  for dep in ${deps_of[$name]}; do externs+=(--extern "$dep=$work/rust/lib$dep.rlib"); done
  if ! "${rustc[@]}" --edition 2024 -L "$work/rust" ${externs[@]+"${externs[@]}"} --test --crate-name "$name" "$root" \
    -o "$work/rust/$name-tests" > "$log.tests.log" 2>&1; then
    echo refused > "$log.tests"
    return
  fi
  (cd "$work" && timeout 900 "$work/rust/$name-tests" < /dev/null) > "$log.run" 2> "$log.errors" || status=$?
  sed -nE "s/^test (.*) \.\.\. (ok|FAILED|ignored).*$/\2 $name::\1/p" "$log.run" | sed 's/ - should panic$//' | sort > "$log.results"
  # libtest ends with 101 when a test failed. Its own count says whether every test has its line here.
  if { [ $status = 0 ] || [ $status = 101 ]; } &&
    [ "$(sed -nE 's/^running ([0-9]+) tests?$/\1/p' "$log.run" | head -n 1)" = "$(grep -c . "$log.results")" ]; then
    echo ran > "$log.tests"
  else
    echo "ended with $status" > "$log.tests"
  fi
}

echo "== libraries"
for name in "${names[@]}"; do build_library "$name"; done
echo "== tests"
for name in "${names[@]}"; do
  { test_guizo "$name"; test_rust "$name"; echo "  $name"; } &
  while [ "$(jobs -rp | wc -l)" -ge "$jobs_limit" ]; do wait -n; done
done
wait

# ---- what the run showed --------------------------------------------------------------------------------
problems=0
problem() {
  echo "error: $*" >&2
  echo "$*" >> "$out/problems.txt"
  problems=$((problems + 1))
}
: > "$out/problems.txt"
: > "$out/differences.txt"
count() { grep -c "^$2 " "$out/log/$1.results" 2> /dev/null || true; }
known() { awk -v test="$1" '$1 == "known" && $2 == test { found = 1 } END { exit !found }' "$list"; }

printf 'crate\tcompiler\tlibrary\ttests\tpassed\tfailed\tignored\tfirst error\n' > "$out/results.tsv"
for name in "${names[@]}"; do
  for kind in guizo rust; do
    log=$out/log/$name.$kind
    tests=$(cat "$log.tests")
    said=
    if [ "$(state "$name.$kind")" = refused ]; then
      said=$(first_error "$log.log")
    else
      case $tests in
        refused) said=$(first_error "$log.tests.log") ;;
        "not listed") said=$(first_error "$log.list.log") ;;
        "not linked") said=$(first_error "$log.harness.log") ;;
      esac
    fi
    printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "${folder_of[$name]}" "$kind" "$(state "$name.$kind")" "$tests" \
      "$(count "$name.$kind" ok)" "$(count "$name.$kind" FAILED)" "$(count "$name.$kind" ignored)" "$said" >> "$out/results.tsv"
    [ "$tests" = ran ] || problem "$name with $kind: library $(state "$name.$kind"), tests $tests: $said"
  done
  # A test that only one of the two has, or that ends otherwise with the other.
  if [ -f "$out/log/$name.guizo.results" ] && [ -f "$out/log/$name.rust.results" ]; then
    diff <(sed 's/: .*//' "$out/log/$name.guizo.results" | sort) <(sort "$out/log/$name.rust.results") |
      sed -nE 's/^< /guizo: /p; s/^> /rustc: /p' >> "$out/differences.txt"
  fi
  while read -r _ test reason; do
    known "${test%:}" || problem "with the compiler of Guizo, ${test%:} fails: $reason"
  done < <(grep '^FAILED ' "$out/log/$name.guizo.results" 2> /dev/null)
  while read -r _ test; do problem "with rustc, $test fails"; done < <(grep '^FAILED ' "$out/log/$name.rust.results" 2> /dev/null)
done
while read -r _ test _; do
  grep -qF "FAILED $test: " "$out/log/${test%%::*}.guizo.results" 2> /dev/null || problem "$test is listed as known, and it did not fail"
done < <(grep '^known ' "$list")

cell() {
  awk -F '\t' -v crate="$1" -v kind="$2" '$1 == crate && $2 == kind {
    if ($4 == "ran") printf "%s passed, %s failed, %s ignored", $5, $6, $7
    else if ($3 != "built") printf "library: %s", $3
    else printf "tests: %s", $4 }' "$out/results.tsv"
}
{
  echo "## The crates with the compiler of Guizo and with rustc"
  echo
  echo "Compiler: $(sed -n 's/^version: //p' "$home/BUILD-INFO"). The other one: $("${rustc[@]}" --version). Nothing here is proved."
  echo
  echo "| Crate | Guizo | rustc | First error of Guizo |"
  echo "|---|---|---|---|"
  for name in "${names[@]}"; do
    folder=${folder_of[$name]}
    echo "| $folder | $(cell "$folder" guizo) | $(cell "$folder" rust) | $(awk -F '\t' -v crate="$folder" '$1 == crate && $2 == "guizo" { print $8 }' "$out/results.tsv") |"
  done
  for part in differences problems; do
    printf '\n### %s\n\n```\n' "${part^}"
    cat "$out/$part.txt"
    echo '```'
  done
} > "$out/summary.md"
cat "$out/summary.md"
if [ $problems -gt 0 ] && [ "${STACK_MEASURE:-}" != 1 ]; then
  echo "$problems problem(s)" >&2
  exit 1
fi
