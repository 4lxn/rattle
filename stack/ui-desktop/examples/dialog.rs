//! The app that `test.py` runs to try the panels for files: `dialog double` answers them itself, `dialog panel`
//! makes real ones that nobody sees. `dialog --show` puts the window on the screen, for a person to try.

use std::path::PathBuf;
use ui::element::{Element, Node};
use ui_desktop::Config;
use ui_desktop::dialog::{self, OpenFile, SaveFile};
use ui_desktop::native::call;
use ui_state::events::{Control, Event};
use ui_state::runtime::{App, Outbox};

struct Files;

const BUTTONS: [&str; 6] = ["open", "folder", "save", "twice", "misnamed", "leave"];

impl App for Files {
    type State = String;
    type Msg = ();

    fn update(_: &mut String, _: (), _: &mut Outbox<()>) {}

    fn on_event(said: &mut String, name: &str, event: Event<'_>, _: &mut Control, _: &mut Outbox<()>) {
        let open = || OpenFile::new("opened").message("Pictures to add").extensions(&["png", ".jpg"]).many();
        match (name, event) {
            ("open", _) => *said = format!("{:?}", call(open())),
            ("folder", _) => *said = format!("{:?}", call(OpenFile::new("opened").folders())),
            ("save", _) => *said = format!("{:?}", call(SaveFile::new("saved", "Untitled.txt").extensions(&["txt"]))),
            ("twice", _) => *said = format!("{:?} {:?}", call(open()), call(open())),
            ("misnamed", _) => *said = format!("{:?}", call(OpenFile::new("click"))),
            ("leave", _) => {
                _ = call(open());
                ui_desktop::quit();
            }
            ("opened" | "saved", event) => *said += &format!(", then {name} {:?}", dialog::paths(&event)),
            ("report", Event::Input { value }) => println!("{value}"),
            _ => {}
        }
    }

    fn view(said: &String) -> Element {
        let node = |tag| Node::new(tag).unwrap();
        let main = node("main").attr("data-on-opened", "opened").unwrap().attr("data-on-saved", "saved").unwrap();
        let main = BUTTONS.iter().fold(main, |main, name| {
            let button = node("button").attr("id", name).unwrap().attr("data-on-click", name).unwrap();
            main.child(Element::node(button.child(Element::text(name)).unwrap())).unwrap()
        });
        let main = main.child(Element::node(node("output").child(Element::text(said)).unwrap())).unwrap();
        let report = node("input").attr("id", "report").unwrap().attr("data-on-input", "report").unwrap();
        Element::node(main.child(Element::node(report.attr("hidden", "").unwrap())).unwrap())
    }

    fn message(_: &str) -> Option<()> {
        None
    }
}

/// Presses the buttons, waits for the answer where one comes, and reports what the app said after each.
const SCRIPT: &str = r#"
const $ = id => document.getElementById(id);
const pause = () => new Promise(done => setTimeout(done, 10));
while (!$("open")) await pause();
const said = () => document.querySelector("output").textContent;
// One answer comes for each panel that was shown.
const missing = () => said().split("Ok(Ok(").length > said().split(", then").length;
const lines = [];
for (const id of ["open", "folder", "save", "twice", "misnamed"]) {
    $(id).click();
    if (said().includes(", then")) lines.push("answered before the handler was done");
    while (missing()) await pause();
    lines.push(id + ": " + said());
}
$("report").value = lines.join(" | ");
$("report").dispatchEvent(new Event("input", {bubbles: true}));
$("leave").click();
"#;

fn main() {
    let words: Vec<String> = std::env::args().collect();
    let show = words.iter().any(|word| word == "--show");
    if words.iter().any(|word| word == "double") {
        dialog::answer_with(|event| match event {
            "opened" => vec![PathBuf::from("/tmp/a \"b\" \\ é\u{2028}.png"), PathBuf::from("/tmp/日本.jpg")],
            _ => Vec::new(),
        });
    }
    let mut config = Config::new("Files").visible(show);
    if !show {
        config = config.head(&format!("<script type=\"module\">{SCRIPT}</script>"));
    }
    ui_desktop::run::<Files>(&config, String::new).unwrap();
}
