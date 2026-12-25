// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Caio Figueirôa
//
// Taken out of stack/runtime/src/executor.rs of Open Rattle, https://github.com/openrattleorg/rattle,
// commit a0582d826dd6f805ca2345c12ac156852eceab3c, Copyright 2026 Open Rattle contributors, under Apache-2.0.
// Modified by the Guizo project: the queue and the generations became types of their own.
//
// This text is there twice. ready/src/ready.rt has the contracts, and they are proved. src/ready.rs is the
// same without them, and the executor uses it. guizo/stack/runtime/take.py makes the second from the first.

//! Who asked for a turn, and which tasks are still there.
//!
//! A task has a place in the executor's table. When it ends, the place goes to another task, and a waker of the
//! first may still be around. So each place counts the tasks that it had, and a turn says which of them asked.

/// A turn that a task asked for: its place in the table, and which task of that place it is.
#[derive(Clone, Copy)]
pub struct Turn {
    pub id: usize,
    pub generation: u64,
}

/// The turns that were asked for and not taken yet, in the order in which they were asked for.
pub struct Turns {
    waiting: Vec<Turn>,
}

impl Turns {
    pub fn new() -> Turns {
        Turns { waiting: Vec::new() }
    }

    /// Asks for a turn. No other turn is lost, and this one comes last.
    pub fn ask(&mut self, turn: Turn) {
        self.waiting.push(turn);
    }

    /// Takes every turn that was asked for, in that order, and leaves none.
    pub fn take(&mut self) -> Vec<Turn> {
        std::mem::replace(&mut self.waiting, Vec::new())
    }

    /// Whether nobody waits for a turn.
    pub fn is_empty(&self) -> bool {
        self.waiting.is_empty()
    }
}

/// For each place of the table, how many of its tasks have ended.
pub struct Places {
    ended: Vec<u64>,
}

impl Places {
    pub fn new() -> Places {
        Places { ended: Vec::new() }
    }

    /// Makes a new place, and gives its number.
    pub fn add(&mut self) -> usize {
        let id = self.ended.len();
        self.ended.push(0);
        id
    }

    /// The turn that the task at this place asks for.
    pub fn turn(&self, id: usize) -> Turn {
        Turn { id, generation: self.ended[id] }
    }

    /// Whether the task that asked for this turn is still the one at its place.
    pub fn is_live(&self, turn: Turn) -> bool {
        turn.id < self.ended.len() && self.ended[turn.id] == turn.generation
    }

    /// Ends the task at this place. No turn of it is live again, whatever comes after.
    pub fn end(&mut self, id: usize) {
        let ended = self.ended[id];
        self.ended[id] = ended + 1;
    }
}
