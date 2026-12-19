//! The properties the module docs claim, checked here until they are
//! contracts.

use crate::request::{parse, Parsed, Refused, Request, MAX_HEAD, MAX_HEADERS};
use crate::response::{BadHeader, Response};
use crate::router::{percent_decode, Found, Router};

fn done(input: &str) -> (Request, usize) {
    match parse(input.as_bytes()) {
        Ok(Parsed::Done(request, used)) => (request, used),
        other => panic!("{input:?} gave {other:?}"),
    }
}

#[test]
fn a_complete_head_parses_and_reports_its_length() {
    let input = "GET /users/7?x=1 HTTP/1.1\r\nHost: a\r\nContent-Length:  3 \r\n\r\nabc";
    let (request, used) = done(input);
    assert_eq!(request.method, "GET");
    assert_eq!(request.path, "/users/7");
    assert_eq!(request.query.as_deref(), Some("x=1"));
    assert_eq!(request.version, (1, 1));
    assert_eq!(request.header("content-length"), Some("3"));
    assert_eq!(request.body_length(), Ok(3));
    assert_eq!(&input[used..], "abc");
}

#[test]
fn every_prefix_of_a_head_is_incomplete_never_refused() {
    let input = "POST /a HTTP/1.0\r\nX: y\r\n\r\n";
    for cut in 0..input.len() {
        assert_eq!(parse(&input.as_bytes()[..cut]), Ok(Parsed::Incomplete), "cut at {cut}");
    }
    assert_eq!(done(input).0.version, (1, 0));
}

#[test]
fn malformed_heads_are_refused() {
    let bad = [
        "GET /a\r\n\r\n",                    // no version
        "GET  /a HTTP/1.1\r\n\r\n",          // two spaces
        "GET a HTTP/1.1\r\n\r\n",            // target not a path
        "G(T /a HTTP/1.1\r\n\r\n",           // method not a token
        "GET /a HTTP/1.1\r\nNoColon\r\n\r\n",
        "GET /a HTTP/1.1\r\nBad Name: x\r\n\r\n",
        "GET /a HTTP/1.1\r\nX: a\r\n folded\r\n\r\n",
        "GET /a HTTP/1.1\r\nX: a\u{1}b\r\n\r\n",
        "GET /a HTTP/1.1\r\nContent-Length: -1\r\n\r\n",
        "GET /a HTTP/1.1\r\nContent-Length: 1\r\nContent-Length: 2\r\n\r\n",
        "GET /a FTP/1.1\r\n\r\n",
    ];
    for input in bad {
        assert_eq!(parse(input.as_bytes()), Err(Refused::Malformed), "{input:?}");
    }
    assert_eq!(parse(b"GET /a HTTP/2.0\r\n\r\n"), Err(Refused::Version));
    let chunked = "POST /a HTTP/1.1\r\nTransfer-Encoding: chunked\r\n\r\n";
    assert_eq!(parse(chunked.as_bytes()), Err(Refused::Unsupported));
    // The same length twice is not ambiguous.
    let twice = "POST /a HTTP/1.1\r\nContent-Length: 2\r\ncontent-length: 2\r\n\r\n";
    assert_eq!(done(twice).0.body_length(), Ok(2));
}

#[test]
fn heads_past_the_limits_are_refused_not_cut() {
    let long = format!("GET /a HTTP/1.1\r\nX: {}\r\n\r\n", "y".repeat(MAX_HEAD));
    assert_eq!(parse(long.as_bytes()), Err(Refused::TooLarge));
    let unfinished = "y".repeat(MAX_HEAD);
    assert_eq!(parse(unfinished.as_bytes()), Err(Refused::TooLarge));
    let at_limit = |n: usize| format!("GET /a HTTP/1.1\r\n{}\r\n", "X: y\r\n".repeat(n));
    assert!(matches!(parse(at_limit(MAX_HEADERS).as_bytes()), Ok(Parsed::Done(..))));
    assert_eq!(parse(at_limit(MAX_HEADERS + 1).as_bytes()), Err(Refused::TooLarge));
}

#[test]
fn responses_carry_the_real_length_and_refuse_split_headers() {
    let response = Response::text(200, "hé").header("X-A", "1").unwrap();
    let text = String::from_utf8(response.to_bytes()).unwrap();
    assert_eq!(
        text,
        "HTTP/1.1 200 OK\r\nContent-Type: text/plain; charset=utf-8\r\nX-A: 1\r\nContent-Length: 3\r\n\r\nhé"
    );
    for (name, value) in [("X", "a\r\nSet-Cookie: s=1"), ("X", "a\nb"), ("X\r\nY", "1"), ("", "1"), ("content-length", "9")] {
        assert_eq!(Response::new(200).header(name, value), Err(BadHeader(name.to_string())), "{name:?}");
    }
}

#[test]
fn routes_match_whole_segments_first_route_wins() {
    let router = Router::new()
        .route("GET", "/users/:id", 1)
        .route("GET", "/users/me", 2)
        .route("POST", "/users", 3)
        .route("GET", "/", 4);
    assert_eq!(router.find("GET", "/users/me"), Found::Route(&1, vec![("id".into(), "me".into())]));
    assert_eq!(router.find("GET", "/users/a%20b/"), Found::Route(&1, vec![("id".into(), "a b".into())]));
    assert_eq!(router.find("GET", "/"), Found::Route(&4, vec![]));
    assert_eq!(router.find("GET", "/users/7/posts"), Found::NotFound);
    assert_eq!(router.find("GET", "/usersx/7"), Found::NotFound);
    assert_eq!(router.find("GET", "/users/%zz"), Found::NotFound);
}

