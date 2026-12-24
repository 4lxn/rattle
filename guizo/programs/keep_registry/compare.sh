#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Gives the same registry and the same lines to the proved program and to the one in Rust in `original`. Both have to
# leave the same file, say the same and end with the same status, and leave nothing else in the folder. At the end it
# kills the proved program while it saves, and reads the file all the time.
# It needs cargo, and the proved program in bazel-bin: `bazel build //...` comes first.
# Usage: compare.sh [PROGRAMS_FOLDER]
set -uo pipefail
programs=$(cd "${1:-$(dirname "$0")/..}" && pwd)
original=$programs/keep_registry/original
work=$(mktemp -d)
trap 'chmod -R u+w "${work:?}"; rm -rf "${work:?}"' EXIT
cargo --version || exit 1
(cd "$original" && CARGO_TARGET_DIR="$work/target" cargo build --quiet --release --locked) || exit 1
theirs=$work/target/release/keep_registry
ours=$programs/bazel-bin/keep_registry/keep_registry
[ -x "$ours" ] || { echo "keep_registry is not built, so nothing is compared"; exit 1; }
mkdir "$work/ours" "$work/theirs"
differences=0 asked=0 after=()

# differs NAME WHAT: counts a difference and prints the start of both files.
differs() {
  differences=$((differences + 1))
  [ "$differences" -le 20 ] || return
  echo "$1: $2"
  diff <(head -c 100000 "$3" 2>&1) <(head -c 100000 "$4" 2>&1) | cut -c1-300 | head -8
}

# same NAME LINES ARGUMENT...: runs both, each in its own folder, and compares what they said, their status and all
# that is then in the folder. The command in `after` runs before it looks into the folder.
same() {
  local name=$1 lines=$2 our_status=0 their_status=0
  shift 2
  (cd "$work/ours" && "$ours" "$@" < "$lines") > "$work/our_words" 2>&1 || our_status=$?
  (cd "$work/theirs" && "$theirs" "$@" < "$lines") > "$work/their_words" 2>&1 || their_status=$?
  asked=$((asked + 1))
  statuses[our_status]=$((${statuses[our_status]:-0} + 1))
  [ "$our_status" -eq "$their_status" ] || differs "$name" "the status $our_status and $their_status" /dev/null /dev/null
  [ "${#after[@]}" -eq 0 ] || "${after[@]}"
  cmp -s "$work/our_words" "$work/their_words" || differs "$name" "the words" "$work/our_words" "$work/their_words"
  diff -r "$work/ours" "$work/theirs" > /dev/null 2>&1 ||
    differs "$name" "the files" "$work/ours/registry" "$work/theirs/registry"
}

# put FILE: both have this registry, or none.
put() {
  rm -rf "$work/ours/registry" "$work/theirs/registry"
  [ -z "${1:-}" ] || { cp "$1" "$work/ours/registry" && cp "$1" "$work/theirs/registry"; }
}

# cases SEED COUNT: the chosen cases and COUNT drawn ones.
cases() {
  local folder=$work/cases-$1 count i
  mkdir -p "$folder"
  count=$("$theirs" --cases "$1" "$2" "$folder") || exit 1
  for ((i = 0; i < count; i++)); do
    if [ -e "$folder/$i.none" ]; then put; elif [ -e "$folder/$i.registry" ]; then put "$folder/$i.registry"; fi
    same "case $i of seed $1" "$folder/$i.lines" registry "$(< "$folder/$i.seconds")"
  done
  echo "seed $1: $count cases, and the last registry has $(wc -l < "$work/ours/registry" 2> /dev/null || echo no) lines"
}

# The comparison itself comes first: it has to see one changed digit in the file, another status, and one more file.
statuses=()
printf '%s\n' '{"Hello":{"version":1,"name":"it"}}' > "$work/hello"
put
same "first" "$work/hello" registry 7
[ "$differences" -eq 0 ] || exit 1
sed -i s/7/8/ "$work/theirs/registry"
same "a changed digit" /dev/null registry 7 > "$work/seen"
[ "$differences" -eq 1 ] || { echo "it doesn't see a changed digit"; exit 1; }
rm "$work/theirs/registry"
mkdir "$work/theirs/registry"
same "a folder" /dev/null registry 7 > "$work/seen"
[ "$differences" -eq 4 ] || { echo "it doesn't see another status, other words and another file"; exit 1; }
rmdir "$work/theirs/registry"
echo "asked with other files on the two sides, it finds $differences differences"
differences=0 asked=0 statuses=()

