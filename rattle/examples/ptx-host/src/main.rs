// Copyright 2026 Open Rattle contributors
// SPDX-License-Identifier: Apache-2.0

//! CLI entrypoint for emitting PTX or running GPU verification on the local CUDA driver.

use std::env;
use std::process::ExitCode;
use std::time::Instant;

use ptx_host::cuda_driver::{CudaContext, CudaError, DeviceBuffer};
use ptx_host::launch::DEFAULT_BLOCK_SIZE;
use ptx_host::ptx::{KernelKind, PtxTarget, TARGET_SM_120, TARGET_SM_70};

const SENTINEL_BITS: u32 = 0xDEAD_BEEF;
const GUARD_TAIL: usize = 37;
const TEST_COUNTS: &[u32] = &[0, 1, 3, 256, 300, 10_000];
const REUSE_ITERS: usize = 100;
const BENCH_WARMUP: usize = 20;
const BENCH_LATENCY_ITERS: usize = 1_000;
const BENCH_BW_COUNT: u32 = 16 * 1024 * 1024;
const BENCH_BW_ITERS: usize = 50;
const ALPHA: f32 = -1.375;

enum Mode {
    Help,
    EmitPtx {
        kernel: KernelKind,
        target: PtxTarget,
    },
    RunTests {
        require_gpu: bool,
        bench: bool,
    },
}

fn usage() -> &'static str {
    "Usage:\n  ptx-host [--run-tests] [--bench] [--require-gpu]\n  ptx-host --emit-ptx [vector_add|vector_scale|vector_axpy] [--arch sm_70|sm_120]\n  ptx-host --help"
}

fn parse_args() -> Result<Mode, String> {
    let args: Vec<String> = env::args().skip(1).collect();
    if args.is_empty() {
        return Ok(Mode::RunTests {
            require_gpu: false,
            bench: false,
        });
    }

    let mut emit_ptx = false;
    let mut run_tests = false;
    let mut require_gpu = false;
    let mut bench = false;
    let mut kernel = KernelKind::VectorAdd;
    let mut target = TARGET_SM_70;
    let mut i = 0;

    while i < args.len() {
        match args[i].as_str() {
            "-h" | "--help" => return Ok(Mode::Help),
            "--run-tests" => {
                run_tests = true;
                i += 1;
            }
            "--bench" => {
                bench = true;
                i += 1;
            }
            "--require-gpu" => {
                require_gpu = true;
                i += 1;
            }
            "--emit-ptx" => {
                emit_ptx = true;
                if let Some(next) = args.get(i + 1) {
                    if !next.starts_with('-') {
                        kernel = KernelKind::parse(next)
                            .ok_or_else(|| format!("unknown kernel `{next}`"))?;
                        i += 2;
                        continue;
                    }
                }
                i += 1;
            }
            "--arch" => {
                let arch = args
                    .get(i + 1)
                    .ok_or_else(|| "missing value after --arch".to_owned())?;
                target =
                    PtxTarget::from_arch(arch).ok_or_else(|| format!("unknown arch `{arch}`"))?;
                i += 2;
            }
            other => return Err(format!("unknown argument `{other}`")),
        }
    }

    if emit_ptx && (run_tests || bench) {
        return Err("cannot combine --emit-ptx with --run-tests or --bench".to_owned());
    }
    if emit_ptx {
        Ok(Mode::EmitPtx { kernel, target })
    } else {
        Ok(Mode::RunTests { require_gpu, bench })
    }
}

fn make_inputs(len: usize) -> (Vec<f32>, Vec<f32>) {
    let special_a = [
        -0.0_f32,
        0.0_f32,
        -1.5_f32,
        3.25_f32,
        f32::from_bits(0x0000_0001), // smallest positive subnormal
        f32::from_bits(0x8000_0001), // smallest negative subnormal
        0.1_f32,
        -1024.0625_f32,
    ];
    let special_b = [
        -0.0_f32,
        -0.0_f32,
        1.5_f32,
        -0.75_f32,
        2.0_f32,
        -2.0_f32,
        -0.2_f32,
        512.03125_f32,
    ];

    let mut a = Vec::with_capacity(len);
    let mut b = Vec::with_capacity(len);
    for i in 0..len {
        if i < special_a.len() {
            a.push(special_a[i]);
            b.push(special_b[i]);
        } else {
            let signed = ((i as i32) % 251) - 125;
            let frac = ((i % 16) as f32) / 16.0;
            a.push((signed as f32) * 0.25 + frac);
            b.push((((i * 7) % 197) as i32 - 98) as f32 * 0.125 - frac * 0.5);
        }
    }
    (a, b)
}

