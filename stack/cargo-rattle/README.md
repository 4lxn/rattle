# cargo rattle (command side)

The command half of [Rattle's package design](../../rfcs/0000-packages.md)
(RFC `0000-packages.md`). AlxcBTW's `rattle/bazel/crates.bzl` is the fetch
half: Bazel reads a package's manifest as data, checks the archive's sha256,
and proves the crates from their source. This is the other half — the tools an
author and a user run outside Bazel:

```console
$ cargo rattle pack [FOLDER]    # make NAME-VERSION.zip; print its sha256
$ cargo rattle add URL          # download, check sha256, write the dependency entry
$ cargo rattle proof-status     # render the verdict table: what proved what
```

## Install

The name follows Cargo's rule for extra commands: any program named
`cargo-NAME` on `PATH` runs as `cargo NAME`. Put `stack/cargo-rattle/cargo-rattle`
on `PATH` (or link it into `~/.cargo/bin`), then run `cargo rattle add URL`.
Without Cargo, run `cargo-rattle add URL` directly; both forms do the same.

**On Windows**, `cargo rattle` does not find the script. On Windows, Cargo looks
on `PATH` (and in `~/.cargo/bin`) for a file named `cargo-rattle.exe`, and only
for that: a `cargo-rattle.cmd`, `.bat` or `.py`, or the bare script, is not
found (`find_external_subcommand` in Cargo's `src/bin/cargo/main.rs`). This
folder ships no binary, so run the script with Python 3.11 or later:

```console
> python path\to\cargo-rattle add URL
> py -3 path\to\cargo-rattle pack
```

The first argument `rattle` that Cargo adds is optional, so these are the same
commands as `cargo rattle add URL` and `cargo rattle pack`. `add` takes
`file:///C:/dir/pkg.zip` as well as `https://` URLs.

A package is a `.zip` of source files with a manifest, `Rattle.json`, at the
root of its one top folder. Nothing in it runs when it is fetched.

## Why this crate exists first

`cargo rattle add` takes a URL because there is no index yet (that is issue #405's
job). The fetch half already ships in `crates.bzl`; the command half has no
home, and without it a package author has no way to produce the archive Bazel
expects. Landing it under `stack/` keeps the two halves of one design together.

## Design notes

- **Package names are crate names.** `crates.bzl` accepts lowercase letters
  and digits starting with a letter; dashes (the `rattle-*` repo convention)
  are refused, so a package is named by its crate, not by its repo. `pack`
  says so when it refuses.
- **`pack` synthesises a manifest** from `rattle.toml` + `BUILD.bazel` when no
  `Rattle.json` is present, so an existing repo can be packed today without
  first adopting the new format.
- **Build wiring is excluded from packages.** `crates.bzl` regenerates the
  build file from the manifest, so a package carries none: `pack` skips
  `BUILD.bazel`, `.bzl` files, and workspace metadata (plus `.git`).
- **`add` writes what Bazel re-checks.** The dependency entry holds the
  archive's sha256; Bazel checks the hash at build time, so nothing in the
  manifest has to be believed.
- **32 MiB cap** mirrors `crates.bzl`'s `MOST_BYTES`: a package is source
  code, not a binary distribution.

## Tests

`tests/test_cargo_rattle.py` covers the paths that can fail quietly: packing a
manifest-authored and a synthesised package, the 32 MiB refusal, the name
rules, malformed archives, a missing manifest, a checksum mismatch, and
`proof-status` rendering. Run them with:

```console
$ python3 -m unittest discover -s tests -v
```

## Status

v0.1.0. The `add` side is deliberately URL-only until an index exists; the
receipt format (issue #4, `rattle-pm`) and the index (issue #405) are the next
two steps, and this crate is the surface both land on.