# http2

HTTP/2 for the Rattle back end, starting with HPACK header compression (RFC 7541). Tracking: [#272](https://github.com/openrattleorg/rattle/issues/272).

All code here is pure (no sockets, no clocks, no threads, no `unsafe`, standard library only) so it can be verified in AnTT when moved from `.rs` to `.rt`.

## Current scope: HPACK

| Module | What it does |
|---|---|
| `hpack::integer` | Prefix-coded integers for 1–8 bit prefixes (RFC 7541 section 5.1) |
| `hpack::huffman` | Canonical Huffman encoder and strict decoder for all 256 byte values + EOS rejection (RFC 7541 section 5.2 and Appendix B) |
| `hpack::table` | The 61-entry static table (Appendix A) and FIFO dynamic table with size accounting (`name.len() + value.len() + 32`), eviction, and max-size updates |
| `hpack::block` | Whole header blocks: an `Encoder` and a `Decoder`, each keeping its dynamic table in step with the peer's. Table size updates lead the next block (the lowest size first); never-indexed fields stay out of every table; the decoder refuses bad indexes, cut strings, misplaced or too-large size updates and lists over their size limit |

HTTP/2 binary framing, stream multiplexing, and `server` integration follow in later PRs.

## Tests

```sh
stack/test.sh http2
```

They check RFC 7541 Appendix C.1 integer vectors, the C.3, C.4 and C.5 header blocks byte for byte, a 50-block round trip with the tables kept equal, and overflow handling, all 256 byte values through Huffman encode/decode, invalid Huffman padding and explicit EOS rejection, and static/dynamic table indexing and eviction rules.
