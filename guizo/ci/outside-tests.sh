#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Asks Guizo what other people ask of Rattle. Three projects wrote tests that this one did not have, and
# each is taken from its own repository at the commit that was read. A case is one of:
#
#   faults   TwinRattle, of https://github.com/SuarezPM/RATTLEd, has a small program for each fault of
#            the front end that the base documents. Each is built with the compiler that Guizo publishes
#            and with rustc, and a program that ends in two ways shows the fault. A fault that showed in
#            the base and does not here is corrected, and one that is new here is an error.
#   kernels  rattle-specgap, of https://github.com/Mukkandi-Sridhar/rattle-specgap, asks both kernels of
#            AnTT about each fixture of core terms, and then about random changes of them. AnTT is built
#            from the sources of the commit. A term that one kernel accepts and the other rejects is an
#            error, because then one of them is wrong.
#   speed    rattle-bench, of https://github.com/CS21B043/rattle-bench, multiplies matrices and compares
#            strings in several languages. The published compiler proves and builds its programs, and they
#            run in turns with those of rustc and gcc on the same machine. Results that differ are an error,
#            and a slow program is not: a shared machine is no place to refuse a change for its speed.
#
# None of this shows that Guizo is right. It shows what these tests can find, on the inputs that they had.
#
# Usage: outside-tests.sh faults|kernels|speed OUTPUT_FOLDER
#   GUIZO_HOME    for faults and speed: the folder of the installed compiler (~/.guizo)
#   MINUTES       for kernels: how long to change terms (30)
#   SEED          for kernels: where the changes begin (1). Another seed gives other changes.
set -euo pipefail

usage='usage: outside-tests.sh faults|kernels|speed OUTPUT_FOLDER'
name=${1:?$usage}
case $name in faults | kernels | speed) ;; *) echo "$usage" >&2 && exit 2 ;; esac
mkdir -p "${2:?$usage}"
out=$(cd "$2" && pwd)
root=$(cd "$(dirname "$0")/../.." && pwd)
home=${GUIZO_HOME:-$HOME/.guizo}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

# fact NAME VALUE
fact() { printf '%s\t%s\n' "$1" "$2" | tee -a "$out/facts.tsv"; }

# take REPOSITORY COMMIT: the files of another project at one commit, in $work/theirs. Git compares what comes
# with the hash that was asked for.
take() {
  git init --quiet "$work/theirs"
  git -C "$work/theirs" fetch --quiet --depth 1 "https://github.com/$1.git" "$2"
  git -C "$work/theirs" checkout --quiet FETCH_HEAD
  fact tests_of "$1"
  fact tests_commit "$(git -C "$work/theirs" rev-parse HEAD)"
}

# compiler_facts: which build of Guizo is asked.
compiler_facts() {
  fact version "$(sed -n 's/^version: //p' "$home/BUILD-INFO")"
  fact compiler_sha256 "$(sha256sum "$home/bin/rattle" | cut -d ' ' -f 1)"
}

rm -f "$out/facts.tsv"
fact case "$name"
fact commit "$(git -C "$root" rev-parse HEAD)"
fact machine "$(sed -n 's/^model name[^:]*: //p' /proc/cpuinfo | head -n 1), $(nproc) logical processors"

case $name in
  faults)
    take SuarezPM/RATTLEd 216b618d90c4361f2b11750004f2d0d7ad098af1
    compiler_facts
    fact rustc "$(rustc --version)"
    python3 -W error "$root/guizo/tools/run.py" outside-faults "$work/theirs/twinrattle/kfb/items" --home "$home" --out "$out/faults.json"
    ;;
  kernels)
    take Mukkandi-Sridhar/rattle-specgap ca9ef6f6a202c2d90f286e927feb4faebf138db2
    fact antt_tree "$(git -C "$root" rev-parse HEAD:antt)"
    fact seed "${SEED:-1}"
    fact minutes "${MINUTES:-30}"
    (cd "$root/antt" && cargo build --release -p antt-core)
    python3 "$work/theirs/scripts/baseline.py" "$root/antt" "$out/baseline.jsonl" --kernels new,proved
    python3 "$work/theirs/scripts/kerneldiff.py" "$root/antt" "$out/campaign" --minutes "${MINUTES:-30}" --seed "${SEED:-1}"
    ;;
  speed)
    take CS21B043/rattle-bench c7b12ae7dd47d550b63714a4adb1b15f15b8e170
    compiler_facts
    fact rustc "$(rustc --version)"
    fact gcc "$(gcc --version | head -n 1)"
    processes=5 repetitions=5
    fact processes "$processes"
    fact repetitions "$repetitions"
    mkdir "$work/bin"
    : > "$out/times.txt"

    # build KERNEL FILE: each program of the kernel in $work/bin/KERNEL-LABEL.
    build() {
      local kernel=$1 file=$2 flags
      # The programs of Guizo are proved safe before they are written.
      "$home/bin/guizo" prove --release --name "$file" -o "$work/bin/$kernel-guizo" "$work/theirs/$kernel/rattle/rust-dialect/src/main.rt"
      flags=(-C opt-level=3 "$work/theirs/$kernel/rust/$file.rs")
      rustc -o "$work/bin/$kernel-rust" "${flags[@]}"
      rustc -C target-cpu=native -o "$work/bin/$kernel-rust-native" "${flags[@]}"
      # Guizo checks each addition for overflow, and a release build of Rust does not.
      rustc -C overflow-checks=on -o "$work/bin/$kernel-rust-checked" "${flags[@]}"
      gcc -O3 -pthread -o "$work/bin/$kernel-c" "$work/theirs/$kernel/c/$file.c"
    }

    # measure KERNEL N VARIANT THREADS LABEL...: one process of each program after another, so many times, so that
    # what slows the machine down for a while slows all of them.
    measure() {
      local kernel=$1 n=$2 variant=$3 threads=$4 label _
      shift 4
      for _ in $(seq "$processes"); do
        for label in "$@"; do
          THREADS=$threads "$work/bin/$kernel-$label" "$variant" "$n" "$repetitions" |
            sed -n "s/^RESULT /$kernel RESULT label=$label /p" | tee -a "$out/times.txt"
        done
      done
    }

    build matmul matmul
    build levenshtein lev
    all=(guizo rust rust-native c)
    for variant in naive reordered; do measure matmul 256 "$variant" 1 "${all[@]}" rust-checked; done
    for variant in naive-wrapping reordered-wrapping; do measure matmul 256 "$variant" 1 guizo; done
    for threads in 1 "$(nproc)"; do measure matmul 1024 optimized "$threads" "${all[@]}"; done
    for variant in naive tworow; do measure levenshtein 50 "$variant" 1 "${all[@]}" rust-checked; done
    for variant in naive-wrapping tworow-wrapping; do measure levenshtein 50 "$variant" 1 guizo; done
    for threads in 1 "$(nproc)"; do measure levenshtein 200 optimized "$threads" "${all[@]}"; done
    for program in "$work"/bin/*; do fact "bytes_of_$(basename "$program")" "$(stat -c %s "$program")"; done
    ;;
esac

python3 -W error "$root/guizo/tools/run.py" outside-tests "$out" --markdown "$out/summary.md" --out "$out/case.json"
