#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Builds AnTT with the command that antt/README.md documents, and records what the build cost.
# Usage: antt-build.sh OUTPUT_FOLDER. It writes antt, antt-core, SHA256SUMS and metrics.json there.
set -euo pipefail

root=$(cd "$(dirname "$0")/../.." && pwd)
mkdir -p "${1:?usage: antt-build.sh OUTPUT_FOLDER}"
out=$(cd "$1" && pwd)
cd "$root/antt"

channel=$(sed -n 's/^channel = "\(.*\)"$/\1/p' rust-toolchain.toml)
[ -n "$channel" ] || { echo "error: no channel in antt/rust-toolchain.toml" >&2; exit 1; }
rustup toolchain install "$channel" --profile minimal >&2

# The allocator, mimalloc, writes the date and the time of its compilation into the binary. With a
# fixed date, two builds of the same sources can be compared byte for byte.
export SOURCE_DATE_EPOCH=0
today=$(LC_ALL=C date '+%b %e %Y')

timer=()
[ ! -x /usr/bin/time ] || timer=(/usr/bin/time -v -o "$out/build.time")
started=$(date +%s)
"${timer[@]}" cargo build --release -p antt -p antt-core
seconds=$(($(date +%s) - started))

git -C "$root" diff --exit-code -- antt/Cargo.lock > /dev/null ||
  { echo "error: the build changed antt/Cargo.lock, so it did not use the locked versions" >&2; exit 1; }

! LC_ALL=C grep -aqF "$today" target/release/antt target/release/antt-core ||
  { echo "error: the day of the build is written in a binary, so no two builds are equal" >&2; exit 1; }

install -m 755 target/release/antt target/release/antt-core "$out/"
(cd "$out" && sha256sum antt antt-core > SHA256SUMS)
peak=null
[ ! -f "$out/build.time" ] || peak=$(awk -F': ' '/Maximum resident set size/ { print $2 }' "$out/build.time")

cat > "$out/metrics.json" << END
{
  "schema": 1,
  "what": "antt release build",
  "command": "cargo build --release -p antt -p antt-core",
  "commit": "$(git -C "$root" rev-parse HEAD)",
  "antt_tree": "$(git -C "$root" rev-parse HEAD:antt)",
  "toolchain": "$(rustc --version)",
  "seconds": $seconds,
  "peak_rss_kib_of_largest_process": ${peak:-null},
  "logical_processors": $(nproc),
  "memory_kib": $(awk '/MemTotal/ { print $2 }' /proc/meminfo),
  "antt_bytes": $(stat -c %s "$out/antt"),
  "antt_core_bytes": $(stat -c %s "$out/antt-core"),
  "antt_sha256": "$(head -n 1 "$out/SHA256SUMS" | cut -d' ' -f1)"
}
END
cat "$out/metrics.json"
