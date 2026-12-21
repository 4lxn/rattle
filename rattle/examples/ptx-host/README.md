# ptx-host

Zero-dependency Rust PTX emitter and cross-platform CUDA Driver API + cuBLAS host runner for Open Rattle issues `#22` and `#297` (CUDA-compatible PTX, not a CUDA clone).

GPU compute is the **most research-heavy row** of the roadmap. This example sits at assurance level **A1**: the PTX emitter, NVIDIA's PTX-to-SASS compiler, the CUDA driver, cuBLAS/cuBLASLt, GPU firmware, and GPU hardware are all trusted, and every foreign function signature in `src/cuda_driver.rs` and `src/cublas.rs` is documented as an A1 axiom.

## Layout

- `Cargo.toml` — standalone `std`-only crate (`edition = "2021"`, zero external dependencies, empty `[workspace]` table so Cargo never merges into parent workspaces).
- `src/ptx.rs` — safe, zero-`unsafe` PTX emitter targeting portable `PTX 8.0` / `sm_70` (default, Volta through Blackwell via driver JIT) and native `PTX 9.0` / `sm_120`. Emits eight kernels with explicit `cvta.to.global.u64`, `.param .u64` pointers before scalar params, overflow-safe 64-bit byte offsets (`mul.wide.u32` / `shl.b64`), explicit IEEE-754 `rn` ops, and exact single-allocation `String::with_capacity` buffers:
  - `vector_add` (`add.rn.f32`), `vector_scale` (`mul.rn.f32`), `vector_axpy` (`fma.rn.f32`)
  - `vector_add_v4` (128-bit coalesced `ld.global.v4.f32` / `st.global.v4.f32` for `count / 4` vectors plus branch-free scalar tail for `count % 4`)
  - `reduce_sum_f32` (grid-stride `u64` loop over fixed 256-thread blocks / 8 warps, `shfl.sync.bfly.b32` with mask `0xffffffff`, 32-byte `.shared` scratch, uniform `bar.sync 0`)
  - `reduce_sum_v4_f32` (`.maxntid 256, 1, 1`, 128-bit `ld.global.v4.f32` grid-stride loop accumulating into 4 independent registers `%f0..%f3` for DRAM latency hiding/ILP, block-0 `count & 3` scalar tail, warp-shuffle + 32-byte `.shared` reduction)
  - `matmul_tiled_f32` (16×16 `.shared` tiled `C = A * B`, two 1024-byte tiles, zero-filled OOB loads for uniform `bar.sync 0`, 16× unrolled `fma.rn.f32`)
  - `matmul_regtiled_f32` (`.maxntid 256, 1, 1`, double-buffered `BM = 128, BN = 128, BK = 8`, `(16, 16, 1)` block, `8×8` output sub-tile = 64 `fma.rn.f32` accumulators/thread, transposed `smem_a[2][8][132]` and `smem_b[2][8][132]` = `16,896` bytes total `.align 16` for bank-conflict-free `ld.shared.v4.f32`, software-pipelined global loads overlapped across all 512 FMAs with a single uniform `bar.sync 0` per tile, arbitrary `(m, n, k)` bounds safety)
- `src/launch.rs` — safe, zero-`unsafe` launch geometry and buffer bounds checks: `Dim3`, `MatmulDims`, `DEFAULT_BLOCK_SIZE = 256`, `REDUCE_BLOCK_SIZE = 256`, `MATMUL_TILE_SIZE = 16`, `MATMUL_REGTILED_BM = 128`, `MATMUL_REGTILED_BN = 128`, `MATMUL_REGTILED_BLOCK = 16`, `VEC4_ALIGN = 16`, `overflow_safe_blocks`, `vec4_thread_count`, `DeviceSliceSpec`, `LaunchConfig::{for_elementwise, for_elementwise_vec4, for_reduce_256, for_matmul_2d, for_matmul_regtiled}`, and `validate_{launch, launch_unary, launch_vec4, vec4_alignment, reduce_256, reduce_v4_256, matmul}`.
- `src/cuda_driver.rs` — dynamic loader for `nvcuda.dll` (Windows, with `LoadLibraryExA` + `LOAD_WITH_ALTERED_SEARCH_PATH` helper shared with `cublas.rs`) and `libcuda.so.1` (Linux). Gracefully returns `CudaError::DriverUnavailable` when absent. Single-threaded (`Rc`, `!Send`/`!Sync`) RAII wrappers: `CudaContext`, reusable `DeviceBuffer<T>`, `CudaStream`, `CudaEvent`, zero-initialized `PinnedBuffer<T>`, `CudaModule`, and `CudaFunction` (preserving all existing APIs and adding `launch_reduce_sum_v4_f32_on_stream` and `launch_matmul_regtiled_f32_on_stream`).
- `src/cublas.rs` — zero-dependency dynamic cuBLAS FFI (`cublas64_13.dll` / `cublas64_12.dll` + `%CUDA_PATH%` fallbacks on Windows via `LOAD_WITH_ALTERED_SEARCH_PATH`; `libcublas.so.13` / `libcublas.so.12` / `libcublas.so` on Linux). Constants and signatures verified verbatim against CUDA 13.3 `cublas_api.h` and `library_types.h`. Single-threaded (`Rc`, `!Send`/`!Sync`) RAII `CublasHandle` destroying `cublasHandle_t` before unloading the DLL and releasing the CUDA context. Implements zero-copy row-major GEMM via column-major `C^T = B^T * A^T` with `i32::try_from`, `Rc::ptr_eq`, and `validate_matmul`:
  - `CublasHandle::sgemm_f32` (`cublasSgemm_v2`, exact FP32 CUDA cores)
  - `CublasHandle::gemm_tf32` (`cublasGemmEx` with `CUDA_R_32F` + `CUBLAS_COMPUTE_32F_FAST_TF32` + `CUBLAS_GEMM_DEFAULT_TENSOR_OP`, Tensor Cores)
