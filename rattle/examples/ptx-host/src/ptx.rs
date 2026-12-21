// Copyright 2026 Open Rattle contributors
// SPDX-License-Identifier: Apache-2.0

//! Pure, zero-dependency PTX emitter for elementwise, vectorized, reduction,
//! and tiled matrix-multiply `f32` kernels.
//!
//! All emitted kernels follow the CUDA Driver API `.param` ABI (64-bit device
//! pointers first to avoid internal padding), use explicit `cvta.to.global.u64`
//! state-space conversions, compute overflow-safe 64-bit byte offsets with
//! `mul.wide.u32` or `shl.b64`, and use explicit IEEE-754 round-to-nearest-even
//! (`rn`) ops.
//!
//! This module contains no `unsafe` code.

use std::ffi::{CString, NulError};
use std::fmt::{self, Write as _};

/// PTX ISA version directive (`.version major.minor`).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct PtxVersion {
    pub major: u32,
    pub minor: u32,
}

impl fmt::Display for PtxVersion {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}.{}", self.major, self.minor)
    }
}

/// PTX 8.0, broadly supported across Volta through Blackwell via driver JIT.
pub const PTX_8_0: PtxVersion = PtxVersion { major: 8, minor: 0 };

/// PTX 9.0, supporting native Blackwell (`sm_120`) code generation.
pub const PTX_9_0: PtxVersion = PtxVersion { major: 9, minor: 0 };

/// PTX emission target combining PTX ISA version and virtual SM architecture.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct PtxTarget {
    pub version: PtxVersion,
    pub arch: &'static str,
}

/// Portable default target: PTX 8.0 / `sm_70` (Volta → Blackwell via driver JIT).
pub const TARGET_SM_70: PtxTarget = PtxTarget {
    version: PTX_8_0,
    arch: "sm_70",
};

/// Native Blackwell target: PTX 9.0 / `sm_120`.
pub const TARGET_SM_120: PtxTarget = PtxTarget {
    version: PTX_9_0,
    arch: "sm_120",
};

impl Default for PtxTarget {
    fn default() -> Self {
        TARGET_SM_70
    }
}

impl PtxTarget {
    /// Looks up a supported PTX target by architecture name.
    pub fn from_arch(arch: &str) -> Option<Self> {
        match arch {
            "sm_70" => Some(TARGET_SM_70),
            "sm_120" => Some(TARGET_SM_120),
            _ => None,
        }
    }
}

/// PTX `f32` kernels supported by this example.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum KernelKind {
    VectorAdd,
    VectorAddV4,
    VectorScale,
    VectorAxpy,
    ReduceSumF32,
    ReduceSumV4F32,
    MatmulTiledF32,
    MatmulRegtiledF32,
}

impl KernelKind {
    /// Canonical `.entry` symbol name used in PTX and `cuModuleGetFunction`.
    pub const fn name(self) -> &'static str {
        match self {
            Self::VectorAdd => "vector_add",
            Self::VectorAddV4 => "vector_add_v4",
            Self::VectorScale => "vector_scale",
            Self::VectorAxpy => "vector_axpy",
            Self::ReduceSumF32 => "reduce_sum_f32",
            Self::ReduceSumV4F32 => "reduce_sum_v4_f32",
            Self::MatmulTiledF32 => "matmul_tiled_f32",
            Self::MatmulRegtiledF32 => "matmul_regtiled_f32",
        }
    }

    /// Parses a kernel name from CLI text.
    pub fn parse(s: &str) -> Option<Self> {
        match s {
            "vector_add" => Some(Self::VectorAdd),
            "vector_add_v4" => Some(Self::VectorAddV4),
            "vector_scale" => Some(Self::VectorScale),
            "vector_axpy" => Some(Self::VectorAxpy),
            "reduce_sum_f32" => Some(Self::ReduceSumF32),
            "reduce_sum_v4_f32" => Some(Self::ReduceSumV4F32),
            "matmul_tiled_f32" => Some(Self::MatmulTiledF32),
            "matmul_regtiled_f32" => Some(Self::MatmulRegtiledF32),
            _ => None,
        }
    }

    /// Emits PTX source text for this kernel targeting `target`.
    pub fn emit(self, target: PtxTarget) -> String {
        match self {
            Self::VectorAdd => emit_vector_add(target),
            Self::VectorAddV4 => emit_vector_add_v4(target),
            Self::VectorScale => emit_vector_scale(target),
            Self::VectorAxpy => emit_vector_axpy(target),
            Self::ReduceSumF32 => emit_reduce_sum_f32(target),
            Self::ReduceSumV4F32 => emit_reduce_sum_v4_f32(target),
            Self::MatmulTiledF32 => emit_matmul_tiled_f32(target),
            Self::MatmulRegtiledF32 => emit_matmul_regtiled_f32(target),
        }
    }
}

fn write_header(buf: &mut String, target: PtxTarget) {
    let _ = writeln!(buf, ".version {}", target.version);
    let _ = writeln!(buf, ".target {}", target.arch);
    let _ = writeln!(buf, ".address_size 64");
    buf.push('\n');
}

fn write_index_and_guard(buf: &mut String) {
    buf.push_str(
        "\tmov.u32 %r0, %ctaid.x;\n\
         \tmov.u32 %r1, %ntid.x;\n\
         \tmov.u32 %r2, %tid.x;\n\
         \tmad.lo.u32 %r3, %r0, %r1, %r2;\n\
         \tld.param.u32 %r4, [param_count];\n\
         \tsetp.ge.u32 %p0, %r3, %r4;\n\
         \t@%p0 bra done;\n\n\
         \tmul.wide.u32 %rd0, %r3, 4;\n\n",
    );
}

