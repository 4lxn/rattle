# server

The I/O half of the Rattle back end: a `std::net` server that reads requests from a connection, routes each one with [`http`](../http/README.md), calls your handler and writes the answer. Every decision lives in the pure `http` crate. What remains here is a small amount of trusted I/O. Tracking: [#69](https://github.com/openrattleorg/rattle/issues/69).

```rust
use http::{response::Response, router::Router};
use server::{serve, Call, Handler};

let router = Router::new().route("GET", "/hello/:name", Box::new(|call: &Call| {
    Response::text(200, &format!("hello, {}", call.param("name").unwrap()))
}) as Handler);
serve(std::net::TcpListener::bind("127.0.0.1:8080")?, router)?;
```

| Case | Answer |
|---|---|
| Malformed head / head over 16 KiB / a coding other than `chunked` / HTTP 2+ | 400 / 431 / 501 / 505, and the handler never runs |
| Malformed chunked body / chunk lines or trailers too long / `Content-Length` and `Transfer-Encoding` together | 400 / 431 / 400 |
| Body over 1 MiB | 413, sent before the body is read (a chunked body, as soon as its sizes pass the limit) |
| Unknown path / known path, other method | 404 / 405 with `Allow` |
| Handler panics | 500, and the server keeps serving |
| More than 256 connections open | 503 straight away |
| Client slower than 10 s, or idle for 10 s between requests | Connection closed |
| `HEAD` | Answered as `GET`, without the body |
| Handler returns `Response::streaming(..)` | Pieces written as they come: chunked for HTTP/1.1, until the connection closes for HTTP/1.0, nothing for `HEAD`, 204 and 304. If a piece fails, no end is written and the connection closes |

An HTTP/1.1 connection is kept for up to 100 requests, and pipelined requests are answered in order. It is closed, with `Connection: close` in the last answer, after `Connection: close` (in any case, in any field, among other items), after any HTTP/1.0 request, after a refused request, after a 404 or 405 for a request that has a body, after a panic, and after the 100th request. A body (chunked ones too, decoded, trailers dropped) is always read in full before the handler runs, so none of it can be taken for the next request. The next request is read only after a streamed answer is written.

## HTTPS

There is no TLS here yet ([the plan](../../rfcs/0000-https.md), [#271](https://github.com/openrattleorg/rattle/issues/271)). Until there is, put a reverse proxy in front that ends TLS: Caddy, nginx, or the load balancer of your cloud provider.

- **Bind to an address that only the proxy can reach**: `127.0.0.1`, or a private network. Never a public address. Whoever reaches this server directly sends passwords and cookies in the clear.
- **Let the proxy redirect `http://` to `https://`, and turn on HSTS there** (`Strict-Transport-Security`), so that a browser doesn't try plain HTTP again.
- **The peer's address is the proxy's.** A client can send `X-Forwarded-For` too, so believe such a header only if your proxy overwrites it.
- **Don't write TLS, key exchange or signatures in an app.**

With [Caddy](https://github.com/caddyserver/caddy), which gets and renews the certificate by itself, the whole configuration is:

```
app.example.com {
	header Strict-Transport-Security "max-age=31536000"
	reverse_proxy 127.0.0.1:8080
}
```

## Tests

Each case in the table above has a test, run over an in-memory pipe (a byte at a time and all at once) and over a real loopback socket.

```sh
stack/test.sh server
```
