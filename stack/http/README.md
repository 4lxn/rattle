# http

HTTP/1.1 for the Rattle back end, with no I/O: read a request head from bytes, write a response to bytes, and route a method and path to a handler. The [`server`](../server/README.md) crate owns the socket and calls this one. Tracking: [#69](https://github.com/openrattles/rattle/issues/69).

| Module | What it does |
|---|---|
| `request` | `parse(bytes)` returns the request and how many bytes it used, or tells you to read more. A malformed, oversized or ambiguous head is refused |
| `response` | `Response::text(200, "hi").header(..)?.to_bytes()`. A header that could split the response is refused, and `Content-Length` is always the real one |
| `router` | `Router::new().route("GET", "/users/:id", h)`. `find` returns the handler and its parameters, `NotAllowed` with the methods that path allows, or `NotFound` |

`Request::wants_close` says whether a request ends its connection (`Connection: close`, or HTTP/1.0). 1xx, 204 and 304 answers and `to_head_bytes` (for `HEAD`) carry no body, and 204 and 304 no `Content-Length`.

Limits: a head up to 16 KiB and 100 headers. `Transfer-Encoding` is refused (501) and two different `Content-Length`s are refused (400), so a proxy in front of us can never disagree with us about where a body ends.

The parser is held to the proved grammar of a request head in [`rattle/examples/http`](../../rattle/examples/http/README.md) by one list, [`heads.txt`](heads.txt): for each head, whether the grammar reads it and whether the parser does. The tests check the parser's column, AnTT proves the grammar's (`Cases.antt`, written by `heads.py --write`). The parser may refuse more than the grammar, never less. After adding a head, run both sides:

```sh
stack/test.sh http
python3 stack/http/heads.py --write    # then: antt check examples/http/grammar/src, from rattle/
```
