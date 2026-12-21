// Copyright 2026 Open Rattle contributors
// SPDX-License-Identifier: Apache-2.0

//! Pure launch geometry calculation and bounds validation.
//!
//! This module contains no `unsafe` code and does not depend on any CUDA library,
//! so all checks run on any host platform and in headless CI.

use std::error::Error;
use std::fmt;

/// Default warp-multiple thread-block size from RFC #74.
pub const DEFAULT_BLOCK_SIZE: u32 = 256;

/// CUDA hardware upper bound on threads per block across supported GPUs.
pub const MAX_THREADS_PER_BLOCK: u32 = 1024;

/// CUDA hardware upper bound on `gridDim.x` (compute capability >= 3.0).
pub const MAX_GRID_X: u32 = (1u32 << 31) - 1;

/// CUDA hardware upper bound on `gridDim.y` and `gridDim.z`.
pub const MAX_GRID_YZ: u32 = 65_535;

/// Three-dimensional CUDA grid or block extent.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Dim3 {
    pub x: u32,
    pub y: u32,
    pub z: u32,
}

impl Dim3 {
    /// Constructs a 3D extent `(x, y, z)`.
    pub const fn new(x: u32, y: u32, z: u32) -> Self {
        Self { x, y, z }
    }

    /// Constructs a 1D extent `(x, 1, 1)`.
    pub const fn linear(x: u32) -> Self {
        Self { x, y: 1, z: 1 }
    }

    /// Returns `x * y * z`, or `None` if the product overflows `u32`.
    pub fn checked_product(self) -> Option<u32> {
        self.x.checked_mul(self.y)?.checked_mul(self.z)
    }
}

/// Validation failure for launch geometry or device buffer lengths.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum LaunchError {
    ZeroBlockDim,
    ZeroGridDim,
    BlockTooLarge {
        threads: u32,
        max: u32,
    },
    GridDimOutOfRange {
        axis: &'static str,
        value: u32,
        max: u32,
    },
    GridTooSmall {
        capacity: u64,
        count: u32,
    },
    CountOutOfBounds {
        buffer: &'static str,
        count: u32,
        len: usize,
    },
    ByteSizeOverflow {
        len: usize,
        elem_size: usize,
    },
}

impl fmt::Display for LaunchError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match *self {
            Self::ZeroBlockDim => write!(f, "block dimension must be non-zero"),
            Self::ZeroGridDim => write!(f, "grid dimension must be non-zero"),
            Self::BlockTooLarge { threads, max } => {
                write!(f, "block has {threads} threads, exceeding limit {max}")
            }
            Self::GridDimOutOfRange { axis, value, max } => {
                write!(f, "grid.{axis} = {value} exceeds CUDA limit {max}")
            }
            Self::GridTooSmall { capacity, count } => {
                write!(
                    f,
                    "1D launch covers {capacity} threads, fewer than count {count}"
                )
            }
            Self::CountOutOfBounds { buffer, count, len } => {
                write!(f, "count {count} exceeds {buffer} buffer length {len}")
            }
            Self::ByteSizeOverflow { len, elem_size } => {
                write!(f, "byte size overflow for {len} * {elem_size}")
            }
        }
    }
}

impl Error for LaunchError {}

/// Checks `len * elem_size` for `usize` overflow and returns the byte count.
pub fn checked_byte_len(len: usize, elem_size: usize) -> Result<usize, LaunchError> {
    len.checked_mul(elem_size)
        .ok_or(LaunchError::ByteSizeOverflow { len, elem_size })
}

/// Computes `ceil(count / block_size)` without overflowing `u32`.
///
/// Proof of non-overflow:
/// - If `block_size == 1`, `count % 1 == 0`, so the result is `count <= u32::MAX`.
/// - If `block_size >= 2`, `count / block_size <= u32::MAX / 2`, so adding `1`
///   cannot overflow `u32`.
/// - For `count == 0`, the result is `0`.
pub fn overflow_safe_blocks(count: u32, block_size: u32) -> Result<u32, LaunchError> {
    if block_size == 0 {
        return Err(LaunchError::ZeroBlockDim);
    }
    let full = count / block_size;
    let rem = u32::from(!count.is_multiple_of(block_size));
    Ok(full + rem)
}

/// Length-carrying metadata for device buffers passed to elementwise `f32` kernels.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct DeviceSliceSpec {
    pub a_len: usize,
    pub b_len: Option<usize>,
    pub out_len: usize,
}

impl DeviceSliceSpec {
    /// Metadata for unary kernels (`a`, `out`) such as `vector_scale`.
    pub const fn unary(a_len: usize, out_len: usize) -> Self {
        Self {
            a_len,
            b_len: None,
            out_len,
        }
    }

    /// Metadata for binary/ternary kernels (`a`, `b`, `out`) such as
    /// `vector_add` and `vector_axpy`.
    pub const fn binary(a_len: usize, b_len: usize, out_len: usize) -> Self {
        Self {
            a_len,
            b_len: Some(b_len),
            out_len,
        }
    }

