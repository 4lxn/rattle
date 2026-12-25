// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0
//
// Written by the Guizo project on `select` of stack/runtime/src/future.rs of Open Rattle:
// https://github.com/openrattleorg/rattle, commit a0582d826dd6f805ca2345c12ac156852eceab3c, under Apache-2.0.

//! The macro `select!`, which waits for several futures of different kinds and
//! runs the code of the one that ends first.

/// Waits for the first of several futures to end, and runs the code beside it.
///
/// ```ignore
/// select! {
///     _ = &mut stop => return,
///     _ = sleep_until(next_try) => connect(),
///     received = socket.recv(&mut buffer) => handle(received),
/// }
/// ```
///
/// It is for what `tokio::select!` is for, and has less. Each line is a pattern, a future and an expression, with
/// a comma between lines. There can be any number of them, from one.
///
/// - The other futures are dropped before the expression runs, so it may use what they borrowed, such as `buffer`
///   above. A future that has to go on is given as `&mut future`. What dropping one loses is in the table of the
///   module `future`.
/// - The expression belongs to the function around it: `break`, `continue`, `return`, `?` and `.await` work there.
/// - All the expressions have one type, which is that of the macro.
/// - The first look at the futures goes from the top down. So in a loop, the stop signal and the clock go above a
///   socket that may always have something. Later looks in one call take turns, as those of the function `select`.
/// - The pattern has to fit every value. There is no `else`, and no `if` after a future.
#[macro_export]
macro_rules! select {
    (@wait $future:expr) => { $future };
    (@wait $future:expr, $($rest:expr),+) => {
        $crate::future::select($future, $crate::select!(@wait $($rest),+))
    };
    (@run $outcome:expr; $pattern:pat => $code:expr) => {
        match $outcome { $pattern => $code }
    };
    (@run $outcome:expr; $pattern:pat => $code:expr, $($patterns:pat => $codes:expr),+) => {
        match $outcome {
            $crate::future::Either::Left($pattern) => $code,
            $crate::future::Either::Right(rest) => $crate::select!(@run rest; $($patterns => $codes),+),
        }
    };
    ($($pattern:pat = $future:expr => $code:expr),+ $(,)?) => {{
        // A statement of its own, so that every future is gone before the code runs.
        let outcome = $crate::select!(@wait $($future),+).await;
        $crate::select!(@run outcome; $($pattern => $code),+)
    }};
}
