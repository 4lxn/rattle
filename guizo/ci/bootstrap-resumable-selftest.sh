#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Tests bootstrap-resumable.sh itself. It copies the script into small repositories whose
# rattle/bootstrap/steps.sh is a stand-in: each function of the upstream schedule writes one small
# file, and waits or fails when the case asks for it. So the test runs what the script adds to the
# schedule and nothing of the build: the budget, the reserve of each stage, going on from a saved
# state, the record of the memory, giving up on a slow machine and starting from a compiler that is
# already built. No compiler is needed, so this runs in the fast checks.
# Usage: bootstrap-resumable-selftest.sh
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

fail() {
  echo "error: $1" >&2
  exit 1
}

# repository NAME
# Writes a repository with the three source folders, the script and the stand-in for the schedule,
# and beside it a folder that stands for /proc.
repository() {
  local at=$work/$1
  mkdir -p "$at/guizo/ci" "$at/rattle/bootstrap/mounts" "$at/antt" "$at/x86-model" "$at.proc/pressure"
  cp "$here/bootstrap-resumable.sh" "$at/guizo/ci/"
  echo /build > "$at/rattle/.gitignore"
  echo sources > "$at/antt/file"
  echo sources > "$at/x86-model/file"
  cat > "$at/rattle/bootstrap/steps.sh" << 'EOF'
# A stand-in for the upstream schedule. WAIT_STAGEn makes stage n last that many seconds, and
# FAIL_STAGEn makes it end with that status. DIFFER makes stages 4 and 5 come out different. DIP
# makes the machine run short of memory, and swap, for that many seconds of stage 1.
image=build/cargo/image
behave() {
  local wait=WAIT_STAGE$1 fail=FAIL_STAGE$1
  sleep "${!wait:-0}"
  [ -z "${!fail:-}" ] || exit "${!fail}"
}
build_antt() {
  behave 0
  mkdir -p build/cargo
  echo "antt${*:+ $*}" > build/cargo/antt
}
compile() {
  behave 1
  echo "unit of $("$1") for $3" > "$2/unit"
}
generate_sources() { :; }
compile_with_antt() {
  behave 1
  if [ -n "${DIP:-}" ]; then
    sed -i 's/^MemAvailable: .*/MemAvailable: 100 kB/; s/^SwapFree: .*/SwapFree: 150 kB/' "$GUIZO_PROC/meminfo"
    printf 'pswpin 27\npswpout 49\n' > "$GUIZO_PROC/vmstat"
    echo 'some avg10=0.00 avg60=0.00 avg300=0.00 total=9000' > "$GUIZO_PROC/pressure/memory"
    sleep "$DIP"
    sed -i 's/^MemAvailable: .*/MemAvailable: 700 kB/; s/^SwapFree: .*/SwapFree: 300 kB/' "$GUIZO_PROC/meminfo"
  fi
  echo bootstrap > "$1"
}
compile_with_prover() {
  behave 2
  echo unit > "$2/unit"
}
build_image() { echo image > "$image"; }
optimize() {
  behave "${2#build/stage}"
  echo unit > "$2/unit"
}
link() { if [ -n "${DIFFER:-}" ]; then echo "$2" > "$2/$3"; else echo compiler > "$2/$3"; fi; }
EOF
  printf '#!/usr/bin/env bash\n' > "$at/rattle/bootstrap/mounts/generate.sh"
  chmod +x "$at/rattle/bootstrap/mounts/generate.sh" "$at/guizo/ci/bootstrap-resumable.sh"
  printf 'MemTotal: 1000 kB\nMemAvailable: 800 kB\nSwapTotal: 500 kB\nSwapFree: 400 kB\n' > "$at.proc/meminfo"
  printf 'pswpin 7\npswpout 9\n' > "$at.proc/vmstat"
  printf 'some avg10=0.00 avg60=0.00 avg300=0.00 total=5000\nfull avg10=0.00 avg60=0.00 avg300=0.00 total=1000\n' \
    > "$at.proc/pressure/memory"
  git -C "$at" init --quiet
  commit "$1" sources
}

