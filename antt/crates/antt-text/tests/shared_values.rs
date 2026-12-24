// Copyright 2026 Anthropic PBC
// SPDX-License-Identifier: Apache-2.0

//! A value that is made only to be written stays alive until the writing is done: the writer knows a shared value by its address.

use antt_text::wire::{In, Out, Wire, bytes_of, value_of};
use std::sync::Arc;

#[test]
fn a_freed_temporary_does_not_alias_the_next_shared_value() {
    // Each temporary is dropped as soon as it is written. The second may
    // land at the first one's address; it must still be written in full.
    struct TwoTemporaries;
    impl Wire for TwoTemporaries {
        fn put(&self, to: &mut Out) -> Option<()> {
            Arc::<[u64]>::from([111; 4]).put(to)?;
            Arc::<[u64]>::from([222; 4]).put(to)
        }
        fn take(from: &mut In<'_>) -> Option<Self> {
            let _ = <(Arc<[u64]>, Arc<[u64]>)>::take(from)?;
            Some(TwoTemporaries)
        }
    }
    let bytes = bytes_of(&TwoTemporaries).expect("carried");
    let (first, second): (Arc<[u64]>, Arc<[u64]>) = value_of(&bytes).expect("read back");
    assert_eq!(&*first, [111; 4]);
    assert_eq!(&*second, [222; 4]);
}

#[test]
fn a_shared_value_is_held_until_the_writing_is_done() {
    // The test above reads back a wrong value only if the allocator hands the
    // freed address out again. This one asks whether it was freed at all.
    struct Temporaries;
    impl Wire for Temporaries {
        fn put(&self, to: &mut Out) -> Option<()> {
            let list = Arc::<[u64]>::from([111; 4]);
            let one = Arc::new(222u64);
            let held = (Arc::downgrade(&list), Arc::downgrade(&one));
            list.put(to)?;
            one.put(to)?;
            drop((list, one));
            assert!(held.0.upgrade().is_some(), "the list was freed");
            assert!(held.1.upgrade().is_some(), "the number was freed");
            Some(())
        }
        fn take(_: &mut In<'_>) -> Option<Self> {
            None
        }
    }
    bytes_of(&Temporaries).expect("carried");
}
