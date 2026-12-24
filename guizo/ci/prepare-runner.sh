#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Makes room on a hosted continuous integration machine: removes preinstalled toolchains that this
# repository never uses, adds swap, and keeps no core files. Stage 1 of the bootstrap has a step that
# upstream documents at 17 GB, which is more than the memory of a small machine.
#
# Usage: prepare-runner.sh [SWAP_GIB]. Only for throwaway machines: it deletes system folders.
set -euo pipefail

[ "${CI:-}" = true ] || { echo "error: this deletes system folders, so it runs only where CI=true" >&2; exit 2; }
swap_gib=${1:-24}

sudo rm -rf /usr/share/dotnet /usr/local/lib/android /opt/ghc /usr/local/.ghcup /opt/hostedtoolcache/CodeQL \
  /usr/share/swift /usr/local/share/boost /usr/local/share/powershell

file=/guizo-swap
if [ -d /mnt ] && [ "$(df --output=avail -BG /mnt | tail -n 1 | tr -dc 0-9)" -gt $((swap_gib + 4)) ]; then
  file=/mnt/guizo-swap
fi
sudo fallocate -l "${swap_gib}G" "$file"
sudo chmod 600 "$file"
sudo mkswap "$file" > /dev/null
sudo swapon "$file"

# Some tests of upstream overflow a stack on purpose, and the system would keep the memory of each
# program that dies. For four of them that took five minutes and 55 GiB of the disk, and nothing here
# reads what it keeps.
sudo sysctl --quiet kernel.core_pattern='|/bin/false'

echo "### Room after preparation"
echo
echo '```'
free -g
df -h / /mnt 2> /dev/null || df -h /
echo '```'
echo
