#!/bin/sh
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Cargo calls this with the compiler and its arguments (RUSTC_WRAPPER in guizo/ci/antt-build.sh). It
# adds fixed names for the folder of the checkout and for Cargo's home. In RUSTFLAGS the two options
# would do the same, but antt's build script hashes RUSTFLAGS into the binary, and with them the
# folders that they name.
exec "$@" "--remap-path-prefix=$FIXED_ROOT=/guizo" "--remap-path-prefix=$FIXED_CARGO_HOME=/cargo"
