#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Runs the schedule of rattle/bootstrap.sh with four additions: a wall clock budget, a record of
# what each stage cost in time and in memory, the ability to go on from where an earlier run
# stopped, and a way to give up early on a machine that is too slow to finish.
#
# It sources rattle/bootstrap/steps.sh and calls the same functions, in the same order, as the
# upstream script. It differs in what it keeps: upstream deletes every stage at the start, and this
# keeps a finished stage, and the work folder of an unfinished stage 1, while the sources are the
# same. rattle/reference/stage0/README.md documents that a run with the same WORK folder goes on
# from what is there. No theorem covers the resulting compiler, exactly as upstream says of its own.
#
# EXPERIMENTAL. An interrupted run leaves AnTT's cache as it was when the processes were stopped,
# and AnTT trusts its cache. Use a resumed run to measure. A compiler that you intend to trust
# should come from one uninterrupted run, compared with the checksum of a second one.
#
# Usage: bootstrap-resumable.sh
#   BUDGET_SECONDS        how long this run may work (default 18000)
#   RESERVE_SECONDS       do not start one of stages 2 to 5 with less than this left. Without it,
#                         each of them asks for one and a half times what it took in the first
#                         complete run: 3057, 609, 348 and 228 seconds
#   MINIMUM_SECONDS       do not start stage 0 or stage 1 with less than this left (default 60)
#   STAGE0_LIMIT_SECONDS  give up before stage 1 when stage 0, built from nothing, took longer
#                         than this (default 0, which never gives up)
#   MEMORY_INTERVAL       seconds between two readings of the memory while a stage runs (default 5)
#   GIVEN_COMPILER        a compiler that is already built. It builds stage 1 in the place of AnTT,
#                         as in upstream's `./bootstrap.sh COMPILER`, and it is then trusted. It has
#                         to lie outside rattle/build, where this script clears what is out of date
# Exit status: 0 the compiler is rattle/build/rattle; 75 the budget ran out and a later run can go
# on; 76 stage 0 was slower than its limit, so nothing after it was built; anything else is a
# failure.
set -euo pipefail

self=$(realpath "$0")
root=$(cd "$(dirname "$self")/../.." && pwd)

