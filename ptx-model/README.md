# ptx-model

A deliberately small Lean model for a PTX-like f32 vector-add kernel. It is an
executable model and a set of checked examples, not a complete PTX ISA model.

## Included subset

- global f32 loads and stores with 4-byte alignment and bounds checks;
- f32 addition and unsigned 32-bit address arithmetic with `UInt32` wrapping;
- an unsigned comparison and a conditional branch;
- private registers, a program counter, and a finite shared global memory;
- sequential execution of threads with fuel-bounded interpretation;
- 1D grid/block launch structures, overflow-free launch validation and ceiling division matching RFC #74 (`PTXModel/Grid.lean`);
- traced sequential grid execution (`runGridTraced`) and data-race / bounds checking (`PTXModel/RaceCheck.lean`);
- an executable co-simulation driver (`ptx-cosim` in `PTXModel/Main.lean`) and Python CUDA Driver API harness (`cosim/run_cosim.py`).

The vector-add example stores three contiguous vectors in one memory allocation.
The tests check the result, out-of-bounds threads, sentinel cells beyond `count`,
invalid and overflowing launch configurations, invalid addresses, binary32
rounding, signed zeros, synthetic traces, and a deliberately racy kernel.

## Build and check

From this directory, with Lean 4.33.1 installed through elan:

```sh
elan toolchain install leanprover/lean4:v4.33.1
elan run leanprover/lean4:v4.33.1 lake build
elan run leanprover/lean4:v4.33.1 lake exe ptx-cosim --self-test
```

`lakefile.lean` (owned by `@noler-projects` in `.github/CODEOWNERS`) adds the
`ptx-cosim` executable target rooted at `PTXModel.Main` and sets `PTXModel`'s
`globs` to `#[.one `PTXModel]` so `lake build PTXModel` stays library-clean.

## Hardware co-simulation (#22, #297)

GPU compute in Rattle is a research item at assurance level **A1**: the vendor's
PTX compiler (`ptxas` / driver JIT), CUDA driver, firmware, and GPU hardware are
trusted. `cosim/run_cosim.py` uses only the Python standard library (`ctypes`
against `nvcuda.dll` on Windows or `libcuda.so.1` on Linux) and compares every
output 32-bit IEEE-754 word bit-for-bit between `ptx-cosim` and the GPU, while
checking `race_free == true`, `oob_writes == 0`, and untouched sentinel padding.

```sh
# CPU-only CI check (no GPU required)
python cosim/run_cosim.py --lean-only

# Require a live CUDA GPU (skips with exit 0 if --require-gpu is omitted)
python cosim/run_cosim.py --require-gpu
```

### Tested hardware output

On **NVIDIA GeForce RTX 5070** (`sm_120`, driver 616.64, CUDA driver API version
`13040`, `ptxas` V13.3.33):

- `lake exe ptx-cosim --self-test`: `{"ok":true,"self_test":"passed"}`
- `python cosim/run_cosim.py --lean-only`: `lean-only PASSED (8/8 cases)`
- `python cosim/run_cosim.py --require-gpu`:
  - `ptxas` note: CUDA 13.3 removed offline `-arch sm_70`, so PTX 8.0 / `.target sm_70` is validated offline with `-arch sm_120` (5712 bytes) and JIT-loaded directly by the driver.
  - PTX 9.0 / `.target sm_120` assembled cleanly with `-arch sm_120` (5712 bytes).
  - `PASSED: 8 cases x 2 PTX target(s) = 16/16 bit-exact matches (Lean <-> NVIDIA GeForce RTX 5070)`
  - Matrix covers `count=0` (`1x4`, sentinel-only), `count=1` (`1x32`), `count=3` (`1x4`, PR #888), `count=5` (`2x4` with sentinels), `count=7` (`2x4`), `count=33` (`2x32`), `count=300` (`2x256`, matching PR #883), and 15 IEEE-754 binary32 edge pairs (`2^24 + 1`, ties-to-even `2^24 + 2` / `+ 3`, negatives, cancellation to `+0.0`, `-0.0 + -0.0`, `-0.0 + +0.0`, `0.1f + 0.2f`, subnormal preservation/carry, and `±inf + 1`).

## Limits

The companion AnTT abstraction is in `antt/` (#915). It uses natural numbers,
so it does not reproduce `UInt32` overflow or the full `Float32` value set and
is not a general semantic twin.

Neither model covers barriers, atomics, warp operations, or the PTX scoped
memory-consistency model. `runGridTraced` executes threads sequentially in
`(ctaX, tidX)` order rather than modeling concurrent interleavings or weak
hardware memory ordering. NaN payload bits are intentionally omitted from the
cross-hardware bit-exact matrix. `cosim/run_cosim.py` tests a self-contained
`vector_add` PTX kernel through the CUDA driver API; it does not prove the
vendor compiler, driver, firmware, or GPU. `fuel` is a recursion budget, not an
instruction count. It is an interpretability device for this executable model,
not an assumption from Rattle's threat model or a hardware guarantee.
