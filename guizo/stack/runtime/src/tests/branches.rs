// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0
//
// Written by the Guizo project in the way of stack/runtime/src/tests/future.rs of Open Rattle:
// https://github.com/openrattleorg/rattle, commit a0582d826dd6f805ca2345c12ac156852eceab3c, under Apache-2.0.

use crate::{block_on, sleep, spawn, time, yield_now};
use std::cell::Cell;
use std::rc::Rc;
use std::time::Duration;

const HOUR: Duration = Duration::from_secs(3600);

/// Sets its flag when dropped.
struct Dropped(Rc<Cell<bool>>);

impl Drop for Dropped {
    fn drop(&mut self) {
        self.0.set(true);
    }
}

/// What happened first, of three futures whose outputs have three types.
async fn first_of(stop_after: Duration, tick_after: Duration, number_after: Duration) -> String {
    let mut stop = spawn(async move {
        sleep(stop_after).await;
        "stop"
    });
    crate::select! {
        word = &mut stop => word.unwrap().to_owned(),
        _ = sleep(tick_after) => String::from("tick"),
        number = async { sleep(number_after).await; 7u32 } => format!("{number}"),
    }
}

#[test]
fn each_of_three_futures_of_different_types_can_be_the_first() {
    block_on(async {
        let soon = Duration::from_millis(5);
        assert_eq!(first_of(soon, HOUR, HOUR).await, "stop");
        assert_eq!(first_of(HOUR, soon, HOUR).await, "tick");
        assert_eq!(first_of(HOUR, HOUR, soon).await, "7");
    });
}

#[test]
fn the_others_are_dropped_before_the_code_runs() {
    let dropped = Rc::new(Cell::new(false));
    let guard = Dropped(Rc::clone(&dropped));
    block_on(async {
        let was_dropped = crate::select! {
            _ = yield_now() => dropped.get(),
            _ = async move { let _guard = guard; sleep(HOUR).await } => false,
        };
        assert!(was_dropped);
        assert_eq!(time::pending(), 0);
    });
}

async fn fill(buffer: &mut [u8; 2]) {
    yield_now().await;
    buffer[0] = 9;
}

#[test]
fn the_code_may_use_what_a_future_borrowed() {
    block_on(async {
        let mut buffer = [1; 2];
        crate::select! {
            () = sleep(HOUR) => buffer[1] = 0,
            () = fill(&mut buffer) => buffer[1] = 8,
        }
        assert_eq!(buffer, [9, 8]);
    });
}

async fn count_to(limit: u32) -> Result<u32, String> {
    let mut turns = 0;
    loop {
        crate::select! {
            is_done = async { turns >= limit } => {
                if is_done {
                    break;
                }
                turns += 1;
                yield_now().await;
                continue;
            },
            _ = sleep(HOUR) => return Err(String::from("the clock")),
        }
    }
    let checked: Result<u32, String> = Ok(turns);
    let seen = crate::select! { result = async { checked } => result? };
    Ok(seen)
}

#[test]
fn the_code_belongs_to_the_function_around_it() {
    assert_eq!(block_on(count_to(3)), Ok(3));
}

#[test]
fn what_stands_above_is_seen_though_what_is_below_is_always_ready() {
    block_on(async {
        let mut stop = spawn(async { yield_now().await });
        let mut turns = 0u32;
        loop {
            crate::select! {
                _ = &mut stop => break,
                () = std::future::ready(()) => {
                    turns += 1;
                    assert!(turns < 1000, "the stop signal was never seen");
                    // Something that is always ready never waits, so the other tasks run only here.
                    yield_now().await;
                },
            }
        }
        assert!(turns > 0);
    });
}

#[test]
fn a_task_goes_on_over_many_calls_beside_four_other_futures() {
    block_on(async {
        let mut task = spawn(async {
            sleep(Duration::from_millis(30)).await;
            5
        });
        let mut ticks = 0;
        let value = loop {
            crate::select! {
                value = &mut task => break value.unwrap(),
                _ = sleep(HOUR) => unreachable!(),
                _ = std::future::pending::<()>() => unreachable!(),
                _ = sleep(Duration::from_millis(4)) => ticks += 1,
                _ = sleep(HOUR) => unreachable!(),
            }
        };
        assert_eq!(value, 5);
        assert!(ticks > 0, "the loop only waited for the task");
    });
}