fn assert_bit_exact(
    label: &str,
    count: usize,
    actual: &[f32],
    expected: &[f32],
) -> Result<(), String> {
    if actual.len() != expected.len() {
        return Err(format!(
            "{label}: length mismatch {} != {}",
            actual.len(),
            expected.len()
        ));
    }
    for i in 0..actual.len() {
        let ab = actual[i].to_bits();
        let eb = expected[i].to_bits();
        if ab != eb {
            let region = if i < count { "active" } else { "sentinel" };
            return Err(format!(
                "{label} ({region} index {i}, count={count}): got {} (0x{ab:08x}), expected {} (0x{eb:08x})",
                actual[i], expected[i]
            ));
        }
    }
    Ok(())
}

fn verify_target(ctx: &CudaContext, target: PtxTarget) -> Result<(), String> {
    let mod_add = ctx
        .load_ptx(&KernelKind::VectorAdd.emit(target))
        .map_err(|e| format!("load vector_add ({}): {e}", target.arch))?;
    let mod_scale = ctx
        .load_ptx(&KernelKind::VectorScale.emit(target))
        .map_err(|e| format!("load vector_scale ({}): {e}", target.arch))?;
    let mod_axpy = ctx
        .load_ptx(&KernelKind::VectorAxpy.emit(target))
        .map_err(|e| format!("load vector_axpy ({}): {e}", target.arch))?;

    let fn_add = mod_add
        .function(KernelKind::VectorAdd.name())
        .map_err(|e| format!("lookup vector_add: {e}"))?;
    let fn_scale = mod_scale
        .function(KernelKind::VectorScale.name())
        .map_err(|e| format!("lookup vector_scale: {e}"))?;
    let fn_axpy = mod_axpy
        .function(KernelKind::VectorAxpy.name())
        .map_err(|e| format!("lookup vector_axpy: {e}"))?;

    let max_alloc = *TEST_COUNTS.iter().max().unwrap_or(&0) as usize + GUARD_TAIL;
    let (a_full, b_full) = make_inputs(max_alloc);
    let sentinel = f32::from_bits(SENTINEL_BITS);

    // Reusable device allocations across every count and kernel launch.
    let mut d_a = DeviceBuffer::from_slice(ctx, &a_full).map_err(|e| format!("upload a: {e}"))?;
    let mut d_b = DeviceBuffer::from_slice(ctx, &b_full).map_err(|e| format!("upload b: {e}"))?;
    let mut d_out =
        DeviceBuffer::<f32>::alloc(ctx, max_alloc).map_err(|e| format!("alloc out: {e}"))?;
    let mut host_out = vec![sentinel; max_alloc];
    let mut expected = vec![sentinel; max_alloc];
    let sentinel_vec = vec![sentinel; max_alloc];

    for &count in TEST_COUNTS {
        let n = count as usize;
        let len = n + GUARD_TAIL;

        // 1. vector_add
        d_out
            .copy_from_slice(&sentinel_vec)
            .map_err(|e| format!("seed sentinel: {e}"))?;
        fn_add
            .launch_vector_add(&d_a, &d_b, &mut d_out, count, DEFAULT_BLOCK_SIZE)
            .map_err(|e| format!("vector_add ({}, count={count}): {e}", target.arch))?;
        d_out
            .copy_to_slice(&mut host_out)
            .map_err(|e| format!("download vector_add: {e}"))?;
        expected.fill(sentinel);
        for i in 0..n {
            expected[i] = a_full[i] + b_full[i];
        }
        assert_bit_exact(
            &format!("{} vector_add", target.arch),
            n,
            &host_out[..len],
            &expected[..len],
        )?;

        // 2. vector_scale
        d_out
            .copy_from_slice(&sentinel_vec)
            .map_err(|e| format!("seed sentinel: {e}"))?;
        fn_scale
            .launch_vector_scale(&d_a, &mut d_out, ALPHA, count, DEFAULT_BLOCK_SIZE)
            .map_err(|e| format!("vector_scale ({}, count={count}): {e}", target.arch))?;
        d_out
            .copy_to_slice(&mut host_out)
            .map_err(|e| format!("download vector_scale: {e}"))?;
        expected.fill(sentinel);
        for i in 0..n {
            expected[i] = ALPHA * a_full[i];
        }
        assert_bit_exact(
            &format!("{} vector_scale", target.arch),
            n,
            &host_out[..len],
            &expected[..len],
        )?;

        // 3. vector_axpy (single-rounding FMA)
        d_out
            .copy_from_slice(&sentinel_vec)
            .map_err(|e| format!("seed sentinel: {e}"))?;
        fn_axpy
            .launch_vector_axpy(&d_a, &d_b, &mut d_out, ALPHA, count, DEFAULT_BLOCK_SIZE)
            .map_err(|e| format!("vector_axpy ({}, count={count}): {e}", target.arch))?;
        d_out
            .copy_to_slice(&mut host_out)
            .map_err(|e| format!("download vector_axpy: {e}"))?;
        expected.fill(sentinel);
        for i in 0..n {
            expected[i] = ALPHA.mul_add(a_full[i], b_full[i]);
        }
        assert_bit_exact(
            &format!("{} vector_axpy", target.arch),
            n,
            &host_out[..len],
            &expected[..len],
        )?;
    }

    // Verify zero-length DeviceBuffer edge case without calling cuMemAlloc_v2(0).
    let d_empty_a = DeviceBuffer::<f32>::alloc(ctx, 0).map_err(|e| format!("empty a: {e}"))?;
    let d_empty_b = DeviceBuffer::<f32>::alloc(ctx, 0).map_err(|e| format!("empty b: {e}"))?;
    let mut d_empty_out =
        DeviceBuffer::<f32>::alloc(ctx, 0).map_err(|e| format!("empty out: {e}"))?;
    fn_add
        .launch_vector_add(
            &d_empty_a,
            &d_empty_b,
            &mut d_empty_out,
            0,
            DEFAULT_BLOCK_SIZE,
        )
        .map_err(|e| format!("empty vector_add: {e}"))?;

    // Reuse existing buffers across REUSE_ITERS launches (zero reallocations inside loop).
    d_a.copy_from_slice(&a_full)
        .map_err(|e| format!("reupload a: {e}"))?;
    d_b.copy_from_slice(&b_full)
        .map_err(|e| format!("reupload b: {e}"))?;
    let bench_count = 10_000u32;
    let start = Instant::now();
    for _ in 0..REUSE_ITERS {
        fn_axpy
            .launch_vector_axpy(
                &d_a,
                &d_b,
                &mut d_out,
                ALPHA,
                bench_count,
                DEFAULT_BLOCK_SIZE,
            )
            .map_err(|e| format!("reuse loop axpy: {e}"))?;
    }
    let elapsed = start.elapsed();
    let per_iter_us = elapsed.as_secs_f64() * 1_000_000.0 / (REUSE_ITERS as f64);

    println!(
        "PASS target={} ptx={} kernels=3 counts={:?} sentinel_tail={} bit-exact; reuse {}x axpy(n={}) avg={:.1} us/launch",
        target.arch, target.version, TEST_COUNTS, GUARD_TAIL, REUSE_ITERS, bench_count, per_iter_us
    );
    Ok(())
}

