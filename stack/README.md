# stack

Open Rattles' own libraries for building whole apps in Rattle: the front end, the back end and the cloud side. Each one is its own crate in its own folder, so a change to one never touches another, and the repository root stays tidy.

| Crate | What it is | Uses | Tracking |
|---|---|---|---|
| [`ui`](ui/README.md) | Element tree, HTML rendering, diff and patch (like Dioxus's core) | | [#56](https://github.com/openrattles/rattle/issues/56) |
| [`ui-state`](ui-state/README.md) | Signals and the app runtime: messages in, patches out | `ui` | [#56](https://github.com/openrattles/rattle/issues/56) |

Planned beside them: an HTTP library and a server for the back end ([#69](https://github.com/openrattles/rattle/issues/69)), and container builds for the cloud ([#70](https://github.com/openrattles/rattle/issues/70)).

## Rules for a crate here

| Rule | Why |
|---|---|
| Rattle's Rust dialect (`.rs`), standard library only | rustc builds it today; renamed to `.rt`, Rattle proves it |
| A crate uses only the crates listed before it in `test.sh` | Dependencies go one way, with no cycles |
| Pure code apart from I/O, and I/O kept in its own crate | Pure code can be proved; I/O is stated as trusted |
| Each claim in a module's doc has a test in `tests.rs` | Tests now, contracts later |

## Build and test

```sh
stack/test.sh              # every crate
stack/test.sh ui-state     # one crate (the crates before it are still built)
```

CI runs `stack/test.sh` whenever `stack/` changes (the `stack library tests` job).
