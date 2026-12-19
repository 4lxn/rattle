# Building AnTT on macOS

AnTT, the proof checker, builds and runs on Apple silicon Macs. The full Rattle compiler does not: it targets x86-64 Linux only. So on a Mac you can work on AnTT, its standard library, proofs, the language server and the docs.

## Steps

1. Install [rustup](https://rustup.rs). The first `cargo` run installs the pinned nightly from `antt/rust-toolchain.toml` for you.
2. Build:

   ```sh
   cd antt
   cargo build --release -p antt -p antt-core
   ```

3. Check the standard library to confirm it works:

   ```sh
   target/release/antt check lib
   ```

   It should end with `85 module(s), 2178 declaration(s) admitted, 0 not`.

4. Try the primer's worked files:

   ```sh
   cd docs/primer && ../../target/release/antt check src
   ```

   `src/Holes.antt` reports errors on purpose, because it shows how holes look. Everything else is admitted.

## What we measured

| | |
|---|---|
| Machine | Apple M5 Ultra, macOS 27.3 |
| Toolchain | rustc 1.99.0-nightly (2026-08-14), as pinned |
| Release build | 8 min 21 s with `-j 6`, 652 MB in `target/` |
| `antt check lib` | 0.5 s, 2178 declarations admitted |

## Known gap: no cache on macOS

AnTT reads its build id from `/proc/self/exe`, which macOS lacks, so every run prints `antt cannot tell which build it is` and checks without its cache. Verdicts are unaffected, but repeat checks are not faster. Upstream issue [anthropics/rattle#6](https://github.com/anthropics/rattle/issues/6) tracks this, and upstream PR [#83](https://github.com/anthropics/rattle/pull/83) fixes it by reading `LC_UUID`. If you wrote that PR, please open it here.

## Getting help

Open an issue with your macOS version, chip and the last 20 lines of the build output.
