// Copyright 2026 Open Rattle contributors
// SPDX-License-Identifier: Apache-2.0

//! Pure, zero-dependency PTX emitter for elementwise `f32` kernels.
//!
//! All emitted kernels follow the CUDA Driver API `.param` ABI (64-bit device
//! pointers first to avoid internal padding), use explicit `cvta.to.global.u64`
//! state-space conversions, guard every thread with `setp.ge.u32` /
//! `@%p0 bra done;`, compute overflow-safe 64-bit byte offsets with
//! `mul.wide.u32`, and use explicit IEEE-754 round-to-nearest-even (`rn`) ops.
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

/// Elementwise `f32` kernels supported by this example.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum KernelKind {
    VectorAdd,
    VectorScale,
    VectorAxpy,
}

impl KernelKind {
    /// Canonical `.entry` symbol name used in PTX and `cuModuleGetFunction`.
    pub const fn name(self) -> &'static str {
        match self {
            Self::VectorAdd => "vector_add",
            Self::VectorScale => "vector_scale",
            Self::VectorAxpy => "vector_axpy",
        }
    }

    /// Parses a kernel name from CLI text.
    pub fn parse(s: &str) -> Option<Self> {
        match s {
            "vector_add" => Some(Self::VectorAdd),
            "vector_scale" => Some(Self::VectorScale),
            "vector_axpy" => Some(Self::VectorAxpy),
            _ => None,
        }
    }

    /// Emits PTX source text for this kernel targeting `target`.
    pub fn emit(self, target: PtxTarget) -> String {
        match self {
            Self::VectorAdd => emit_vector_add(target),
            Self::VectorScale => emit_vector_scale(target),
            Self::VectorAxpy => emit_vector_axpy(target),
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

/// Converts PTX source text into a null-terminated `CString` for `cuModuleLoadData`.
pub fn to_c_string(ptx: &str) -> Result<CString, NulError> {
    CString::new(ptx)
}
