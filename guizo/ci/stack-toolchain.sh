#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Downloads the toolchain that the site offers and unpacks it. The version and the sha256 are not written here:
# they are in the record that guizo/toolchain/released.toml names, so a new version changes them in one place.
#
# Usage: stack-toolchain.sh FOLDER
# It prints the folder of the toolchain.
set -euo pipefail

mkdir -p "${1:?usage: stack-toolchain.sh FOLDER}"
folder=$(realpath "$1")
guizo=$(cd "$(dirname "$0")/.." && pwd)
name="guizo-x86_64-linux"
record=$guizo/measurements/$(sed -n 's/^record = "\(.*\)"$/\1/p' "$guizo/toolchain/released.toml")
version=$(jq -er .build_info.version "$record")
sum=$(jq -er --arg file "$name.tar.zst" \
  '[.. | objects | select(.file? == $file) | .sha256] | unique | if length == 1 then .[0] else error("the record has not one sum") end' "$record")
curl -fsSL --retry 3 -o "$folder/$name.tar.zst" "https://github.com/cfigueiroa/guizo/releases/download/$version/$name.tar.zst"
echo "$sum  $folder/$name.tar.zst" | sha256sum --check --quiet >&2
zstd -dc --long=27 "$folder/$name.tar.zst" | tar -xf - -C "$folder"
grep -qx "version: $version" "$folder/$name/BUILD-INFO"
echo "$folder/$name"
