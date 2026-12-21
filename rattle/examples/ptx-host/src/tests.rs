// Copyright 2026 Open Rattle contributors
// SPDX-License-Identifier: Apache-2.0

//! Pure unit tests for PTX emission and launch validation (no GPU required),
//! plus an opt-in hardware smoke test marked `#[ignore]`.

use crate::launch::{
    checked_byte_len, overflow_safe_blocks, validate_launch, validate_launch_unary,
    DeviceSliceSpec, Dim3, LaunchConfig, LaunchError, DEFAULT_BLOCK_SIZE, MAX_GRID_X, MAX_GRID_YZ,
    MAX_THREADS_PER_BLOCK,
};
use crate::ptx::{
    emit_vector_add, emit_vector_axpy, emit_vector_scale, to_c_string, KernelKind, PtxTarget,
    TARGET_SM_120, TARGET_SM_70,
};

fn assert_common_ptx_structure(src: &str, target: PtxTarget, entry: &str, expected_cvtas: usize) {
    assert!(src.contains(&format!(".version {}", target.version)));
    assert!(src.contains(&format!(".target {}", target.arch)));
    assert!(src.contains(".address_size 64"));
    assert!(src.contains(&format!(".visible .entry {entry}(")));
    assert!(src.contains(".param .u64"));
    assert!(src.contains(".param .u32 param_count"));
    assert!(src.contains("mad.lo.u32"));
    assert!(src.contains("mul.wide.u32"));
    assert!(src.contains("setp.ge.u32 %p0, %r3, %r4;"));
    assert!(src.contains("@%p0 bra done;"));
    assert!(src.contains("ld.global.f32"));
    assert!(src.contains("st.global.f32"));
    assert!(src.contains("done:\n\tret;"));
    assert_eq!(src.matches("cvta.to.global.u64").count(), expected_cvtas);

    let opens = src.matches('{').count();
    let closes = src.matches('}').count();
    assert_eq!(opens, 1, "expected exactly one kernel body opening brace");
    assert_eq!(opens, closes, "PTX braces must be balanced");
    assert!(to_c_string(src).is_ok(), "PTX must have no interior NULs");
}

#[test]
fn ptx_vector_add_targets() {
    for target in [TARGET_SM_70, TARGET_SM_120] {
        let src = emit_vector_add(target);
        assert!(src.len() <= 896, "vector_add exceeded pre-sized capacity");
        assert_common_ptx_structure(&src, target, "vector_add", 3);
        assert!(src.contains(".param .u64 param_a,"));
        assert!(src.contains(".param .u64 param_b,"));
        assert!(src.contains(".param .u64 param_out,"));
        assert!(src.contains("add.rn.f32"));
    }
}

#[test]
fn ptx_vector_scale_targets() {
    for target in [TARGET_SM_70, TARGET_SM_120] {
        let src = emit_vector_scale(target);
        assert!(src.len() <= 832, "vector_scale exceeded pre-sized capacity");
        assert_common_ptx_structure(&src, target, "vector_scale", 2);
        assert!(src.contains(".param .u64 param_a,"));
        assert!(src.contains(".param .u64 param_out,"));
        assert!(src.contains(".param .f32 param_alpha,"));
        assert!(src.contains("mul.rn.f32"));
    }
}

#[test]
fn ptx_vector_axpy_targets() {
    for target in [TARGET_SM_70, TARGET_SM_120] {
        let src = emit_vector_axpy(target);
        assert!(src.len() <= 960, "vector_axpy exceeded pre-sized capacity");
        assert_common_ptx_structure(&src, target, "vector_axpy", 3);
        assert!(src.contains(".param .u64 param_a,"));
        assert!(src.contains(".param .u64 param_b,"));
        assert!(src.contains(".param .u64 param_out,"));
        assert!(src.contains(".param .f32 param_alpha,"));
        assert!(src.contains("fma.rn.f32"));
    }
}