fn bench_target(ctx: &CudaContext, target: PtxTarget) -> Result<(), String> {
    let mod_add = ctx
        .load_ptx(&KernelKind::VectorAdd.emit(target))
        .map_err(|e| format!("load vector_add ({}): {e}", target.arch))?;
    let mod_axpy = ctx
        .load_ptx(&KernelKind::VectorAxpy.emit(target))
        .map_err(|e| format!("load vector_axpy ({}): {e}", target.arch))?;
    let fn_add = mod_add
        .function(KernelKind::VectorAdd.name())
        .map_err(|e| format!("lookup vector_add: {e}"))?;
    let fn_axpy = mod_axpy
        .function(KernelKind::VectorAxpy.name())
        .map_err(|e| format!("lookup vector_axpy: {e}"))?;

    let n = BENCH_BW_COUNT as usize;
    let host_init = vec![1.25_f32; n];
    let d_a = DeviceBuffer::from_slice(ctx, &host_init).map_err(|e| format!("alloc a: {e}"))?;
    let d_b = DeviceBuffer::from_slice(ctx, &host_init).map_err(|e| format!("alloc b: {e}"))?;
    let mut d_out = DeviceBuffer::<f32>::alloc(ctx, n).map_err(|e| format!("alloc out: {e}"))?;

    // Warmup GPU clocks and JIT cache before timing.
    for _ in 0..BENCH_WARMUP {
        fn_axpy
            .launch_vector_axpy_async(&d_a, &d_b, &mut d_out, ALPHA, 10_000, DEFAULT_BLOCK_SIZE)
            .map_err(|e| format!("warmup axpy: {e}"))?;
    }
    ctx.sync().map_err(|e| format!("warmup sync: {e}"))?;

    // 1. Synchronous vs pipelined launch latency at n = 10_000.
    let start_sync = Instant::now();
    for _ in 0..BENCH_LATENCY_ITERS {
        fn_axpy
            .launch_vector_axpy(&d_a, &d_b, &mut d_out, ALPHA, 10_000, DEFAULT_BLOCK_SIZE)
            .map_err(|e| format!("bench sync axpy: {e}"))?;
    }
    let sync_us = start_sync.elapsed().as_secs_f64() * 1_000_000.0 / (BENCH_LATENCY_ITERS as f64);

    let start_async = Instant::now();
    for _ in 0..BENCH_LATENCY_ITERS {
        fn_axpy
            .launch_vector_axpy_async(&d_a, &d_b, &mut d_out, ALPHA, 10_000, DEFAULT_BLOCK_SIZE)
            .map_err(|e| format!("bench async axpy: {e}"))?;
    }
    ctx.sync().map_err(|e| format!("bench async sync: {e}"))?;
    let async_us = start_async.elapsed().as_secs_f64() * 1_000_000.0 / (BENCH_LATENCY_ITERS as f64);

    // 2. DRAM bandwidth at 16M f32 (3 buffers * 64 MiB = 192 MiB traffic per launch).
    let bytes_per_launch = (n as f64) * 3.0 * (std::mem::size_of::<f32>() as f64);
    for _ in 0..5 {
        fn_add
            .launch_vector_add_async(&d_a, &d_b, &mut d_out, BENCH_BW_COUNT, DEFAULT_BLOCK_SIZE)
            .map_err(|e| format!("warmup bw add: {e}"))?;
    }
    ctx.sync().map_err(|e| format!("warmup bw sync: {e}"))?;

    let start_add = Instant::now();
    for _ in 0..BENCH_BW_ITERS {
        fn_add
            .launch_vector_add_async(&d_a, &d_b, &mut d_out, BENCH_BW_COUNT, DEFAULT_BLOCK_SIZE)
            .map_err(|e| format!("bench bw add: {e}"))?;
    }
    ctx.sync().map_err(|e| format!("bench bw add sync: {e}"))?;
    let add_gbps =
        bytes_per_launch * (BENCH_BW_ITERS as f64) / start_add.elapsed().as_secs_f64() / 1e9;

    let start_axpy = Instant::now();
    for _ in 0..BENCH_BW_ITERS {
        fn_axpy
            .launch_vector_axpy_async(
                &d_a,
                &d_b,
                &mut d_out,
                ALPHA,
                BENCH_BW_COUNT,
                DEFAULT_BLOCK_SIZE,
            )
            .map_err(|e| format!("bench bw axpy: {e}"))?;
    }
    ctx.sync().map_err(|e| format!("bench bw axpy sync: {e}"))?;
    let axpy_gbps =
        bytes_per_launch * (BENCH_BW_ITERS as f64) / start_axpy.elapsed().as_secs_f64() / 1e9;

    println!(
        "BENCH target={} ptx={} latency(n=10000, {}x): sync={:.2} us/launch, pipelined={:.2} us/launch | bw(n=16M, {}x): add={:.1} GB/s, axpy={:.1} GB/s",
        target.arch, target.version, BENCH_LATENCY_ITERS, sync_us, async_us, BENCH_BW_ITERS, add_gbps, axpy_gbps
    );
    Ok(())
}

