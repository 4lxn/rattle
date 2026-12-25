// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0
//
// Written by the Guizo project in the way of stack/runtime/src/tests/net.rs of Open Rattle:
// https://github.com/openrattleorg/rattle, commit a0582d826dd6f805ca2345c12ac156852eceab3c, under Apache-2.0.

use crate::net::{self, UdpSocket};
use crate::{block_on, sleep, spawn, timeout, Elapsed};
use std::time::Duration;

const LONG: Duration = Duration::from_secs(5);

fn local() -> UdpSocket {
    UdpSocket::bind("127.0.0.1:0").unwrap()
}

/// Two sockets that each have the other as their peer.
fn pair() -> (UdpSocket, UdpSocket) {
    let (one, other) = (local(), local());
    one.connect(other.local_addr().unwrap()).unwrap();
    other.connect(one.local_addr().unwrap()).unwrap();
    (one, other)
}

#[test]
fn datagrams_keep_their_ends_and_name_their_sender() {
    block_on(async {
        let (here, there) = (local(), local());
        let to = there.local_addr().unwrap();
        for text in ["one", "", "three"] {
            assert_eq!(here.send_to(text.as_bytes(), to).await.unwrap(), text.len());
        }
        let mut buffer = [0; 16];
        for text in ["one", "", "three"] {
            let (count, from) = timeout(LONG, there.recv_from(&mut buffer)).await.unwrap().unwrap();
            assert_eq!(&buffer[..count], text.as_bytes());
            assert_eq!(from, here.local_addr().unwrap());
        }
    });
}

#[test]
fn a_datagram_longer_than_the_buffer_loses_its_end_and_not_the_next_one() {
    block_on(async {
        let (one, other) = pair();
        one.send(b"a long one").await.unwrap();
        one.send(b"next").await.unwrap();
        let mut buffer = [0; 6];
        assert_eq!(timeout(LONG, other.recv(&mut buffer)).await.unwrap().unwrap(), 6);
        assert_eq!(&buffer, b"a long");
        assert_eq!(timeout(LONG, other.recv(&mut buffer)).await.unwrap().unwrap(), 4);
        assert_eq!(&buffer[..4], b"next");
    });
}

#[test]
fn a_socket_with_a_peer_hears_only_its_peer() {
    block_on(async {
        let (one, other) = pair();
        assert_eq!(one.peer_addr().unwrap(), other.local_addr().unwrap());
        let stranger = local();
        stranger.send_to(b"stranger", one.local_addr().unwrap()).await.unwrap();
        other.send(b"peer").await.unwrap();
        let mut buffer = [0; 16];
        let count = timeout(LONG, one.recv(&mut buffer)).await.unwrap().unwrap();
        assert_eq!(&buffer[..count], b"peer");
    });
}

#[test]
fn a_dropped_receive_leaves_nothing_waiting_and_loses_no_datagram() {
    block_on(async {
        let (one, other) = pair();
        let mut buffer = [0; 16];
        assert_eq!(timeout(Duration::from_millis(20), other.recv(&mut buffer)).await.unwrap_err(), Elapsed);
        assert_eq!(net::pending(), 0);
        one.send(b"late").await.unwrap();
        let count = timeout(LONG, other.recv(&mut buffer)).await.unwrap().unwrap();
        assert_eq!(&buffer[..count], b"late");
    });
}

#[test]
fn a_receive_that_waits_lets_the_other_tasks_run() {
    block_on(async {
        let (one, other) = pair();
        // Only the second task can end the wait of the first, and both are on this thread.
        let receiving = spawn(async move {
            let mut buffer = [0; 16];
            let count = other.recv(&mut buffer).await.unwrap();
            buffer[..count].to_vec()
        });
        let sending = spawn(async move {
            sleep(Duration::from_millis(20)).await;
            one.send(b"now").await.unwrap();
        });
        sending.await.unwrap();
        assert_eq!(timeout(LONG, receiving).await.unwrap().unwrap(), b"now".to_vec());
    });
}

#[test]
fn many_pairs_talk_at_once_on_one_thread() {
    block_on(async {
        let mut talks = Vec::new();
        for id in 0..20u8 {
            let (one, other) = pair();
            spawn(async move {
                let mut buffer = [0; 2];
                while let Ok(count) = other.recv(&mut buffer).await {
                    if other.send(&buffer[..count]).await.is_err() {
                        break;
                    }
                }
            });
            talks.push(spawn(async move {
                let mut buffer = [0; 2];
                for round in 0..50u8 {
                    one.send(&[id, round]).await.unwrap();
                    assert_eq!(one.recv(&mut buffer).await.unwrap(), 2);
                    assert_eq!(buffer, [id, round], "an answer went to the wrong socket");
                }
            }));
        }
        for talk in talks {
            timeout(LONG, talk).await.expect("a talk stopped").unwrap();
        }
    });
}

/// Linux tells a socket with a peer that nobody had the port. Other systems may not.
#[cfg(target_os = "linux")]
#[test]
fn a_peer_that_is_gone_is_an_error_of_the_next_receive() {
    block_on(async {
        let (one, other) = pair();
        drop(other);
        one.send(b"anyone?").await.unwrap();
        let mut buffer = [0; 16];
        let error = timeout(LONG, one.recv(&mut buffer)).await.unwrap().unwrap_err();
        assert_eq!(error.kind(), std::io::ErrorKind::ConnectionRefused);
    });
}

#[test]
fn a_socket_that_std_made_waits_without_blocking_and_goes_back_blocking() {
    let one = std::net::UdpSocket::bind("127.0.0.1:0").unwrap();
    let address = one.local_addr().unwrap();
    let back = block_on(async {
        let socket = UdpSocket::from_std(one).unwrap();
        let mut buffer = [0; 4];
        assert_eq!(timeout(Duration::from_millis(20), socket.recv(&mut buffer)).await.unwrap_err(), Elapsed);
        socket.into_std().unwrap()
    });
    let sender = std::thread::spawn(move || {
        std::thread::sleep(Duration::from_millis(100));
        std::net::UdpSocket::bind("127.0.0.1:0").unwrap().send_to(b"late", address).unwrap();
    });
    // Blocking again: this waits for the datagram instead of failing with WouldBlock.
    let mut buffer = [0; 4];
    assert_eq!(back.recv(&mut buffer).unwrap(), 4);
    sender.join().unwrap();
}