- `src/tests.rs` — pure host unit tests (exact single-allocation capacity, parameter ordering, brace balance, PTX instruction presence, overflow, alignment, reduce/matmul validation) plus an `#[ignore]` hardware smoke test.
- `src/main.rs` — CLI binary supporting `--emit-ptx` (all 8 kernels), `--run-tests` (`--require-gpu` to fail instead of skipping), and `--bench` (GPU-side `CudaEvent` timing for bandwidth at 16M/64M, tiled vs register-tiled matmul, cuBLAS FP32/TF32, and pinned PCIe H2D/D2H).

Only `src/cuda_driver.rs` and `src/cublas.rs` contain `unsafe` code.

## Usage

```sh
# Run pure unit tests (works on any host without a GPU)
cargo test

# Emit PTX to stdout
cargo run -- --emit-ptx reduce_sum_v4_f32 --arch sm_70
cargo run -- --emit-ptx matmul_regtiled_f32 --arch sm_120

# Run hardware verification (exits 0 with SKIP if no GPU/driver is found)
cargo run -- --run-tests

# Require a local NVIDIA GPU (fails if unavailable)
cargo run -- --run-tests --require-gpu

# Run release hardware tests and benchmarks
cargo run --release -- --run-tests --bench --require-gpu

# Run the ignored hardware smoke unit test directly
cargo test -- --ignored
```

## Verification run (Windows, CUDA 13.3, RTX 5070)

Executed inside `rattle/examples/ptx-host/` with `rustc 1.97.1`, `cargo 1.97.1`, `ptxas` 13.3 (`V13.3.33`), and an `NVIDIA GeForce RTX 5070` (`compute_cap 12.0`, 12 GB GDDR7 @ 28 Gbps = 672 GB/s theoretical peak, max SM boost 3090 MHz, 250 W TDP):

- `cargo fmt --check` — exit `0`
- `cargo clippy --all-targets -- -D warnings` — exit `0` (zero warnings)
- `cargo test` — `13 passed; 0 failed; 1 ignored` (`0.00s`)
- `cargo test -- --ignored` — `1 passed; 0 failed; 13 filtered out` (`0.16s`)

### `ptxas` offline resource table (all 8 kernels: 0 B stack, 0 B spill stores, 0 B spill loads)

CUDA 13.3 `ptxas` dropped `--gpu-name sm_70`; `.target sm_70` (PTX 8.0) was checked offline with both `--gpu-name sm_75` and `--gpu-name sm_120`, and `.target sm_120` (PTX 9.0) with `--gpu-name sm_120` (identical register/smem/barrier counts to `sm_70 -> sm_120`):

| Kernel | `sm_70 -> sm_75` regs | `sm_70 -> sm_120` / `sm_120` regs | Barriers | Shared mem | Stack / Spill |
| --- | ---: | ---: | ---: | ---: | --- |
| `vector_add` | 12 | 12 | 0 | 0 B | 0 / 0 B |
| `vector_add_v4` | 18 | 22 | 0 | 0 B | 0 / 0 B |
| `vector_scale` | 10 | 10 | 0 | 0 B | 0 / 0 B |
| `vector_axpy` | 12 | 12 | 0 | 0 B | 0 / 0 B |
| `reduce_sum_f32` | 11 | 14 | 1 | 32 B | 0 / 0 B |
| `reduce_sum_v4_f32` | 22 | 20 | 1 | 32 B | 0 / 0 B |
| `matmul_tiled_f32` | 35 | 36 | 1 | 2,048 B | 0 / 0 B |
| `matmul_regtiled_f32` | 128 | 128 | 1 | 16,896 B | 0 / 0 B |

### RTX 5070 hardware verification & benchmarks (`CudaEvent::elapsed_ms`)

Final verification run (`cargo run --release -- --run-tests --bench --require-gpu`):

