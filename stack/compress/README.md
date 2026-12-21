# compress

DEFLATE (RFC 1951), gzip (RFC 1952) and zlib (RFC 1950) in plain Rust, for the gzip layer of [`middleware`](../middleware/README.md) and the PNG files of [`image`](../image/README.md). Tracking: [#276](https://github.com/openrattleorg/rattle/issues/276).

| Module | Function | Notes |
|---|---|---|
| `crc32` | `crc32(bytes)`, `update(crc, bytes)` | The CRC of gzip and PNG |
| `deflate` | `deflate(bytes) -> Vec<u8>` | Raw DEFLATE: one block with the fixed codes, or stored blocks when shorter |
| `inflate` | `inflate(bytes, max) -> Result<Vec<u8>, Error>` | Stored, fixed and dynamic blocks; refuses more than `max` bytes of output |
| `gzip` | `gzip(bytes)`, `gunzip(bytes, max)` | One member, no name and no time, so the output depends on the input alone |
| `zlib` | `zlib(bytes)`, `unzlib(bytes, max)`, `adler32(bytes)` | The wrapper PNG keeps its pixels in; no preset dictionary |

## What it does not do

- **Dynamic codes when writing.** The encoder writes only the fixed Huffman codes, so its output is some 10–20% larger than zlib's on text. Every decoder reads it.
- **Streaming.** Both directions take and give whole buffers. The middleware compresses whole bodies only.
- **`Content-Encoding: deflate`**: the middleware never sends it, since browsers disagree on whether it means a zlib stream or raw DEFLATE; gzip is what they all accept. The zlib format itself is here, for PNG.
- **Several gzip members** in one stream: `gunzip` reads one and refuses bytes after it.

## Limits

The encoder tries at most 64 earlier places for each repeat, so its time is linear in the input. The decoder stops at `max` bytes of output, so a small stream cannot fill the memory (a 1 KB stream can expand to more than 1 MB).

## Tests

`stack/test.sh compress`. They check the CRC check values, that every input of many shapes (empty, noise, runs, text, a repeat at the edge of the window) comes back through `inflate` and `gunzip`, streams written by zlib (fixed, dynamic and stored) against fixed bytes, the output limit, and that truncated, trailing, reserved and wrong-checksum streams are refused; Adler-32 against its check value and a long run of 0xFF, and zlib streams from Python's zlib.