#[test]
fn ptx_target_and_kernel_parsing() {
    assert_eq!(PtxTarget::default(), TARGET_SM_70);
    assert_eq!(PtxTarget::from_arch("sm_70"), Some(TARGET_SM_70));
    assert_eq!(PtxTarget::from_arch("sm_120"), Some(TARGET_SM_120));
    assert_eq!(PtxTarget::from_arch("sm_50"), None);

    assert_eq!(KernelKind::parse("vector_add"), Some(KernelKind::VectorAdd));
    assert_eq!(
        KernelKind::parse("vector_scale"),
        Some(KernelKind::VectorScale)
    );
    assert_eq!(
        KernelKind::parse("vector_axpy"),
        Some(KernelKind::VectorAxpy)
    );
    assert_eq!(KernelKind::parse("unknown"), None);
    assert_eq!(
        KernelKind::VectorAxpy.emit(TARGET_SM_120),
        emit_vector_axpy(TARGET_SM_120)
    );
}

#[test]
fn overflow_safe_blocks_edges() {
    assert_eq!(overflow_safe_blocks(0, DEFAULT_BLOCK_SIZE), Ok(0));
    assert_eq!(overflow_safe_blocks(1, DEFAULT_BLOCK_SIZE), Ok(1));
    assert_eq!(overflow_safe_blocks(255, DEFAULT_BLOCK_SIZE), Ok(1));
    assert_eq!(overflow_safe_blocks(256, DEFAULT_BLOCK_SIZE), Ok(1));
    assert_eq!(overflow_safe_blocks(257, DEFAULT_BLOCK_SIZE), Ok(2));
    assert_eq!(
        overflow_safe_blocks(u32::MAX, DEFAULT_BLOCK_SIZE),
        Ok(16_777_216)
    );
    assert_eq!(
        overflow_safe_blocks(u32::MAX - 1, DEFAULT_BLOCK_SIZE),
        Ok(16_777_216)
    );
    assert_eq!(overflow_safe_blocks(u32::MAX, 1), Ok(u32::MAX));
    assert_eq!(overflow_safe_blocks(0, 1), Ok(0));
    assert_eq!(overflow_safe_blocks(10, 0), Err(LaunchError::ZeroBlockDim));
}

#[test]
fn launch_validation_cases() {
    let valid = validate_launch(Dim3::linear(2), Dim3::linear(256), 300, 300, 300, 300);
    assert_eq!(
        valid,
        Ok(LaunchConfig {
            grid: Dim3::linear(2),
            block: Dim3::linear(256),
            count: 300,
        })
    );

    assert_eq!(
        validate_launch(Dim3::linear(2), Dim3::linear(256), 300, 299, 300, 300),
        Err(LaunchError::CountOutOfBounds {
            buffer: "a",
            count: 300,
            len: 299,
        })
    );
    assert_eq!(
        validate_launch(Dim3::linear(2), Dim3::linear(256), 300, 300, 10, 300),
        Err(LaunchError::CountOutOfBounds {
            buffer: "b",
            count: 300,
            len: 10,
        })
    );
    assert_eq!(
        validate_launch(Dim3::linear(2), Dim3::linear(256), 300, 300, 300, 256),
        Err(LaunchError::CountOutOfBounds {
            buffer: "out",
            count: 300,
            len: 256,
        })
    );
    assert_eq!(
        validate_launch_unary(Dim3::linear(1), Dim3::linear(256), 128, 128, 127),
        Err(LaunchError::CountOutOfBounds {
            buffer: "out",
            count: 128,
            len: 127,
        })
    );

    assert_eq!(
        validate_launch(Dim3::linear(1), Dim3::new(0, 1, 1), 1, 1, 1, 1),
        Err(LaunchError::ZeroBlockDim)
    );
    assert_eq!(
        validate_launch(Dim3::new(1, 0, 1), Dim3::linear(256), 1, 1, 1, 1),
        Err(LaunchError::ZeroGridDim)
    );
    assert_eq!(
        validate_launch(
            Dim3::linear(1),
            Dim3::linear(MAX_THREADS_PER_BLOCK + 1),
            1,
            1,
            1,
            1
        ),
        Err(LaunchError::BlockTooLarge {
            threads: MAX_THREADS_PER_BLOCK + 1,
            max: MAX_THREADS_PER_BLOCK,
        })
    );
    assert_eq!(
        validate_launch(Dim3::linear(1), Dim3::new(32, 32, 2), 1, 1, 1, 1),
        Err(LaunchError::BlockTooLarge {
            threads: 2048,
            max: MAX_THREADS_PER_BLOCK,
        })
    );
    assert_eq!(
        validate_launch(Dim3::linear(MAX_GRID_X + 1), Dim3::linear(1), 1, 1, 1, 1),
        Err(LaunchError::GridDimOutOfRange {
            axis: "x",
            value: MAX_GRID_X + 1,
            max: MAX_GRID_X,
        })
    );
    assert_eq!(
        validate_launch(
            Dim3::new(1, MAX_GRID_YZ + 1, 1),
            Dim3::linear(1),
            1,
            1,
            1,
            1
        ),
        Err(LaunchError::GridDimOutOfRange {
            axis: "y",
            value: MAX_GRID_YZ + 1,
            max: MAX_GRID_YZ,
        })
    );
    assert_eq!(
        validate_launch(Dim3::linear(1), Dim3::linear(256), 257, 257, 257, 257),
        Err(LaunchError::GridTooSmall {
            capacity: 256,
            count: 257,
        })
    );
}