#[test]
fn a_path_with_other_methods_lists_them() {
    let router = Router::new()
        .route("GET", "/a/:x", 1)
        .route("PUT", "/a/:x", 2)
        .route("GET", "/a/b", 3)
        .route("DELETE", "/a/:x", 4);
    assert_eq!(router.find("POST", "/a/b"), Found::NotAllowed(vec!["GET".into(), "PUT".into(), "DELETE".into()]));
    assert_eq!(router.find("POST", "/nope"), Found::<i32>::NotFound);
}

#[test]
fn percent_decoding_refuses_broken_escapes() {
    assert_eq!(percent_decode("a%2Fb%c3%A9").as_deref(), Some("a/bé"));
    for bad in ["%", "%4", "%g1", "%ff", "a%+1"] {
        assert_eq!(percent_decode(bad), None, "{bad:?}");
    }
}

#[test]
fn connection_close_is_read_in_any_case_field_and_list_item_and_http_1_0_closes() {
    let closes = |head: &str| done(head).0.wants_close();
    assert!(closes("GET / HTTP/1.1\r\nConnection: close\r\n\r\n"));
    assert!(closes("GET / HTTP/1.1\r\nCONNECTION: Keep-Alive,\t CLOSE \r\n\r\n"));
    assert!(closes("GET / HTTP/1.1\r\nConnection: upgrade\r\nconnection: close\r\n\r\n"));
    assert!(closes("GET / HTTP/1.0\r\n\r\n"));
    assert!(closes("GET / HTTP/1.0\r\nConnection: keep-alive\r\n\r\n"));
    assert!(!closes("GET / HTTP/1.1\r\n\r\n"));
    assert!(!closes("GET / HTTP/1.1\r\nConnection: keep-alive\r\nX-Connection: close\r\nClose: 1\r\n\r\n"));
    assert!(!closes("GET / HTTP/1.1\r\nConnection: closed, x-close\r\n\r\n"));
}

#[test]
fn bodyless_answers_have_no_body_and_204_and_304_no_length() {
    let text = |response: Response, head: bool| {
        String::from_utf8(if head { response.to_head_bytes() } else { response.to_bytes() }).unwrap()
    };
    let ct = "Content-Type: text/plain; charset=utf-8\r\n";
    assert_eq!(text(Response::text(200, "hi"), true), format!("HTTP/1.1 200 OK\r\n{ct}Content-Length: 2\r\n\r\n"));
    assert_eq!(text(Response::text(204, "x"), false), format!("HTTP/1.1 204 No Content\r\n{ct}\r\n"));
    assert_eq!(text(Response::text(304, "x"), false), format!("HTTP/1.1 304 Not Modified\r\n{ct}\r\n"));
    assert_eq!(text(Response::text(200, "hi"), false), format!("HTTP/1.1 200 OK\r\n{ct}Content-Length: 2\r\n\r\nhi"));
}

/// Text with `\r \n \t \0 \xNN` written out, as `heads.txt` has it.
fn unescape(text: &str) -> Vec<u8> {
    let mut out = Vec::new();
    let mut chars = text.chars();
    while let Some(c) = chars.next() {
        assert!(c.is_ascii(), "{text:?}");
        if c != '\\' {
            out.push(c as u8);
            continue;
        }
        out.push(match chars.next() {
            Some('r') => b'\r',
            Some('n') => b'\n',
            Some('t') => b'\t',
            Some('0') => 0,
            Some('x') => u8::from_str_radix(&chars.by_ref().take(2).collect::<String>(), 16).unwrap(),
            _ => panic!("bad escape in {text:?}"),
        });
    }
    out
}

/// `heads.txt` is also checked by the grammar in `rattle/examples/http`, which
/// proves its first column. Here: the parser takes no head that the grammar
/// refuses (a `gap` row is a known exception), and where both take one they
/// read the same method, target, version and fields.
#[test]
fn the_parser_takes_nothing_the_grammar_refuses() {
    let mut rows = 0;
    for row in include_str!("../heads.txt").lines().filter(|l| !l.is_empty() && !l.starts_with('#')) {
        rows += 1;
        let cols: Vec<&str> = row.split('\t').collect();
        let input = unescape(cols[2]);
        let got = parse(&input);
        let takes = match (cols[0], cols[1]) {
            ("ok", "ok") | ("no", "gap") => true,
            ("ok", "no") | ("no", "no") => false,
            other => panic!("{row:?}: {other:?} is not allowed"),
        };
        assert_eq!(matches!(got, Ok(Parsed::Done(..))), takes, "{row:?} gave {got:?}");
        if let (Ok(Parsed::Done(request, used)), "ok") = (&got, cols[0]) {
            let target = request.path.clone() + &request.query.as_ref().map_or(String::new(), |q| format!("?{q}"));
            let mut read = vec![request.method.clone(), target, format!("{}.{}", request.version.0, request.version.1)];
            read.extend(request.headers.iter().map(|(name, value)| format!("{name}={value}")));
            let written: Vec<String> = cols[3..].iter().map(|c| String::from_utf8(unescape(c)).unwrap()).collect();
            assert_eq!((read, *used), (written, input.len()), "{row:?}");
        }
    }
    assert!(rows > 50, "heads.txt was not read");
}