cases 1 1500
cases 2 1500
cases 3 1500

# What is not in the corpus: arguments, and files that can't be read or written.
same "no argument" "$work/hello"
same "one argument" "$work/hello" registry
same "three arguments" "$work/hello" registry 7 7
for seconds in "" x -1 1.5 01 " 7 " 18446744073709551615 18446744073709551616 '"7"' null; do
  put
  same "the seconds '$seconds'" "$work/hello" registry "$seconds"
done
long=$(printf 'n%.0s' {1..250})
for file in "" . / not/there "a name with spaces" "$long" "$long$long" "$(printf './%.0s' {1..2041})registry" \
  "$(printf './%.0s' {1..2042})registry"; do
  same "the file '${file:0:40}'" "$work/hello" "$file" 7
done
put
mkdir "$work/ours/registry" "$work/theirs/registry"
same "a folder in place of the file" "$work/hello" registry 7
put "$work/cases-1/0.lines"
echo old > "$work/ours/registry.new"
echo old > "$work/theirs/registry.new"
same "a draft that is there already" "$work/hello" registry 7
rm "$work/ours/registry.new" "$work/theirs/registry.new"
put
same "a registry of one" "$work/hello" registry 7
for side in ours theirs; do
  mv "$work/$side/registry" "$work/$side/other" && ln -s other "$work/$side/registry"
done
same "a link in place of the file, which gets a file in its place" "$work/hello" registry 8
[ ! -L "$work/ours/registry" ] || differs "a link" "is still there" /dev/null /dev/null
rm "$work/ours/other" "$work/theirs/other"
if [ "$(id -u)" -ne 0 ]; then
  chmod 000 "$work/ours/registry" "$work/theirs/registry"
  after=(chmod 400 "$work/ours/registry" "$work/theirs/registry")
  same "a file that can't be read" "$work/hello" registry 8
  after=()
  chmod 500 "$work/ours" "$work/theirs"
  same "a folder where nothing can be made" "$work/hello" registry 8
  chmod 700 "$work/ours" "$work/theirs"
  same "a file that is only to be read, which gets a new one in its place" "$work/hello" registry 8
  modes=$(stat -c %a "$work/ours/registry" "$work/theirs/registry" | paste -sd ' ')
  echo "the new file has the mode ${modes% *} and ${modes#* }"
  [ "${modes% *}" = "${modes#* }" ] || differs "the mode" "of the new file" /dev/null /dev/null
fi
put
same "lines that can't be read" "$work" registry 7
[ ! -e "$work/ours/registry" ] || differs "lines that can't be read" "there is a registry" /dev/null /dev/null
echo "asked $asked times, $differences differences; how often each status came:"
for status in "${!statuses[@]}"; do echo "  $status: ${statuses[status]}"; done
"$theirs" --looser "$work"/cases-*/*.registry

# The proved program alone: it is ended at any moment, and somebody reads the file all the time. There is always a
# whole registry, with the 2,000 machines as they were and the one that says `Hello`.
for ((i = 0; i < 2000; i++)); do
  printf '{"name":"machine-%d","version":1,"first_seen":7,"last_seen":7,"facts":null}\n' "$i"
done > "$work/many"
put "$work/many"
cd "$work/ours" || exit 1
"$ours" registry 0 < "$work/hello"
(while [ ! -e "$work/stop" ]; do wc -l < registry; done > "$work/read") &
reader=$! ended=0 drafts=0 broken=0
for ((i = 1; i <= 300; i++)); do
  "$ours" registry "$i" < "$work/hello" &
  saver=$!
  sleep "0.00$((RANDOM % 10))$((RANDOM % 10))"
  kill -9 "$saver" 2> /dev/null
  wait "$saver" 2> /dev/null || ended=$((ended + 1))
  [ ! -e registry.new ] || { drafts=$((drafts + 1)); rm registry.new; }
  head -n 2000 registry | cmp -s - "$work/many" && [ "$(tail -n +2001 registry | wc -l)" -eq 1 ] ||
    broken=$((broken + 1))
done
touch "$work/stop"
wait "$reader"
parts=$(grep -cvx 2001 "$work/read")
echo "ended $ended times of 300, with a draft left $drafts times, and the registry was broken $broken times;" \
  "read $(wc -l < "$work/read") times, and $parts times it was not whole"
[ "$ended" -gt 0 ] && [ "$broken" -eq 0 ] && [ "$parts" -eq 0 ] || differences=$((differences + 1))
[ "$differences" -eq 0 ]
