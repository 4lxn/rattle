// Copyright 2026 Anthropic PBC
// SPDX-License-Identifier: Apache-2.0

//! The bytes of a set of reads are the same in whatever order the reads come.
use antt_bytes::hash::Digest;
use antt_bytes::reads::{OwnedRead, Read, ReadKind, encode_reads};

#[test]
fn encode_reads_is_a_function_of_the_set() {
    let read = |byte: u8, owner: &str| OwnedRead {
        read: Read {
            kind: ReadKind::Scope,
            name: "x".into(),
            hash: Digest([byte; 32]),
        },
        owner: Some(owner.into()),
    };
    let (one, two) = (read(1, "a"), read(2, "b"));
    assert_eq!(
        encode_reads(&[one.clone(), two.clone()]),
        encode_reads(&[two, one])
    );
}
