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

#[test]
fn a_picture_that_cannot_be_taken_is_an_error() {
    let taken = std::thread::spawn(|| picture::<Counter>(&Config::new("Counter"), || 0)).join().unwrap();
    let expected = if cfg!(target_os = "macos") { Error::NotMainThread } else { Error::Unsupported };
    assert_eq!(taken, Err(expected));
}

/// `picture.js` builds these two paths from the names it holds.
#[test]
fn the_page_can_say_that_it_is_ready_for_a_picture() {
    let host = Host::new::<Counter>(&Config::new("Counter"), || 0);
    let script = get(&host, "/__app/picture.js");
    assert_eq!((script.status, script.content_type.as_str()), (200, "text/javascript; charset=utf-8"));
    let script = String::from_utf8(script.body).unwrap();
    for url in [host::READY, host::FAILED] {
        let name = url.strip_prefix("app://localhost/__app/").unwrap();
        assert!(script.contains(&format!("tell(\"{name}\")")), "{name}");
    }
}

#[test]
fn a_pixel_is_found_by_its_column_and_row() {
    let picture = Picture { width: 2, height: 2, rgba: (0..16).collect() };
    assert_eq!(picture.pixel(1, 0), Some([4, 5, 6, 7]));
    assert_eq!(picture.pixel(0, 1), Some([8, 9, 10, 11]));
    for (x, y) in [(2, 0), (0, 2), (usize::MAX, 0), (1, usize::MAX)] {
        assert_eq!(picture.pixel(x, y), None, "{x},{y}");
    }
}

/// Read here with the PNG specification's own layout; `test.py` reads real pictures with other programs.
#[test]
fn a_png_holds_every_row_with_its_check_sums() {
    let picture = Picture { width: 1, height: 2, rgba: vec![1, 2, 3, 255, 4, 5, 6, 255] };
    let png = picture.png();
    let mut rest = png.strip_prefix(b"\x89PNG\r\n\x1a\n").unwrap();
    let mut chunks = Vec::new();
    while let Some((length, more)) = rest.split_first_chunk::<4>() {
        let (body, more) = more.split_at(4 + u32::from_be_bytes(*length) as usize);
        let (check, more) = more.split_first_chunk::<4>().unwrap();
        assert_eq!(u32::from_be_bytes(*check), compress::crc32(body));
        chunks.push((&body[..4], &body[4..]));
        rest = more;
    }
    let kinds: Vec<_> = chunks.iter().map(|(kind, _)| *kind).collect();
    assert_eq!(kinds, [b"IHDR", b"sRGB", b"IDAT", b"IEND"]);
    assert_eq!(chunks[0].1, [0, 0, 0, 1, 0, 0, 0, 2, 8, 6, 0, 0, 0]);
    let data = chunks[2].1;
    let (stream, sum) = data[2..].split_last_chunk::<4>().unwrap();
    assert_eq!(compress::inflate(stream, 100).unwrap(), [0, 1, 2, 3, 255, 0, 4, 5, 6, 255]);
    // The two sums of RFC 1950: one more than the sum of the bytes, and the sum of those sums.
    assert_eq!(u32::from_be_bytes(*sum), 1884 << 16 | 532);
    assert_eq!(u16::from_be_bytes([data[0], data[1]]) % 31, 0);
}

#[test]
fn an_offscreen_app_that_cannot_open_is_an_error() {
    let opened = std::thread::spawn(|| offscreen::Offscreen::open::<Counter>(&Config::new("Counter"), || 0).err());
    let expected = if cfg!(target_os = "macos") { Error::NotMainThread } else { Error::Unsupported };
    assert_eq!(opened.join().unwrap(), Some(expected));
}

#[test]
fn text_is_typed_as_one_key_for_each_character() {
    let typed = |text| offscreen::keys(text).map(|(character, _)| character).collect::<String>();
    assert_eq!(typed("a \u{e9}\u{1f600}"), "a \u{e9}\u{1f600}");
    // A new line is Enter however it is written, and what is no key is left out.
    assert_eq!(typed("a\nb\r\nc\rd\n\ne\t"), "a\rb\rc\rd\r\re\t");
    assert_eq!(typed("\0a\u{1b}\u{7f}\u{f702}\u{9f}b"), "ab");
    let enter = offscreen::Key::Enter.event();
    assert_eq!(offscreen::keys("\n").collect::<Vec<_>>(), [enter]);
}

#[test]
fn input_reaches_the_page_in_the_order_it_was_given() {
    use offscreen::{Input, Line};
    let go = |line: &mut Line| std::iter::from_fn(|| line.next()).collect::<Vec<_>>();
    let (press, release, key) = (Input::Press(1.0, 1.0), Input::Release(1.0, 1.0), Input::Key('a', 0));
    let mut line = Line::default();
    for input in [press, release, key, key, press] {
        line.push(input);
    }
    assert_eq!(go(&mut line), [press, release]);
    line.drawn();
    assert_eq!(go(&mut line), [], "the release may still be on its way");
    line.drawn();
    assert_eq!(go(&mut line), [key, key]);
    for _ in 0..3 {
        line.drawn();
        assert_eq!(go(&mut line), [], "each key goes down and up");
    }
    line.drawn();
    assert_eq!(go(&mut line), [press]);
}

/// A game passes on every move, many for each picture; a key must not wait for them all.
#[test]
fn moves_in_a_row_hold_up_a_key_for_two_pictures() {
    use offscreen::{Input, Line};
    let mut line = Line::default();
    for x in 0..100 {
        line.push(Input::Move(f64::from(x), 0.0));
        assert!(line.next().is_some());
    }
    line.push(Input::Key('a', 0));
    line.push(Input::Move(0.0, 0.0));
    for _ in 0..2 {
        assert_eq!(line.next(), None);
        line.drawn();
    }
    assert_eq!(line.next(), Some(Input::Key('a', 0)));
}
