#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Gives the same inputs to the proved programs and to the one in Rust in `original`, in both directions: frames to lines
# of JSON, and lines to frames. Both have to write the same bytes and end with the same status.
# It needs cargo, and the proved programs in bazel-bin: `bazel build //...` comes first.
# Usage: compare.sh [PROGRAMS_FOLDER]
set -uo pipefail
programs=$(cd "${1:-$(dirname "$0")/..}" && pwd)
original=$programs/read_messages/original
work=$(mktemp -d)
trap 'rm -rf "${work:?}"' EXIT
cargo --version || exit 1
(cd "$original" && CARGO_TARGET_DIR="$work/target" cargo build --quiet --release --locked) || exit 1
theirs=$work/target/release/read_messages
missing=0
for direction in to-agent from-agent; do
  "$theirs" "$direction" --vectors > "$work/vectors" || exit 1
  # Each one is in the tests of the crate, with its bytes and its line.
  while read -r hex json; do
    echo "VECTOR $direction $hex $json"
    bytes=$(sed 's/../\\x&/g' <<< "$hex")
    if ! grep -qF -- "b\"$bytes\"" "$programs/messages/src/tests.rt" || ! grep -qF -- "r#\"$json\"#" "$programs/messages/src/tests.rt"; then
      echo "this one is not in messages/src/tests.rt"
      missing=$((missing + 1))
    fi
  done < "$work/vectors"
done
echo "$missing vectors are missing in the tests"
for way in read write; do
  for name in ${way}_to_agent ${way}_from_agent; do
    [ -x "$programs/bazel-bin/$name/$name" ] || { echo "$name is not built, so nothing is compared"; exit 1; }
  done
done
differences=0 asked=0

# same read|write DIRECTION INPUT NAME [PROGRAM]: asks both programs. Without a name it prints only what differs.
same() {
  local name=${5:-$1_${2//-/_}} our_status=0 their_status=0 mode=()
  [ "$1" = read ] || mode=(--back)
  "$programs/bazel-bin/$name/$name" < "$3" > "$work/ours" || our_status=$?
  "$theirs" "$2" "${mode[@]}" < "$3" > "$work/theirs" || their_status=$?
  asked=$((asked + 1))
  if ! cmp "$work/ours" "$work/theirs"; then
    differences=$((differences + 1))
    if [ "$1" = read ]; then
      diff <(head -c 100000 "$work/ours") <(head -c 100000 "$work/theirs") | cut -c1-300 | head -8
    else
      diff <("$theirs" "$2" < "$work/ours") <("$theirs" "$2" < "$work/theirs") | cut -c1-300 | head -8
    fi
  fi
  if [ "$our_status" -ne "$their_status" ]; then
    differences=$((differences + 1))
    echo "$name ${4:-, a cut input}: ours ends with $our_status, theirs with $their_status"
  fi
  [ -z "${4:-}" ] || echo "$name, $4: $(wc -c < "$3") bytes in, $(wc -c < "$work/ours") bytes out, status $our_status and $their_status"
}

# cuts read|write DIRECTION INPUT: inputs that begin or end anywhere, also in the middle of a message.
cuts() {
  tail -c 3000 "$3" > "$work/tail"
  for size in $(seq 0 400); do
    head -c "$size" "$3" > "$work/cut"
    same "$1" "$2" "$work/cut" ""
    tail -c "$size" "$work/tail" > "$work/cut"
    same "$1" "$2" "$work/cut" ""
  done
}

# The comparison itself comes first: it has to see that the program for the other direction is another one.
for way in read write; do
  asks=--corpus
  [ "$way" = read ] || asks=--lines
  "$theirs" to-agent "$asks" 1 100 > "$work/corpus" || exit 1
  before=$differences
  same "$way" to-agent "$work/corpus" "" "${way}_from_agent" > /dev/null
  [ "$differences" -gt "$before" ] || { echo "it takes ${way}_from_agent for ${way}_to_agent"; exit 1; }
done
echo "asked of the programs for the other direction, it finds $differences differences"
differences=0 asked=0

for direction in to-agent from-agent; do
  : > "$work/lines-$direction"
  for seed in 1 2 3 4 5; do
    "$theirs" "$direction" --corpus "$seed" 20000 > "$work/corpus" || exit 1
    same read "$direction" "$work/corpus" "seed $seed"
    cat "$work/ours" >> "$work/lines-$direction"
  done
  echo "$direction, lines of each kind:"
  sed -E 's/^\{"([A-Za-z]+)".*/\1/; s/^"([A-Za-z]+)"$/\1/' "$work/lines-$direction" | sort | uniq -c
  "$theirs" "$direction" --corpus 6 10 > "$work/corpus" || exit 1
  cuts read "$direction" "$work/corpus"
  # The limit, and one byte more.
  { printf '\x00\x00\x10\x00'; head -c 1048576 /dev/zero; printf '\x01\x00\x00\x00\x01'; } > "$work/most"
  same read "$direction" "$work/most" "a frame of 1048576 bytes and one more"
  { printf '\x01\x00\x10\x00'; head -c 1048577 /dev/zero; } > "$work/more"
  same read "$direction" "$work/more" "a frame of 1048577 bytes"
done
echo "from frames to lines: asked $asked times, $differences differences"

for direction in to-agent from-agent; do
  for seed in 1 2 3 4 5; do
    "$theirs" "$direction" --lines "$seed" 20000 > "$work/corpus" || exit 1
    same write "$direction" "$work/corpus" "lines of seed $seed"
    # These more lines give no frame in either, as the original here is made as strict as ours.
    echo "  $("$theirs" "$direction" --looser < "$work/corpus")"
  done
  # What the other program printed, with its lines about the frames that are no message.
  same write "$direction" "$work/lines-$direction" "the lines of read_${direction//-/_}"
  "$theirs" "$direction" --lines 6 10 > "$work/corpus" || exit 1
  cuts write "$direction" "$work/corpus"
  "$theirs" "$direction" --largest > "$work/corpus" || exit 1
  same write "$direction" "$work/corpus" "a message of 1048576 bytes and one of 1048577"
  # Both ways, from frames to lines and back: the same frames, and every status is 0.
  for seed in 1 2 3; do
    "$theirs" "$direction" --messages "$seed" 20000 > "$work/frames" || exit 1
    same read "$direction" "$work/frames" "only messages of seed $seed"
    [ "$(wc -l < "$work/ours")" -gt 20000 ] || differences=$((differences + 1))
    cp "$work/ours" "$work/corpus"
    same write "$direction" "$work/corpus" "their lines back"
    if cmp "$work/ours" "$work/frames"; then echo "  the same frames again"; else differences=$((differences + 1)); fi
  done
done
echo "in both directions: asked $asked times, $differences differences"
[ "$differences" -eq 0 ] && [ "$missing" -eq 0 ]
