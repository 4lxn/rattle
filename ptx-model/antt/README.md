# ptx-model/antt — The AnTT twin

This directory contains the AnTT twin of the minimal Lean PTX model proposed in
[#888](https://github.com/openrattleorg/rattle/pull/888). Each `.antt` file
mirrors the Lean file of the same name when that companion model is present:
change the Lean file, then make the same change here. The AnTT project is
checked independently and does not require the Lean files to be present.

## Layout

| File | Mirrors | Contents |
|---|---|---|
| `src/Syntax.antt` | `PTXModel/Syntax.lean` | `Reg`, `Value`, `Regs`, `Instr`, `fround`/`fadd` (binary32 rounding) |
| `src/Memory.antt` | `PTXModel/Memory.lean` | Bounded memory, aligned loads and stores |
| `src/Interp.antt` | `PTXModel/Interp.lean` | `State`, `step`, fuel-bounded `run` |
| `src/VectorAdd.antt` | `PTXModel/VectorAdd.lean` | The vector-add kernel and thread composition |
| `src/Tests.antt` | `PTXModel/Tests.lean` | Checked examples |

## Design notes

- **Float representation**: `Float` is represented as `ℕ` (the integer value).
  `fadd` implements binary32 rounding for integer addition: values below 2^24
  are exact; above, the result is rounded to the nearest multiple of
  2^(floor(log2 n) - 23), with ties to even. This captures the essential
  binary32 behavior needed for the tests without depending on the full
  IEEE 754 library.
- **Self-contained**: the project only mounts `std` and `native` from the
  AnTT library. No external IEEE-754 library dependency.

## Building AnTT

From the `antt/` workspace root:

```sh
cargo build --release -p antt
```

The binary is `target/release/antt` (or `target/release/antt.exe` on Windows).

## Checking

From this directory (`ptx-model/antt/`):

```sh
# Check the whole project (no holes allowed)
antt check src

# Check one file
antt check src/Syntax.antt

# Evaluate the vector-add program declared in VectorAdd.antt
antt nf src/VectorAdd.antt vectorAddCode

# Format a file
antt fmt src/Syntax.antt
```

For a verdict on someone else's text, add `--no-cache`:

```sh
antt check --no-cache src
```

## Windows and standard-library pointers

The `antt-project.json` in this checkout keeps relative mounts: `std` points to
`../../antt/lib` and `native` points to `../../antt/lib/native`. No absolute
mounts are stored in the main project.

The successful validation described below was performed on a temporary copy of
the project, `/tmp/ptx-antt-check` under Git Bash. Only that copy's
`antt-project.json` was changed to point `std` and `native` to a temporary AnTT
library in which the Git pointer files under `antt/lib/src/` had been resolved
to their actual source files.

A Windows checkout with those pointer files unresolved cannot load `std`:
AnTT attempts to parse the pointer text as AnTT source and reports
`Parse: a dot is part of a qualified name`. The temporary resolution is thus
part of the validation environment; it does not mean that the main checkout
contains absolute mounts or resolved library pointers.

## Status of the tests

All five tests in `src/Tests.antt` are proved with `refl` and the public
`unfolding` computation bundles:

- `test-load-unaligned` and `test-store-oob` use `MemoryComputes`;
- `test-binary32-rounding` uses `SyntaxComputes`;
- `test-vector-add` and `test-out-of-bounds` use `SyntaxComputes`,
  `MemoryComputes`, `InterpComputes`, and `VectorAddComputes`, including both
  executions at fuel 32.

On the resolved temporary copy, both `antt check src` and
`antt check --no-cache src` pass: 49 declarations admitted, 0 rejected, and
0 holes. No test remains a hole or is documented as unverified.

## Scope and soundness

This is a small executable reading of a PTX-like subset, not a complete PTX
ISA or concurrent memory model. The vendor PTX compiler, CUDA driver and GPU
remain trusted. Hardware execution of the companion example is tracked in
[#883](https://github.com/openrattleorg/rattle/pull/883); this AnTT model does
not claim equivalence with the Lean model or with a real GPU by itself.
