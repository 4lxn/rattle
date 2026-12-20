# rpc

Server functions: write a function once, call it from the client like a local one, and it runs on the server over HTTP. Each function picks its wire format: JSON, CBOR (RFC 8949) or MessagePack. Tracking: [#258](https://github.com/openrattleorg/rattle/issues/258), [#339](https://github.com/openrattleorg/rattle/issues/339), [#340](https://github.com/openrattleorg/rattle/issues/340), [#341](https://github.com/openrattleorg/rattle/issues/341).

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
| `context` | `Context`, `BadStatus` | What a body reads of the request and sets on its answer |
| `format` | `Format`, `encode`, `decode`, `Malformed` | The three formats over `json::Value` |
| `cbor` | CBOR | Shortest heads, definite lengths; reads half, single and double floats |
| `msgpack` | MessagePack | The smallest int, str, array and map forms |
| `transport` | `Transport`, `HttpTransport`, `Reply` | Through `client`; a test can give its own transport |

## The request and the answer

A body whose first argument is `cx: &mut Context` gets the call's context; `call` leaves it out. Through it a body reads `header`, `query`, `query_param` (decoded, `+` as a space), `cookie`, `peer` (the client's address) and the whole `request`, and sets `set_status`, `set_header` and `set_cookie` (a `session` `SetCookie`).

```rust
rpc::server_fn! {
    pub fn visits(cx: &mut Context) -> Result<u32, String> {
        let n = cx.cookie("visits").and_then(|v| v.parse().ok()).unwrap_or(0) + 1;
        cx.set_cookie(&SetCookie::new("visits", &n.to_string())).map_err(|e| format!("{e:?}"))?;
        Ok(n)
    }
}
```

The answer always carries `{"ok"|"err": …}` in the function's format, so a client reads the function's value at any status: a body that sets 401 and returns `Err` gives `Error::Failed`. A body cannot set the content type, length, framing or `Connection`, nor a status that has no body (1xx, 204, 205, 304). A second cookie of one name replaces the first.

`HttpTransport` keeps the cookies its server sets, for one origin, and sends them on each call: `Max-Age` of 0 or less deletes one; `Secure` cookies are never kept, since it speaks plain `http://`; `Domain`, `Path` and expiry times are not read. A browser transport leaves cookies to the browser.

## Middleware and sign-in

`Route::layer` wraps one function's handler in any `Fn(Handler) -> Handler`, which is what the `middleware` and `log` crates write (`|h| stack.wrap(h)` for a whole `middleware::Stack`); layers added first are outermost. For every function at once, wrap the router `mount` gives back. `Route::require` puts a sign-in check before the body:

```rust
let route = balance::route().require(|cx: &Context| {
    let v = session::signed::read(&keys, "session", cx.cookies(), now, &policy)
        .map_err(|_| Response::text(401, "sign in first"))?;
    Ok(User { name: String::from_utf8(v.payload).map_err(|_| Response::text(401, "sign in first"))? })
});
// in the body: let user = cx.user::<User>();
```

The check runs before the arguments are read, so a caller who is not signed in never gets a body decoded or run; its refusal is the whole answer, and the client sees `Error::Status(401, …)`. The check writes that answer itself, so it adds the `WWW-Authenticate` field its scheme needs (`auth::bearer::unauthorized` for bearer tokens). The body gets the user as the type the check gave, through `cx.user::<U>()`.

## Client and server builds

`server_fn!` always writes `name::call`. The route and the function body are written only under `--cfg rpc_server` (or in tests), so a client build does not hold the body, its constants or its secrets. A test compiles `examples/shop.rs` both ways and looks for a secret string in each object file.

## What it does not do

- **postcard.** It needs the same Rust types on both ends and has no self-describing form; the three formats here all decode without the types.
- **Streaming.** Arguments and answers are whole bodies.
- **Typed extractors.** A body reads the request through `Context`; there are no argument types that pull a header or cookie in by themselves.
- **A browser transport.** `HttpTransport` uses the socket client; a wasm `fetch` transport goes through `Transport` and is not written yet.
- **Byte strings, tags and extension types.** The value tree is JSON's, so CBOR byte strings and tags and MessagePack bin and ext are refused.

## Limits

Whole numbers must fit in ±2^53 (they travel as JSON numbers); larger ones are refused on both sides. Nesting deeper than the JSON depth limit is refused, a length longer than the input is refused before any allocation, and a map with one key twice is refused. A function name is used once per router; `mount` panics on a second. The text of a non-200 answer is cut to 200 bytes in `Error::Status`.

## Tests

`stack/test.sh rpc`. One function is served over a real socket in every format with equal results; the encoders are checked against bytes from the specifications; malformed, trailing, deep and duplicate-key input is refused; a refused request never runs the body; a cookie set in one call is read in the next over a real socket; a body reads headers, query and cookies and sets status, headers and cookies, within the limits above; a protected function answers 401 and never runs until the caller signs in with a signed session cookie, and a layer sees every call to its function; and a client build is checked to hold no server body.