- Accuracy:
  - All 8 kernels passed bit-exact checks for both `sm_70` (PTX 8.0) and `sm_120` (PTX 9.0), including 37-element `0xDEAD_BEEF` sentinel tail untouched past bounds:
    - `reduce_sum_v4_f32`: `[0, 1, 3, 4, 5, 31, 32, 33, 256, 1_003, 10_003]` bit-exact integers + fractional `10_003` (`rel_tol = 1e-4`).
    - `matmul_regtiled_f32`: `1×1×1`, `17×19×23`, `130×135×25`, `256×256×256` bit-exact integers with untouched sentinel tail.
    - `cublas` (`17×19×23` / `256×256×256`): `sgemm_f32` `max_rel = 2.06e-7` / `1.74e-6`, `gemm_tf32` `max_rel = 9.41e-4` / `2.74e-3`.

| Benchmark | `sm_70` (PTX 8.0) | `sm_120` (PTX 9.0) | Peak observed (earlier identical-PTX run) |
| --- | ---: | ---: | ---: |
| `vector_add` (16M, 50×) | 529.3 GB/s (0.380 ms) | 533.0 GB/s (0.378 ms) | 585.1 GB/s |
| `vector_add_v4` (16M, 50×) | 523.3 GB/s (0.385 ms) | 533.1 GB/s (0.378 ms) | 586.2 GB/s |
| `vector_add` (64M, 20×) | 528.0 GB/s (1.525 ms) | 528.2 GB/s (1.525 ms) | 587.6 GB/s |
| `vector_add_v4` (64M, 20×) | 522.7 GB/s (1.541 ms) | 539.3 GB/s (1.493 ms) | 584.1 GB/s |
| `reduce_sum_f32` (16M, 50×) | 526.4 GB/s (0.127 ms) | 507.9 GB/s (0.132 ms) | 591.9 GB/s |
| `reduce_sum_v4_f32` (16M, 50×) | 532.4 GB/s (0.126 ms) | 548.9 GB/s (0.122 ms) | 617.8 GB/s |
| `reduce_sum_f32` (64M, 20×) | 522.4 GB/s (0.514 ms) | 535.5 GB/s (0.501 ms) | 591.1 GB/s |
| `reduce_sum_v4_f32` (64M, 20×) | 567.8 GB/s (0.473 ms) | 532.3 GB/s (0.504 ms) | 630.5 GB/s (93.8% GDDR7 peak) |
| `matmul_tiled_f32` (1024³, 20×) | 2.53 TFLOPS (0.850 ms) | 2.55 TFLOPS (0.843 ms) | 2.81 TFLOPS |
| `matmul_regtiled_f32` (1024³, 20×) | 14.15 TFLOPS (0.152 ms) | 13.26 TFLOPS (0.162 ms) | 14.93 TFLOPS |
| `matmul_regtiled_f32` (2048³, 10×) | 18.25 TFLOPS (0.941 ms) | 18.55 TFLOPS (0.926 ms) | 20.82 TFLOPS |
| `matmul_regtiled_f32` (4096³, 5×) | 20.72 TFLOPS (6.633 ms) | 20.74 TFLOPS (6.625 ms) | 22.79 TFLOPS (6.031 ms) |
| `cublasSgemm_v2` FP32 (2048³, 10×) | — | 22.03 TFLOPS (0.780 ms) | 24.64 TFLOPS (0.697 ms) |
| `cublasSgemm_v2` FP32 (4096³, 5×) | — | 21.56 TFLOPS (6.374 ms) | 22.54 TFLOPS (6.097 ms) |
| `cublasGemmEx` TF32 TC (2048³, 10×) | — | 29.75 TFLOPS (0.578 ms) | 30.69 TFLOPS (0.560 ms) |
| `cublasGemmEx` TF32 TC (4096³, 5×) | — | 31.95 TFLOPS (4.302 ms) | 33.72 TFLOPS (4.076 ms) |
| `PinnedBuffer` async H2D (64 MiB, 20×) | 24.4 GB/s | 27.1 GB/s | 28.1 GB/s |
| `PinnedBuffer` async D2H (64 MiB, 20×) | 26.0 GB/s | 24.5 GB/s | 28.0 GB/s |

*(Single-threaded desktop WDDM power/boost variation accounts for ~8–10% run-to-run spread between the peak and final runs; in both runs `matmul_regtiled_f32` sits at ~96–101% of `cublasSgemm_v2` on `4096³`.)*

## What could not be verified

- **Linux (`libcuda.so.1` and `libcublas.so.*`) compilation and runtime paths** — only Windows (`nvcuda.dll`, `cublas64_13.dll`) was compiled and executed on this host.
- **Non-Blackwell GPU hardware** — `sm_70` PTX was JIT-loaded and verified on an RTX 5070 (`sm_120`), not on physical Volta/Turing/Ampere/Ada/Hopper GPUs.
- **Offline `ptxas --gpu-name sm_70` assembly** — CUDA 13.3 `ptxas` dropped `sm_70` as an offline target; `sm_70` PTX was checked offline with `--gpu-name sm_75` and `--gpu-name sm_120` instead, plus runtime JIT via `cuModuleLoadData`.
- **GPU and cuBLAS CI execution** — hosted CI runners do not have NVIDIA GPUs or cuBLAS, so CI can only run the pure unit tests and `--run-tests` skip path.
