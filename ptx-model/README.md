# ptx-model

A deliberately small Lean model for a PTX-like f32 vector-add kernel. It is an
executable model and a set of checked examples, not a complete PTX ISA model.

## Included subset

- global f32 loads and stores with 4-byte alignment and bounds checks;
- f32 addition and unsigned 32-bit address arithmetic;
- an unsigned comparison and a conditional branch;
- private registers, a program counter, and a finite shared global memory;
- sequential execution of threads with fuel-bounded interpretation.

The vector-add example stores three contiguous vectors in one memory allocation.
The tests check the result, an out-of-bounds thread, invalid addresses, and
binary32 rounding.

## Build and check

From this directory, with Lean 4.33.1 installed through elan:

```sh
elan toolchain install leanprover/lean4:v4.33.1
elan run leanprover/lean4:v4.33.1 lake build
```

## Limits

This is not an AnTT twin yet. It does not model barriers, atomics, warp
operations, the PTX scoped memory-consistency model, the CUDA driver, or a real
GPU. Those remain separate work; no hardware validation is claimed here.
