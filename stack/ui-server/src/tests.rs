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
use ui_state::router::{PageError, Route};

#[derive(Debug, PartialEq, Eq)]
enum Page {
    Home,
    Post(u32),
    Admin,
    Odd,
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
            _ => None,
        }
    }
    fn segments(&self) -> Vec<String> {
        match self {
            Page::Home => vec![],
            Page::Post(id) => vec!["post".into(), id.to_string()],
            Page::Admin => vec!["admin".into()],
            Page::Odd => vec!["odd".into()],
        }
    }
    fn view(&self) -> Element {
        main("Page", &format!("{self:?}"))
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
            (404, "<!DOCTYPE html><main><h1>Not found</h1><p>/no/such/page</p></main>".to_string())
        );
        // A known route with a parameter it cannot read is not found too.
        assert_eq!(get(base, "GET", "/post/abc").0, 404);
        assert_eq!(get(base, "GET", "/").0, 200);
        assert_eq!(get(base, "GET", "/post/7"), (200, "<!DOCTYPE html><main><h1>Page</h1><p>Post(7)</p></main>".to_string()));
    });
}

#[test]
fn a_failed_page_answers_its_routes_error_page_with_its_status() {
    serving(|base| {
        assert_eq!(get(base, "GET", "/post/0"), (410, "<!DOCTYPE html><main><h1>Post gone</h1><p>this post was deleted</p></main>".to_string()));
        assert_eq!(get(base, "GET", "/admin"), (403, "<!DOCTYPE html><main><h1>403</h1><p>sign in first</p></main>".to_string()));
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