/// Emits PTX for `out[i] = a[i] + b[i]` (`f32`, IEEE-754 round-to-nearest-even).
///
/// Parameter ABI order: `(a: *const f32, b: *const f32, out: *mut f32, count: u32)`.
pub fn emit_vector_add(target: PtxTarget) -> String {
    let mut buf = String::with_capacity(896);
    write_header(&mut buf, target);
    buf.push_str(
        ".visible .entry vector_add(\n\
         \t.param .u64 param_a,\n\
         \t.param .u64 param_b,\n\
         \t.param .u64 param_out,\n\
         \t.param .u32 param_count\n\
         )\n\
         {\n\
         \t.reg .pred %p<1>;\n\
         \t.reg .u32 %r<5>;\n\
         \t.reg .f32 %f<3>;\n\
         \t.reg .u64 %rd<10>;\n\n",
    );
    write_index_and_guard(&mut buf);
    buf.push_str(
        "\tld.param.u64 %rd1, [param_a];\n\
         \tcvta.to.global.u64 %rd2, %rd1;\n\
         \tadd.u64 %rd3, %rd2, %rd0;\n\
         \tld.global.f32 %f0, [%rd3];\n\n\
         \tld.param.u64 %rd4, [param_b];\n\
         \tcvta.to.global.u64 %rd5, %rd4;\n\
         \tadd.u64 %rd6, %rd5, %rd0;\n\
         \tld.global.f32 %f1, [%rd6];\n\n\
         \tadd.rn.f32 %f2, %f0, %f1;\n\n\
         \tld.param.u64 %rd7, [param_out];\n\
         \tcvta.to.global.u64 %rd8, %rd7;\n\
         \tadd.u64 %rd9, %rd8, %rd0;\n\
         \tst.global.f32 [%rd9], %f2;\n\n\
         done:\n\
         \tret;\n\
         }\n",
    );
    buf
}

/// Emits PTX for `out[i] = alpha * a[i]` (`f32`, IEEE-754 round-to-nearest-even).
///
/// Parameter ABI order: `(a: *const f32, out: *mut f32, alpha: f32, count: u32)`.
pub fn emit_vector_scale(target: PtxTarget) -> String {
    let mut buf = String::with_capacity(832);
    write_header(&mut buf, target);
    buf.push_str(
        ".visible .entry vector_scale(\n\
         \t.param .u64 param_a,\n\
         \t.param .u64 param_out,\n\
         \t.param .f32 param_alpha,\n\
         \t.param .u32 param_count\n\
         )\n\
         {\n\
         \t.reg .pred %p<1>;\n\
         \t.reg .u32 %r<5>;\n\
         \t.reg .f32 %f<3>;\n\
         \t.reg .u64 %rd<7>;\n\n",
    );
    write_index_and_guard(&mut buf);
    buf.push_str(
        "\tld.param.u64 %rd1, [param_a];\n\
         \tcvta.to.global.u64 %rd2, %rd1;\n\
         \tadd.u64 %rd3, %rd2, %rd0;\n\
         \tld.global.f32 %f0, [%rd3];\n\n\
         \tld.param.f32 %f1, [param_alpha];\n\
         \tmul.rn.f32 %f2, %f1, %f0;\n\n\
         \tld.param.u64 %rd4, [param_out];\n\
         \tcvta.to.global.u64 %rd5, %rd4;\n\
         \tadd.u64 %rd6, %rd5, %rd0;\n\
         \tst.global.f32 [%rd6], %f2;\n\n\
         done:\n\
         \tret;\n\
         }\n",
    );
    buf
}

/// Emits PTX for `out[i] = fma(alpha, a[i], b[i])` (`f32`, single-rounding IEEE-754).
///
/// Uses `fma.rn.f32`, matching Rust's `f32::mul_add(alpha, a[i], b[i])` bit-for-bit
/// for normal, signed-zero, and subnormal inputs (no `ftz`).
///
/// Parameter ABI order:
/// `(a: *const f32, b: *const f32, out: *mut f32, alpha: f32, count: u32)`.
pub fn emit_vector_axpy(target: PtxTarget) -> String {
    let mut buf = String::with_capacity(960);
    write_header(&mut buf, target);
    buf.push_str(
        ".visible .entry vector_axpy(\n\
         \t.param .u64 param_a,\n\
         \t.param .u64 param_b,\n\
         \t.param .u64 param_out,\n\
         \t.param .f32 param_alpha,\n\
         \t.param .u32 param_count\n\
         )\n\
         {\n\
         \t.reg .pred %p<1>;\n\
         \t.reg .u32 %r<5>;\n\
         \t.reg .f32 %f<4>;\n\
         \t.reg .u64 %rd<10>;\n\n",
    );
    write_index_and_guard(&mut buf);
    buf.push_str(
        "\tld.param.u64 %rd1, [param_a];\n\
         \tcvta.to.global.u64 %rd2, %rd1;\n\
         \tadd.u64 %rd3, %rd2, %rd0;\n\
         \tld.global.f32 %f0, [%rd3];\n\n\
         \tld.param.u64 %rd4, [param_b];\n\
         \tcvta.to.global.u64 %rd5, %rd4;\n\
         \tadd.u64 %rd6, %rd5, %rd0;\n\
         \tld.global.f32 %f1, [%rd6];\n\n\
         \tld.param.f32 %f2, [param_alpha];\n\
         \tfma.rn.f32 %f3, %f2, %f0, %f1;\n\n\
         \tld.param.u64 %rd7, [param_out];\n\
         \tcvta.to.global.u64 %rd8, %rd7;\n\
         \tadd.u64 %rd9, %rd8, %rd0;\n\
         \tst.global.f32 [%rd9], %f3;\n\n\
         done:\n\
         \tret;\n\
         }\n",
    );
    buf
}

