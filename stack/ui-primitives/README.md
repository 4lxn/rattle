# ui-primitives

Accessible primitive components for the Rattle UI library, tracked in [#327](https://github.com/openrattleorg/rattle/issues/327). It builds on [`ui`](../ui/README.md).

Each component is a plain state value, with a `key` method for the keyboard on the ones that are operated (the read-only ones have none), and a view that builds an element tree with the roles, states and relations a screen reader needs. There is no styling: every part carries `data-part` (what it is) and `data-state` (`open`, `closed`, `on`, `off`, `active` ...) for any stylesheet to hook. The views are element trees, so every renderer shows them. Moving focus belongs to the renderer: a key method returns a `Reply` saying where focus goes (`Target::Trigger` or `Target::Item(n)`) and what was chosen.

| File | Owns |
|---|---|
| [`src/dialog.rs`](src/dialog.rs) | A modal dialog: Tab and Shift+Tab stay inside, Escape closes, focus goes back to the opener |
| [`src/popover.rs`](src/popover.rs) | A button and a panel; Escape or a click outside closes it |
| [`src/menu.rs`](src/menu.rs) | A menu button: arrows go round the items, Home/End, typeahead, Enter chooses, Escape and Tab close, even with every item disabled |
| [`src/tabs.rs`](src/tabs.rs) | Tabs: Left/Right select and go round, only the selected tab takes Tab, other panels hidden |
| [`src/accordion.rs`](src/accordion.rs) | Headings with buttons that show or hide named regions, one or several open |
| [`src/slider.rs`](src/slider.rs) | A whole-number slider: arrows, Page Up/Down, Home/End, clamped and snapped to steps |
| [`src/switch.rs`](src/switch.rs) | An on/off switch: Space or Enter flips it |
| [`src/tooltip.rs`](src/tooltip.rs) | A tip shown on focus or hover that describes its trigger; Escape hides it |
| [`src/select.rs`](src/select.rs) | A combobox over a listbox: opens on the choice, Up/Down, typeahead, Enter chooses, Escape cancels |
| [`src/toast.rs`](src/toast.rs) | Toasts in a polite region, errors in an assertive one, closing on time, by button or by Escape |
| [`src/progress.rs`](src/progress.rs) | A read-only progress bar: a value in a range, or no value while it is indeterminate |
| [`src/loading.rs`](src/loading.rs) | A spinner and a skeleton: announced waits that take no focus |
| [`src/avatar.rs`](src/avatar.rs) | An avatar: the image, or the name's initials when it fails |
| [`src/badge.rs`](src/badge.rs) | A badge: a count that caps at its maximum and hides at zero |
| [`src/breadcrumb.rs`](src/breadcrumb.rs) | A breadcrumb: the trail ending in the current page, with decorative separators |
| [`src/pagination.rs`](src/pagination.rs) | Pagination: page numbers with gaps, and Previous/Next that stop at the ends |
| [`src/roving.rs`](src/roving.rs) | The shared arrow, Home/End and typeahead model, skipping disabled items |
| [`src/key.rs`](src/key.rs) | `Key`, read from the platform's key names |
| `src/tests.rs` and [`src/tests/`](src/tests/) | Keyboard and accessibility-tree tests, one file per component |

## Example

```rust
use ui_primitives::{switch::Switch, Key};

let mut wifi = Switch::new(false);
wifi.key(Key::Space);               // on
let view = wifi.view("Wi-Fi")?;     // <button role="switch" aria-checked="true" data-state="on">Wi-Fi</button>
```

## Tests

`stack/test.sh ui-primitives` runs them. Each component's tests read its view through `ui::a11y::tree` and `focus_order`, the tree and Tab order a screen reader and keyboard get. The dialog test checks that Tab and Shift+Tab go round inside it, that focus outside is pulled in, and that Escape returns focus to the opener and takes the dialog out of the tree. `stack/controls.py ui-primitives` breaks each behaviour on purpose and checks that exactly its test fails.
