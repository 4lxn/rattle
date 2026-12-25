#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Proves Guizo's own programs, which are in guizo/programs, with a compiler that an earlier run of
# this fork built.
#
# Nothing here builds the compiler. The script takes it as a file, and uses it only when its sha256
# is the one in RECORD, which is this fork's record of that compiler. The verdict comes from the
# checker inside it, and not from the sources of antt/ at this commit.
#
# A first build spends most of its time on Rattle's own library, whose proofs each module checks
# again. Bazel keeps what it checked in CACHE_FOLDER, and a later build of the same library takes it
# from there. So whoever can write to that folder can have a false claim accepted: a run may only
# take it from a run that it trusts as much as itself. That it pays to keep it between runs was shown
# by CS21B043/setup-rattle.
#
# `key` prints what that folder depends on: a name for the compiler and the library, and one for
# what the programs use of the library. The folder is worth keeping while both are the same, and
# still of use while the first one is. The third name is of the programs and of this script. While
# it and the first one are the same, a program that a run proved is still what these sources say.
#
# Usage: programs.sh key [PROGRAMS_FOLDER [RECORD]]
#        programs.sh prove PATH_TO_COMPILER OUTPUT_FOLDER CACHE_FOLDER [PROGRAMS_FOLDER [RECORD]]
set -euo pipefail

usage="usage: programs.sh key [PROGRAMS_FOLDER [RECORD]]
       programs.sh prove PATH_TO_COMPILER OUTPUT_FOLDER CACHE_FOLDER [PROGRAMS_FOLDER [RECORD]]"
here=$(cd "$(dirname "$0")" && pwd)
command=${1:?$usage}
shift
case $command in
  key) ;;
  prove)
    compiler=$(realpath "${1:?$usage}")
    mkdir -p "${2:?$usage}" "${3:?$usage}"
    out=$(realpath "$2")
    cache=$(realpath "$3")
    shift 3
    ;;
  *) echo "$usage" >&2 && exit 2 ;;
esac
programs=$(realpath "${1:-$here/../programs}")
record=$(realpath "${2:-$here/../measurements/compiler-correction-run-51764204472.json}")
rattle=$(realpath "$programs/../../rattle")
wanted=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["compiler"]["sha256"])' "$record")
[[ $wanted =~ ^[0-9a-f]{64}$ ]] || { echo "error: $record has no sha256 of a compiler" >&2 && exit 1; }

# key: the folders that a program outside Rattle's can use, as git names their contents.
if [ "$command" = key ]; then
  library=$(
    echo "$wanted"
    for folder in antt/lib rattle/antt rattle/bazel rattle/examples/zlib rattle/library rattle/logic; do
      git -C "$rattle/.." rev-parse --verify "HEAD:$folder"
    done
  )
  uses=$(cd "$programs" && find . \( -name BUILD.bazel -o -name MODULE.bazel -o -name .bazelversion \) -type f |
    LC_ALL=C sort | xargs cat)
  sources=$(git -C "$programs" rev-parse --verify "HEAD:./" && sha256sum < "$0")
  echo "library=$(sha256sum <<< "$library" | cut -c 1-16)"
  echo "uses=$(sha256sum <<< "$uses" | cut -c 1-16)"
  echo "programs=$(sha256sum <<< "$sources" | cut -c 1-16)"
  exit
fi

work=$(mktemp -d)
trap 'rm -rf "${work:?}"' EXIT
failures=0
for file in facts.tsv steps.tsv failures.txt; do : > "$out/$file"; done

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

# told FILE: prints the end of what a step printed. No line of it is a command to the forge.
told() {
  local token
  token=$(od -An -N16 -tx1 /dev/urandom | tr -d ' \n')
  echo "::stop-commands::$token"
  tail -n 400 "$1"
  echo "::$token::"
}

