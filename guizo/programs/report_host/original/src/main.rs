// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0

//! The line of `report_host`, from what the crate sysinfo says. It is here to compare the two.
//!
//! Usage: report_host_sysinfo
//!        report_host_sysinfo --usage BEFORE AFTER [BEFORE AFTER]...
//!
//! sysinfo doesn't give the ticks of the processors, so both are `null` in the line. It gives the use between two
//! readings, and `--usage` prints that in hundredths of a percent, a line for each pair. BEFORE and AFTER are files
//! with texts of `/proc/stat`. sysinfo opens that path and no other, so `--usage` writes each text over it. Give it a
//! mount namespace where a file of yours stands there.

use std::error::Error;
use std::fmt::Write;
use std::process::ExitCode;
use std::{env, fs, thread};

use sysinfo::{MINIMUM_CPU_UPDATE_INTERVAL, ProcessRefreshKind, ProcessesToUpdate, System};

const STAT: &str = "/proc/stat";

fn main() -> ExitCode {
    let arguments: Vec<String> = env::args().skip(1).collect();
    let answer = match arguments.split_first() {
        None => report(),
        Some((mode, texts)) if mode == "--usage" && !texts.is_empty() && texts.len() % 2 == 0 => usages(texts),
        Some(_) => Err("usage: report_host_sysinfo [--usage BEFORE AFTER [BEFORE AFTER]...]".into()),
    };
    match answer {
        Ok(lines) => {
            print!("{lines}");
            ExitCode::SUCCESS
        }
        Err(error) => {
            eprintln!("error: {error}");
            ExitCode::FAILURE
        }
    }
}

fn report() -> Result<String, Box<dyn Error>> {
    let mut system = System::new()?;
    system.refresh_memory();
    system.refresh_cpu_usage();
    // With its tasks, sysinfo counts each thread as a process of its own.
    let without_threads = ProcessRefreshKind::nothing().without_tasks();
    system.refresh_processes_specifics(ProcessesToUpdate::All, true, without_threads);
    let load = System::load_average()?;
    let members = [
        ("memory_total_kb", Some(kilobytes(system.total_memory()))),
        ("memory_free_kb", Some(kilobytes(system.free_memory()))),
        ("memory_available_kb", Some(kilobytes(system.available_memory()))),
        ("swap_total_kb", Some(kilobytes(system.total_swap()))),
        ("swap_free_kb", Some(kilobytes(system.free_swap()))),
        ("processors", Some(system.cpus().len() as u64)),
        ("busy_ticks", None),
        ("all_ticks", None),
        ("started_at", Some(System::boot_time()?)),
        ("uptime_seconds", Some(System::uptime()?)),
        ("load_1_hundredths", Some(hundredths(load.one))),
        ("load_5_hundredths", Some(hundredths(load.five))),
        ("load_15_hundredths", Some(hundredths(load.fifteen))),
        ("processes", Some(system.processes().len() as u64)),
    ];
    let shown: Vec<String> = members
        .iter()
        .map(|(name, value)| format!("\"{name}\":{}", value.map_or("null".to_string(), |number| number.to_string())))
        .collect();
    Ok(format!("{{{}}}\n", shown.join(",")))
}

/// sysinfo counts bytes, and Linux says units of 1024 of them.
fn kilobytes(bytes: u64) -> u64 {
    bytes / 1024
}

/// Linux writes two decimals, and a float doesn't hold most of them exactly.
fn hundredths(load: f64) -> u64 {
    (load * 100.0).round() as u64
}

/// The use of the processors between the texts of each pair, with every digit that sysinfo's float has.
fn usages(texts: &[String]) -> Result<String, Box<dyn Error>> {
    let mut systems = Vec::new();
    for pair in texts.chunks_exact(2) {
        fs::copy(&pair[0], STAT)?;
        let mut system = System::new()?;
        system.refresh_cpu_usage();
        systems.push((system, &pair[1]));
    }
    // sysinfo reads the processors again only when this time has passed. One wait is enough for all of them.
    thread::sleep(MINIMUM_CPU_UPDATE_INTERVAL);
    let mut lines = String::new();
    for (system, after) in &mut systems {
        fs::copy(after, STAT)?;
        system.refresh_cpu_usage();
        writeln!(lines, "{}", f64::from(system.global_cpu_usage()) * 100.0)?;
    }
    Ok(lines)
}