# commit NAME MESSAGE: commits everything in the repository NAME, whoever runs the test.
commit() {
  git -C "$work/$1" -c core.autocrlf=false add .
  git -C "$work/$1" -c core.autocrlf=false -c user.name=test -c user.email=test@example.com commit --quiet -m "$2"
}

# run NAME [VARIABLE=VALUE...]
# Runs the script in the repository NAME. Leaves its exit status in "status" and its words in
# NAME.out.
status=0
run() {
  local name=$1
  shift
  status=0
  env GUIZO_PROC="$work/$name.proc" MEMORY_INTERVAL=0.2 MINIMUM_SECONDS=1 "$@" \
    "$work/$name/guizo/ci/bootstrap-resumable.sh" > "$work/$name.out" 2>&1 || status=$?
}

# expect_status NAME STATUS WHAT
expect_status() {
  [ "$status" = "$2" ] || { cat "$work/$1.out" >&2; fail "$3: the script must end with $2, and it ended with $status"; }
}

# events NAME COUNT: the stage and the outcome of the last COUNT events of the record, one a line.
events() { tail -n "$2" "$work/$1/rattle/build/guizo-bootstrap/timings.tsv" | cut -f2,4 | tr '\t' ' '; }

# expect_events NAME WHAT LINE...
expect_events() {
  local name=$1 what=$2 wanted got
  shift 2
  wanted=$(printf '%s\n' "$@")
  got=$(events "$name" "$#")
  [ "$got" = "$wanted" ] || fail "$what: the record must end with [$wanted] and it ends with [$got]"
  echo "ok: $what"
}

# expect_state NAME STATE NEXT
expect_state() {
  grep -q "\"state\": \"$2\", \"next\": \"$3\"" "$work/$1/rattle/build/guizo-bootstrap/status.json" \
    || fail "the state of '$1' must be $2 with $3 next, and it is $(cat "$work/$1/rattle/build/guizo-bootstrap/status.json")"
}

# memory NAME STAGE: what the last line of that stage says in the record of the memory.
memory() { grep -P "\t$2\t" "$work/$1/rattle/build/guizo-bootstrap/memory.tsv" | tail -n 1 | cut -f3- | tr '\t' ' '; }

# A run from nothing builds every stage, compares stages 4 and 5 and records the memory.
repository whole
run whole DIP=2
expect_status whole 0 "a run from nothing"
expect_events whole "a run from nothing builds every stage" "stage1-work fresh" "plan starting at stage 1" \
  "stage0 finished" "stage1 finished" "stage2 finished" "stage3 finished" "stage4 finished" "stage5 finished" \
  "finish stages 4 and 5 are equal"
expect_state whole complete none
[ -f "$work/whole/rattle/build/rattle" ] || fail "a complete run must install the compiler"
grep -q -E '^[0-9a-f]{64} [ *]build/rattle$' "$work/whole/rattle/build/guizo-bootstrap/rattle.sha256" \
  || fail "a complete run must write the checksum"
[ "$(wc -l < "$work/whole/rattle/build/guizo-bootstrap/memory.tsv")" = 6 ] || fail "the record of the memory must have one line a stage"
[ "$(memory whole stage0)" = "800 800 100 0 0 0" ] || fail "the memory of a quiet stage is wrong: $(memory whole stage0)"
[ "$(memory whole stage1)" = "800 100 350 20 40 4" ] || fail "the memory of a stage that swapped is wrong: $(memory whole stage1)"
[ "$(memory whole stage2)" = "700 700 200 0 0 0" ] || fail "the memory of the stage after it is wrong: $(memory whole stage2)"
echo "ok: the memory of each stage is recorded"

# A second run on the same sources builds none of stages 1 to 5.
run whole
expect_status whole 0 "a run on a complete state"
expect_events whole "a complete state is kept" "stage1-work kept" "plan starting at stage 6" "stage0 finished" \
  "finish stages 4 and 5 are equal"