/// Emits vectorized 128-bit PTX for `out[i] = a[i] + b[i]` (`f32`, IEEE-754 `rn`).
///
/// Uses `ld.global.v4.f32` and `st.global.v4.f32` for the bulk `count / 4`
/// 4-element vectors and scalar `ld.global.f32` / `st.global.f32` for the
/// remaining `0..3` tail elements. Requires 16-byte aligned base pointers.
///
/// Parameter ABI order: `(a: *const f32, b: *const f32, out: *mut f32, count: u32)`.
pub fn emit_vector_add_v4(target: PtxTarget) -> String {
    let mut buf = String::with_capacity(1664);
    write_header(&mut buf, target);
    buf.push_str(
        ".visible .entry vector_add_v4(\n\
         \t.param .u64 param_a,\n\
         \t.param .u64 param_b,\n\
         \t.param .u64 param_out,\n\
         \t.param .u32 param_count\n\
         )\n\
         {\n\
         \t.reg .pred %p<2>;\n\
         \t.reg .u32 %r<8>;\n\
         \t.reg .f32 %f<12>;\n\
         \t.reg .u64 %rd<10>;\n\n\
         \tmov.u32 %r0, %ctaid.x;\n\
         \tmov.u32 %r1, %ntid.x;\n\
         \tmov.u32 %r2, %tid.x;\n\
         \tmad.lo.u32 %r3, %r0, %r1, %r2;\n\
         \tld.param.u32 %r4, [param_count];\n\
         \tshr.u32 %r5, %r4, 2;\n\
         \tand.b32 %r7, %r4, 3;\n\
         \tadd.u32 %r6, %r5, %r7;\n\
         \tsetp.ge.u32 %p0, %r3, %r6;\n\
         \t@%p0 bra done;\n\n\
         \tld.param.u64 %rd1, [param_a];\n\
         \tcvta.to.global.u64 %rd2, %rd1;\n\
         \tld.param.u64 %rd4, [param_b];\n\
         \tcvta.to.global.u64 %rd5, %rd4;\n\
         \tld.param.u64 %rd7, [param_out];\n\
         \tcvta.to.global.u64 %rd8, %rd7;\n\n\
         \tsetp.ge.u32 %p1, %r3, %r5;\n\
         \t@%p1 bra tail;\n\n\
         \tmul.wide.u32 %rd0, %r3, 16;\n\
         \tadd.u64 %rd3, %rd2, %rd0;\n\
         \tld.global.v4.f32 {%f0, %f1, %f2, %f3}, [%rd3];\n\n\
         \tadd.u64 %rd6, %rd5, %rd0;\n\
         \tld.global.v4.f32 {%f4, %f5, %f6, %f7}, [%rd6];\n\n\
         \tadd.rn.f32 %f8, %f0, %f4;\n\
         \tadd.rn.f32 %f9, %f1, %f5;\n\
         \tadd.rn.f32 %f10, %f2, %f6;\n\
         \tadd.rn.f32 %f11, %f3, %f7;\n\n\
         \tadd.u64 %rd9, %rd8, %rd0;\n\
         \tst.global.v4.f32 [%rd9], {%f8, %f9, %f10, %f11};\n\
         \tbra done;\n\n\
         tail:\n\
         \tsub.u32 %r6, %r3, %r5;\n\
         \tshl.b32 %r5, %r5, 2;\n\
         \tadd.u32 %r6, %r5, %r6;\n\
         \tmul.wide.u32 %rd0, %r6, 4;\n\n\
         \tadd.u64 %rd3, %rd2, %rd0;\n\
         \tld.global.f32 %f0, [%rd3];\n\
         \tadd.u64 %rd6, %rd5, %rd0;\n\
         \tld.global.f32 %f1, [%rd6];\n\
         \tadd.rn.f32 %f2, %f0, %f1;\n\
         \tadd.u64 %rd9, %rd8, %rd0;\n\
         \tst.global.f32 [%rd9], %f2;\n\n\
         done:\n\
         \tret;\n\
         }\n",
    );
    buf
}

/// Emits PTX for a grid-stride block reduction writing one partial sum per block.
///
/// Requires a fixed block size of 256 threads (8 warps). All 32 lanes of every
/// warp reach every `shfl.sync.bfly.b32` with membermask `0xffffffff`, and all
/// 256 threads reach `bar.sync 0`. Out-of-bounds lanes contribute `0.0f32`.
///
/// Parameter ABI order:
/// `(input: *const f32, partial_out: *mut f32, count: u32)`.
pub fn emit_reduce_sum_f32(target: PtxTarget) -> String {
    let mut buf = String::with_capacity(2560);
    write_header(&mut buf, target);
    buf.push_str(
        ".visible .entry reduce_sum_f32(\n\
         \t.param .u64 param_input,\n\
         \t.param .u64 param_partial_out,\n\
         \t.param .u32 param_count\n\
         )\n\
         {\n\
         \t.shared .align 4 .b8 smem[32];\n\
         \t.reg .pred %p<5>;\n\
         \t.reg .u32 %r<12>;\n\
         \t.reg .f32 %f<2>;\n\
         \t.reg .u64 %rd<10>;\n\n\
         \tmov.u32 %r0, %tid.x;\n\
         \tmov.u32 %r1, %ctaid.x;\n\
         \tmov.u32 %r2, %ntid.x;\n\
         \tmov.u32 %r3, %nctaid.x;\n\
         \tld.param.u32 %r4, [param_count];\n\
         \tcvt.u64.u32 %rd4, %r4;\n\
         \tcvt.u64.u32 %rd5, %r0;\n\
         \tmad.wide.u32 %rd0, %r1, %r2, %rd5;\n\
         \tmul.wide.u32 %rd1, %r3, %r2;\n\n\
         \tld.param.u64 %rd7, [param_input];\n\
         \tcvta.to.global.u64 %rd2, %rd7;\n\
         \tmov.f32 %f0, 0f00000000;\n\n\
         loop:\n\
         \tsetp.ge.u64 %p0, %rd0, %rd4;\n\
         \t@%p0 bra reduce_warp;\n\
         \tshl.b64 %rd3, %rd0, 2;\n\
         \tadd.u64 %rd6, %rd2, %rd3;\n\
         \tld.global.f32 %f1, [%rd6];\n\
         \tadd.rn.f32 %f0, %f0, %f1;\n\
         \tadd.u64 %rd0, %rd0, %rd1;\n\
         \tbra loop;\n\n\
         reduce_warp:\n",
    );
    for offset in [16u32, 8, 4, 2, 1] {
        let _ = write!(
            buf,
            "\tmov.b32 %r6, %f0;\n\
             \tshfl.sync.bfly.b32 %r7, %r6, {offset}, 0x1f, 0xffffffff;\n\
             \tmov.b32 %f1, %r7;\n\
             \tadd.rn.f32 %f0, %f0, %f1;\n"
        );
    }
    buf.push_str(
        "\n\tand.b32 %r8, %r0, 31;\n\
         \tshr.u32 %r9, %r0, 5;\n\
         \tsetp.ne.u32 %p1, %r8, 0;\n\
         \t@%p1 bra after_smem_store;\n\
         \tshl.b32 %r10, %r9, 2;\n\
         \tmov.u32 %r11, smem;\n\
         \tadd.u32 %r11, %r11, %r10;\n\
         \tst.shared.f32 [%r11], %f0;\n\
         after_smem_store:\n\
         \tbar.sync 0;\n\n\
         \tsetp.ge.u32 %p2, %r9, 1;\n\
         \t@%p2 bra done;\n\n\
         \tmov.f32 %f0, 0f00000000;\n\
         \tsetp.ge.u32 %p3, %r8, 8;\n\
         \t@%p3 bra reduce_final;\n\
         \tshl.b32 %r10, %r8, 2;\n\
         \tmov.u32 %r11, smem;\n\
         \tadd.u32 %r11, %r11, %r10;\n\
         \tld.shared.f32 %f0, [%r11];\n\n\
         reduce_final:\n",
    );
    for offset in [4u32, 2, 1] {
        let _ = write!(
            buf,
            "\tmov.b32 %r6, %f0;\n\
             \tshfl.sync.bfly.b32 %r7, %r6, {offset}, 0x1f, 0xffffffff;\n\
             \tmov.b32 %f1, %r7;\n\
             \tadd.rn.f32 %f0, %f0, %f1;\n"
        );
    }
    buf.push_str(
        "\n\tsetp.ne.u32 %p4, %r8, 0;\n\
         \t@%p4 bra done;\n\
         \tld.param.u64 %rd8, [param_partial_out];\n\
         \tcvta.to.global.u64 %rd9, %rd8;\n\
         \tmul.wide.u32 %rd3, %r1, 4;\n\
         \tadd.u64 %rd9, %rd9, %rd3;\n\
         \tst.global.f32 [%rd9], %f0;\n\n\
         done:\n\
         \tret;\n\
         }\n",
    );
    buf
}

