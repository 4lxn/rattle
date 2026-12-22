# json

JSON for the Rattle back end: a `Value`, `decode` and `encode`, with no I/O. Tracking: [#69](https://github.com/openrattleorg/rattle/issues/69).

```rust
let value = json::decode(r#"{"name": "rattle", "stars": 5}"#)?;
assert_eq!(value.get("name").and_then(|v| v.as_str()), Some("rattle"));
let text = json::encode(&value); // {"name":"rattle","stars":5}
```

| Rule | Why |
|---|---|
| Accepts exactly RFC 8259: no trailing commas, leading zeros, lone surrogates or text after the value | What we accept, every other JSON reader accepts too |
| Nesting deeper than 128 is refused | A hostile body cannot overflow the stack |
| A key written twice is refused | Readers that keep the first and readers that keep the last can't be made to disagree |
| Object keys keep their written order | `encode(decode(t))` changes only whitespace |
| A number that is not finite is written as `null` | JSON has no `Infinity` or `NaN`; this matches `JSON.stringify` |

## Your own types

`json::record!` declares a struct or a plain enum and its JSON form in one place, so the two cannot drift apart. `to_string` and `from_str` then write and read it.

```rust
json::record! {
    #[derive(Debug, PartialEq)]
    pub struct Pin { pub label: String, pub at: (f64, f64), pub count: u32, note: Option<String>, pub kind: Kind }
}
json::record! {
    pub enum Kind { Cafe, Park }
}

let text = json::to_string(&pin); // {"label":"Elm","at":[1.5,-2],"count":3,"note":null,"kind":"Park"}
let back: Pin = json::from_str(&text)?;
```

| Rule | Why |
|---|---|
| A key the type does not have is refused | A typo in a field name fails loudly instead of being dropped |
| A missing key is refused unless the field is an `Option<T>`; an explicit `null` is read normally | Optional fields stay optional, required ones stay required |
| An integer must be whole and fit its type, within ±2^53 | A number is never silently rounded or wrapped |
| An enum is its variant's name, spelled exactly | `"park"` is not `Park` |

For a type declared somewhere else, `json::wire_struct!(Ty { fields })` and `json::wire_enum!(Ty { variants })` add the same JSON form to it.

## Finding and changing a value

`json::pointer` implements JSON Pointer (RFC 6901): a string like `/foo/0/bar` names one value inside a `Value`. `json::patch` implements JSON Patch (RFC 6902): a list of `add`, `remove`, `replace`, `move`, `copy` and `test` operations that change a `Value`. A patch document is read with `json::patch::operations`, and a patch is applied to a copy, so if one operation fails, the document is unchanged.

```rust
let doc = json::decode(r#"{"foo": ["bar", "baz"]}"#)?;
let at = json::pointer::resolve(&doc, "/foo/1")?; // "baz"
let patch_doc = json::decode(r#"[{"op": "remove", "path": "/foo/0"}, {"op": "add", "path": "/foo/-", "value": "qux"}]"#)?;
let patch = json::patch::operations(&patch_doc)?;
let patched = json::patch::apply(&doc, &patch)?;
// {"foo":["baz","qux"]}
```

| Rule | Why |
|---|---|
| `~0` is `~` and `~1` is `/` in a pointer token | Keys can contain these characters |
| The empty pointer names the whole document | You can replace the root |
| An array index has no leading zeros; `-` means one past the end | What every JSON Patch reader accepts |
| A patch document is read with `json::patch::operations` | An unknown `op`, a missing or duplicated `op`/`path`/`from`/`value`, a wrong type or a pointer that does not parse is refused; members an operation does not use are ignored; a `value` member over `json::patch::MAX_SIZE` nodes or deeper than `MAX_DEPTH` is refused as well |
| A patch is atomic: one failure changes nothing | The document is only replaced when every operation succeeds |
| An error names the operation that failed (`PatchError::at`, counting from zero) | You can tell which operation to fix |
| `apply` refuses a document over `json::patch::MAX_SIZE` nodes or deeper than `MAX_DEPTH`, before and after every operation | A hostile patch cannot fill memory or drive a recursive walk, encode or drop past the stack |
| `test` compares objects without regard to key order | RFC 6902 equality |

```sh
stack/test.sh json
```