# Each of stages 2 to 5 waits for its own reserve. The state says that the stage before is done.
reserve_of() {
  local stage=$1 short=$2 enough=$3
  rm "$work/whole/rattle/build/guizo-bootstrap/done-stage$stage"
  run whole BUDGET_SECONDS="$short"
  expect_status whole 75 "stage $stage with $short seconds"
  events whole 1 | grep -q "^stage$stage deferred with [0-9]*s left$" || fail "stage $stage must be deferred with $short seconds left"
  expect_state whole interrupted "stage$stage"
  run whole BUDGET_SECONDS="$enough"
  expect_status whole 0 "stage $stage with $enough seconds"
  expect_state whole complete none
  echo "ok: stage $stage is deferred with $short seconds and started with $enough"
}
reserve_of 2 3050 3200
reserve_of 3 600 760
reserve_of 4 340 500
reserve_of 5 220 380

# RESERVE_SECONDS replaces the reserve of every stage.
rm "$work/whole/rattle/build/guizo-bootstrap/done-stage2"
run whole BUDGET_SECONDS=100 RESERVE_SECONDS=10
expect_status whole 0 "a reserve given by the caller"
expect_events whole "a reserve given by the caller replaces the measured ones" "stage1-work kept" "plan starting at stage 2" \
  "stage0 finished" "stage2 finished" "stage3 finished" "stage4 finished" "stage5 finished" "finish stages 4 and 5 are equal"

# Changed sources start over.
echo change > "$work/whole/rattle/file"
commit whole change
run whole
expect_status whole 0 "a run on changed sources"
expect_events whole "changed sources start over" "stage1-work fresh" "plan starting at stage 1" "stage0 finished" \
  "stage1 finished" "stage2 finished" "stage3 finished" "stage4 finished" "stage5 finished" "finish stages 4 and 5 are equal"

# A stage that the budget stops is recorded as interrupted, and a later run goes on from it.
repository stopped
run stopped BUDGET_SECONDS=8 WAIT_STAGE1=60
expect_status stopped 75 "a stage that outlasts the budget"
expect_events stopped "the budget stops a stage" "stage1-work fresh" "plan starting at stage 1" "stage0 finished" \
  "stage1 interrupted"
expect_state stopped interrupted stage1
run stopped
expect_status stopped 0 "the run after an interrupted one"
expect_events stopped "a later run goes on from the interrupted stage" "stage1-work kept" "plan starting at stage 1" \
  "stage0 finished" "stage1 finished" "stage2 finished" "stage3 finished" "stage4 finished" "stage5 finished" \
  "finish stages 4 and 5 are equal"

# A machine that is slower in stage 0 than the limit is given up before stage 1, but only when
# stage 0 was built from nothing.
repository slow
run slow STAGE0_LIMIT_SECONDS=1 WAIT_STAGE0=3
expect_status slow 76 "a slow stage 0 from nothing"
expect_events slow "a slow machine is given up before stage 1" "stage1-work fresh" "plan starting at stage 1" \
  "stage0 finished" "slow-machine stage 0 took more than the limit of 1s, so the run stops before stage 1"
expect_state slow slow stage1
[ ! -e "$work/slow/rattle/build/stage1/bootstrap" ] || fail "a run that gives up must not build stage 1"
run slow STAGE0_LIMIT_SECONDS=1 WAIT_STAGE0=3
expect_status slow 0 "a slow stage 0 on what an earlier run left"
echo "ok: the limit counts only when stage 0 was built from nothing"
repository quick
run quick STAGE0_LIMIT_SECONDS=30
expect_status quick 0 "a stage 0 inside its limit"
echo "ok: a machine inside the limit goes on"

# A stage that fails ends the run with its status.
repository failing
run failing FAIL_STAGE2=7
expect_status failing 7 "a stage that fails"
expect_events failing "a failure is recorded with its status" "stage1 finished" "stage2 failed with status 7"
expect_state failing failed stage2

