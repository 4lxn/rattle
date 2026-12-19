# Roadmap

Open Rattles aims to run everywhere current hardware runs, with the same proof story as the x86-64 Linux target: code is proved against a model of the processor and the operating system, and what is trusted is written down. Every row links to a tracking issue. Pick one, comment there, and see [CONTRIBUTING.md](CONTRIBUTING.md).

We support current platforms only. Intel Macs, 32-bit x86 and 32-bit ARM are out of scope.

## Platforms

"Host" means the toolchain (`antt`, `rattle`) runs there. "Target" means proved Rattle programs run there.

| Platform | Host today | Target today | Tracking |
|---|---|---|---|
| Linux x86-64 | Yes | Yes | (the base) |
| Linux ARM64 | AnTT should build; CI lane wanted | No | [#21](https://github.com/open-rattles/rattle/issues/21), [#1](https://github.com/open-rattles/rattle/issues/1), [#7](https://github.com/open-rattles/rattle/issues/7) |
| Linux RISC-V (RV64GC) | No | No | [#14](https://github.com/open-rattles/rattle/issues/14) |
| macOS (Apple silicon) | AnTT only | No | [#15](https://github.com/open-rattles/rattle/issues/15) |
| Windows x86-64 | No | No | [#16](https://github.com/open-rattles/rattle/issues/16) |
| Windows ARM64 | No | No | [#17](https://github.com/open-rattles/rattle/issues/17) |
| iOS and iPadOS | (built on a Mac) | No | [#18](https://github.com/open-rattles/rattle/issues/18) |
| Android | (built on a desktop) | No | [#19](https://github.com/open-rattles/rattle/issues/19) |
| Web (WebAssembly + WASI) | (runs in browsers and runtimes) | No | [#20](https://github.com/open-rattles/rattle/issues/20) |

## GPU and ML accelerators

| Backend | Tracking |
|---|---|
| CUDA-compatible NVIDIA (PTX on NVIDIA's driver; not a CUDA clone), AMD ROCm / HIP, Vulkan (SPIR-V), OpenCL / SYCL, Apple Metal | [#22](https://github.com/open-rattles/rattle/issues/22) |
| Google TPU, AWS Trainium and Inferentia, through StableHLO | [#24](https://github.com/open-rattles/rattle/issues/24) |

## Languages and frameworks

| Goal | Tracking |
|---|---|
| Call proved Rattle code from Python (wheels on PyPI) and from PyTorch (custom operators, StableHLO) | [#26](https://github.com/open-rattles/rattle/issues/26) |

## How the platform work fits together

Most of the effort is shared, so the order matters:

1. **Name the target end to end** ([#1](https://github.com/open-rattles/rattle/issues/1) stage S1). Every other target waits on this.
2. **Processor models**: A64 ([#7](https://github.com/open-rattles/rattle/issues/7)), RV64 ([#14](https://github.com/open-rattles/rattle/issues/14)), wasm ([#20](https://github.com/open-rattles/rattle/issues/20)). These live in their own folders and can start now, in parallel.
3. **OS models**: split Linux into a neutral core plus arch layers (#1 stage S3), then Darwin (#15) and Windows (#16). macOS and Windows have no stable system call ABI, so those models describe library calls (`libSystem`, `ntdll` / `kernel32`) instead.
4. **Relaxed memory**: ARM, RISC-V and GPUs are weaker than x86. Threads stay off on those targets until #1 stage S6 lands.
5. **Packaging**: Mach-O, PE/COFF, Android `.so` with JNI, iOS static libraries, wasm modules.

## Infrastructure and tooling

| Item | Tracking |
|---|---|
| Fit the Linux gate on a free GitHub runner | [#5](https://github.com/open-rattles/rattle/issues/5) |
| A first Rattle hello world, timed against Rust | [#10](https://github.com/open-rattles/rattle/issues/10) |

## Research questions

The [open questions in the README](README.md#open-questions) (effects, legible contracts, stack bounds, liveness and constant time, FFI, kernels, scaling, incremental adoption, packages) are all open to contributors too. Open an issue to start one.
