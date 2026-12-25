// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0
//
// Written by the Guizo project after stack/runtime/src/net.rs of Open Rattle, which does TCP in the same way:
// https://github.com/openrattleorg/rattle, commit a0582d826dd6f805ca2345c12ac156852eceab3c, under Apache-2.0.

//! Non-blocking UDP: a socket that sends and receives datagrams without
//! blocking the thread, and waits in the reactor.
//!
//! Every wait here is cancel-safe. A datagram is taken from the system in the
//! same poll that gives it to the caller, so a future that is dropped while
//! it waits has taken none, and has sent none.

use std::io;
use std::net::{SocketAddr, ToSocketAddrs};

use super::{raw, retry};
use crate::reactor::Interest;

/// A socket for datagrams. Two futures of one socket may wait at once, one that sends and one that receives.
pub struct UdpSocket {
    inner: std::net::UdpSocket,
}

impl UdpSocket {
    /// Binds now. Only looking up a name can block, so give it an address.
    pub fn bind(address: impl ToSocketAddrs) -> io::Result<UdpSocket> {
        UdpSocket::from_std(std::net::UdpSocket::bind(address)?)
    }

    /// Takes a socket that `std` made and makes it non-blocking.
    pub fn from_std(inner: std::net::UdpSocket) -> io::Result<UdpSocket> {
        inner.set_nonblocking(true)?;
        Ok(UdpSocket { inner })
    }

    /// Gives the socket back to `std`, blocking again, as `std` makes it.
    pub fn into_std(self) -> io::Result<std::net::UdpSocket> {
        self.inner.set_nonblocking(false)?;
        Ok(self.inner)
    }

    /// Picks the peer for `send`, and receives only from it. It sends nothing, so it says nothing of whether
    /// the peer is there. It does not wait, but for looking up a name.
    pub fn connect(&self, address: impl ToSocketAddrs) -> io::Result<()> {
        self.inner.connect(address)
    }

    pub fn local_addr(&self) -> io::Result<SocketAddr> {
        self.inner.local_addr()
    }

    pub fn peer_addr(&self) -> io::Result<SocketAddr> {
        self.inner.peer_addr()
    }

    /// Sends one datagram to the peer that `connect` picked, once the system has room for it. An error can be
    /// about an earlier datagram: `ConnectionRefused` says that nobody had the port that it went to.
    pub async fn send(&self, bytes: &[u8]) -> io::Result<usize> {
        retry(raw(&self.inner), Interest::Write, || self.inner.send(bytes)).await
    }

    /// Sends one datagram to `address`, once the system has room for it.
    pub async fn send_to(&self, bytes: &[u8], address: SocketAddr) -> io::Result<usize> {
        retry(raw(&self.inner), Interest::Write, || self.inner.send_to(bytes, address)).await
    }

    /// The length of the next datagram, which it writes to `buffer`. The end of one that is too long is lost.
    /// On a socket with a peer, `ConnectionRefused` says that a datagram that was sent found nobody.
    pub async fn recv(&self, buffer: &mut [u8]) -> io::Result<usize> {
        retry(raw(&self.inner), Interest::Read, || self.inner.recv(buffer)).await
    }

    /// The same, with the address that the datagram came from.
    pub async fn recv_from(&self, buffer: &mut [u8]) -> io::Result<(usize, SocketAddr)> {
        retry(raw(&self.inner), Interest::Read, || self.inner.recv_from(buffer)).await
    }
}
