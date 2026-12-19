# ui-web

The browser renderer from [RFC 0058](../../rfcs/0058-front-end.md).
The [counter](examples/counter.rs) is an ordinary [ui-state app](../ui-state/README.md).
The same Rust code that builds the native tests runs in the browser through
rustc's `wasm32-unknown-unknown` target. Rattle's own verified Wasm target
is separate work.

## Run the counter

With Python 3, rustc and its `wasm32-unknown-unknown` standard library installed,
build into an empty directory and serve that directory on loopback.

```sh
out=$(mktemp -d)
python3 -B stack/ui-web/build.py "$out"
python3 -u -m http.server --bind 127.0.0.1 --directory "$out" 0
```

Open the URL printed by the server. Click the label or the button. Each click
changes one text node. The [page](examples/index.html) passes the Wasm instance's
exports to `mount(host, exports)`. Call its return value to remove the listeners,
drop the app and clear the host. Each mount owns its host's children and one
Wasm instance. A nested app temporarily owns the children of its host.
If an outer update needs those children, it stops the nested app and
restores the original nodes first. Removing a branch stops its apps too.

## Where the work happens

- The app exports `ui_start` and calls `ui_web::start::<MyApp>(initial_state)`.
  The [Rust side](src/lib.rs) sends the initial tree as JSON. Text is a string.
  An element is `[tag, attributes, children]`. Keys stay in the runtime.
- The [host](ui.js) delegates click, input, submit and keydown events.
  The first two little-endian u32 words give the event kind (0 to 3 in
  that order) and the number of child indices. Each index is a u32.
  A click adds two signed 32-bit coordinates. Input and keydown append
  the value or key as UTF-8. Submit adds nothing. `Runtime::event_at`
  bubbles the event through the tree. The host honors stop and
  prevent-default flags before applying the returned patches. Input
  from a custom element during a patch could target the wrong row.
  The host ignores events fired synchronously by DOM changes in that
  frame. Send an event after the frame instead, e.g. via `queueMicrotask`.
- `ui_bytes(n)` provides a Rust-owned buffer for exactly n bytes until the
  next Wasm call. The host writes the event there and `ui_event()` returns
  the length of the JSON response. A malformed event gives a zero length.
  A runaway dispatch gives a null patch list. Both errors unmount the app.
- Each patch starts with an operation and a path of child indices, counting
  text nodes. Moves reuse the existing DOM node. Attribute changes remove
  stale attributes and write only changed values. On an input, an explicit
  change to the `value` attribute also updates the live value, subject to
  native validation. Use `value=""` to clear a draft. An unchanged or
  omitted value leaves edits alone. File selection stays with the browser.

The browser, Wasm host and DOM calls are trusted. The app controls the tag
names, attribute names and URL or script contexts. The host creates text nodes
directly. It does not sanitize arbitrary markup or attributes. These are tests,
not proofs.

## Tests

```sh
stack/test.sh ui-web
python3 -B stack/controls.py ui-web
python3 -B stack/ui-web/test.py
```

The [native tests](src/tests.rs) check both frame shapes, dispatch and teardown.
The last command also needs Chrome or Chromium. Set `CHROME` to its executable
if needed. The [browser tests](tests.js) run the compiled counter, check its DOM
writes and exercise all six patch kinds, including focus across keyed moves.
The size check requires the sum of the separately gzipped HTML, JS and Wasm
files to stay below 50,000 bytes. No server or package install is needed for
the test.
