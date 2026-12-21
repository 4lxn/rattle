# ptx-host

Zero-dependency Rust PTX emitter and cross-platform CUDA Driver API host runner for Open Rattle issues `#22` and `#297` (CUDA-compatible PTX, not a CUDA clone).

GPU compute is the **most research-heavy row** of the roadmap. This example sits at assurance level **A1**: the PTX emitter, NVIDIA's PTX-to-SASS compiler, the CUDA driver, GPU firmware, and GPU hardware are all trusted, and every foreign function signature in `src/cuda_driver.rs` is documented as an A1 axiom.

## Layout

- `Cargo.toml` — standalone `std`-only crate (`edition = "2021"`, zero external dependencies, empty `[workspace]` table so Cargo never merges into parent workspaces).
- `src/ptx.rs` — safe, zero-`unsafe` PTX emitter for `vector_add` (`add.rn.f32`), `vector_scale` (`mul.rn.f32`), and `vector_axpy` (`fma.rn.f32`) targeting portable `PTX 8.0` / `sm_70` (default, Volta through Blackwell via driver JIT) and native `PTX 9.0` / `sm_120`. Uses explicit `cvta.to.global.u64`, `mad.lo.u32`, `mul.wide.u32`, strict `setp.ge.u32` / `@%p0 bra done;` bounds guards, coalesced `ld.global.f32` / `st.global.f32`, and pre-sized `String::with_capacity` buffers.
- `src/launch.rs` — safe, zero-`unsafe` launch geometry and buffer bounds checks: `Dim3`, `DEFAULT_BLOCK_SIZE = 256`, `overflow_safe_blocks` (no `u32` overflow even at `u32::MAX`), `DeviceSliceSpec` (checks `count <= len` and `len * size_of::<f32>()` overflow), `LaunchConfig::for_elementwise`, and `validate_launch` / `validate_launch_unary`.
- `src/cuda_driver.rs` — runtime loader for `nvcuda.dll` (Windows) and `libcuda.so.1` (Linux, linking `dl` for glibc < 2.34 compatibility) with no link-time dependency on the CUDA toolkit. Gracefully returns `CudaError::DriverUnavailable` when no driver or GPU is present. Provides single-threaded (`Rc`-based) RAII wrappers: `CudaContext` (including `sync()`), reusable `DeviceBuffer<T>` (sealed POD elements, skips `cuMemAlloc_v2(0)` for empty buffers), `CudaModule`, and `CudaFunction` (both synchronous and pipelined `*_async` launch helpers; rejects cross-context buffers via `CudaError::ContextMismatch` and checks null driver handles).
- `src/tests.rs` — pure host unit tests (no GPU required) plus an `#[ignore]` hardware smoke test.
- `src/main.rs` — CLI binary supporting `--emit-ptx`, `--run-tests` (default; add `--require-gpu` to fail instead of skipping when no GPU is present), and `--bench` (sync vs pipelined latency and 16M-element DRAM bandwidth).

## Usage

```sh
# Run pure unit tests (works on any host without a GPU)
cargo test

# Emit PTX to stdout
cargo run -- --emit-ptx vector_axpy --arch sm_70
cargo run -- --emit-ptx vector_axpy --arch sm_120

# Run hardware verification (exits 0 with SKIP if no GPU/driver is found)
cargo run -- --run-tests

# Require a local NVIDIA GPU (fails if unavailable)
cargo run -- --run-tests --require-gpu

# Run release hardware tests and latency/bandwidth benchmarks
cargo run --release -- --run-tests --bench --require-gpu

# Run the ignored hardware smoke unit test directly
cargo test -- --ignored
```

## Verification run (Windows, CUDA 13.3, RTX 5070)

All commands were executed inside `rattle/examples/ptx-host/` with `rustc 1.97.1`, `cargo 1.97.1`, `ptxas` 13.3 (`V13.3.33`), and an `NVIDIA GeForce RTX 5070` (`compute_cap 12.0`, driver `616.64`):

