//! The window that `test.py` runs: a script in the page uses it as a person would, then reports through the
//! app, which prints the report and quits. `check --show` puts it on the screen.

use std::rc::Rc;
use ui::element::{Element, Node};
use ui_desktop::Config;
use ui_state::events::{Control, Event};
use ui_state::runtime::{App, Outbox};

struct Check;

#[derive(Default)]
struct State {
    clicks: u32,
    name: String,
    saved: u32,
    script: String,
    _owned: Option<Owned>,
}

/// Prints when the app's state is dropped.
struct Owned;

impl Drop for Owned {
    fn drop(&mut self) {
        println!("dropped");
    }
}

fn node(tag: &str, attrs: &[(&str, &str)], children: Vec<Element>) -> Element {
    let start = Node::new(tag).unwrap();
    let node = attrs.iter().fold(start, |node, (name, value)| node.attr(name, value).unwrap());
    Element::node(children.into_iter().fold(node, |node, child| node.child(child).unwrap()))
}

impl App for Check {
    type State = State;
    type Msg = ();

    fn update(_: &mut State, _: (), _: &mut Outbox<()>) {}

    fn on_event(state: &mut State, name: &str, event: Event<'_>, control: &mut Control, _: &mut Outbox<()>) {
        match (name, event) {
            ("add", _) => state.clicks += 1,
            ("name", Event::Input { value }) => state.name = value.to_owned(),
            ("save", _) => {
                control.prevent_default();
                state.saved += 1;
            }
            ("script", _) => ui_web::script::run("sum", "return 6 * 7;").unwrap(),
            ("sum", Event::Custom { detail, .. }) => state.script = detail.to_owned(),
            ("report", Event::Input { value }) => {
                println!("{value}");
                ui_desktop::quit();
            }
            _ => {}
        }
    }

    fn view(state: &State) -> Element {
        let shown = format!("{} {} {} {}", state.clicks, state.name, state.saved, state.script);
        node("main", &[("data-on-sum", "sum")], vec![
            node("button", &[("id", "add"), ("data-on-click", "add")], vec![Element::text("Add")]),
            node("button", &[("id", "script"), ("data-on-click", "script")], vec![Element::text("Script")]),
            node("form", &[("data-on-submit", "save"), ("action", "/gone")], vec![
                node("input", &[("id", "name"), ("data-on-input", "name")], vec![]),
                node("button", &[("id", "save")], vec![Element::text("Save")]),
            ]),
            node("input", &[("id", "report"), ("data-on-input", "report")], vec![]),
            node("output", &[], vec![Element::text(&shown)]),
        ])
    }

    fn message(_: &str) -> Option<()> {
        None
    }
}

const SCRIPT: &str = r#"
const $ = id => document.getElementById(id);
const shown = () => document.querySelector("output").textContent;
async function until(ok, what) {
    for (let i = 0; i < 500 && !ok(); i++) await new Promise(done => setTimeout(done, 10));
    if (!ok()) throw new Error(what + "; the page shows " + JSON.stringify(document.body.innerText));
}
function type(id, value) {
    $(id).value = value;
    $(id).dispatchEvent(new Event("input", {bubbles: true}));
}
function check(got, want, what) {
    if (got !== want) throw new Error(what + ": " + JSON.stringify(got));
}
let report = "passed";
try {
    await until(() => $("add"), "the app is in the page");
    $("add").click();
    $("add").click();
    check(shown(), "2  0 ", "two clicks, each shown before the next line runs");
    type("name", "東京 🦊");
    check(shown(), "2 東京 🦊 0 ", "typed text reaches the app whole");
    $("save").click();
    check(shown(), "2 東京 🦊 1 ", "a submit is handled");
    check(location.href, "app://localhost/", "a cancelled submit stays on the page");
    $("script").click();
    await until(() => shown().endsWith('{"result":42}'), "a script the app runs answers it");
    const asset = await fetch("/data.bin");
    check(asset.headers.get("Content-Type"), "application/octet-stream", "an asset's type");
    check(String(new Uint8Array(await asset.arrayBuffer())), "0,255,128", "an asset's bytes");
    check((await fetch("/missing")).status, 404, "a missing asset");
    // Neither the page nor a frame in it can go to another site by itself.
    const frame = document.createElement("iframe");
    frame.src = "https://example.invalid/";
    document.body.append(frame);
    location.href = "https://example.invalid/";
    await new Promise(done => setTimeout(done, 300));
    check(location.href, "app://localhost/", "the page went nowhere");
    const start = performance.now();
    for (let i = 0; i < 100; i++) $("add").click();
    check(shown().split(" ")[0], "102", "a hundred clicks more");
    report = "passed, " + ((performance.now() - start) / 100).toFixed(2) + " ms for a click";
} catch (error) {
    report = String(error);
}
type("report", report);
"#;

fn main() {
    let show = std::env::args().any(|word| word == "--show");
    let config = Config::new("Check")
        .visible(show)
        .asset("/data.bin", "application/octet-stream", &[0, 255, 128])
        .head(&format!("<script type=\"module\">{SCRIPT}</script>"));
    let alive = Rc::new(());
    let held = alive.clone();
    let state = move || {
        let _ = &held;
        State { _owned: Some(Owned), ..State::default() }
    };
    ui_desktop::run::<Check>(&config, state).unwrap();
    // The window is gone, and everything the app owned with it.
    println!("closed {}", Rc::strong_count(&alive));
}
