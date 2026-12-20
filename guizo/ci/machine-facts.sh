#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Prints what the machine is, as a Markdown table. Every baseline carries these facts.
set -euo pipefail

echo "### Machine"
echo
echo "| Fact | Value |"
echo "|---|---|"
echo "| Kernel | $(uname -sr) |"
echo "| System | $(. /etc/os-release && echo "$PRETTY_NAME") |"
echo "| Processor | $(awk -F': ' '/model name/ { print $2; exit }' /proc/cpuinfo) |"
echo "| Logical processors | $(nproc) |"
echo "| AVX2 | $(grep -qw avx2 /proc/cpuinfo && echo yes || echo no) |"
echo "| Memory | $(awk '/MemTotal/ { printf "%.1f GiB", $2 / 1048576 }' /proc/meminfo) |"
echo "| Swap | $(awk '/SwapTotal/ { printf "%.1f GiB", $2 / 1048576 }' /proc/meminfo) |"
echo "| Free disk here | $(df -BG --output=avail . | tail -n 1 | tr -d ' ') |"
echo
