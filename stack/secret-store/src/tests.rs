//! The properties the module docs claim.
//!
//! The answers are the example of the AWS API reference for `GetSecretValue`
//! and variations on it, given by a scripted server on this machine. The
//! signature was computed by a second implementation, in Python, from the text
//! of the request. Nothing here reaches AWS.

use crate::aws::{Config, Store};
use crate::{base64, Error, Secret, Version};
use client::Roots;
use object_store::sigv4::{Credentials, Date};
use std::io::{Read, Write};
use std::net::TcpListener;
use std::thread::JoinHandle;

const KEY: &str = "wJalrXUtnFEMI/K7MDENG+bPxRfiCYEXAMPLEKEY";
const TOKEN: &str = "EXAMPLE-SESSION-TOKEN";const NAME: &str = "MyTestDatabaseSecret";
const ARN: &str = "arn:aws:secretsmanager:us-west-2:123456789012:secret:MyTestDatabaseSecret-a1b2c3"; // not-a-secret: the name of the example in the AWS API reference
const ID: &str = "EXAMPLE1-90ab-cdef-fedc-ba987SECRET1";
const PASSWORD: &str = "EXAMPLE-PASSWORD";

fn config() -> Config {
    Config { region: "us-west-2".to_string(), credentials: Credentials::new("AKIDEXAMPLE", KEY), session_token: Some(TOKEN.to_string()) }
}

