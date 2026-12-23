//! The properties the module docs claim.
//!
//! The answers are the examples of the API references of AWS and Azure, one
//! written after the fields in Google Cloud's (it has no example), and
//! variations on them, given by a scripted server on this machine. The
//! signature for AWS was computed by a second implementation, in Python, from
//! the text of the request. Nothing here reaches a cloud.

use crate::aws::{Config, Store};
use crate::{azure, base64, google, Error, Secret, Version};
use client::Roots;
use object_store::sigv4::{Credentials, Date};
use std::io::{Read, Write};
use std::net::{SocketAddr, TcpListener};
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

/// A server on this machine that gives one answer, and the request it was sent.
fn serve(status: &str, body: &str) -> (SocketAddr, JoinHandle<String>) {
    let listener = TcpListener::bind("127.0.0.1:0").unwrap();
    let address = listener.local_addr().unwrap();
    let script = format!("HTTP/1.1 {status}\r\nContent-Length: {}\r\n\r\n{body}", body.len());
    let thread = std::thread::spawn(move || {
        let (mut stream, _) = listener.accept().unwrap();
        let mut request = Vec::new();
        let mut buffer = [0; 4096];
        // Only a request to AWS has a body: one JSON object, so it ends at the first brace.
        while !request.ends_with(if request.starts_with(b"POST") { b"}" } else { b"\r\n\r\n" }) {
            let n = stream.read(&mut buffer).unwrap();
            assert!(n > 0, "the request was cut short");
            request.extend_from_slice(&buffer[..n]);
        }
        stream.write_all(script.as_bytes()).unwrap();
        String::from_utf8(request).unwrap()
    });
    (address, thread)
}

