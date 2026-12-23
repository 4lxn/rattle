# secret-store

Reads a secret from a cloud's secret store, by name and version. AWS Secrets Manager only for now; Google Cloud, Azure and Oracle Cloud are still to come. Tracking: [#1425](https://github.com/openrattleorg/rattle/issues/1425).

```rust
use secret_store::{aws::{Config, Store}, Version};

let mut roots = client::Roots::new();
roots.add_der(&std::fs::read("AmazonRootCA1.cer")?)?;
let config = Config {
    region: "us-east-1".to_string(),
    credentials: object_store::Credentials::new(&key_id, &secret_key),
    session_token: Some(token), // None for the keys of a user
};
let store = Store::new(config, roots)?;
let password = store.get("prod/database", Version::Latest)?;
connect(password.text().ok_or("not text")?);
```

`Version` is `Latest`, `Id("...")` or `Label("AWSPREVIOUS")`. The name can also be an ARN.

## Read this first

This is plain Rust, **tested and not proved**, and it has had **no outside review**. It has never read a real secret: the answers in the tests are the example of the AWS API reference and variations on it, from a server on the same machine.

## What it keeps

| Property | How |
|---|---|
| The value is never printed | `Debug` of `Secret` says `[redacted]`, and there is no `Display`. `bytes` and `text` are the only ways to it |
| Errors are safe to log | They carry the status and the store's one-word code, never the text of an answer. The keys and the session token aren't printed either |
| The value never crosses a network in the clear | https only, to a server that the caller's roots vouch for. `Store::on_this_machine` takes a loopback address only, for tests |
| Nothing odd is sent | A name, version or region that isn't one, or a token with a line break, is refused first |
| It is the secret you asked for | An answer with another name, ARN, version id or label is refused |

## What it doesn't do

- Find the keys. A server on AWS gets short-lived ones from its environment or the metadata service, and has to make a new `Store` when they change.
- Cache or try again. Each `get` is one request with a limit of 10 seconds (`timeout` changes it), so read secrets at startup and keep them.
- Wipe the value from memory when it is dropped.
