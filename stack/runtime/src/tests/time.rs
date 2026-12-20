use crate::{block_on, sleep, sleep_until, spawn, time, timeout, Elapsed};
use std::cell::RefCell;
use std::rc::Rc;
use std::time::{Duration, Instant};

#[test]
fn timers_fire_in_deadline_order_and_wait_together() {
    let start = Instant::now();
    let order = block_on(async {
        let log = Rc::new(RefCell::new(Vec::new()));
        let mut tasks = Vec::new();
        for ms in [600, 200, 400] {
            let log = Rc::clone(&log);
            tasks.push(spawn(async move {
                let begun = Instant::now();
                sleep(Duration::from_millis(ms)).await;
                let slept = begun.elapsed();
                assert!(slept >= Duration::from_millis(ms), "woke early");
                // The wait ends at the earliest deadline, not a later one.
                assert!(slept < Duration::from_millis(ms + 150), "{ms} ms timer woke after {slept:?}");
                log.borrow_mut().push(ms);
            }));
        }
        for task in tasks {
            task.await.unwrap();
        }
        assert_eq!(time::pending(), 0);
        Rc::try_unwrap(log).unwrap().into_inner()
    });
    assert_eq!(order, [200, 400, 600]);
    let took = start.elapsed();
    // One after another, they would take 1200 ms.
    assert!(took >= Duration::from_millis(600) && took < Duration::from_millis(900), "{took:?}");
}

#[test]
fn a_timeout_ends_a_slow_future_and_keeps_a_fast_ones_output() {
    block_on(async {
        let start = Instant::now();
        assert_eq!(timeout(Duration::from_millis(20), sleep(Duration::from_secs(3600))).await, Err(Elapsed));
        assert!(start.elapsed() >= Duration::from_millis(20));
        assert_eq!(timeout(Duration::from_secs(3600), async { 5 }).await, Ok(5));
        // Neither the hour-long sleep nor the hour-long timeout is left.
        assert_eq!(time::pending(), 0);
    });
}

#[test]
fn a_deadline_in_the_past_ends_at_once() {
    let start = Instant::now();
    block_on(sleep_until(start - Duration::from_secs(1).min(start.elapsed())));
    block_on(sleep(Duration::ZERO));
    assert!(start.elapsed() < Duration::from_secs(1));
}
