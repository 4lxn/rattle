use super::*;
use crate::host::{Answer, Follow, Host, follow};
use ui::element::{Element, Node};
use ui_state::devtools::{Level, log};
use ui_state::events::{Control, Event};
use ui_state::runtime::Outbox;

/// A counter whose clicks are its owner's to read after it is gone.
struct Counter;

impl App for Counter {
    type State = u32;
    type Msg = ();

    fn update(count: &mut u32, _: (), _: &mut Outbox<()>) {
        *count += 1;
        log(Level::Info, "counter", || format!("now {count}"));
    }

    fn on_event(count: &mut u32, name: &str, _: Event<'_>, control: &mut Control, send: &mut Outbox<()>) {
        match name {
            "save" => control.prevent_default(),
            _ => Self::update(count, (), send),
        }
    }

    fn view(count: &u32) -> Element {
        let form = Node::new("form").unwrap().attr("data-on-click", "add").unwrap().attr("data-on-submit", "save").unwrap();
        Element::node(form.child(Element::text(&count.to_string())).unwrap())
    }

    fn message(_: &str) -> Option<()> {
        Some(())
    }
}

const CLICK: [u8; 16] = [0; 16];
const SUBMIT: [u8; 8] = [2, 0, 0, 0, 0, 0, 0, 0];

fn post(host: &Host, call: &str, body: &[u8]) -> (u16, String) {
    let answer = host.answer("POST", &format!("app://localhost/__app/{call}"), body);
    (answer.status, String::from_utf8(answer.body).unwrap())
}

fn get(host: &Host, path: &str) -> Answer {
    host.answer("GET", &format!("app://localhost{path}"), b"")
}

