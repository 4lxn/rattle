#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Builds a program that uses libraries of this folder, with the installed toolchain of Guizo. No proof is checked.
#
# Usage: build.sh PROGRAM OUTPUT LIBRARY...
# PROGRAM is a source file, and a LIBRARY the name of a folder here. GUIZO_HOME is where the toolchain is, if not
# in ~/.guizo.
set -euo pipefail

usage="usage: build.sh PROGRAM OUTPUT LIBRARY..."
here=$(cd "$(dirname "$0")" && pwd)
home=${GUIZO_HOME:-$HOME/.guizo}
program=${1:?$usage}
output=${2:?$usage}
shift 2

layout() { sed -n "s/^$1=//p" "$home/toolchain/steps/layout"; }
[ -x "$home/bin/rattle" ] || { echo "error: there is no toolchain in $home" >&2; exit 2; }
folder=$home/toolchain/root/$(layout BIN)/library
library=$(layout LIBRARY)
below=$(layout DEPS)
name=$(basename "$program")
name=${name%.*}
name=${name//[^A-Za-z0-9_]/_}

used=
for one in "$@"; do
  as=$(awk -F: -v crate="$one" '$1 == crate { print $2 }' "$here/crates.txt")
  [ -n "$as" ] || { echo "error: there is no library $one in $here/crates.txt" >&2; exit 2; }
  used+=,$as
done

# From the last line of the list to the first, so that a library is known to be wanted before its line comes.
wanted=${used//,/ }" "
crates=()
while IFS=: read -r crate as uses; do
  [[ $wanted == *" $as "* ]] || continue
  wanted+="${uses//,/ } "
  crates=("$as=$here/$crate/src/lib.rs,$below${uses:+,$uses}" ${crates[@]+"${crates[@]}"})
done < <(grep -v '^#' "$here/crates.txt" | tac)

words=(build --unproved --crate-name "$name" --output "$output" --library-crates "$library")
for one in ${library//,/ }; do words+=("$one=$folder/$one/$one.rti"); done
"$home/bin/rattle" "${words[@]}" ${crates[@]+"${crates[@]}"} "$name=$program,$below$used"
chmod +x "$output"