#[test]
fn byte_size_overflow_and_elementwise_helper() {
    assert_eq!(
        checked_byte_len(usize::MAX, 4),
        Err(LaunchError::ByteSizeOverflow {
            len: usize::MAX,
            elem_size: 4,
        })
    );
    assert_eq!(
        DeviceSliceSpec::binary(usize::MAX, 1, 1).validate(0),
        Err(LaunchError::ByteSizeOverflow {
            len: usize::MAX,
            elem_size: 4,
        })
    );

    let noop = LaunchConfig::for_elementwise(0, DEFAULT_BLOCK_SIZE).expect("valid noop");
    assert!(noop.is_noop());
    assert_eq!(noop.grid, Dim3::linear(0));

    assert_eq!(
        LaunchConfig::for_elementwise(u32::MAX, 1),
        Err(LaunchError::GridDimOutOfRange {
            axis: "x",
            value: u32::MAX,
            max: MAX_GRID_X,
        })
    );
}

#[test]
#[ignore = "requires an NVIDIA GPU and CUDA driver"]
fn cuda_hardware_smoke_vector_add() {
    use crate::cuda_driver::{CudaContext, DeviceBuffer};

    let ctx = CudaContext::new(0).expect("CUDA GPU context");
    let module = ctx
        .load_ptx(&emit_vector_add(TARGET_SM_70))
        .expect("load sm_70 PTX");
    let func = module.function("vector_add").expect("vector_add symbol");

    let a_host = [1.5_f32, -0.0, 3.25, -7.5];
    let b_host = [-1.5_f32, -0.0, 0.75, 2.25];
    let a = DeviceBuffer::from_slice(&ctx, &a_host).expect("upload a");
    let b = DeviceBuffer::from_slice(&ctx, &b_host).expect("upload b");
    let mut out = DeviceBuffer::<f32>::alloc(&ctx, a_host.len()).expect("alloc out");
    func.launch_vector_add(&a, &b, &mut out, a_host.len() as u32, DEFAULT_BLOCK_SIZE)
        .expect("launch vector_add");
    let mut result = [0.0_f32; 4];
    out.copy_to_slice(&mut result).expect("download out");
    for i in 0..a_host.len() {
        assert_eq!(result[i].to_bits(), (a_host[i] + b_host[i]).to_bits());
    }
}