#[test]
fn a_click_in_the_window_runs_the_app_and_answers_its_patches() {
    let host = Host::new::<Counter>(&Config::new("Counter"), || 6);
    let (status, tree) = post(&host, "start", b"");
    assert_eq!((status, tree.as_str()), (200, r#"["form",{"data-on-click":"add","data-on-submit":"save"},["6"]]"#));
    assert_eq!(post(&host, "event", &CLICK), (200, r#"[false,false,[["text",[0],"7"]]]"#.to_owned()));
    assert_eq!(post(&host, "log", b""), (200, r#"[["info","counter","now 7"]]"#.to_owned()));
    assert_eq!(post(&host, "log", b""), (200, String::new()), "each record leaves once");
}

#[test]
fn a_handlers_cancel_is_in_the_answer() {
    let host = Host::new::<Counter>(&Config::new("Counter"), || 0);
    post(&host, "start", b"");
    assert_eq!(post(&host, "event", &SUBMIT), (200, "[false,true,[]]".to_owned()));
}

#[test]
fn a_reload_starts_the_app_again_from_its_first_state() {
    let host = Host::new::<Counter>(&Config::new("Counter"), || 0);
    post(&host, "start", b"");
    post(&host, "event", &CLICK);
    assert!(post(&host, "start", b"").1.ends_with(r#"["0"]]"#));
}

#[test]
fn an_event_that_no_app_can_take_is_refused() {
    let host = Host::new::<Counter>(&Config::new("Counter"), || 0);
    assert_eq!(post(&host, "event", &CLICK).0, 400, "not started");
    post(&host, "start", b"");
    assert_eq!(post(&host, "event", b"?").0, 400, "malformed");
    assert_eq!(post(&host, "event", &CLICK).0, 200);
    assert_eq!(post(&host, "stop", b""), (200, String::new()));
    assert_eq!(post(&host, "event", &CLICK).0, 400, "stopped");
}

/// An app whose state tells when it is dropped.
struct Held;

impl App for Held {
    type State = std::rc::Rc<()>;
    type Msg = ();
    fn update(_: &mut Self::State, _: (), _: &mut Outbox<()>) {}
    fn view(_: &Self::State) -> Element {
        Element::text("held")
    }
    fn message(_: &str) -> Option<()> {
        None
    }
}

#[test]
fn closing_the_window_drops_what_the_app_owns() {
    let owned = std::rc::Rc::new(());
    let state = owned.clone();
    let host = Host::new::<Held>(&Config::new("Held"), move || state.clone());
    post(&host, "start", b"");
    assert_eq!(std::rc::Rc::strong_count(&owned), 3);
    drop(host);
    assert_eq!(std::rc::Rc::strong_count(&owned), 1);
}

/// Opening a second window from a handler is refused, and the refused window is dropped while the first
/// one's app is running.
#[test]
fn a_window_that_never_opened_leaves_the_running_app_alone() {
    let host = Host::new::<Counter>(&Config::new("Counter"), || 6);
    post(&host, "start", b"");
    drop(Host::new::<Counter>(&Config::new("Second"), || 0));
    assert_eq!(post(&host, "event", &CLICK).0, 200);
}

#[test]
fn an_asset_with_a_space_or_an_accent_is_found_by_its_escaped_path() {
    let config = Config::new("Assets").asset("/my file.txt", "text/plain", b"space").asset("/café.txt", "text/plain", b"accent");
    let host = Host::new::<Counter>(&config, || 0);
    assert_eq!(get(&host, "/my%20file.txt").body, b"space");
    assert_eq!(get(&host, "/caf%C3%A9.txt").body, b"accent");
    for missing in ["/my+file.txt", "/my%2520file.txt", "/my%2", "/my%zzfile.txt", "/caf%E9.txt"] {
        assert_eq!(get(&host, missing).status, 404, "{missing}");
    }
}

#[test]
fn the_page_escapes_its_title_and_loads_the_renderer() {
    let config = Config::new("<b> & co").head("<link rel=\"stylesheet\" href=\"/style.css\">");
    let host = Host::new::<Counter>(&config, || 0);
    let page = get(&host, "/?q#top");
    let html = String::from_utf8(page.body).unwrap();
    assert_eq!((page.status, page.content_type.as_str()), (200, "text/html; charset=utf-8"));
    assert!(html.contains("<title>&lt;b&gt; &amp; co</title><link rel=\"stylesheet\" href=\"/style.css\"></head>"), "{html}");
    assert!(html.contains("src=\"/__app/desktop.js\""), "{html}");
    for script in ["/__app/desktop.js", "/__app/ui.js"] {
        let script = get(&host, script);
        assert_eq!((script.status, script.content_type.as_str()), (200, "text/javascript; charset=utf-8"));
        assert!(String::from_utf8(script.body).unwrap().contains("mount("));
    }
}

#[test]
fn an_asset_is_served_at_its_exact_path_and_the_last_one_wins() {
    let config = Config::new("Assets").asset("/a.png", "image/png", b"old").asset("/a.png", "image/png", b"new");
    let host = Host::new::<Counter>(&config, || 0);
    let found = Answer { status: 200, content_type: "image/png".to_owned(), body: b"new".to_vec() };
    assert_eq!(get(&host, "/a.png?v=2"), found);
    for missing in ["/a.pn", "/a.png/", "/b/../a.png", "/A.png", "/__app/a.png", "/__app/event"] {
        assert_eq!(get(&host, missing).status, 404, "{missing}");
    }
    assert_eq!(host.answer("GET", "app://elsewhere/a.png", b"").status, 404);
    assert_eq!(host.answer("POST", "app://localhost/a.png", b"").status, 404);
}

#[test]
fn only_the_programs_own_pages_open_in_the_window() {
    assert_eq!(follow("app://localhost/", false), Follow::Here);
    assert_eq!(follow("app://localhost/about#x", true), Follow::Here);
    for site in ["https://example.com/", "HTTP://example.com/", "mailto:a@example.com"] {
        assert_eq!(follow(site, true), Follow::Outside, "{site}");
        assert_eq!(follow(site, false), Follow::Refuse, "nobody clicked {site}");
    }
    for other in ["file:///etc/passwd", "javascript:alert(1)", "data:text/html,x", "about:srcdoc", "tel:1", "",
                  "app://localhost.example.com/", "app://other/", "https"] {
        assert_eq!(follow(other, true), Follow::Refuse, "{other}");
    }
}

#[test]
fn a_window_is_never_smaller_than_a_point() {
    let config = Config::new("Small").size(f64::NAN, -5.0).min_size(f64::NAN, 300.0);
    assert_eq!((config.size, config.min_size), ((1.0, 1.0), (0.0, 300.0)));
}

/// Tests run off the main thread, so this opens nothing on any system.
#[test]
fn a_window_that_cannot_open_is_an_error() {
    let opened = std::thread::spawn(|| run::<Counter>(&Config::new("Counter"), || 0)).join().unwrap();
    let expected = if cfg!(target_os = "macos") { Error::NotMainThread } else { Error::Unsupported };
    assert_eq!(opened, Err(expected));
    quit();
}

/// A plugin that needs both permissions and says when it runs.
struct Record<'a>(&'a std::cell::Cell<u32>);

impl native::Plugin for Record<'_> {
    type Answer = &'static str;
    const NEEDS: &'static [native::Permission] = &[native::Permission::Camera, native::Permission::Microphone];

    fn run(self) -> &'static str {
        self.0.set(self.0.get() + 1);
        "recorded"
    }
}

#[test]
fn a_plugin_runs_only_when_all_it_needs_is_allowed() {
    use native::{Access, Denied, Permission};
    let ran = std::cell::Cell::new(0);
    for access in [Access::Undeclared, Access::NotAsked, Access::Refused, Access::Blocked, Access::Unsupported] {
        for missing in [Permission::Camera, Permission::Microphone] {
            let state = |asked| if asked == missing { access } else { Access::Allowed };
            assert_eq!(native::call_with(Record(&ran), state), Err(Denied { permission: missing, access }));
        }
    }
    assert_eq!(ran.get(), 0, "it ran without a permission");
    assert_eq!(native::call_with(Record(&ran), |_| Access::Allowed), Ok("recorded"));
    assert_eq!(ran.get(), 1);
}

#[test]
fn a_permission_without_a_reason_in_the_metadata_is_undeclared_whatever_the_system_says() {
    use native::{Access, access_of};
    for status in 0..5 {
        assert_eq!(access_of(false, Some(status)), Access::Undeclared);
    }
    let read = [0, 1, 2, 3, 4].map(|status| access_of(true, Some(status)));
    assert_eq!(read, [Access::NotAsked, Access::Blocked, Access::Refused, Access::Allowed, Access::Blocked]);
    assert_eq!(access_of(true, None), Access::Unsupported);
}

/// This test program is not in an app, so nothing is declared; asking must not stop it, and shows nothing.
#[test]
fn outside_an_app_nothing_is_asked_and_a_plugin_says_why() {
    use native::{Access, Badge, Permission, access, ask, call};
    let expected = if cfg!(target_os = "macos") { Access::Undeclared } else { Access::Unsupported };
    for permission in [Permission::Camera, Permission::Microphone] {
        ask(permission);
        assert_eq!(access(permission), expected);
    }
    let denied = call(Record(&std::cell::Cell::new(0))).unwrap_err();
    assert_eq!((denied.permission, denied.access), (Permission::Camera, expected));
    let said = denied.to_string();
    assert!(said.starts_with("camera: ") && (said.contains("app.json") || !cfg!(target_os = "macos")), "{said}");
    assert_eq!(call(Badge("3".into())), Ok(None), "no window is open");
}

/// `test.py` sends the same script through a real page.
#[test]
fn the_paths_reach_the_app_as_they_were_chosen() {
    let chosen = ["/tmp/a \"b\" \\ é\u{2028}.png", "/tmp/日本.jpg"];
    for paths in [&chosen[..], &chosen[..1], &[]] {
        let script = dialog::script("opened", paths.iter().map(|&path| path.to_owned()).collect());
        let detail = script.strip_prefix("globalThis.__app?.(\"opened\", ").unwrap().strip_suffix(')').unwrap();
        let read = dialog::paths(&Event::Custom { name: "opened", detail }).unwrap();
        assert_eq!(read, paths.iter().map(std::path::PathBuf::from).collect::<Vec<_>>());
    }
}

#[test]
fn an_event_that_answers_no_panel_has_no_paths() {
    for detail in ["null", "{}", "\"/tmp/a\"", "[1]", "[\"/tmp/a\", null]", "[", ""] {
        assert_eq!(dialog::paths(&Event::Custom { name: "opened", detail }), None, "{detail}");
    }
    assert_eq!(dialog::paths(&Event::Input { value: "[]" }), None);
}

#[test]
fn a_panel_needs_a_window_and_an_event_of_the_apps_own() {
    use dialog::{NotShown, OpenFile, SaveFile, answer_with};
    let asked = std::rc::Rc::new(std::cell::RefCell::new(Vec::new()));
    let heard = asked.clone();
    for _ in 0..2 {
        assert_eq!(native::call(OpenFile::new("opened")), Ok(Err(NotShown::NoWindow)));
        assert_eq!(native::call(SaveFile::new("saved", "a.txt")), Ok(Err(NotShown::NoWindow)));
        for name in ["", "click", "input", "Opened", "a b", "a\"b"] {
            assert_eq!(native::call(OpenFile::new(name)), Ok(Err(NotShown::BadEvent)), "{name}");
            assert_eq!(native::call(SaveFile::new(name, "a.txt")), Ok(Err(NotShown::BadEvent)), "{name}");
        }
        // The second time round with a stand-in for the user, which only hears of what can be answered.
        let heard = heard.clone();
        answer_with(move |event| {
            heard.borrow_mut().push(event.to_owned());
            Vec::new()
        });
    }
    assert_eq!(*asked.borrow(), ["opened", "saved"]);
}

#[test]
fn a_dot_before_an_extension_is_left_out_and_an_empty_one_is_no_extension() {
    let expected = dialog::OpenFile::new("opened").extensions(&["png", "tar.gz"]);
    assert_eq!(dialog::OpenFile::new("opened").extensions(&[".png", "", ".", "tar.gz"]), expected);
    assert_ne!(expected, dialog::OpenFile::new("opened"));
}