# Each stage runs this script again, so the path is made absolute before the folder changes.
given=${GIVEN_COMPILER:-}
if [ -n "$given" ]; then
  if [ ! -f "$given" ] || [ ! -x "$given" ]; then
    echo "error: GIVEN_COMPILER is not a program: $given" >&2
    exit 2
  fi
  given=$(realpath "$given")
  case $given in
    "$root"/rattle/build/*)
      echo "error: GIVEN_COMPILER is inside rattle/build, where this script clears what is out of date: $given" >&2
      exit 2 ;;
  esac
  export GIVEN_COMPILER=$given
fi

cd "$root/rattle"
record=build/guizo-bootstrap

# Cargo builds everything in stage 0 only when it has nothing from an earlier run. Only then does
# the time of stage 0 say how fast the machine is.
from_nothing=yes
if [ -d build/cargo ]; then from_nothing=no; fi
mkdir -p "$record"

# shellcheck source=/dev/null
source bootstrap/steps.sh
export ANTT_CACHE_DIR=$PWD/build/stage1/antt-cache

# steps.sh assigns "image" at its top level, where a linter that does not read it cannot see it. If
# a later upstream stops assigning it, fail here and say so.
# shellcheck disable=SC2154
image_file=${image:?bootstrap/steps.sh no longer sets image}

# The work of one stage, with the shell options of the upstream script. Each runs as its own
# process, so that it can be timed and stopped as a whole.
case ${1:-} in
  --stage0)
    # Upstream's options for a given compiler, since AnTT then does not build stage 1.
    if [ -n "$given" ]; then
      build_antt --config profile.release.lto=false --config profile.release.codegen-units=16
    else
      build_antt
    fi
    generate_sources
    bootstrap/mounts/generate.sh
    exit ;;
  --stage1)
    if [ -n "$given" ]; then
      compile "$given" build/stage1 compiler/cli/bootstrap
      link "$given" build/stage1 bootstrap
    else
      compile_with_antt build/stage1/bootstrap
    fi
    exit ;;
  --stage2)
    compile_with_prover build/stage1/bootstrap build/stage2
    build_image
    link build/stage1/bootstrap build/stage2 rattle --image "$image_file"
    exit ;;
  --stage3)
    optimize build/stage2/rattle build/stage3
    link build/stage2/rattle build/stage3 rattle --image "$image_file"
    exit ;;
  --stage4 | --stage5)
    stage=${1#--stage}
    optimize "build/stage$((stage - 1))/rattle" "build/stage$stage" -O3 --profile compiler/cli/rattle/profile.txt
    link "build/stage$((stage - 1))/rattle" "build/stage$stage" rattle --image "$image_file"
    exit ;;
  "") ;;
  *)
    echo "error: unknown argument $1" >&2
    exit 2 ;;
esac

budget=${BUDGET_SECONDS:-18000}
minimum=${MINIMUM_SECONDS:-60}
limit=${STAGE0_LIMIT_SECONDS:-0}
interval=${MEMORY_INTERVAL:-5}
started=$(date +%s)

# What stages 2 to 5 took in the first complete run, in seconds. The record of that run is
# guizo/measurements/bootstrap-run-50671801586.json.
measured=([2]=2038 [3]=406 [4]=232 [5]=152)

# reserve STAGE: the time that has to be left before one of stages 2 to 5 is started. A stage that
# the budget stops halfway is built again from nothing, so starting it without room is waste. The
# factor is what stage 1 cost more on the slowest machine seen so far: 16,432 against 11,061
# seconds, in guizo/measurements/bootstrap-run-50706143396.json.
reserve() { echo "${RESERVE_SECONDS:-$((measured[$1] * 3 / 2))}"; }

remaining() { echo $((budget - ($(date +%s) - started))); }

# One line per event: time, stage, seconds, outcome.
note() { printf '%s\t%s\t%s\t%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$1" "$2" "$3" | tee -a "$record/timings.tsv"; }

state() { printf '{"schema": 1, "state": "%s", "next": "%s", "sources": "%s"}\n' "$1" "$2" "$identity" > "$record/status.json"; }

# Where the kernel publishes its counters. The test of this script points it at a folder of its own.
proc=${GUIZO_PROC:-/proc}

# memory_now prints the memory available and the swap in use, in kB, or nothing where the kernel
# does not publish them.
memory_now() {
  awk '/^MemAvailable:/ { a = $2 } /^SwapTotal:/ { t = $2 } /^SwapFree:/ { f = $2 }
       END { if (a != "" && t != "" && f != "") print a, t - f }' "$proc/meminfo" 2> /dev/null || true
}

# counters_now prints three numbers that the kernel counts since it started: pages read from swap,
# pages written to swap, and microseconds in which some task waited for memory. A - stands for a
# number that the kernel does not publish.
counters_now() {
  local read_in written stalled
  read_in=$(awk '$1 == "pswpin" { print $2 }' "$proc/vmstat" 2> /dev/null) || read_in=
  written=$(awk '$1 == "pswpout" { print $2 }' "$proc/vmstat" 2> /dev/null) || written=
  stalled=$(sed -n 's/^some .* total=\([0-9][0-9]*\)$/\1/p' "$proc/pressure/memory" 2> /dev/null) || stalled=
  echo "${read_in:--} ${written:--} ${stalled:--}"
}

# watch_memory FILE keeps in FILE the least memory available and the most swap in use since it
# was started, in kB. It runs beside a stage and is stopped when the stage ends.
watch_memory() {
  local file=$1 low="" high="" available used
  while :; do
    read -r available used < <(memory_now) || true
    if [ -n "${available:-}" ]; then
      if [ -z "$low" ] || [ "$available" -lt "$low" ]; then low=$available; fi
      if [ -z "$high" ] || [ "$used" -gt "$high" ]; then high=$used; fi
      printf '%s\t%s\n' "$low" "$high" > "$file.new"
      mv "$file.new" "$file"
    fi
    sleep "$interval"
  done
}

# difference BEFORE AFTER [DIVISOR]
difference() { if [ "$1" = - ] || [ "$2" = - ]; then echo -; else echo $((($2 - $1) / ${3:-1})); fi; }

# memory_note STAGE AVAILABLE_AT_THE_START COUNTERS_AT_THE_START writes one line per stage in
# memory.tsv: time, stage, the memory available when it started, the least memory available and
# the most swap in use while it ran, all three in kB, then pages read from swap, pages written to
# swap and milliseconds in which some task waited for memory. A - stands for what was not read.
# steps.sh chooses how many jobs stage 1 runs from the memory available when it starts.
memory_note() {
  local low=- high=- read0 written0 stalled0 read1 written1 stalled1
  read -r read0 written0 stalled0 <<< "$3"
  read -r read1 written1 stalled1 < <(counters_now)
  if [ -s "$record/.memory" ]; then IFS=$'\t' read -r low high < "$record/.memory"; fi
  rm -f "$record/.memory" "$record/.memory.new"
  printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$1" "${2:--}" "$low" "$high" \
    "$(difference "$read0" "$read1")" "$(difference "$written0" "$written1")" "$(difference "$stalled0" "$stalled1" 1000)" \
    >> "$record/memory.tsv"
  echo "Memory of $1, in kB: ${2:--} available at the start, $low at the least, $high of swap in use at the most"
}

# The sources that the stages are built from. A changed tree, or an uncommitted change, starts over.
# So does another given compiler, and a run without one after a run with one.
identity=$(git -C "$root" rev-parse HEAD:rattle HEAD:antt HEAD:x86-model | sha256sum | cut -c1-32)
given_sum=
if [ -n "$given" ]; then
  given_sum=$(sha256sum < "$given" | cut -d' ' -f1)
  identity=$identity-given-${given_sum:0:32}
fi
[ -z "$(git -C "$root" status --porcelain -- rattle antt x86-model)" ] || identity=uncommitted-$started

finished() { [ "$(cat "$record/done-stage$1" 2> /dev/null)" = "$identity" ]; }

watcher=
stop_watcher() {
  [ -n "$watcher" ] || return 0
  kill "$watcher" 2> /dev/null || true
  wait "$watcher" 2> /dev/null || true
  watcher=
}
trap stop_watcher EXIT

# run_stage NUMBER MINIMUM: runs a stage inside what is left of the budget. It leaves the seconds
# that the stage took in "took".
took=0
run_stage() {
  local stage=$1 left from status=0 available counters
  left=$(remaining)
  if [ "$left" -lt "$2" ]; then
    note "stage$stage" 0 "deferred with ${left}s left"
    state interrupted "stage$stage"
    exit 75
  fi
  echo "Stage $stage"
  from=$(date +%s)
  available=$(memory_now | cut -d' ' -f1)
  counters=$(counters_now)
  rm -f "$record/.memory" "$record/.memory.new"
  watch_memory "$record/.memory" > /dev/null 2>&1 &
  watcher=$!
  timeout --signal=TERM --kill-after=120 "$left" "$self" "--stage$stage" || status=$?
  stop_watcher
  took=$(($(date +%s) - from))
  memory_note "stage$stage" "$available" "$counters"
  case $status in
    0) note "stage$stage" "$took" finished ;;
    124 | 137)
      note "stage$stage" "$took" interrupted
      state interrupted "stage$stage"
      exit 75 ;;
    *)
      note "stage$stage" "$took" "failed with status $status"
      state failed "stage$stage"
      exit "$status" ;;
  esac
}

[ -z "$given" ] || note given-compiler 0 "$given_sum"

# Stage 1 keeps its work folder while the sources are the same. A later stage is kept only whole.
if [ "$(cat build/stage1/.guizo-sources 2> /dev/null)" != "$identity" ]; then
  rm -rf build/stage1 "$record"/done-stage*
  mkdir -p build/stage1
  echo "$identity" > build/stage1/.guizo-sources
  note stage1-work 0 fresh
else
  note stage1-work 0 kept
fi
first=1
while [ "$first" -le 5 ] && finished "$first"; do first=$((first + 1)); done
for stage in 2 3 4 5; do
  if [ "$stage" -ge "$first" ]; then
    rm -rf "build/stage$stage" "$record/done-stage$stage"
    mkdir -p "build/stage$stage"
  fi
done
rm -f build/rattle
note plan 0 "starting at stage $first"

# Stage 0 runs every time: it is incremental, and the later stages need what it writes.
run_stage 0 "$minimum"

# A machine that is slow in stage 0 is slow in stage 1, which is most of the work, and a run that
# cannot finish inside the limit of the job costs hours to say so. Giving up here costs minutes.
if [ "$limit" -gt 0 ] && [ "$from_nothing" = yes ] && [ "$first" = 1 ] && [ "$took" -gt "$limit" ]; then
  note slow-machine "$took" "stage 0 took more than the limit of ${limit}s, so the run stops before stage 1"
  state slow stage1
  exit 76
fi

for stage in 1 2 3 4 5; do
  [ "$stage" -ge "$first" ] || continue
  if [ "$stage" = 1 ]; then run_stage 1 "$minimum"; else run_stage "$stage" "$(reserve "$stage")"; fi
  echo "$identity" > "$record/done-stage$stage"
done

diff --recursive --brief build/stage4 build/stage5
install build/stage5/rattle build/rattle
sha256sum build/rattle | tee "$record/rattle.sha256"
note finish "$(($(date +%s) - started))" "stages 4 and 5 are equal"
state complete none
echo "The compiler is build/rattle, and no theorem covers it."