/// Emits vectorized 128-bit PTX for a grid-stride block reduction writing one
/// partial sum per block.
///
/// Uses `ld.global.v4.f32` accumulating into 4 independent `f32` registers for
/// instruction-level parallelism, folds them before handling the `count & 3`
/// scalar tail on block 0 threads `0..3`, then performs warp-shuffle and
/// shared-memory reduction across 256 threads (8 warps). Requires 16-byte
/// aligned `input` base pointer and a fixed block size of 256 threads.
///
/// Parameter ABI order:
/// `(input: *const f32, partial_out: *mut f32, count: u32)`.
pub fn emit_reduce_sum_v4_f32(target: PtxTarget) -> String {
    let mut buf = String::with_capacity(3072);
    write_header(&mut buf, target);
    buf.push_str(
        ".visible .entry reduce_sum_v4_f32(\n\
         \t.param .u64 param_input,\n\
         \t.param .u64 param_partial_out,\n\
         \t.param .u32 param_count\n\
         )\n\
         .maxntid 256, 1, 1\n\
         {\n\
         \t.shared .align 4 .b8 smem[32];\n\
         \t.reg .pred %p<6>;\n\
         \t.reg .u32 %r<14>;\n\
         \t.reg .f32 %f<8>;\n\
         \t.reg .u64 %rd<10>;\n\n\
         \tmov.u32 %r0, %tid.x;\n\
         \tmov.u32 %r1, %ctaid.x;\n\
         \tmov.u32 %r2, %ntid.x;\n\
         \tmov.u32 %r3, %nctaid.x;\n\
         \tld.param.u32 %r4, [param_count];\n\
         \tshr.u32 %r12, %r4, 2;\n\
         \tand.b32 %r5, %r4, 3;\n\
         \tcvt.u64.u32 %rd4, %r12;\n\
         \tcvt.u64.u32 %rd5, %r0;\n\
         \tmad.wide.u32 %rd0, %r1, %r2, %rd5;\n\
         \tmul.wide.u32 %rd1, %r3, %r2;\n\n\
         \tld.param.u64 %rd7, [param_input];\n\
         \tcvta.to.global.u64 %rd2, %rd7;\n\
         \tmov.f32 %f0, 0f00000000;\n\
         \tmov.f32 %f1, 0f00000000;\n\
         \tmov.f32 %f2, 0f00000000;\n\
         \tmov.f32 %f3, 0f00000000;\n\n\
         loop:\n\
         \tsetp.ge.u64 %p0, %rd0, %rd4;\n\
         \t@%p0 bra fold_accum;\n\
         \tshl.b64 %rd3, %rd0, 4;\n\
         \tadd.u64 %rd6, %rd2, %rd3;\n\
         \tld.global.v4.f32 {%f4, %f5, %f6, %f7}, [%rd6];\n\
         \tadd.rn.f32 %f0, %f0, %f4;\n\
         \tadd.rn.f32 %f1, %f1, %f5;\n\
         \tadd.rn.f32 %f2, %f2, %f6;\n\
         \tadd.rn.f32 %f3, %f3, %f7;\n\
         \tadd.u64 %rd0, %rd0, %rd1;\n\
         \tbra loop;\n\n\
         fold_accum:\n\
         \tadd.rn.f32 %f0, %f0, %f1;\n\
         \tadd.rn.f32 %f2, %f2, %f3;\n\
         \tadd.rn.f32 %f0, %f0, %f2;\n\n\
         \tsetp.ne.u32 %p5, %r1, 0;\n\
         \tsetp.ge.or.u32 %p5, %r0, %r5, %p5;\n\
         \t@%p5 bra reduce_warp;\n\
         \tshl.b32 %r13, %r12, 2;\n\
         \tadd.u32 %r13, %r13, %r0;\n\
         \tmul.wide.u32 %rd3, %r13, 4;\n\
         \tadd.u64 %rd6, %rd2, %rd3;\n\
         \tld.global.f32 %f4, [%rd6];\n\
         \tadd.rn.f32 %f0, %f0, %f4;\n\n\
         reduce_warp:\n",
    );
    write_reduce_256_epilogue(&mut buf);
    buf
}

