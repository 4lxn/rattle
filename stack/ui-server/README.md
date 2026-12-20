# ui-server

Serves the pages of a [`ui-state`](../ui-state/README.md) app from the server, each with its own status ([#332](https://github.com/openrattleorg/rattle/issues/332)).

```rust
let router = Router::new()
    .route("GET", "/api/status", status)   // your own routes come first
    .fallback(ui_server::pages::<Page>()); // every other GET is a page
```

| Request | Answer |
|---|---|
| A path a route matches | 200 and the route's page |
| A path no route matches (or a parameter it cannot read) | 404 and `Route::not_found` with the path |
| A route whose `render` returns `PageError` | The error's status (400 to 599; anything else is 500) and the route's `error_view` |
| A route whose `Route::redirect` returns another | 302 with `Location` where the redirects end; a loop is 500 |
| A method other than GET or HEAD | 405 with `Allow: GET, HEAD` |

Each page is a whole document, as `text/html; charset=utf-8`, made by [`ui::head::render_document`](../ui/README.md#the-document-head): the title, meta entries, links and scripts the page's components set go into `<head>`, and the rest is the body. Text in the page is escaped by `ui`.

## Tests

From the repository root:

```sh
stack/test.sh ui-server
```

The test suite starts a server on a loopback port and asks it for pages with `client`: an unknown path, a failed page, a mistaken success status, the program's own route, a POST, two pages with their own titles and descriptions, a moved route and a redirect loop. Seven controls in `controls.py` check that the tests catch a wrong status, a dropped query, a page answered to POST, a description that stays the layout's and a redirect to the old path.
