#!/usr/bin/env bash
# Copyright 2026 Yacine Alloul
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0
#
# From scripts/build.sh of rattle-tab (https://github.com/yacinealloul/rattle-tab, commit
# f4e40b5d5bb717b08b466a4e8f861cec04992873, Apache-2.0). Modified by the Guizo project: it takes the
# sources from a commit of this repository, builds the native checker of the same commit without the
# patch, and records what it built.

# Builds the proof checker of one commit twice: for WebAssembly, with the patch beside this file, and
# for this machine, without it. compare.mjs then holds the first against the second.
#
# Usage: build.sh COMMIT OUTPUT_FOLDER
# It writes there: antt.wasm.gz, antt (native), stack-probe.wasm, facts.json, sources/ (the library,
# the primer and the fixtures of that commit) and licenses/.
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../../.." && pwd)
commit=$(git -C "$root" rev-parse --verify "${1:?usage: build.sh COMMIT OUTPUT_FOLDER}^{commit}")
mkdir -p "${2:?usage: build.sh COMMIT OUTPUT_FOLDER}"
out=$(cd "$2" && pwd)
work=${WORK:-$out/work}
[ ! -e "$work" ] || { echo "error: $work exists. Give a new folder: nothing is removed here" >&2; exit 2; }
mkdir -p "$work/native" "$work/web"
case $work in
  *[[:space:]]*) echo "error: \"$work\" has a space in it, which the flags below cannot carry" >&2; exit 2 ;;
esac

# 1. The sources of that commit, without what the checker's build does not read.
git -C "$root" archive "$commit" antt LICENSE NOTICE | tar -x -C "$work/native" --exclude=antt/mathlib
cp -a "$work/native/." "$work/web/"
patch -d "$work/web" -p1 --fuzz=0 --no-backup-if-mismatch < "$here/antt-wasm32.patch"

channel=$(sed -n 's/^channel = "\(.*\)"$/\1/p' "$work/web/antt/rust-toolchain.toml")
[ -n "$channel" ] || { echo "error: no channel in antt/rust-toolchain.toml" >&2; exit 1; }
rustup toolchain install "$channel" --profile minimal --component rust-src --target wasm32-wasip1 >&2
sysroot=$(rustc "+$channel" --print sysroot)
cargo_home=${CARGO_HOME:-$HOME/.cargo}

# 2. The module. The kernels need panics that unwind, so the standard library is built again with
#    them. The linker gives the module a stack of 64 MiB, which STACK_BYTES in antt-terms counts on,
#    and puts it first, so that running off its end runs off the memory and is a trap, not a write over
#    the data of the module. It also stops the memory at 2 GiB: the addresses just below 4 GiB, where a
#    pointer that ran off the start of the memory would land, then never exist. The remapped prefixes
#    keep the folders of this machine out of the messages of the module.
flags="-C panic=unwind -C link-arg=-zstack-size=67108864 -C link-arg=--stack-first -C link-arg=--max-memory=2147483648"
remap="--remap-path-prefix=$sysroot=/rust --remap-path-prefix=$cargo_home=/cargo --remap-path-prefix=$work/web=/rattle"
settings=(--config profile.release.lto=false --config profile.release.codegen-units=16)
started=$(date +%s)
(
  cd "$work/web/antt"
  CARGO_TARGET_DIR="$work/target-web" RUSTFLAGS="$flags $remap" \
    cargo build --locked --release -p antt-web --target wasm32-wasip1 -Z build-std=std,panic_unwind \
    "${settings[@]}" --config profile.release.strip=true
)
web_seconds=$(($(date +%s) - started))
#    The module of the test of the stack, with the same toolchain and flags.
(
  cd "$here/stack-probe"
  CARGO_TARGET_DIR="$work/target-probe" RUSTFLAGS="$flags" \
    cargo "+$channel" build --locked --release --target wasm32-wasip1 -Z build-std=std,panic_unwind
)

# 3. The native checker, from the sources as the commit has them.
started=$(date +%s)
(cd "$work/native/antt" && CARGO_TARGET_DIR="$work/target-native" cargo build --locked --release -p antt "${settings[@]}")
native_seconds=$(($(date +%s) - started))

# 4. What the page and the comparison read. The library is full of symbolic links, which the files of
#    the page do not have, so the copies follow them.
mkdir -p "$out/sources/docs"
cp -RL "$work/native/antt/lib" "$out/sources/lib"
cp -RL "$work/native/antt/docs/primer" "$out/sources/docs/primer"
cp -RL "$work/native/antt/fixtures" "$out/sources/fixtures"

module=$work/target-web/wasm32-wasip1/release/antt.wasm
gzip -9 -n -c "$module" > "$out/antt.wasm.gz"
install -m 755 "$work/target-native/release/antt" "$out/antt"
cp "$work/target-probe/wasm32-wasip1/release/stack-probe.wasm" "$out/stack-probe.wasm"
node "$here/licenses.mjs" "$work/web" "$out/licenses"

cat > "$out/facts.json" << END
{
  "schema": 1,
  "what": "the checker of one commit, for WebAssembly with the patch and for this machine without it",
  "commit": "$commit",
  "antt_tree": "$(git -C "$root" rev-parse "$commit:antt")",
  "patch_sha256": "$(sha256sum "$here/antt-wasm32.patch" | cut -d' ' -f1)",
  "toolchain": "$(rustc "+$channel" --version)",
  "module_bytes": $(stat -c %s "$module"),
  "module_sha256": "$(sha256sum "$module" | cut -d' ' -f1)",
  "module_gz_bytes": $(stat -c %s "$out/antt.wasm.gz"),
  "module_seconds": $web_seconds,
  "native_bytes": $(stat -c %s "$out/antt"),
  "native_sha256": "$(sha256sum "$out/antt" | cut -d' ' -f1)",
  "native_seconds": $native_seconds,
  "logical_processors": $(nproc)
}
END
cat "$out/facts.json"