fn write_reduce_256_epilogue(buf: &mut String) {
    for offset in [16u32, 8, 4, 2, 1] {
        let _ = write!(
            buf,
            "\tmov.b32 %r6, %f0;\n\
             \tshfl.sync.bfly.b32 %r7, %r6, {offset}, 0x1f, 0xffffffff;\n\
             \tmov.b32 %f1, %r7;\n\
             \tadd.rn.f32 %f0, %f0, %f1;\n"
        );
    }
    buf.push_str(
        "\n\tand.b32 %r8, %r0, 31;\n\
         \tshr.u32 %r9, %r0, 5;\n\
         \tsetp.ne.u32 %p1, %r8, 0;\n\
         \t@%p1 bra after_smem_store;\n\
         \tshl.b32 %r10, %r9, 2;\n\
         \tmov.u32 %r11, smem;\n\
         \tadd.u32 %r11, %r11, %r10;\n\
         \tst.shared.f32 [%r11], %f0;\n\
         after_smem_store:\n\
         \tbar.sync 0;\n\n\
         \tsetp.ge.u32 %p2, %r9, 1;\n\
         \t@%p2 bra done;\n\n\
         \tmov.f32 %f0, 0f00000000;\n\
         \tsetp.ge.u32 %p3, %r8, 8;\n\
         \t@%p3 bra reduce_final;\n\
         \tshl.b32 %r10, %r8, 2;\n\
         \tmov.u32 %r11, smem;\n\
         \tadd.u32 %r11, %r11, %r10;\n\
         \tld.shared.f32 %f0, [%r11];\n\n\
         reduce_final:\n",
    );
    for offset in [4u32, 2, 1] {
        let _ = write!(
            buf,
            "\tmov.b32 %r6, %f0;\n\
             \tshfl.sync.bfly.b32 %r7, %r6, {offset}, 0x1f, 0xffffffff;\n\
             \tmov.b32 %f1, %r7;\n\
             \tadd.rn.f32 %f0, %f0, %f1;\n"
        );
    }
    buf.push_str(
        "\n\tsetp.ne.u32 %p4, %r8, 0;\n\
         \t@%p4 bra done;\n\
         \tld.param.u64 %rd8, [param_partial_out];\n\
         \tcvta.to.global.u64 %rd9, %rd8;\n\
         \tmul.wide.u32 %rd3, %r1, 4;\n\
         \tadd.u64 %rd9, %rd9, %rd3;\n\
         \tst.global.f32 [%rd9], %f0;\n\n\
         done:\n\
         \tret;\n\
         }\n",
    );
}

/// Emits PTX for a 16x16 shared-memory tiled `f32` matrix multiply
/// `C (m x n) = A (m x k) * B (k x n)`.
///
/// Requires block size `(16, 16, 1)` (256 threads). Out-of-bounds tile loads
/// zero-fill shared memory so every thread executes both `bar.sync 0` barriers
/// uniformly for arbitrary matrix dimensions `(m, n, k)`.
///
/// Parameter ABI order:
/// `(a: *const f32, b: *const f32, c: *mut f32, m: u32, n: u32, k: u32)`.
pub fn emit_matmul_tiled_f32(target: PtxTarget) -> String {
    let mut buf = String::with_capacity(4096);
    write_header(&mut buf, target);
    buf.push_str(
        ".visible .entry matmul_tiled_f32(\n\
         \t.param .u64 param_a,\n\
         \t.param .u64 param_b,\n\
         \t.param .u64 param_c,\n\
         \t.param .u32 param_m,\n\
         \t.param .u32 param_n,\n\
         \t.param .u32 param_k\n\
         )\n\
         {\n\
         \t.shared .align 4 .b8 smem_a[1024];\n\
         \t.shared .align 4 .b8 smem_b[1024];\n\
         \t.reg .pred %p<4>;\n\
         \t.reg .u32 %r<19>;\n\
         \t.reg .f32 %f<3>;\n\
         \t.reg .u64 %rd<10>;\n\n\
         \tmov.u32 %r0, %tid.x;\n\
         \tmov.u32 %r1, %tid.y;\n\
         \tmov.u32 %r2, %ctaid.x;\n\
         \tmov.u32 %r3, %ctaid.y;\n\
         \tshl.b32 %r4, %r3, 4;\n\
         \tadd.u32 %r4, %r4, %r1;\n\
         \tshl.b32 %r5, %r2, 4;\n\
         \tadd.u32 %r5, %r5, %r0;\n\
         \tld.param.u32 %r6, [param_m];\n\
         \tld.param.u32 %r7, [param_n];\n\
         \tld.param.u32 %r8, [param_k];\n\n\
         \tshr.u32 %r9, %r8, 4;\n\
         \tand.b32 %r10, %r8, 15;\n\
         \tsetp.ne.u32 %p0, %r10, 0;\n\
         \tselp.u32 %r10, 1, 0, %p0;\n\
         \tadd.u32 %r9, %r9, %r10;\n\n\
         \tshl.b32 %r11, %r1, 4;\n\
         \tadd.u32 %r11, %r11, %r0;\n\
         \tshl.b32 %r11, %r11, 2;\n\
         \tshl.b32 %r12, %r1, 6;\n\
         \tmov.u32 %r13, smem_a;\n\
         \tadd.u32 %r12, %r13, %r12;\n\
         \tshl.b32 %r13, %r0, 2;\n\
         \tmov.u32 %r14, smem_b;\n\
         \tadd.u32 %r13, %r14, %r13;\n\n\
         \tld.param.u64 %rd0, [param_a];\n\
         \tcvta.to.global.u64 %rd1, %rd0;\n\
         \tld.param.u64 %rd0, [param_b];\n\
         \tcvta.to.global.u64 %rd2, %rd0;\n\
         \tld.param.u64 %rd0, [param_c];\n\
         \tcvta.to.global.u64 %rd3, %rd0;\n\n\
         \tmov.f32 %f0, 0f00000000;\n\
         \tmov.u32 %r14, 0;\n\n\
         tile_loop:\n\
         \tsetp.ge.u32 %p0, %r14, %r9;\n\
         \t@%p0 bra store;\n\n\
         \tshl.b32 %r15, %r14, 4;\n\n\
         \tadd.u32 %r16, %r15, %r0;\n\
         \tsetp.lt.u32 %p1, %r4, %r6;\n\
         \tsetp.lt.and.u32 %p1, %r16, %r8, %p1;\n\
         \tmov.f32 %f1, 0f00000000;\n\
         \t@!%p1 bra store_a;\n\
         \tmul.wide.u32 %rd4, %r4, %r8;\n\
         \tcvt.u64.u32 %rd5, %r16;\n\
         \tadd.u64 %rd4, %rd4, %rd5;\n\
         \tshl.b64 %rd4, %rd4, 2;\n\
         \tadd.u64 %rd6, %rd1, %rd4;\n\
         \tld.global.f32 %f1, [%rd6];\n\
         store_a:\n\
         \tmov.u32 %r18, smem_a;\n\
         \tadd.u32 %r18, %r18, %r11;\n\
         \tst.shared.f32 [%r18], %f1;\n\n\
         \tadd.u32 %r17, %r15, %r1;\n\
         \tsetp.lt.u32 %p2, %r17, %r8;\n\
         \tsetp.lt.and.u32 %p2, %r5, %r7, %p2;\n\
         \tmov.f32 %f2, 0f00000000;\n\
         \t@!%p2 bra store_b;\n\
         \tmul.wide.u32 %rd4, %r17, %r7;\n\
         \tcvt.u64.u32 %rd5, %r5;\n\
         \tadd.u64 %rd4, %rd4, %rd5;\n\
         \tshl.b64 %rd4, %rd4, 2;\n\
         \tadd.u64 %rd6, %rd2, %rd4;\n\
         \tld.global.f32 %f2, [%rd6];\n\
         store_b:\n\
         \tmov.u32 %r18, smem_b;\n\
         \tadd.u32 %r18, %r18, %r11;\n\
         \tst.shared.f32 [%r18], %f2;\n\n\
         \tbar.sync 0;\n\n",
    );
    for j in 0..16u32 {
        let a_off = j * 4;
        let b_off = j * 64;
        if j == 0 {
            buf.push_str(
                "\tld.shared.f32 %f1, [%r12];\n\
                 \tld.shared.f32 %f2, [%r13];\n\
                 \tfma.rn.f32 %f0, %f1, %f2, %f0;\n",
            );
        } else {
            let _ = write!(
                buf,
                "\tld.shared.f32 %f1, [%r12+{a_off}];\n\
                 \tld.shared.f32 %f2, [%r13+{b_off}];\n\
                 \tfma.rn.f32 %f0, %f1, %f2, %f0;\n"
            );
        }
    }
    buf.push_str(
        "\n\tbar.sync 0;\n\
         \tadd.u32 %r14, %r14, 1;\n\
         \tbra tile_loop;\n\n\
         store:\n\
         \tsetp.lt.u32 %p3, %r4, %r6;\n\
         \tsetp.lt.and.u32 %p3, %r5, %r7, %p3;\n\
         \t@!%p3 bra done;\n\
         \tmul.wide.u32 %rd4, %r4, %r7;\n\
         \tcvt.u64.u32 %rd5, %r5;\n\
         \tadd.u64 %rd4, %rd4, %rd5;\n\
         \tshl.b64 %rd4, %rd4, 2;\n\
         \tadd.u64 %rd6, %rd3, %rd4;\n\
         \tst.global.f32 [%rd6], %f0;\n\n\
         done:\n\
         \tret;\n\
         }\n",
    );
    buf
}

