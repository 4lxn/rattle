# http2

HTTP/2 for the Rattle back end, so far HPACK header compression (RFC 7541) and the binary frames (RFC 9113). Tracking: [#272](https://github.com/openrattleorg/rattle/issues/272).

All code here is pure (no sockets, no clocks, no threads, no `unsafe`, standard library only) so it can be verified in AnTT when moved from `.rs` to `.rt`.

## Current scope: HPACK

| Module | What it does |
|---|---|
| `hpack::integer` | Prefix-coded integers for 1–8 bit prefixes (RFC 7541 section 5.1) |
| `hpack::huffman` | Canonical Huffman encoder and strict decoder for all 256 byte values + EOS rejection (RFC 7541 section 5.2 and Appendix B) |
| `hpack::table` | The 61-entry static table (Appendix A) and FIFO dynamic table with size accounting (`name.len() + value.len() + 32`), eviction, and max-size updates |
| `hpack::block` | Whole header blocks: an `Encoder` and a `Decoder`, each keeping its dynamic table in step with the peer's. Table size updates lead the next block (the lowest size first); never-indexed fields stay out of every table; the decoder refuses bad indexes, cut strings, misplaced or too-large size updates and lists over their size limit |

## Current scope: frames

| Module | What it does |
|---|---|
| `frame` | Reads and writes all ten frame types (RFC 9113 section 6). `decode` waits for a whole frame, refuses one longer than the advertised SETTINGS_MAX_FRAME_SIZE before its payload arrives, strips padding and ignores the reserved bit. Each wrong stream, wrong size, bad padding, zero window increment and out-of-range setting comes back as a connection or stream error with its RFC 9113 error code. Unknown types are kept so the caller can ignore them |

Streams, flow control, and `server` integration follow in later PRs.

## Tests

```sh
stack/test.sh http2
```

They check RFC 7541 Appendix C.1 integer vectors, the C.3, C.4 and C.5 header blocks byte for byte, a 50-block round trip with the tables kept equal, and overflow handling, all 256 byte values through Huffman encode/decode, invalid Huffman padding and explicit EOS rejection, and static/dynamic table indexing and eviction rules. For frames: every type round-trips byte for byte, a cut frame waits, and each refusal named above returns its error code.
