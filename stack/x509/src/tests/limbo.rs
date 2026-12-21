//! x509-limbo (C2SP, Apache-2.0): cases from other people's test suites for chain checkers,
//! read from the text that `limbo.py` makes. See `src/testdata/limbo.txt` for the part that is kept in the repository.

use crate::verify::{ServerName, TrustAnchor, UnixTime, Verifier, VerifyError};
use std::collections::BTreeMap;
use std::net::IpAddr;

struct Case {
    id: String,
    accepted: bool,
    name: String,
    time: i64,
    anchors: Vec<Vec<u8>>,
    certs: Vec<Vec<u8>>,
}

fn cases(text: &str) -> Vec<Case> {
    let unhex = super::recorded::unhex;
    let mut out: Vec<Case> = Vec::new();
    for line in text.lines().filter(|l| !l.starts_with('#')) {
        let (kind, rest) = line.split_once(' ').unwrap();
        match kind {
            "case" => {
                let f: Vec<&str> = rest.split(' ').collect();
                out.push(Case { id: f[0].to_string(), accepted: f[1] == "ok", name: f[2].to_string(), time: f[3].parse().unwrap(), anchors: Vec::new(), certs: Vec::new() });
            }
            "anchor" => out.last_mut().unwrap().anchors.push(unhex(rest)),
            "cert" => out.last_mut().unwrap().certs.push(unhex(rest)),
            _ => panic!("{line}"),
        }
    }
    out
}

/// What this crate says about a case: the chain is the peer's certificate and the
/// intermediates, in the order that the case gives them.
fn verdict(case: &Case) -> Result<(), VerifyError> {
    // A root that cannot be read is left out, as the loader of the system roots does.
    let anchors: Vec<TrustAnchor<'_>> = case.anchors.iter().filter_map(|a| TrustAnchor::from_certificate(a).ok()).collect();
    let name = match case.name.split_once(':').unwrap() {
        ("dns", n) => ServerName::dns(n)?,
        (_, hex) => {
            let b = super::recorded::unhex(hex);
            match b.len() {
                4 => ServerName::ip(IpAddr::from(<[u8; 4]>::try_from(&b[..]).unwrap())),
                _ => ServerName::ip(IpAddr::from(<[u8; 16]>::try_from(&b[..]).unwrap())),
            }
        }
    };
    let chain: Vec<&[u8]> = case.certs.iter().map(|c| c.as_slice()).collect();
    Verifier::new(&anchors).verify_server(&chain, &name, UnixTime(case.time)).map(|_| ())
}