/// Emits PTX for a 2D double-buffered register-tiled `f32` matrix multiply
/// `C (m x n) = A (m x k) * B (k x n)`.
///
/// Uses `BM = 128, BN = 128, BK = 8` with block `(16, 16, 1)` (256 threads),
/// where each thread computes an `8 x 8` output sub-tile (64 `fma.rn.f32`
/// accumulators in registers). Both shared tiles are double-buffered and padded
/// to stride `132` floats (`528` bytes, 16-byte aligned per row): `smem_a` is
/// stored transposed `[2][BK][BM + 4]` and `smem_b` is stored `[2][BK][BN + 4]`
/// (`16,896` bytes total), enabling bank-conflict-free `ld.shared.v4.f32` loads
/// with per-thread fragments mapped at `tx * 4` / `tx * 4 + 64` and
/// `ty * 4` / `ty * 4 + 64`. Global loads for tile `t + 1` are software-pipelined
/// across all 512 FMAs of tile `t` with a single uniform `bar.sync 0` per tile.
/// Out-of-bounds loads zero-fill shared memory for arbitrary `(m, n, k)`.
///
/// Parameter ABI order:
/// `(a: *const f32, b: *const f32, c: *mut f32, m: u32, n: u32, k: u32)`.
pub fn emit_matmul_regtiled_f32(target: PtxTarget) -> String {
    let mut buf = String::with_capacity(43_008);
    write_header(&mut buf, target);
    buf.push_str(
        ".visible .entry matmul_regtiled_f32(\n\
         \t.param .u64 param_a,\n\
         \t.param .u64 param_b,\n\
         \t.param .u64 param_c,\n\
         \t.param .u32 param_m,\n\
         \t.param .u32 param_n,\n\
         \t.param .u32 param_k\n\
         )\n\
         .maxntid 256, 1, 1\n\
         {\n\
         \t.shared .align 16 .b8 smem_a[8448];\n\
         \t.shared .align 16 .b8 smem_b[8448];\n\
         \t.reg .pred %p<10>;\n\
         \t.reg .u32 %r<27>;\n\
         \t.reg .f32 %f<88>;\n\
         \t.reg .u64 %rd<9>;\n\n\
         \tmov.u32 %r0, %tid.x;\n\
         \tmov.u32 %r1, %tid.y;\n\
         \tshl.b32 %r2, %r1, 4;\n\
         \tadd.u32 %r2, %r2, %r0;\n\
         \tmov.u32 %r3, %ctaid.y;\n\
         \tshl.b32 %r3, %r3, 7;\n\
         \tmov.u32 %r4, %ctaid.x;\n\
         \tshl.b32 %r4, %r4, 7;\n\
         \tld.param.u32 %r5, [param_m];\n\
         \tld.param.u32 %r6, [param_n];\n\
         \tld.param.u32 %r7, [param_k];\n\n\
         \tshr.u32 %r8, %r7, 3;\n\
         \tand.b32 %r9, %r7, 7;\n\
         \tsetp.ne.u32 %p0, %r9, 0;\n\
         \tselp.u32 %r9, 1, 0, %p0;\n\
         \tadd.u32 %r8, %r8, %r9;\n\n\
         \tshr.u32 %r11, %r2, 3;\n\
         \tand.b32 %r12, %r2, 7;\n\
         \tshr.u32 %r13, %r2, 5;\n\
         \tand.b32 %r14, %r2, 31;\n\n\
         \tmad.lo.u32 %r19, %r12, 132, %r11;\n\
         \tshl.b32 %r19, %r19, 2;\n\
         \tmov.u32 %r15, smem_a;\n\
         \tadd.u32 %r15, %r15, %r19;\n\n\
         \tmad.lo.u32 %r19, %r13, 132, %r14;\n\
         \tshl.b32 %r19, %r19, 2;\n\
         \tmov.u32 %r16, smem_b;\n\
         \tadd.u32 %r16, %r16, %r19;\n\n\
         \tshl.b32 %r19, %r1, 4;\n\
         \tmov.u32 %r17, smem_a;\n\
         \tadd.u32 %r17, %r17, %r19;\n\n\
         \tshl.b32 %r19, %r0, 4;\n\
         \tmov.u32 %r18, smem_b;\n\
         \tadd.u32 %r18, %r18, %r19;\n\n\
         \tld.param.u64 %rd5, [param_a];\n\
         \tcvta.to.global.u64 %rd0, %rd5;\n\
         \tld.param.u64 %rd5, [param_b];\n\
         \tcvta.to.global.u64 %rd1, %rd5;\n\
         \tld.param.u64 %rd5, [param_c];\n\
         \tcvta.to.global.u64 %rd2, %rd5;\n\n",
    );

    for acc in 0..64u32 {
        let _ = writeln!(buf, "\tmov.f32 %f{acc}, 0f00000000;");
    }

    // If k == 0, skip straight to store epilogue (writes zeros).
    buf.push_str(
        "\n\tsetp.eq.u32 %p0, %r8, 0;\n\
         \t@%p0 bra store;\n\n\
         \tadd.u32 %r19, %r3, %r11;\n\
         \tsetp.lt.u32 %p1, %r19, %r5;\n\
         \tadd.u32 %r20, %r19, 32;\n\
         \tsetp.lt.u32 %p2, %r20, %r5;\n\
         \tadd.u32 %r20, %r19, 64;\n\
         \tsetp.lt.u32 %p3, %r20, %r5;\n\
         \tadd.u32 %r20, %r19, 96;\n\
         \tsetp.lt.u32 %p4, %r20, %r5;\n\n\
         \tadd.u32 %r20, %r4, %r14;\n\
         \tsetp.lt.u32 %p5, %r20, %r6;\n\
         \tadd.u32 %r21, %r20, 32;\n\
         \tsetp.lt.u32 %p6, %r21, %r6;\n\
         \tadd.u32 %r21, %r20, 64;\n\
         \tsetp.lt.u32 %p7, %r21, %r6;\n\
         \tadd.u32 %r21, %r20, 96;\n\
         \tsetp.lt.u32 %p8, %r21, %r6;\n\n\
         \t// Precompute stepped global pointers for A and B tiles.\n\
         \tmul.wide.u32 %rd5, %r19, %r7;\n\
         \tcvt.u64.u32 %rd6, %r12;\n\
         \tadd.u64 %rd5, %rd5, %rd6;\n\
         \tshl.b64 %rd5, %rd5, 2;\n\
         \tadd.u64 %rd0, %rd0, %rd5;\n\
         \tcvt.u64.u32 %rd3, %r7;\n\
         \tshl.b64 %rd3, %rd3, 7;\n\n\
         \tmul.wide.u32 %rd5, %r13, %r6;\n\
         \tcvt.u64.u32 %rd6, %r20;\n\
         \tadd.u64 %rd5, %rd5, %rd6;\n\
         \tshl.b64 %rd5, %rd5, 2;\n\
         \tadd.u64 %rd1, %rd1, %rd5;\n\
         \tcvt.u64.u32 %rd4, %r6;\n\
         \tshl.b64 %rd4, %rd4, 5;\n\n",
    );

    // Helper closure for issuing 8 predicated global loads from (%rd0, %rd1) at k_base in %r10.
    let emit_tile_loads = |buf: &mut String, prefix: &str| {
        let _ = write!(
            buf,
            "\tadd.u32 %r21, %r10, %r12;\n\
             \tsetp.lt.u32 %p9, %r21, %r7;\n\
             \tmov.f32 %f80, 0f00000000;\n\
             \tmov.f32 %f81, 0f00000000;\n\
             \tmov.f32 %f82, 0f00000000;\n\
             \tmov.f32 %f83, 0f00000000;\n\
             \t@!%p9 bra {prefix}_skip_a;\n\
             \t@%p1 ld.global.f32 %f80, [%rd0];\n\
             \tadd.u64 %rd5, %rd0, %rd3;\n\
             \t@%p2 ld.global.f32 %f81, [%rd5];\n\
             \tadd.u64 %rd5, %rd5, %rd3;\n\
             \t@%p3 ld.global.f32 %f82, [%rd5];\n\
             \tadd.u64 %rd5, %rd5, %rd3;\n\
             \t@%p4 ld.global.f32 %f83, [%rd5];\n\
             {prefix}_skip_a:\n\
             \tadd.u32 %r21, %r10, %r13;\n\
             \tsetp.lt.u32 %p9, %r21, %r7;\n\
             \tmov.f32 %f84, 0f00000000;\n\
             \tmov.f32 %f85, 0f00000000;\n\
             \tmov.f32 %f86, 0f00000000;\n\
             \tmov.f32 %f87, 0f00000000;\n\
             \t@!%p9 bra {prefix}_skip_b;\n\
             \t@%p5 ld.global.f32 %f84, [%rd1];\n\
             \t@%p6 ld.global.f32 %f85, [%rd1+128];\n\
             \t@%p7 ld.global.f32 %f86, [%rd1+256];\n\
             \t@%p8 ld.global.f32 %f87, [%rd1+384];\n\
             {prefix}_skip_b:\n"
        );
    };

    // Prologue: load tile 0 into smem[0], barrier, advance pointers to tile 1.
    buf.push_str("\tmov.u32 %r10, 0;\n");
    emit_tile_loads(&mut buf, "pro");
    buf.push_str(
        "\tst.shared.f32 [%r15], %f80;\n\
         \tst.shared.f32 [%r15+128], %f81;\n\
         \tst.shared.f32 [%r15+256], %f82;\n\
         \tst.shared.f32 [%r15+384], %f83;\n\
         \tst.shared.f32 [%r16], %f84;\n\
         \tst.shared.f32 [%r16+128], %f85;\n\
         \tst.shared.f32 [%r16+256], %f86;\n\
         \tst.shared.f32 [%r16+384], %f87;\n\
         \tbar.sync 0;\n\
         \tadd.u64 %rd0, %rd0, 32;\n\
         \tadd.u64 %rd1, %rd1, %rd4;\n\
         \tmov.u32 %r9, 0;\n\n\
         tile_loop:\n\
         \tadd.u32 %r22, %r9, 1;\n\
         \tsetp.lt.u32 %p0, %r22, %r8;\n\
         \tand.b32 %r23, %r9, 1;\n\
         \tsetp.ne.u32 %p9, %r23, 0;\n\
         \tselp.u32 %r24, 4224, 0, %p9;\n\
         \tselp.u32 %r25, 0, 4224, %p9;\n\
         \tadd.u32 %r19, %r17, %r24;\n\
         \tadd.u32 %r20, %r18, %r24;\n\
         \t@!%p0 bra do_compute;\n\
         \tshl.b32 %r10, %r22, 3;\n",
    );
    emit_tile_loads(&mut buf, "lp");
    buf.push_str("\ndo_compute:\n");

    // Unrolled BK=8 outer-product loop using 4x ld.shared.v4.f32 and 64x fma.rn.f32.
    for kk in 0..8u32 {
        let base_off = kk * 528;
        let hi_off = base_off + 256;
        if base_off == 0 {
            buf.push_str(
                "\tld.shared.v4.f32 {%f64, %f65, %f66, %f67}, [%r19];\n\
                 \tld.shared.v4.f32 {%f68, %f69, %f70, %f71}, [%r19+256];\n\
                 \tld.shared.v4.f32 {%f72, %f73, %f74, %f75}, [%r20];\n\
                 \tld.shared.v4.f32 {%f76, %f77, %f78, %f79}, [%r20+256];\n",
            );
        } else {
            let _ = write!(
                buf,
                "\tld.shared.v4.f32 {{%f64, %f65, %f66, %f67}}, [%r19+{base_off}];\n\
                 \tld.shared.v4.f32 {{%f68, %f69, %f70, %f71}}, [%r19+{hi_off}];\n\
                 \tld.shared.v4.f32 {{%f72, %f73, %f74, %f75}}, [%r20+{base_off}];\n\
                 \tld.shared.v4.f32 {{%f76, %f77, %f78, %f79}}, [%r20+{hi_off}];\n"
            );
        }
        for i in 0..8u32 {
            let a_reg = 64 + i;
            for j in 0..8u32 {
                let b_reg = 72 + j;
                let acc = i * 8 + j;
                let _ = writeln!(buf, "\tfma.rn.f32 %f{acc}, %f{a_reg}, %f{b_reg}, %f{acc};");
            }
        }
    }

    buf.push_str(
        "\n\t@!%p0 bra store;\n\
         \tadd.u32 %r21, %r15, %r25;\n\
         \tadd.u32 %r26, %r16, %r25;\n\
         \tst.shared.f32 [%r21], %f80;\n\
         \tst.shared.f32 [%r21+128], %f81;\n\
         \tst.shared.f32 [%r21+256], %f82;\n\
         \tst.shared.f32 [%r21+384], %f83;\n\
         \tst.shared.f32 [%r26], %f84;\n\
         \tst.shared.f32 [%r26+128], %f85;\n\
         \tst.shared.f32 [%r26+256], %f86;\n\
         \tst.shared.f32 [%r26+384], %f87;\n\
         \tbar.sync 0;\n\
         \tadd.u64 %rd0, %rd0, 32;\n\
         \tadd.u64 %rd1, %rd1, %rd4;\n\
         \tmov.u32 %r9, %r22;\n\
         \tbra tile_loop;\n\n\
         store:\n\
         \tshl.b32 %r19, %r1, 2;\n\
         \tadd.u32 %r19, %r3, %r19;\n\
         \tshl.b32 %r20, %r0, 2;\n\
         \tadd.u32 %r20, %r4, %r20;\n",
    );

    for i in 0..8u32 {
        let row_off = if i < 4 { i } else { 60 + i };
        if row_off == 0 {
            buf.push_str("\tmov.u32 %r21, %r19;\n");
        } else {
            let _ = writeln!(buf, "\tadd.u32 %r21, %r19, {row_off};");
        }
        buf.push_str(
            "\tsetp.lt.u32 %p3, %r21, %r5;\n\
             \tmul.wide.u32 %rd6, %r21, %r6;\n",
        );
        for j in 0..8u32 {
            let col_off = if j < 4 { j } else { 60 + j };
            let acc = i * 8 + j;
            if col_off == 0 {
                buf.push_str("\tmov.u32 %r22, %r20;\n");
            } else {
                let _ = writeln!(buf, "\tadd.u32 %r22, %r20, {col_off};");
            }
            let _ = write!(
                buf,
                "\tsetp.lt.and.u32 %p4, %r22, %r6, %p3;\n\
                 \tcvt.u64.u32 %rd7, %r22;\n\
                 \tadd.u64 %rd5, %rd6, %rd7;\n\
                 \tshl.b64 %rd5, %rd5, 2;\n\
                 \tadd.u64 %rd8, %rd2, %rd5;\n\
                 \t@%p4 st.global.f32 [%rd8], %f{acc};\n"
            );
        }
    }

    buf.push_str(
        "\ndone:\n\
         \tret;\n\
         }\n",
    );
    buf
}

/// Converts PTX source text into a null-terminated `CString` for `cuModuleLoadData`.
pub fn to_c_string(ptx: &str) -> Result<CString, NulError> {
    CString::new(ptx)
}