- `cargo fmt --check` — exit `0`
- `cargo clippy --all-targets -- -D warnings` — exit `0` (zero warnings)
- `cargo test` — `7 passed; 0 failed; 1 ignored` (`0.00s`)
- `cargo test -- --ignored` — `1 passed; 0 failed; 7 filtered out` (`0.15s`)
- `ptxas` offline validation:
  - CUDA 13.3 `ptxas` no longer supports `--gpu-name sm_70` (`ptxas fatal : Value 'sm_70' is not defined for option 'gpu-name'`; its minimum supported offline GPU target is `sm_75`).
  - `.target sm_70` (PTX 8.0) emitted PTX compiled with exit `0` under both `ptxas --gpu-name sm_75` and `ptxas --gpu-name sm_120` for all three kernels (`vector_add`: 12 regs, `vector_scale`: 10 regs, `vector_axpy`: 12 regs; 0 bytes stack frame, 0 bytes spill stores/loads).
  - `.target sm_120` (PTX 9.0) emitted PTX compiled with exit `0` under `ptxas --gpu-name sm_120` for all three kernels (`vector_add`: 12 regs, `vector_scale`: 10 regs, `vector_axpy`: 12 regs; 0 bytes stack frame, 0 bytes spill stores/loads).
- `cargo run --release -- --run-tests --bench --require-gpu`:
  ```text
  GPU: NVIDIA GeForce RTX 5070 (sm_120)
  PASS target=sm_70 ptx=8.0 kernels=3 counts=[0, 1, 3, 256, 300, 10000] sentinel_tail=37 bit-exact; reuse 100x axpy(n=10000) avg=14.3 us/launch
  BENCH target=sm_70 ptx=8.0 latency(n=10000, 1000x): sync=14.76 us/launch, pipelined=10.05 us/launch | bw(n=16M, 50x): add=531.2 GB/s, axpy=544.3 GB/s
  PASS target=sm_120 ptx=9.0 kernels=3 counts=[0, 1, 3, 256, 300, 10000] sentinel_tail=37 bit-exact; reuse 100x axpy(n=10000) avg=37.4 us/launch
  BENCH target=sm_120 ptx=9.0 latency(n=10000, 1000x): sync=15.06 us/launch, pipelined=11.83 us/launch | bw(n=16M, 50x): add=515.9 GB/s, axpy=524.0 GB/s
  ```
  Each launch tests negative values, `-0.0`/`+0.0`, positive and negative subnormals (`0x0000_0001`, `0x8000_0001`), fractional `f32` values, exact bit-for-bit equality against Rust IEEE-754 operations (`+`, `*`, `f32::mul_add`), a 37-element `0xDEAD_BEEF` sentinel tail left untouched past `count`, zero-length `DeviceBuffer::alloc(ctx, 0)`, and 100 reused-buffer `vector_axpy` launches with no reallocations inside the loop. The bandwidth benchmark transfers `16M * 3 * 4 = 192 MiB` per launch (well past L2 cache).

## What could not be verified

- **Linux (`libcuda.so.1`) compilation and runtime path** — only Windows (`nvcuda.dll`) was compiled and executed on this host.
- **Non-Blackwell GPU hardware** — `sm_70` PTX was JIT-loaded and verified on an RTX 5070 (`sm_120`), not on physical Volta/Turing/Ampere/Ada/Hopper GPUs.
- **Offline `ptxas --gpu-name sm_70` assembly** — CUDA 13.3 `ptxas` dropped `sm_70` as an offline target; `sm_70` PTX was checked offline with `--gpu-name sm_75` and `--gpu-name sm_120` instead, plus runtime JIT via `cuModuleLoadData`.
- **GPU CI execution** — hosted CI runners do not have NVIDIA GPUs, so CI can only run the pure unit tests and `--run-tests` skip path.
