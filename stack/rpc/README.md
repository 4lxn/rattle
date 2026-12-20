# rpc

Server functions: write a function once, call it from the client like a local one, and it runs on the server over HTTP. Each function picks its wire format: JSON, CBOR (RFC 8949) or MessagePack. Tracking: [#258](https://github.com/openrattleorg/rattle/issues/258), [#341](https://github.com/openrattleorg/rattle/issues/341).

```rust
rpc::server_fn! {
    pub fn total(items: Vec<Item>, limit: f64) -> Result<f64, Refused> as Cbor {
        // runs on the server only
    }
}

// client
let sum = total::call(&HttpTransport::new("http://127.0.0.1:8080"), items, 50.0)?;
// server (built with --cfg rpc_server)
rpc::mount(&mut router, vec![total::route()]);
```

| Module | What it holds | Notes |
|---|---|---|
| `lib` | `server_fn!`, `call`, `Route`, `mount`, `Error` | `POST /rpc/NAME`; the body is the arguments as one array, the answer is `{"ok": v}` or `{"err": e}` |
| `wire` | `Wire`, `wire_struct!`, `wire_enum!` | Turns Rust values into the shared value tree and back, refusing other shapes |
| `format` | `Format`, `encode`, `decode`, `Malformed` | The three formats over `json::Value` |
| `cbor` | CBOR | Shortest heads, definite lengths; reads half, single and double floats |
| `msgpack` | MessagePack | The smallest int, str, array and map forms |
| `transport` | `Transport`, `HttpTransport`, `Reply` | Through `client`; a test can give its own transport |

## Client and server builds

`server_fn!` always writes `name::call`. The route and the function body are written only under `--cfg rpc_server` (or in tests), so a client build does not hold the body, its constants or its secrets. A test compiles `examples/shop.rs` both ways and looks for a secret string in each object file.

## What it does not do

- **postcard.** It needs the same Rust types on both ends and has no self-describing form; the three formats here all decode without the types.
- **Streaming.** Arguments and answers are whole bodies.
- **A browser transport.** `HttpTransport` uses the socket client; a wasm `fetch` transport goes through `Transport` and is not written yet.
- **Byte strings, tags and extension types.** The value tree is JSON's, so CBOR byte strings and tags and MessagePack bin and ext are refused.

## Limits

Whole numbers must fit in ±2^53 (they travel as JSON numbers); larger ones are refused on both sides. Nesting deeper than the JSON depth limit is refused, a length longer than the input is refused before any allocation, and a map with one key twice is refused. A function name is used once per router; `mount` panics on a second. The text of a non-200 answer is cut to 200 bytes in `Error::Status`.

## Tests

`stack/test.sh rpc`. One function is served over a real socket in every format with equal results; the encoders are checked against bytes from the specifications; malformed, trailing, deep and duplicate-key input is refused; a refused request never runs the body; and a client build is checked to hold no server body.