# Stages 4 and 5 that differ are a failure, and no compiler is installed.
repository differing
run differing DIFFER=1
[ "$status" != 0 ] || fail "stages 4 and 5 that differ must fail the run"
[ ! -e "$work/differing/rattle/build/rattle" ] || fail "no compiler may be installed when stages 4 and 5 differ"
[ "$(events differing 1)" = "stage5 finished" ] || fail "a run whose stages differ must not record a finish"
echo "ok: stages 4 and 5 that differ fail the run"

# A kernel that publishes none of the counters does not stop the build.
repository blind
rm -r "$work/blind.proc"
mkdir "$work/blind.proc"
run blind
expect_status blind 0 "a machine without the counters"
[ "$(memory blind stage1)" = "- - - - - -" ] || fail "what was not read must be recorded as -: $(memory blind stage1)"
echo "ok: a machine without the counters builds, and the record says what was not read"

# program NAME WORD: writes a program that stands for a compiler that is already built.
program() {
  printf '#!/bin/sh\necho %s\n' "$2" > "$work/$1"
  chmod +x "$work/$1"
}

# expect_stage1 UNIT ANTT WHAT: which compiler built stage 1, and with which options Cargo built AnTT.
expect_stage1() {
  local built=$work/given/rattle/build
  [ "$(cat "$built/stage1/unit" 2> /dev/null || echo none)" = "$1" ] || fail "$3: stage 1 must hold '$1'"
  [ "$(cat "$built/cargo/antt")" = "$2" ] || fail "$3: AnTT must be built as '$2', and it was built as '$(cat "$built/cargo/antt")'"
}

# A given compiler builds stage 1 in the place of AnTT, and the record names it by its sha256.
light="antt --config profile.release.lto=false --config profile.release.codegen-units=16"
stages=("stage0 finished" "stage1 finished" "stage2 finished" "stage3 finished" "stage4 finished" "stage5 finished"
  "finish stages 4 and 5 are equal")
program compiler-one one
program compiler-two two
repository given
run given GIVEN_COMPILER="$work/compiler-one"
expect_status given 0 "a run from a given compiler"
expect_events given "a given compiler builds stage 1" "given-compiler $(sha256sum < "$work/compiler-one" | cut -d' ' -f1)" \
  "stage1-work fresh" "plan starting at stage 1" "${stages[@]}"
expect_stage1 "unit of one for compiler/cli/bootstrap" "$light" "a run from a given compiler"
run given GIVEN_COMPILER="$work/compiler-one"
expect_status given 0 "the same given compiler again"
expect_events given "the same given compiler keeps the state" "stage1-work kept" "plan starting at stage 6" "stage0 finished" \
  "finish stages 4 and 5 are equal"

# The path may be relative to the folder of the caller.
cd "$work"
run given GIVEN_COMPILER=compiler-two
cd "$here"
expect_status given 0 "another given compiler"
expect_events given "another given compiler starts over" "given-compiler $(sha256sum < "$work/compiler-two" | cut -d' ' -f1)" \
  "stage1-work fresh" "plan starting at stage 1" "${stages[@]}"
expect_stage1 "unit of two for compiler/cli/bootstrap" "$light" "another given compiler"
run given
expect_status given 0 "a run without a given compiler after one with it"
expect_events given "a run without a given compiler starts over" "stage1-work fresh" "plan starting at stage 1" "${stages[@]}"
expect_stage1 none antt "a run without a given compiler"

# A given compiler that is no program, or that this script could clear, is refused and left alone.
echo text > "$work/no-program"
install -m 755 "$work/compiler-one" "$work/given/rattle/build/inside"
for refused in "$work/no-program" "$work/missing" "$work/given/rattle/build/inside"; do
  run given GIVEN_COMPILER="$refused"
  expect_status given 2 "the given compiler $(basename "$refused")"
done
[ -x "$work/given/rattle/build/inside" ] || fail "a refused run must not clear anything"
echo "ok: a given compiler that is no program, or lies in rattle/build, is refused"

echo "selftest: ok"