fn run_tests(require_gpu: bool, bench: bool) -> ExitCode {
    let ctx = match CudaContext::new(0) {
        Ok(ctx) => ctx,
        Err(CudaError::DriverUnavailable(reason)) => {
            if require_gpu {
                eprintln!("FAIL: CUDA GPU required, but driver unavailable: {reason}");
                return ExitCode::FAILURE;
            }
            println!("SKIP: CUDA driver unavailable ({reason})");
            return ExitCode::SUCCESS;
        }
        Err(err) => {
            if require_gpu {
                eprintln!("FAIL: failed to initialize CUDA device 0: {err}");
                return ExitCode::FAILURE;
            }
            println!("SKIP: could not initialize CUDA device 0 ({err})");
            return ExitCode::SUCCESS;
        }
    };

    let (major, minor) = ctx.compute_capability();
    println!("GPU: {} (sm_{}{})", ctx.device_name(), major, minor);

    let mut targets = vec![TARGET_SM_70];
    if major >= 12 {
        targets.push(TARGET_SM_120);
    }

    for target in targets {
        if let Err(err) = verify_target(&ctx, target) {
            eprintln!("FAIL: {err}");
            return ExitCode::FAILURE;
        }
        if bench {
            if let Err(err) = bench_target(&ctx, target) {
                eprintln!("FAIL: {err}");
                return ExitCode::FAILURE;
            }
        }
    }
    ExitCode::SUCCESS
}

fn main() -> ExitCode {
    match parse_args() {
        Ok(Mode::Help) => {
            println!("{}", usage());
            ExitCode::SUCCESS
        }
        Ok(Mode::EmitPtx { kernel, target }) => {
            print!("{}", kernel.emit(target));
            ExitCode::SUCCESS
        }
        Ok(Mode::RunTests { require_gpu, bench }) => run_tests(require_gpu, bench),
        Err(err) => {
            eprintln!("error: {err}\n{}", usage());
            ExitCode::FAILURE
        }
    }
}