/// The cases where this crate and the case differ on purpose, each with its reason, and
/// `None` for a difference that is a fault. A case that is accepted by the suite and
/// refused here for one of the first two reasons is a gap of this part, not a decision.
fn allowed(case: &Case, ours: &Result<(), VerifyError>) -> Option<&'static str> {
    let id = case.id.as_str();
    if case.accepted {
        return match ours {
            Err(VerifyError::UnsupportedConstraint) => Some("gap: name constraints are applied in a later part"),
            Err(VerifyError::WrongUsage | VerifyError::NotACa) if id.starts_with("bettertls::pathbuilding::") => {
                Some("gap: a bad certificate comes first in the order sent and another path is good; path building is a later part")
            }
            Err(VerifyError::UnknownIssuer) => Some("gap: the chain is not in the order sent, or has more than one possible issuer; path building is a later part"),
            Err(VerifyError::UnsupportedAlgorithm) if id.starts_with("rfc9881::ml-dsa") => Some("ML-DSA signatures are not supported"),
            Err(VerifyError::WrongUsage) if id == "rfc5280::ca-as-leaf" || id == "pathlen::validation-ignores-pathlen-in-leaf" => {
                Some("a key usage without digitalSignature is refused for a server, as RFC 8446 section 4.4.2.2 asks")
            }
            _ => None,
        };
    }
    const BASELINE: &str = "a rule of the CA/Browser Forum's Baseline Requirements about how a certificate is written, which no client has to check to decide trust";
    const ANCHOR: &str = "what is in a trust anchor besides its name and key is not read (a decision, see the README)";
    const KEY_IN_HANDSHAKE: &str = "the key of the server is used and refused by the handshake, not looked at here";
    let table: &[(&str, &str)] = &[
        ("webpki::cn::", "the common name is never read, so what it holds cannot matter"),
        ("webpki::aki::root-with-aki", ANCHOR),
        ("webpki::eku::root-has-eku", ANCHOR),
        ("webpki::eku::", "a server certificate without a purpose, or with any purpose, or a critical one, is taken as allowed (a decision, see the README)"),
        ("webpki::san::public-suffix", "there is no list of public suffixes here"),
        ("webpki::san::san-critical", BASELINE),
        ("webpki::malformed-aia", "extensions that are not read are skipped (the parser's rule)"),
        ("webpki::forbidden-", KEY_IN_HANDSHAKE),
        ("webpki::ee-basicconstraints-ca", "a CA certificate is taken as a server certificate if it is one (a decision, see the README)"),
        ("rfc5280::aki::", "key identifiers are not needed to decide trust, and are not required"),
        ("rfc5280::ski::root", ANCHOR),
        ("rfc5280::ski::", "key identifiers are not needed to decide trust, and are not required"),
        ("rfc5280::root-missing-basic-constraints", ANCHOR),
        ("rfc5280::root-non-critical-basic-constraints", ANCHOR),
        ("rfc5280::validity::expired-root", "the validity of a trust anchor is not checked (a decision, see the README)"),
        ("rfc5280::serial::zero", "a serial number of zero is read: a real root has it"),
        ("rfc5280::san::underscore-dns", "an underscore in a host name is read, as private networks use it"),
        ("rfc5280::leaf-ku-keycertsign", "a server certificate that may also sign is taken as a server certificate if it is one (a decision, see the README)"),
        ("rfc5280::pc::", "policies are not processed: the web PKI has none"),
        ("rfc5280::nc::permitted-dns-match-noncritical", ANCHOR),
        ("rfc5280::nc::excluded-", ANCHOR),
        ("rfc5280::nc::permitted-ip-mismatch", ANCHOR),
        ("rfc5280::nc::invalid-dnsname-leading-period", ANCHOR),
    ];
    table.iter().find(|(prefix, _)| id.starts_with(prefix)).map(|(_, why)| *why)
}

/// Runs `text` and returns the differences that are not allowed, and a count by outcome.
fn run(text: &str) -> (Vec<String>, BTreeMap<String, usize>) {
    let mut faults = Vec::new();
    let mut counts = BTreeMap::new();
    for case in cases(text) {
        let ours = verdict(&case);
        let family: Vec<&str> = case.id.split("::").take(2).collect();
        let what = match (&ours, case.accepted) {
            (Ok(()), true) => "agrees: accepted".to_string(),
            (Err(e), false) => format!("agrees: refused as {}", format!("{e:?}").split(['(', ' ']).next().unwrap_or("")),
            _ => match allowed(&case, &ours) {
                Some(reason) => format!("allowed: {reason}"),
                None => {
                    faults.push(format!("{} (suite: {}, here: {:?})", case.id, if case.accepted { "accept" } else { "refuse" }, ours));
                    format!("DIFFERENT {} {} {:?}", family.join("::"), if case.accepted { "accept" } else { "refuse" }, ours.map_err(|e| std::mem::discriminant(&e)).err().map(|_| ()))
                }
            },
        };
        *counts.entry(what).or_insert(0) += 1;
    }
    (faults, counts)
}

#[test]
fn the_limbo_cases_in_the_repository_are_decided_as_the_suite_says() {
    let (faults, counts) = run(include_str!("../testdata/limbo.txt"));
    assert!(counts.values().sum::<usize>() >= 30, "{counts:?}");
    assert!(faults.is_empty(), "{faults:#?}");
}

#[test]
#[ignore = "needs X509_LIMBO, the path of the whole suite as limbo.py writes it"]
fn the_whole_limbo_suite_is_decided_as_the_suite_says_or_for_a_reason() {
    let path = std::env::var("X509_LIMBO").expect("X509_LIMBO");
    let text = std::fs::read_to_string(path).unwrap();
    let (faults, counts) = run(&text);
    for (what, n) in &counts {
        eprintln!("{n:6} {what}");
    }
    for f in &faults { eprintln!("{f}"); }
    assert!(faults.is_empty(), "{} differences", faults.len());
}