# step NAME COMMAND...: runs the command in the folder of the programs, and ends with its exit
# status. What it printed goes to NAME.out and NAME.log. steps.tsv gets a line with the seconds that
# it took, its exit status, and the two numbers of watch_memory.
step() {
  local step=$1 status=0 low=- high=- began watcher
  shift
  echo "== $step: $*"
  rm -f "${work:?}/memory"
  watch_memory "$work/memory" > /dev/null 2>&1 &
  watcher=$!
  began=$(date +%s)
  (cd "$programs" && "$@") > "$out/$step.out" 2> "$out/$step.log" || status=$?
  kill "$watcher"
  wait "$watcher" 2> /dev/null || true
  if [ -f "$work/memory" ]; then read -r low high < "$work/memory"; fi
  printf '%s\t%s\t%s\t%s\t%s\n' "$step" "$(($(date +%s) - began))" "$status" "$low" "$high" >> "$out/steps.tsv"
  told "$out/$step.log"
  echo "== $step: exit status $status"
  return "$status"
}

found=$(sha256sum "$compiler" | cut -d ' ' -f 1)
if [ "$found" != "$wanted" ]; then
  echo "error: the sha256 of the compiler is $found, and the record has $wanted" >&2
  exit 1
fi
install -D -m 755 "$compiler" "$rattle/build/rattle"
fact compiler_sha256 "$found"
fact cache_before_mib "$(du -sm "$cache" | cut -f 1)"

# first_error LOG: prints the first error of the compiler in what Bazel printed.
first_error() {
  awk '/^error/ { count++ } count && /^(ERROR|INFO|WARNING|Target|Use )/ { exit } count == 1' "$1"
}

# refused MISTAKE: puts the mistake in the program, asks for a proof of it, and takes the mistake
# out again. The build has to end as a refusal does, and its first error has to say what the file of
# the mistake says after "Refused with", or something else was refused.
refused() {
  local folder name reason status=0
  folder=$(dirname "$(dirname "$1")")
  name=mistake-$(basename "$1" .diff)
  reason=$(sed -n 's/^Refused with: //p' "$1")
  if [ -z "$reason" ]; then
    fail "$name does not say what it is refused with"
    return
  fi
  # The dry run is there because patch leaves files behind for a change that does not fit.
  if ! patch --dry-run --fuzz=0 -s -p1 -d "$folder" < "$1"; then
    fail "$name does not fit the program"
    return
  fi
  patch --fuzz=0 --no-backup-if-mismatch -s -p1 -d "$folder" < "$1"
  step "$name" bazel build --disk_cache="$cache" //... || status=$?
  patch --fuzz=0 --no-backup-if-mismatch -s -R -p1 -d "$folder" < "$1"
  first_error "$out/$name.log" > "$out/$name.first-error.txt"
  if [ "$status" -ne 1 ]; then
    fail "a refusal ends the build with the exit status 1, and with $name it ended with $status"
  elif ! grep -qF -- "$reason" "$out/$name.first-error.txt"; then
    fail "the first error with $name does not say: $reason"
  else
    refusals=$((refusals + 1))
  fi
}

