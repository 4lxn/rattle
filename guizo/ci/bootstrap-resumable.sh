#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Runs the schedule of rattle/bootstrap.sh with three additions: a wall clock budget, a record of
# what each stage cost, and the ability to go on from where an earlier run stopped.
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
#   BUDGET_SECONDS   how long this run may work (default 18000)
#   RESERVE_SECONDS  do not start one of stages 2 to 5 with less than this left (default 1800)
# Exit status: 0 the compiler is rattle/build/rattle; 75 the budget ran out and a later run can go
# on; anything else is a failure.
set -euo pipefail

self=$(realpath "$0")
root=$(cd "$(dirname "$self")/../.." && pwd)
cd "$root/rattle"
record=build/guizo-bootstrap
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
    build_antt
    generate_sources
    bootstrap/mounts/generate.sh
    exit ;;
  --stage1)
    compile_with_antt build/stage1/bootstrap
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
reserve=${RESERVE_SECONDS:-1800}
started=$(date +%s)

remaining() { echo $((budget - ($(date +%s) - started))); }

# One line per event: time, stage, seconds, outcome.
note() { printf '%s\t%s\t%s\t%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$1" "$2" "$3" | tee -a "$record/timings.tsv"; }

state() { printf '{"schema": 1, "state": "%s", "next": "%s", "sources": "%s"}\n' "$1" "$2" "$identity" > "$record/status.json"; }

# The sources that the stages are built from. A changed tree, or an uncommitted change, starts over.
identity=$(git -C "$root" rev-parse HEAD:rattle HEAD:antt HEAD:x86-model | sha256sum | cut -c1-32)
[ -z "$(git -C "$root" status --porcelain -- rattle antt x86-model)" ] || identity=uncommitted-$started

finished() { [ "$(cat "$record/done-stage$1" 2> /dev/null)" = "$identity" ]; }

# run_stage NUMBER MINIMUM: runs a stage inside what is left of the budget.
run_stage() {
  local stage=$1 left from status=0
  left=$(remaining)
  if [ "$left" -lt "$2" ]; then
    note "stage$stage" 0 "deferred with ${left}s left"
    state interrupted "stage$stage"
    exit 75
  fi
  echo "Stage $stage"
  from=$(date +%s)
  timeout --signal=TERM --kill-after=120 "$left" "$self" "--stage$stage" || status=$?
  case $status in
    0) note "stage$stage" "$(($(date +%s) - from))" finished ;;
    124 | 137)
      note "stage$stage" "$(($(date +%s) - from))" interrupted
      state interrupted "stage$stage"
      exit 75 ;;
    *)
      note "stage$stage" "$(($(date +%s) - from))" "failed with status $status"
      state failed "stage$stage"
      exit "$status" ;;
  esac
}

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
run_stage 0 60
for stage in 1 2 3 4 5; do
  [ "$stage" -ge "$first" ] || continue
  if [ "$stage" = 1 ]; then run_stage 1 60; else run_stage "$stage" "$reserve"; fi
  echo "$identity" > "$record/done-stage$stage"
done

diff --recursive --brief build/stage4 build/stage5
install build/stage5/rattle build/rattle
sha256sum build/rattle | tee "$record/rattle.sha256"
note finish "$(($(date +%s) - started))" "stages 4 and 5 are equal"
state complete none
echo "The compiler is build/rattle, and no theorem covers it."
