//! Pages served with their status: found, not found and failed.

use super::{pages, HTML};
use client::request::Request;
use client::Options;
use http::response::Response;
use http::router::Router;
use server::{Call, Handler};
use std::net::TcpListener;
use std::time::Duration;
use ui::element::{Element, Node};
use ui::head;
use ui_state::router::{PageError, Route};

#[derive(Debug, PartialEq, Eq)]
enum Page {
    Home,
    Post(u32),
    Admin,
    Odd,
    Old,
    Spin,
}

fn main(heading: &str, text: &str) -> Element {
    let h1 = Node::new("h1").unwrap().child(Element::text(heading)).unwrap();
    let p = Node::new("p").unwrap().child(Element::text(text)).unwrap();
    Element::node(Node::new("main").unwrap().child(Element::node(h1)).unwrap().child(Element::node(p)).unwrap())
}

impl Route for Page {
    fn from_segments(segments: &[&str]) -> Option<Self> {
        match segments {
            [] => Some(Page::Home),
            ["post", id] => id.parse().ok().map(Page::Post),
            ["admin"] => Some(Page::Admin),
            ["odd"] => Some(Page::Odd),
            ["old"] => Some(Page::Old),
            ["spin"] => Some(Page::Spin),
            _ => None,
        }
    }
    fn segments(&self) -> Vec<String> {
        match self {
            Page::Home => vec![],
            Page::Post(id) => vec!["post".into(), id.to_string()],
            Page::Admin => vec!["admin".into()],
            Page::Odd => vec!["odd".into()],
            Page::Old => vec!["old".into()],
            Page::Spin => vec!["spin".into()],
        }
    }
    fn view(&self) -> Element {
        // The layout sets the site's title and description; a post sets
        // its own, drawn inside the layout, so they come later and win.
        let mut body = vec![head::title("Site"), head::meta("description", "A site"), head::stylesheet("/site.css")];
        if let Page::Post(id) = self {
            body.push(head::title(&format!("Post {id}")));
            body.push(head::meta("description", &format!("All about post {id}")));
        }
        body.push(main("Page", &format!("{self:?}")));
        Element::node(Node::new("div").unwrap().with_children(body).unwrap())
    }
    fn not_found(path: &str) -> Element {
        main("Not found", path)
    }
    fn render(&self) -> Result<Element, PageError> {
        match self {
            Page::Post(0) => Err(PageError::new(410, "this post was deleted")),
            Page::Admin => Err(PageError::new(403, "sign in first")),
            // A mistaken success status is still an error page.
            Page::Odd => Err(PageError::new(200, "odd")),
            _ => Ok(self.view()),
        }
    }
    fn redirect(&self) -> Option<Self> {
        match self {
            Page::Old => Some(Page::Post(5)),
            Page::Spin => Some(Page::Spin),
            _ => None,
        }
    }
    fn error_view(&self, error: &PageError) -> Element {
        match self {
            Page::Post(_) => main("Post gone", error.message()),
            _ => main(&error.status().to_string(), error.message()),
        }
    }
}

fn serving(run: impl FnOnce(&str)) {
    let listener = TcpListener::bind("127.0.0.1:0").unwrap();
    let address = listener.local_addr().unwrap();
    let server = server::Server::new(listener).unwrap();
    let stopper = server.stopper();
    let api: Handler = Box::new(|_: &Call| Response::text(200, "api"));
    let router = Router::new().route("GET", "/api/status", api).fallback(pages::<Page>());
    let serving = std::thread::spawn(move || server.serve(router));
    run(&format!("http://{address}"));
    stopper.stop(Duration::from_secs(5));
    serving.join().unwrap().unwrap();
}

const HEAD: &str = "<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\">";

/// The whole document for a page with no head entries of its own.
fn plain(body: &str) -> String {
    format!("{HEAD}</head><body>{body}</body></html>")
}

/// The head of a served document, from its start to `</head>`.
fn head_of(document: &str) -> &str {
    &document[..document.find("</head>").unwrap()]
}

fn get(base: &str, method: &str, path: &str) -> (u16, String) {
    let request = Request::new(method, &format!("{base}{path}")).unwrap();
    let response = client::send(&request, &Options::default()).unwrap();
    if response.status != 405 {
        assert_eq!(response.header("content-type"), Some(HTML), "{path}");
    }
    (response.status, String::from_utf8(response.body).unwrap())
}

#[test]
fn an_unknown_path_is_404_with_the_not_found_page() {
    serving(|base| {
        assert_eq!(
            get(base, "GET", "/no/such/page?x=1"),
            (404, plain("<main><h1>Not found</h1><p>/no/such/page</p></main>"))
        );
        // A known route with a parameter it cannot read is not found too.
        assert_eq!(get(base, "GET", "/post/abc").0, 404);
        assert_eq!(get(base, "GET", "/").0, 200);
        let (status, post) = get(base, "GET", "/post/7");
        assert_eq!(status, 200);
        assert!(post.ends_with("<body><div><main><h1>Page</h1><p>Post(7)</p></main></div></body></html>"), "{post}");
    });
}

#[test]
fn a_failed_page_answers_its_routes_error_page_with_its_status() {
    serving(|base| {
        assert_eq!(get(base, "GET", "/post/0"), (410, plain("<main><h1>Post gone</h1><p>this post was deleted</p></main>")));
        assert_eq!(get(base, "GET", "/admin"), (403, plain("<main><h1>403</h1><p>sign in first</p></main>")));
        assert_eq!(get(base, "GET", "/odd").0, 500);
    });
}

#[test]
fn the_programs_own_routes_come_first_and_pages_are_only_read() {
    serving(|base| {
        let request = Request::new("GET", &format!("{base}/api/status")).unwrap();
        let response = client::send(&request, &Options::default()).unwrap();
        assert_eq!((response.status, response.body), (200, b"api".to_vec()));
        let (status, _) = get(base, "POST", "/");
        assert_eq!(status, 405);
        assert_eq!(get(base, "HEAD", "/"), (200, String::new()));
    });
}

#[test]
fn each_page_sets_its_own_title_and_description_in_the_served_head() {
    serving(|base| {
        let (_, home) = get(base, "GET", "/");
        assert_eq!(
            head_of(&home),
            format!("{HEAD}<title>Site</title><meta name=\"description\" content=\"A site\"><link rel=\"stylesheet\" href=\"/site.css\">")
        );
        let (_, post) = get(base, "GET", "/post/7");
        assert_eq!(
            head_of(&post),
            format!("{HEAD}<title>Post 7</title><meta name=\"description\" content=\"All about post 7\"><link rel=\"stylesheet\" href=\"/site.css\">")
        );
        // The entries are in the head only: the body keeps the page alone.
        let body = &post[post.find("</head>").unwrap()..];
        assert!(!body.contains("<title>") && !body.contains("<head>") && !body.contains("<meta"), "{post}");
    });
}

#[test]
fn a_route_that_moved_is_answered_with_a_redirect_to_its_new_home() {
    serving(|base| {
        let response = client::send(&Request::new("GET", &format!("{base}/old")).unwrap(), &Options::default()).unwrap();
        assert_eq!((response.status, response.header("location")), (302, Some("/post/5")));
        let response = client::send(&Request::new("GET", &format!("{base}/spin")).unwrap(), &Options::default()).unwrap();
        assert_eq!(response.status, 500);
    });
}