# after_the_proof: what the proved programs do, and what the proof is worth.
after_the_proof() {
  local mistake program
  for program in check_windows_paths print_sha256 report_host report_usage read_to_agent read_from_agent \
    write_to_agent write_from_agent run_with_limit keep_registry print_matching_lines; do
    install -D -m 755 "$programs/bazel-bin/$program/$program" "$out/bin/$program"
    fact "${program}_sha256" "$(sha256sum "$out/bin/$program" | cut -d ' ' -f 1)"
  done
  step same-answers python3 -W error "$here/../tools/run.py" --root "$rattle/.." same-answers "$out/bin/check_windows_paths" ||
    fail "the program and the Python version of its rule do not give the same answers"
  told "$out/same-answers.out"
  step same-digests python3 -W error "$here/../tools/run.py" --root "$rattle/.." same-digests "$out/bin/print_sha256" ||
    fail "print_sha256 and the hashlib of Python do not give the same digests"
  told "$out/same-digests.out"
  step same-lines python3 -W error "$here/../tools/run.py" --root "$rattle/.." same-lines "$out/bin/print_matching_lines" ||
    fail "print_matching_lines and grep do not print the same lines"
  told "$out/same-lines.out"
  step pattern-tests bazel test --disk_cache="$cache" --test_output=errors //coilregex:coilregex_test ||
    fail "a test of the library coilregex failed"
  told "$out/pattern-tests.out"
  # The library came with tests of its own. They run its code, which a proof does not do.
  step vectors bazel test --disk_cache="$cache" --test_output=all //sha256:vectors ||
    fail "a test of the library sha256 failed"
  told "$out/vectors.out"
  # The program in Rust is only here to compare. Cargo.lock has the digest of each crate that it takes.
  step sysinfo cargo build --release --locked --manifest-path "$programs/report_host/original/Cargo.toml" \
    --target-dir "$work/sysinfo" || fail "the program that asks sysinfo was not built"
  step same-facts python3 -W error "$here/../tools/run.py" --root "$rattle/.." same-facts "$out/bin/report_host" \
    "$out/bin/report_usage" "$work/sysinfo/release/report_host_sysinfo" ||
    fail "report_host and report_usage do not say the same as sysinfo"
  told "$out/same-facts.out"
  step host-facts bazel test --disk_cache="$cache" --test_output=errors //host_facts:host_facts_test ||
    fail "a test of the library host_facts failed"
  told "$out/host-facts.out"
  # It builds the program in Rust that is beside it, and asks both builds.
  step same-messages bash "$programs/read_messages/compare.sh" "$programs" ||
    fail "the programs for messages and the one in Rust do not give the same answers"
  told "$out/same-messages.out"
  step message-tests bazel test --disk_cache="$cache" --test_output=errors //messages:messages_test \
    //postcard:postcard_test //coilproto:coilproto_test //coilson:coilson_test ||
    fail "a test of the libraries for messages failed"
  told "$out/message-tests.out"
  # It starts some hundred commands under run_with_limit, and the same ones under timeout and flock.
  step same-limits python3 -W error "$here/../tools/run.py" --root "$rattle/.." same-limits "$out/bin/run_with_limit" ||
    fail "run_with_limit does not do with a command what timeout does"
  told "$out/same-limits.out"
  step time-limit bazel test --disk_cache="$cache" --test_output=errors //time_limit:time_limit_test ||
    fail "a test of the library time_limit failed"
  told "$out/time-limit.out"
  # It builds the program in Rust that is beside it. At the end it kills the proved one while it saves.
  step same-registry bash "$programs/keep_registry/compare.sh" "$programs" ||
    fail "keep_registry and the program in Rust do not leave the same registry"
  told "$out/same-registry.out"
  step machines bazel test --disk_cache="$cache" --test_output=errors //machines:machines_test ||
    fail "a test of the library machines failed"
  told "$out/machines.out"
  for mistake in "$programs"/*/mistakes/*.diff; do
    [ ! -f "$mistake" ] || refused "$mistake"
  done
  fact mistakes_refused "$refusals"
  [ "$refusals" -gt 0 ] || fail "no mistake was refused, so nothing here shows that the proof says anything"
}

refusals=0
# A crate has a target NAME.dev, which prints each goal that is still open. It gives no verdict.
if step prove bazel build --keep_going --disk_cache="$cache" --profile="$out/prove.profile.gz" //...; then
  after_the_proof
else
  fail "the programs were not proved"
  (cd "$programs" && bazel query 'filter("\.dev$", //...)' 2> /dev/null) > "$work/open" || true
  while read -r target; do
    name=${target##*:}
    step "$name" bazel run --disk_cache="$cache" "$target" || true
    told "$out/$name.out"
  done < "$work/open"
fi
fact cache_after_mib "$(du -sm "$cache" | cut -f 1)"

{
  echo "### Guizo's own programs"
  echo
  if [ "$failures" -eq 0 ]; then
    echo "Every one is proved. The proof refused each of the $refusals mistakes that were put in them."
  else
    sed 's/^/- /' "$out/failures.txt"
  fi
  echo
  echo '| Step | Seconds | Exit status | Least memory available, kB | Most swap in use, kB |'
  echo '|---|---|---|---|---|'
  sed 's/\t/ | /g; s/^/| /; s/$/ |/' "$out/steps.tsv"
  echo
  sed 's/\t/: /; s/^/- /' "$out/facts.tsv"
} > "$out/summary.md"
[ "$failures" -eq 0 ]
