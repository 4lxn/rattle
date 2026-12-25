// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0
//
// Written by the Guizo project on stack/runtime of Open Rattle:
// https://github.com/openrattleorg/rattle, commit a0582d826dd6f805ca2345c12ac156852eceab3c, under Apache-2.0.

//! A worker that keeps a talk with a server over UDP, and finds the server again after it goes away.
//!
//! Both are tasks on one thread. The server is not there at first, comes, goes without a word, and comes back at
//! the same address. The worker waits for three things at once: a signal to stop, its clock and its socket. While
//! nobody answers, it waits twice as long before each new try. The program ends in less than a second.

use runtime::net::UdpSocket;
use runtime::{block_on, select, sleep, sleep_until, spawn, timeout, JoinHandle};
use std::cell::Cell;
use std::io;
use std::net::SocketAddr;
use std::rc::Rc;
use std::time::{Duration, Instant};

const FIRST_WAIT: Duration = Duration::from_millis(20);
const LONGEST_WAIT: Duration = Duration::from_millis(500);
/// How long after a ping the next one goes.
const PING_EVERY: Duration = Duration::from_millis(5);
/// A server that said nothing for so long is gone.
const SILENCE: Duration = Duration::from_millis(1000);

/// One life of the server: it greets who says hello, and goes away after so many pings.
async fn serve(address: SocketAddr, pings: u32) -> io::Result<()> {
    let socket = UdpSocket::bind(address)?;
    let mut buffer = [0; 16];
    let mut answered = 0;
    while answered < pings {
        let (count, worker) = socket.recv_from(&mut buffer).await?;
        if &buffer[..count] == b"hello" {
            socket.send_to(b"welcome", worker).await?;
        } else {
            socket.send_to(b"pong", worker).await?;
            answered += 1;
        }
    }
    Ok(())
}

/// The server lives twice. It comes only after the worker has failed so many times in all.
async fn server(address: SocketAddr, failures: Rc<Cell<u32>>) -> io::Result<()> {
    for comes_after in [3, 5] {
        while failures.get() < comes_after {
            sleep(Duration::from_millis(1)).await;
        }
        serve(address, 5).await?;
    }
    Ok(())
}

/// A socket whose peer is the server, if it answers.
async fn meet(server: SocketAddr) -> io::Result<Option<UdpSocket>> {
    let socket = UdpSocket::bind("127.0.0.1:0")?;
    socket.connect(server)?;
    socket.send(b"hello").await?;
    let mut buffer = [0; 16];
    let is_welcome = match timeout(SILENCE, socket.recv(&mut buffer)).await {
        Ok(Ok(count)) => &buffer[..count] == b"welcome",
        // Nobody has the port, or nobody answered in time.
        Ok(Err(_)) | Err(_) => false,
    };
    Ok(if is_welcome { Some(socket) } else { None })
}

async fn worker(address: SocketAddr, failures: Rc<Cell<u32>>, mut stop: JoinHandle<io::Result<()>>) -> io::Result<()> {
    let mut wait = FIRST_WAIT;
    loop {
        let Some(socket) = meet(address).await? else {
            println!("nobody answers, and the next try is in {} ms", wait.as_millis());
            failures.set(failures.get() + 1);
            select! {
                _ = &mut stop => return Ok(()),
                _ = sleep(wait) => {},
            }
            wait = (wait * 2).min(LONGEST_WAIT);
            continue;
        };
        println!("the server answers");
        wait = FIRST_WAIT;

        let mut buffer = [0; 16];
        let mut heard = Instant::now();
        let mut next_ping = heard;
        loop {
            select! {
                ended = &mut stop => {
                    println!("told to stop");
                    return ended.unwrap_or(Ok(()));
                },
                _ = sleep_until(next_ping) => {
                    if heard.elapsed() > SILENCE || socket.send(b"ping").await.is_err() {
                        break;
                    }
                    next_ping = Instant::now() + PING_EVERY;
                },
                received = socket.recv(&mut buffer) => match received {
                    Ok(_) => heard = Instant::now(),
                    Err(_) => break,
                },
            }
        }
        println!("the server is gone");
    }
}

fn main() {
    let talk = async {
        // A port that was free a moment ago. The server takes it when it comes.
        let address = std::net::UdpSocket::bind("127.0.0.1:0")?.local_addr()?;
        let failures = Rc::new(Cell::new(0));
        // The end of the server's second life is the signal to stop.
        let stop = spawn(server(address, Rc::clone(&failures)));
        worker(address, failures, stop).await
    };
    match block_on(timeout(Duration::from_secs(20), talk)) {
        Ok(Ok(())) => {}
        Ok(Err(error)) => panic!("{error}"),
        Err(_) => panic!("the talk did not end in 20 s"),
    }
}
