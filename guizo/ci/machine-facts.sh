#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Prints what the machine is, as a Markdown table. Every baseline carries these facts.
set -euo pipefail

# Linux on x86-64 names the processor in the line `model name` of /proc/cpuinfo. Linux on ARM64
# prints no such line, so the name comes from lscpu, which reads it from the implementer and part.
processor=$(awk -F': ' '/^model name/ { print $2; exit }' /proc/cpuinfo)
[ -n "$processor" ] ||
  processor=$(LC_ALL=C lscpu 2> /dev/null | awk -F': *' '/^Model name/ { print $2; exit }' || true)
architecture=$(uname -m)
avx2="not an x86-64 machine"
[ "$architecture" != x86_64 ] || avx2=$(grep -qw avx2 /proc/cpuinfo && echo yes || echo no)

echo "### Machine"
echo
echo "| Fact | Value |"
echo "|---|---|"
echo "| Kernel | $(uname -sr) |"
echo "| System | $(. /etc/os-release && echo "$PRETTY_NAME") |"
echo "| Architecture | $architecture |"
echo "| Processor | ${processor:-not named by /proc/cpuinfo or lscpu} |"
echo "| Logical processors | $(nproc) |"
echo "| AVX2 | $avx2 |"
echo "| Memory | $(awk '/MemTotal/ { printf "%.1f GiB", $2 / 1048576 }' /proc/meminfo) |"
echo "| Swap | $(awk '/SwapTotal/ { printf "%.1f GiB", $2 / 1048576 }' /proc/meminfo) |"
echo "| Free disk here | $(df -BG --output=avail . | tail -n 1 | tr -d ' ') |"
echo