/// The documented answer, with this in place of its value.
fn answer(value: &str) -> String {
    format!(r#"{{"ARN":"{ARN}","CreatedDate":1.523477145713E9,"Name":"{NAME}",{value}"VersionId":"{ID}","VersionStages":["AWSCURRENT","blue"]}}"#)
}

fn text_answer() -> String {
    answer(r#""SecretString":"{\n  \"username\":\"david\",\n  \"password\":\"EXAMPLE-PASSWORD\"\n}\n","#)
}

/// A store on this machine that gives one answer, and the request it was sent.
fn store(status: &str, body: &str) -> (Store, JoinHandle<String>) {
    let listener = TcpListener::bind("127.0.0.1:0").unwrap();
    let address = listener.local_addr().unwrap();
    let script = format!("HTTP/1.1 {status}\r\nContent-Type: application/x-amz-json-1.1\r\nContent-Length: {}\r\n\r\n{body}", body.len());
    let thread = std::thread::spawn(move || {
        let (mut stream, _) = listener.accept().unwrap();
        let mut request = Vec::new();
        let mut buffer = [0; 4096];
        // The body is the one JSON object of the request, so it ends at the first brace.
        while !request.ends_with(b"}") {
            let n = stream.read(&mut buffer).unwrap();
            assert!(n > 0, "the request was cut short");
            request.extend_from_slice(&buffer[..n]);
        }
        stream.write_all(script.as_bytes()).unwrap();
        String::from_utf8(request).unwrap()
    });
    (Store::on_this_machine(config(), address).unwrap(), thread)
}

fn ask(status: &str, body: &str, name: &str, version: Version) -> Result<Secret, Error> {
    let (store, thread) = store(status, body);
    let result = store.get(name, version);
    thread.join().unwrap();
    result
}

#[test]
fn a_secret_is_read_by_name_and_version() {
    for (name, version, body) in [
        (NAME, Version::Latest, format!(r#"{{"SecretId":"{NAME}"}}"#)),
        (NAME, Version::Id(ID), format!(r#"{{"SecretId":"{NAME}","VersionId":"{ID}"}}"#)),
        (NAME, Version::Label("blue"), format!(r#"{{"SecretId":"{NAME}","VersionStage":"blue"}}"#)),
        (ARN, Version::Latest, format!(r#"{{"SecretId":"{ARN}"}}"#)),
        // AWS also finds a secret by its ARN without the last seven characters.
        (&ARN[..ARN.len() - 7], Version::Latest, format!(r#"{{"SecretId":"{}"}}"#, &ARN[..ARN.len() - 7])),
    ] {
        let (store, thread) = store("200 OK", &text_answer());
        let secret = store.get(name, version).unwrap();
        assert_eq!(secret.text(), Some("{\n  \"username\":\"david\",\n  \"password\":\"EXAMPLE-PASSWORD\"\n}\n"));
        assert_eq!(secret.version(), ID);
        let request = thread.join().unwrap();
        assert!(request.starts_with("POST / HTTP/1.1\r\n"), "{request}");
        assert!(request.contains("\r\nx-amz-target: secretsmanager.GetSecretValue\r\n"), "{request}");
        assert!(request.contains("\r\ncontent-type: application/x-amz-json-1.1\r\n"), "{request}");
        assert!(request.contains(&format!("\r\nx-amz-security-token: {TOKEN}\r\n")), "{request}");
        assert!(request.ends_with(&format!("\r\n\r\n{body}")), "{request}");
    }
}

#[test]
fn a_binary_secret_is_its_bytes() {
    let secret = ask("200 OK", &answer(r#""SecretBinary":"AP/+gA==","#), NAME, Version::Latest).unwrap();
    assert_eq!(secret.bytes(), [0, 255, 254, 128]);
    assert_eq!(secret.text(), None);
}

#[test]
fn base64_has_one_spelling() {
    for (text, bytes) in [("", ""), ("Zg==", "f"), ("Zm8=", "fo"), ("Zm9v", "foo"), ("Zm9vYg==", "foob"), ("Zm9vYmE=", "fooba"), ("Zm9vYmFy", "foobar")] {
        assert_eq!(base64::decode(text).as_deref(), Some(bytes.as_bytes()), "{text}");
    }
    for text in ["Zg", "Zg=", "Zh==", "Zm9=", "Z===", "====", "Zm 9", "Zm9v\n", "Z-_v", "Zg==Zg=="] {
        assert_eq!(base64::decode(text), None, "{text:?}");
    }
}

#[test]
fn the_request_is_signed_for_the_store_of_the_region() {
    let date = Date { year: 2026, month: 12, day: 23, hour: 8, minute: 5, second: 9 };
    let request = Store::new(config(), Roots::new()).unwrap().request(NAME, Version::Latest, &date).unwrap();
    assert!(request.url().secure);
    assert_eq!(request.url().authority(), "secretsmanager.us-west-2.amazonaws.com");
    let head = String::from_utf8(request.head_bytes()).unwrap();
    let signed = "SignedHeaders=content-type;host;x-amz-content-sha256;x-amz-date;x-amz-security-token;x-amz-target";
    assert!(head.contains(&format!("Credential=AKIDEXAMPLE/20261223/us-west-2/secretsmanager/aws4_request, {signed}, Signature=f7e140521fb4f9a7fca6361151f00f2d050bdec5edd969d8a9c8e251b0ed4ca6\r\n")), "{head}");

    let china = Store::new(Config { region: "cn-north-1".to_string(), ..config() }, Roots::new()).unwrap();
    let request = china.request(NAME, Version::Latest, &date).unwrap();
    assert_eq!(request.url().authority(), "secretsmanager.cn-north-1.amazonaws.com.cn");
}

#[test]
fn the_value_and_the_keys_are_never_printed() {
    let secret = ask("200 OK", &text_answer(), NAME, Version::Latest).unwrap();
    let store = Store::new(config(), Roots::new()).unwrap();
    let mut printed = vec![format!("{secret:?} {secret:#?}"), format!("{store:?} {store:#?}"), format!("{:?}", config())];
    // Answers with the value in them that are refused, one for each way to fail.
    let text = text_answer();
    for (status, body, name, version) in [
        ("200 OK", text.clone(), "Other", Version::Latest),
        ("200 OK", text.clone(), NAME, Version::Label("green")),
        ("200 OK", text.replace("VersionId", "Version"), NAME, Version::Latest),
        ("200 OK", text.replace("}\\n\"", "}"), NAME, Version::Latest),
        ("200 OK", answer(r#""SecretBinary":"EXAMPLE-PASSWORD","#), NAME, Version::Latest),
        ("200 OK", answer(r#""SecretBinary":"","SecretString":"EXAMPLE-PASSWORD","#), NAME, Version::Latest),
        ("500 Oops", text.clone(), NAME, Version::Latest),
        ("400 Bad Request", r#"{"__type":"No EXAMPLE-PASSWORD","message":"EXAMPLE-PASSWORD"}"#.to_string(), NAME, Version::Latest),
    ] {
        assert!(body.contains(PASSWORD));
        let error = ask(status, &body, name, version).unwrap_err();
        printed.push(format!("{error} {error:?}"));
    }
    for text in printed {
        assert!(!text.contains(PASSWORD) && !text.contains("david"), "{text}");
        assert!(!text.contains(KEY) && !text.contains(TOKEN), "{text}");
    }
}

#[test]
fn an_answer_about_something_else_is_refused() {
    let other = Err(Error::BadAnswer("it is about another secret"));
    let result = |name, version| ask("200 OK", &text_answer(), name, version).map(|_| ());
    assert_eq!(result("MyTestDatabase", Version::Latest), other);
    assert_eq!(result("arn:aws:secretsmanager:us-west-2:123456789012:secret:MyTest", Version::Latest), other);
    // The ARN of "MyTest" would have six characters after its hyphen.
    let longer = text_answer().replace("MyTestDatabase", "MyTest-Database");
    let asked = "arn:aws:secretsmanager:us-west-2:123456789012:secret:MyTest";
    assert_eq!(ask("200 OK", &longer, asked, Version::Latest).map(|_| ()), other);
    let version = Err(Error::BadAnswer("it is about another version"));
    assert_eq!(result(NAME, Version::Id("EXAMPLE2-90ab-cdef-fedc-ba987SECRET2")), version);
    assert_eq!(result(NAME, Version::Label("AWSPREVIOUS")), version);
}

#[test]
fn a_refusal_carries_the_status_and_the_code() {
    for (body, code) in [
        (r#"{"__type":"ResourceNotFoundException","Message":"Secrets Manager can't find the specified secret."}"#, "ResourceNotFoundException"),
        (r#"{"__type":"com.amazonaws.secretsmanager#DecryptionFailure"}"#, "DecryptionFailure"),
        ("<html>", ""),
        ("", ""),
    ] {
        let error = ask("400 Bad Request", body, NAME, Version::Latest).unwrap_err();
        assert_eq!(error, Error::Refused { status: 400, code: code.to_string() });
    }
}

#[test]
fn what_is_no_name_version_region_or_key_is_not_sent() {
    let date = Date { year: 2026, month: 12, day: 23, hour: 8, minute: 5, second: 9 };
    let store = Store::new(config(), Roots::new()).unwrap();
    let long = "a".repeat(2049);
    for (name, version) in [
        ("", Version::Latest),
        ("two words", Version::Latest),
        ("line\nbreak", Version::Latest),
        (&long, Version::Latest),
        (NAME, Version::Id("7")),
        (NAME, Version::Id(&long[..65])),
        (NAME, Version::Label("")),
        (NAME, Version::Label(&long[..257])),
    ] {
        assert!(matches!(store.request(name, version, &date), Err(Error::BadRequest(_))), "{name:?} {version:?}");
    }
    for region in ["", "us-west-2.example.com", "example.com/", "a@b", "US-WEST-2", &long[..33]] {
        assert!(matches!(Store::new(Config { region: region.to_string(), ..config() }, Roots::new()), Err(Error::BadRequest(_))), "{region:?}");
    }
    let split = Store::new(Config { session_token: Some("a\r\nb: c".to_string()), ..config() }, Roots::new()).unwrap();
    assert!(matches!(split.request(NAME, Version::Latest, &date), Err(Error::BadRequest(_))));
}

#[test]
fn plain_http_never_leaves_this_machine() {
    for address in ["192.0.2.1:80", "10.0.0.1:80", "0.0.0.0:80", "[2001:db8::1]:80"] {
        assert!(matches!(Store::on_this_machine(config(), address.parse().unwrap()), Err(Error::BadRequest(_))), "{address}");
    }
    for address in ["127.0.0.1:80", "[::1]:80"] {
        assert!(Store::on_this_machine(config(), address.parse().unwrap()).is_ok(), "{address}");
    }
}