/// AWS's store with one answer.
fn store(status: &str, body: &str) -> (Store, JoinHandle<String>) {
    let (address, thread) = serve(status, body);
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

const GOOGLE: &str = r#"{"name":"projects/123456789012/secrets/database/versions/7","payload":{"data":"RVhBTVBMRS1QQVNTV09SRA==","dataCrc32c":"1"}}"#;
const AZURE: &str = r#"{"value":"EXAMPLE-PASSWORD","id":"https://myvault.vault.azure.net/secrets/mysecretname/4387e9f3d6e14c459867679a90fd0f79","attributes":{"enabled":true}}"#;
const AZURE_ID: &str = "4387e9f3d6e14c459867679a90fd0f79";

fn google_config() -> google::Config {
    google::Config { project: "my-project".to_string(), token: TOKEN.to_string() }
}

fn azure_config() -> azure::Config {
    azure::Config { vault: "myvault".to_string(), token: TOKEN.to_string() }
}

/// Reads from Google Cloud's stand-in: the result and the request.
fn ask_google(status: &str, body: &str, name: &str, version: Version) -> (Result<Secret, Error>, String) {
    let (address, thread) = serve(status, body);
    (google::Store::on_this_machine(google_config(), address).unwrap().get(name, version), thread.join().unwrap())
}

/// Reads from Azure's stand-in: the result and the request.
fn ask_azure(status: &str, body: &str, name: &str, version: Version) -> (Result<Secret, Error>, String) {
    let (address, thread) = serve(status, body);
    (azure::Store::on_this_machine(azure_config(), address).unwrap().get(name, version), thread.join().unwrap())
}

#[test]
fn google_reads_by_name_and_version() {
    for (version, last) in [(Version::Latest, "latest"), (Version::Id("7"), "7"), (Version::Label("live"), "live")] {
        let (secret, request) = ask_google("200 OK", GOOGLE, "database", version);
        let secret = secret.unwrap();
        assert_eq!((secret.text(), secret.version()), (Some(PASSWORD), "7"));
        assert!(request.starts_with(&format!("GET /v1/projects/my-project/secrets/database/versions/{last}:access HTTP/1.1\r\n")), "{request}");
        assert!(request.contains(&format!("\r\nauthorization: Bearer {TOKEN}\r\n")), "{request}");
    }
    let request = google::Store::new(google_config(), Roots::new()).request("database", Version::Latest).unwrap();
    assert!(request.url().secure);
    assert_eq!(request.url().authority(), "secretmanager.googleapis.com");
}

#[test]
fn azure_reads_by_name_and_version() {
    for (name, version, path) in [
        ("mysecretname", Version::Latest, "mysecretname".to_string()),
        ("MySecretName", Version::Id(AZURE_ID), format!("MySecretName/{AZURE_ID}")),
    ] {
        let (secret, request) = ask_azure("200 OK", AZURE, name, version);
        let secret = secret.unwrap();
        assert_eq!((secret.text(), secret.version()), (Some(PASSWORD), AZURE_ID));
        assert!(request.starts_with(&format!("GET /secrets/{path}?api-version=2025-07-01 HTTP/1.1\r\n")), "{request}");
        assert!(request.contains(&format!("\r\nauthorization: Bearer {TOKEN}\r\n")), "{request}");
    }
    let request = azure::Store::new(azure_config(), Roots::new()).unwrap().request("mysecretname", Version::Latest).unwrap();
    assert!(request.url().secure);
    assert_eq!(request.url().authority(), "myvault.vault.azure.net");
}

#[test]
fn google_and_azure_refuse_an_answer_about_something_else() {
    let secret = Err(Error::BadAnswer("it is about another secret"));
    let version = Err(Error::BadAnswer("it is about another version"));
    assert_eq!(ask_google("200 OK", GOOGLE, "data", Version::Latest).0.map(|_| ()), secret);
    assert_eq!(ask_google("200 OK", GOOGLE, "database", Version::Id("8")).0.map(|_| ()), version);
    assert_eq!(ask_azure("200 OK", AZURE, "mysecret", Version::Latest).0.map(|_| ()), secret);
    assert_eq!(ask_azure("200 OK", AZURE, "mysecretname", Version::Id("5")).0.map(|_| ()), version);
}

#[test]
fn google_and_azure_print_no_value_and_no_token() {
    let google = google::Store::new(google_config(), Roots::new());
    let azure = azure::Store::new(azure_config(), Roots::new()).unwrap();
    let mut printed = vec![format!("{google:?} {:?} {azure:?} {:?}", google_config(), azure_config())];
    let refusal = |code: &str| format!(r#"{{"error":{{"code":"{code}","status":"{code}","message":"EXAMPLE-PASSWORD"}}}}"#);
    for (status, body, code) in [
        ("404 Not Found", refusal("NOT_FOUND"), "NOT_FOUND"),
        ("404 Not Found", refusal("SecretNotFound"), "SecretNotFound"),
        ("403 Forbidden", refusal("No EXAMPLE-PASSWORD"), ""),
    ] {
        for result in [ask_google(status, &body, "database", Version::Latest).0, ask_azure(status, &body, "mysecretname", Version::Latest).0] {
            let error = result.unwrap_err();
            assert_eq!(error, Error::Refused { status: status[..3].parse().unwrap(), code: code.to_string() });
            printed.push(format!("{error} {error:?}"));
        }
    }
    let broken = GOOGLE.replace("RVhBTVBMRS1QQVNTV09SRA==", PASSWORD);
    printed.push(format!("{:?}", ask_google("200 OK", &broken, "database", Version::Latest).0.unwrap_err()));
    printed.push(format!("{:?}", ask_azure("200 OK", &AZURE.replace("value", "text"), "mysecretname", Version::Latest).0.unwrap_err()));
    for text in printed {
        assert!(!text.contains(PASSWORD) && !text.contains(TOKEN), "{text}");
    }
}

#[test]
fn google_and_azure_send_nothing_odd() {
    let bad = |result: Result<client::request::Request, Error>| assert!(matches!(result, Err(Error::BadRequest(_))), "{result:?}");
    let google = google::Store::new(google_config(), Roots::new());
    let azure = azure::Store::new(azure_config(), Roots::new()).unwrap();
    for name in ["", "..", "a/b", "a?b", "a#b", "a b", "a%2fb", "\u{e9}", &"a".repeat(256)] {
        bad(google.request(name, Version::Latest));
        bad(google.request("database", Version::Id(name)));
        bad(google.request("database", Version::Label(name)));
        bad(azure.request(name, Version::Latest));
        bad(azure.request("mysecretname", Version::Id(name)));
        bad(google::Store::new(google::Config { project: name.to_string(), ..google_config() }, Roots::new()).request("database", Version::Latest));
        assert!(matches!(azure::Store::new(azure::Config { vault: name.to_string(), ..azure_config() }, Roots::new()), Err(Error::BadRequest(_))), "{name:?}");
    }
    bad(google.request("database", Version::Id("live")));
    bad(azure.request("mysecretname", Version::Label("live")));
    let token = "a\r\nb: c".to_string();
    bad(google::Store::new(google::Config { token: token.clone(), ..google_config() }, Roots::new()).request("database", Version::Latest));
    bad(azure::Store::new(azure::Config { token, ..azure_config() }, Roots::new()).unwrap().request("mysecretname", Version::Latest));
    let far = "192.0.2.1:80".parse().unwrap();
    assert!(google::Store::on_this_machine(google_config(), far).is_err() && azure::Store::on_this_machine(azure_config(), far).is_err());
}
