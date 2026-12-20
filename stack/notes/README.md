# notes

A small example app built from the whole stack: [`ui`](../ui/README.md) renders the page on the server, [`json`](../json/README.md) reads and writes the API, [`http`](../http/README.md) routes, and [`server`](../server/README.md) owns the socket. Copy it to start your own.

From the repository root, build and start the app. Use an absolute output
path because `stack/test.sh` changes into `stack/` before building.

```sh
STACK_OUT="$PWD/out" stack/test.sh notes
./out/notes 127.0.0.1:8080
```

The program listens on the address you supply. If you omit the address,
it listens on all interfaces, using `PORT` or port 8080 by default.

While the server is running, open <http://127.0.0.1:8080/> in your browser
or use these commands in another terminal:

```sh
curl -X POST -d '{"text": "hello"}' 127.0.0.1:8080/api/notes
curl 127.0.0.1:8080/api/notes       # {"notes":["hello"]}
```

| Route | What it does |
|---|---|
| `GET /` | The page, with every note escaped, so a note can't add markup or script |
| `GET /api/notes` | `{"notes": [...]}` |
| `POST /api/notes` | Takes `{"text": "..."}`, 1 to 500 characters and no U+0000, which no page can show; anything else gets 400 |
| `GET /health` | `ok`, for load balancers and container checks |

Notes live in memory, and only the newest 100 are kept. A database crate will come later.

## No panics in the handlers

A program built with Rattle aborts on a panic, so one request that panics would end the whole server. The handlers here return `Err(Failure)` instead (`server::fallible`), which is a 500 and a log line under both rustc and Rattle, and `no_handler_can_panic_by_construction` in `src/tests.rs` fails if `src/lib.rs` gets an `unwrap`, an `expect`, a panicking macro or an index, using [`no-panic`](../no-panic/README.md). That is a scan, not a proof: overflow, a division by zero, and a panic inside a crate that the handlers call are not found.