    /// Validates that every buffer length fits in `usize` bytes as `f32` and
    /// holds at least `count` elements.
    pub fn validate(self, count: u32) -> Result<(), LaunchError> {
        let elem_size = std::mem::size_of::<f32>();
        checked_byte_len(self.a_len, elem_size)?;
        if let Some(b_len) = self.b_len {
            checked_byte_len(b_len, elem_size)?;
        }
        checked_byte_len(self.out_len, elem_size)?;

        let count_usize = count as usize;
        if count_usize > self.a_len {
            return Err(LaunchError::CountOutOfBounds {
                buffer: "a",
                count,
                len: self.a_len,
            });
        }
        if let Some(b_len) = self.b_len {
            if count_usize > b_len {
                return Err(LaunchError::CountOutOfBounds {
                    buffer: "b",
                    count,
                    len: b_len,
                });
            }
        }
        if count_usize > self.out_len {
            return Err(LaunchError::CountOutOfBounds {
                buffer: "out",
                count,
                len: self.out_len,
            });
        }
        Ok(())
    }
}

/// Validated launch configuration for a 1D elementwise kernel.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct LaunchConfig {
    pub grid: Dim3,
    pub block: Dim3,
    pub count: u32,
}

impl LaunchConfig {
    /// Builds a 1D launch configuration for `count` elements and `block_size`
    /// threads per block.
    ///
    /// When `count == 0`, returns `grid = Dim3::linear(0)` so callers can skip
    /// calling `cuLaunchKernel` while preserving block validation.
    pub fn for_elementwise(count: u32, block_size: u32) -> Result<Self, LaunchError> {
        if block_size == 0 {
            return Err(LaunchError::ZeroBlockDim);
        }
        if block_size > MAX_THREADS_PER_BLOCK {
            return Err(LaunchError::BlockTooLarge {
                threads: block_size,
                max: MAX_THREADS_PER_BLOCK,
            });
        }
        let blocks = overflow_safe_blocks(count, block_size)?;
        if blocks > MAX_GRID_X {
            return Err(LaunchError::GridDimOutOfRange {
                axis: "x",
                value: blocks,
                max: MAX_GRID_X,
            });
        }
        Ok(Self {
            grid: Dim3::linear(blocks),
            block: Dim3::linear(block_size),
            count,
        })
    }

    /// Returns `true` if there is no work to launch (`count == 0`).
    pub const fn is_noop(self) -> bool {
        self.count == 0
    }
}

fn validate_dims(grid: Dim3, block: Dim3, count: u32) -> Result<(), LaunchError> {
    if block.x == 0 || block.y == 0 || block.z == 0 {
        return Err(LaunchError::ZeroBlockDim);
    }
    if grid.x == 0 || grid.y == 0 || grid.z == 0 {
        return Err(LaunchError::ZeroGridDim);
    }
    let threads = block.checked_product().ok_or(LaunchError::BlockTooLarge {
        threads: u32::MAX,
        max: MAX_THREADS_PER_BLOCK,
    })?;
    if threads > MAX_THREADS_PER_BLOCK {
        return Err(LaunchError::BlockTooLarge {
            threads,
            max: MAX_THREADS_PER_BLOCK,
        });
    }
    if grid.x > MAX_GRID_X {
        return Err(LaunchError::GridDimOutOfRange {
            axis: "x",
            value: grid.x,
            max: MAX_GRID_X,
        });
    }
    if grid.y > MAX_GRID_YZ {
        return Err(LaunchError::GridDimOutOfRange {
            axis: "y",
            value: grid.y,
            max: MAX_GRID_YZ,
        });
    }
    if grid.z > MAX_GRID_YZ {
        return Err(LaunchError::GridDimOutOfRange {
            axis: "z",
            value: grid.z,
            max: MAX_GRID_YZ,
        });
    }
    let capacity = u64::from(grid.x) * u64::from(block.x);
    if capacity < u64::from(count) {
        return Err(LaunchError::GridTooSmall { capacity, count });
    }
    Ok(())
}

/// Validates launch dimensions and binary/ternary (`a`, `b`, `out`) buffer bounds.
pub fn validate_launch(
    grid: Dim3,
    block: Dim3,
    count: u32,
    a_len: usize,
    b_len: usize,
    out_len: usize,
) -> Result<LaunchConfig, LaunchError> {
    validate_dims(grid, block, count)?;
    DeviceSliceSpec::binary(a_len, b_len, out_len).validate(count)?;
    Ok(LaunchConfig { grid, block, count })
}

/// Validates launch dimensions and unary (`a`, `out`) buffer bounds.
pub fn validate_launch_unary(
    grid: Dim3,
    block: Dim3,
    count: u32,
    a_len: usize,
    out_len: usize,
) -> Result<LaunchConfig, LaunchError> {
    validate_dims(grid, block, count)?;
    DeviceSliceSpec::unary(a_len, out_len).validate(count)?;
    Ok(LaunchConfig { grid, block, count })
}
