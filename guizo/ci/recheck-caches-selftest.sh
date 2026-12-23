#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Tests rattle/bootstrap/recheck/caches.sh, which lists the caches that a program left as it was
# proved, for recheck.sh to check the proof again with AnTT alone. The script of the base stops after
# its first line when no logic of the compiler was built, so it lists too few for a program that was
# built by itself, and it leaves out the typing cache of a library crate that is not sliced, which the
# verdict cites. The fork corrected both.
#
# The script is run in a made-up tree, with made-up crates and made-up output of Bazel, so nothing is
# built and this is one of the fast checks. The crates and the cases are those of the test that came
# with the correction, upstream pull request 327 by AkhtarXx. Here each case is also run with the
# script of the base, which must give the list that is wrong: a test that the base does not fail would
# not have seen the defect.
# Usage: recheck-caches-selftest.sh
set -euo pipefail

root=$(cd "$(dirname "$0")/../.." && pwd)
script=rattle/bootstrap/recheck/caches.sh
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

repo="$work/a folder with spaces"
mkdir -p "$repo/bootstrap/recheck" "$repo/bazel"
cp "$root/$script" "$repo/bootstrap/recheck/fork.sh"
if ! git -C "$root" show "rattle-base-3237c149:$script" > "$repo/bootstrap/recheck/base.sh"; then
  echo "error: the base of the fork is not in this clone, and the test needs its script" >&2
  exit 1
fi
# What the script reads besides the crates.
cp "$root/rattle/bootstrap/steps.sh" "$repo/bootstrap/steps.sh"
cp "$root/rattle/bazel/rust.bzl" "$repo/bazel/rust.bzl"
repo=$(realpath "$repo")
bin=$repo/bazel-bin

# crate FOLDER, with the crate's BUILD.bazel on standard input.
crate() {
  mkdir -p "$repo/$1"
  cat > "$repo/$1/BUILD.bazel"
}

crate library/core << 'EOF'
rattle_library(
    name = "core",
    sliced = True,
)
EOF
crate library/std << 'EOF'
rattle_library(
    name = "std",
    sliced = True,
    deps = ["//library/core"],
)
EOF
crate library/arena << 'EOF'
rattle_library(
    name = "arena",
    # sliced = True is not set for this crate.
    sliced = False,
)
EOF
crate library/bump << 'EOF'
rattle_library(
    name = "bump",
)
EOF
crate compiler/helper << 'EOF'
rattle_library(
    name = "helper",
    sliced=True,
)
EOF
crate tests/programs/cat << 'EOF'
program_test(
    name = "cat",
    deps = ["//library/std"],
)
EOF
crate tests/programs/boxes << 'EOF'
program_test(
    name = "boxes",
    deps = [
        "//library/arena",
        "//library/bump",
        "//library/std",
    ],
)
EOF

# built LOGIC...
# Makes the output of Bazel afresh, with the caches of all the crates and with these logics.
built() {
  local step crate logic
  rm -rf "$bin"
  for crate in library/{core,std,arena,bump} compiler/helper; do
    for step in contracts theorem typing; do
      mkdir -p "$bin/$crate/${crate##*/}.$step.cache"
    done
  done
  # A program skips the typing step, and has a verdict.
  for crate in tests/programs/{cat,boxes}; do
    for step in contracts theorem verdict; do
      mkdir -p "$bin/$crate/${crate##*/}.$step.cache"
    done
  done
  for logic; do
    mkdir -p "$bin/$logic"
  done
}

# expect SCRIPT STATUS FOLDER CACHE...
# The script must end with STATUS, list these caches in this order, and complain of nothing.
expect() {
  local which=$1 wanted=$2 folder=$3 status=0 cache
  shift 3
  : > "$work/wanted"
  for cache; do
    echo "$bin/$cache" >> "$work/wanted"
  done
  BIN=$bin bash "$repo/bootstrap/recheck/$which.sh" "$folder" > "$work/listed" 2> "$work/said" || status=$?
  if [ "$status" != "$wanted" ]; then
    cat "$work/listed" "$work/said" >&2
    echo "error: the script of the $which on $folder must end with $wanted, and it ended with $status" >&2
    exit 1
  fi
  if ! diff -u "$work/wanted" "$work/listed" >&2; then
    echo "error: the script of the $which on $folder listed other caches than these $#" >&2
    exit 1
  fi
  if [ -s "$work/said" ]; then
    cat "$work/said" >&2
    echo "error: the script of the $which on $folder complained" >&2
    exit 1
  fi
  echo "ok: the script of the $which on $folder ends with $wanted and lists $# cache(s)"
}

core=(library/core/core.{contracts,theorem}.cache)
std=(library/std/std.{contracts,theorem}.cache)
arena=(library/arena/arena.{contracts,theorem}.cache)
bump=(library/bump/bump.{contracts,theorem}.cache)
helper=(compiler/helper/helper.{contracts,theorem}.cache)
cat=(tests/programs/cat/cat.{contracts,theorem,verdict}.cache)
boxes=(tests/programs/boxes/boxes.{contracts,theorem,verdict}.cache)

# The first defect. A program that is built by itself needs no logic of the compiler, and without one
# the base stops after the logic of the program.
built bazel/checked_linux_logic
expect base 2 tests/programs/cat bazel/checked_linux_logic
expect fork 0 tests/programs/cat bazel/checked_linux_logic "${core[@]}" "${std[@]}" "${cat[@]}"
# With no logic at all it lists nothing.
built
expect base 2 tests/programs/cat
expect fork 0 tests/programs/cat "${core[@]}" "${std[@]}" "${cat[@]}"

# The second defect. With a logic of the compiler the base goes on, and leaves out the typing caches
# of the two crates of the library that are not sliced. A comment does not make a crate sliced.
built bazel/checked_linux_logic compiler/some_logic
logics=(bazel/checked_linux_logic compiler/some_logic)
expect base 0 tests/programs/boxes "${logics[@]}" "${core[@]}" "${arena[@]}" "${bump[@]}" "${std[@]}" "${boxes[@]}"
expect fork 0 tests/programs/boxes "${logics[@]}" "${core[@]}" \
  "${arena[@]}" library/arena/arena.typing.cache "${bump[@]}" library/bump/bump.typing.cache \
  "${std[@]}" "${boxes[@]}"
# What the two list alike: every crate below this program is sliced.
expect base 0 tests/programs/cat "${logics[@]}" "${core[@]}" "${std[@]}" "${cat[@]}"
expect fork 0 tests/programs/cat "${logics[@]}" "${core[@]}" "${std[@]}" "${cat[@]}"
# A sliced crate outside the library. The verdict takes no typing cache of it, and the base lists one.
expect base 0 compiler/helper "${logics[@]}" "${core[@]}" "${helper[@]}" compiler/helper/helper.typing.cache
expect fork 0 compiler/helper "${logics[@]}" "${core[@]}" "${helper[@]}"

# Nothing was built, so there is nothing to list.
rm -rf "$bin"
mkdir "$bin"
expect base 2 tests/programs/cat
expect fork 0 tests/programs/cat

echo "selftest: ok"
