#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Runs one part of the two test commands that rattle/README.md gives under "Testing", with a
# compiler that an earlier run of this fork built, and keeps what Bazel said of each target.
#
# The README gives them 12 cores, 32 GiB of memory and more than two hours. A free machine of the
# forge has 4 cores and 16 GiB, and a job there ends after six hours. So the commands are cut into
# parts, and each part runs on a machine of its own. No target is left out by the cut: a part that
# does not take a folder of its own takes what the others leave, so a folder that a later commit adds
# falls in one of them. The selftest checks that.
#
# Nothing here builds the compiler. The script takes it as a file, and uses it only when its sha256
# is the one in RECORD, which is this fork's record of that compiler.
#
# A test that fails is an answer, and the script records it and ends with 0. It ends with another
# status when Bazel did not get to the end, because then there is no answer for some of the targets.
#
# The tests run programs that nobody proved, so this belongs on a machine that is thrown away.
#
# Usage: original-tests.sh parts [NAME...]
#        original-tests.sh run PATH_TO_COMPILER OUTPUT_FOLDER PART MINUTES [RATTLE_FOLDER [RECORD]]
set -euo pipefail

usage="usage: original-tests.sh parts [NAME...]
       original-tests.sh run PATH_TO_COMPILER OUTPUT_FOLDER PART MINUTES [RATTLE_FOLDER [RECORD]]"
here=$(cd "$(dirname "$0")" && pwd)
command=${1:?$usage}
shift

# The parts: a name, the command of the README that it belongs to, and the targets that it takes.
parts() {
  cat << 'END'
rest	tests	//... -//compiler/... -//examples/... -//library/... -//tests/...
compiler	tests	//compiler/... -//compiler/backend/... -//compiler/proving/...
compiler-backend	tests	//compiler/backend/...
compiler-proving	tests	//compiler/proving/...
examples	tests	//examples/...
library	tests	//library/...
tests	tests	//tests/... -//tests/dialect/... -//tests/language/... -//tests/programs/...
tests-dialect	tests	//tests/dialect/...
tests-language	tests	//tests/language/...
tests-programs	tests	//tests/programs/...
proved	proofs	//compiler:proved
verdicts	proofs	//compiler:verdicts
END
}

# part_field NAME NUMBER: a field of the part of that name, or nothing.
part_field() { parts | awk -F '\t' -v name="$1" -v field="$2" '$1 == name { print $field }'; }

case $command in
  parts)
    # The names, as a list in JSON. Without a name, all of them.
    if [ "$#" -eq 0 ]; then
      # shellcheck disable=SC2046 # Each name is a word.
      set -- $(parts | cut -f 1)
    fi
    list=""
    for name; do
      if [ -z "$(part_field "$name" 1)" ]; then
        echo "error: there is no part called $name" >&2
        exit 2
      fi
      list="$list${list:+,}\"$name\""
    done
    echo "[$list]"
    exit 0
    ;;
  run) ;;
  *)
    echo "$usage" >&2
    exit 2
    ;;
esac

compiler=${1:?$usage}
out=${2:?$usage}
part=${3:?$usage}
minutes=${4:?$usage}
rattle=${5:-$here/../../rattle}
record=${6:-$here/../measurements/bootstrap-run-50748933656.json}

kind=$(part_field "$part" 2)
if [ -z "$kind" ]; then
  echo "error: there is no part called $part" >&2
  exit 2
fi
if ! [[ $minutes =~ ^[1-9][0-9]*$ ]]; then
  echo "error: $minutes is not a number of minutes" >&2
  exit 2
fi
read -r -a targets <<< "$(part_field "$part" 3)"
# As the README gives them. Nothing is checked off by the first: `off` is also what Bazel takes when
# nobody says anything, and it means that no proof is taken from a store of proofs.
options=()
if [ "$kind" = tests ]; then options=(--define checked=off); fi

rattle=$(cd "$rattle" && pwd)
mkdir -p "$out"
out=$(cd "$out" && pwd)
: > "$out/facts.tsv"

# fact NAME VALUE
fact() { printf '%s\t%s\n' "$1" "$2" >> "$out/facts.tsv"; }

# watch_memory FILE keeps in FILE the least memory available and the most swap in use since it was
# started, in kB. It runs beside Bazel and is stopped when Bazel ends.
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

wanted=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1], encoding="utf-8"))["compiler"]["sha256"])' "$record")
found=$(sha256sum "$compiler" | cut -d ' ' -f 1)
if [ "$found" != "$wanted" ]; then
  echo "error: the sha256 of the compiler is $found, and the record has $wanted" >&2
  exit 1
fi
install -D -m 755 "$compiler" "$rattle/build/rattle"

fact part "$part"
fact kind "$kind"
fact targets "${targets[*]}"
fact compiler_sha256 "$found"
fact commit "$(git -C "$rattle" rev-parse HEAD 2> /dev/null || echo unknown)"
fact bazel "$(cd "$rattle" && bazel --version)"
fact cores "$(nproc)"

watch_memory "$out/memory" > /dev/null 2>&1 &
watcher=$!
began=$(date +%s)
status=0
# The signal is the one of Ctrl-C, so that Bazel ends what it runs and says what it did not get to.
(cd "$rattle" && timeout --signal=INT --kill-after=600 "${minutes}m" \
  bazel test "${options[@]}" --build_event_json_file="$out/events.json" --profile="$out/profile.gz" \
  --color=no --curses=no --show_progress_rate_limit=60 -- "${targets[@]}") > "$out/log" 2>&1 || status=$?
took=$(($(date +%s) - began))
kill "$watcher"
wait "$watcher" 2> /dev/null || true

fact seconds "$took"
fact exit_status "$status"
if [ -f "$out/memory" ]; then
  read -r low high < "$out/memory"
  rm "$out/memory"
  fact least_memory_available_kb "$low"
  fact most_swap_used_kb "$high"
fi

# No line of what Bazel printed is a command to the forge.
token=$(od -An -N16 -tx1 /dev/urandom | tr -d ' \n')
echo "::stop-commands::$token"
tail -n 300 "$out/log"
echo "::$token::"
echo "== $part: exit status $status after $took seconds"

# 0: all passed. 1: a target could not be built. 3: a test failed. 4: there is no test among the
# targets, which is so for `verdicts`. Any other status is of a Bazel that stopped on the way.
case $status in
  0 | 1 | 3 | 4) ;;
  *)
    echo "error: Bazel did not get to the end of $part" >&2
    exit 1
    ;;
esac
