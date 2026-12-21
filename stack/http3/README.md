# http3

HTTP/3 for the Rattle back end, so far the layer below it: the packets of QUIC version 1 ([RFC 9000](https://www.rfc-editor.org/rfc/rfc9000), [RFC 9001](https://www.rfc-editor.org/rfc/rfc9001)). Tracking: [#273](https://github.com/openrattleorg/rattle/issues/273).

All code here is pure (no sockets, no clocks, no threads, no `unsafe`, only the standard library and [`crypto`](../crypto/README.md)) so it can be verified in AnTT when moved from `.rs` to `.rt`. Today it is tested, not proved.

## Current scope: packets

| Module | What it does |
|---|---|
| `quic::varint` | Integers of 1, 2, 4 or 8 bytes (RFC 9000 section 16) and a reader that never goes past its bytes |
| `quic::number` | Packet numbers cut to 1 to 4 bytes and found again (section 17.1, Appendix A) |
| `quic::header` | What a datagram holds before any key is used (section 17): Initial, 0-RTT, Handshake, 1-RTT, Retry and Version Negotiation packets, those of other versions, and several packets in one datagram. A bad one is dropped with a reason and never closes a connection, since anyone can send it |
| `quic::frame` | All frame types, 0x00 to 0x1e, both ways (section 19). A frame that breaks a rule is refused with its error code when read and isn't written. `decode_all` also checks which packets a frame may be in and which side may send it |
| `quic::params` | Transport parameters, with their limits and defaults (section 18). Unknown ones are ignored; one sent twice, or a server's own from a client, is refused |
| `quic::protect` | Keys from a secret, sealing and opening packets, header protection, key updates and the tag of a Retry packet (RFC 9001 section 5), with AES-128-GCM and ChaCha20-Poly1305 |

## Not here yet

| Part | What it needs |
|---|---|
| A connection: TLS handshake, streams, acknowledgments, loss recovery, congestion control, limits on key use | The modules above and `tls`. The rules that take a connection's state (stream limits, flow control, connection IDs in use) belong there |
| QPACK (RFC 9204) and the frames of HTTP/3 (RFC 9114) | Streams |
| A UDP socket in `server` | A connection |
| AES-256-GCM packets | HKDF with SHA-384 in `crypto` |

## Tests

```sh
stack/test.sh http3
```

They check the examples of both RFCs byte for byte: the integers and packet numbers of RFC 9000 Appendix A, and from RFC 9001 Appendix A the client's and the server's Initial packets, the Retry packet, the ChaCha20-Poly1305 packet and the secret after a key update. Every frame type is compared with its bytes, read back, and refused when cut anywhere. Each limit is tested on both sides of its border, each frame in each kind of packet, and a packet with any one bit changed must not open. Random and damaged input must not make a reader panic. `stack/controls.py http3` plants a bug for each main rule and checks that these tests catch it.
