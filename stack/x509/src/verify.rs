//! Checking the certificate chain of a server (RFC 5280 section 6, RFC 6125 / 9525 for
//! names), for a TLS client. Bytes in, a verdict out: no input or output, no clock (the
//! caller passes the time), no files (the caller passes the trust anchors).
//!
//! This is part 1: one chain, in the order the server sent it. `chain[0]` is the server's
//! certificate, and each certificate after it has to be the one that signed the one before.
//! The chain ends at the first certificate whose issuer is a trust anchor. Certificates
//! after that are not read. A server that sends its certificates in another order, or
//! that sends two possible issuers, is refused with [`VerifyError::UnknownIssuer`] for now;
//! a later part builds paths.
//!
//! What a chain has to be, and the test of each claim:
//!
//! - Every signature checks out, and the last one with the key of a trust anchor whose
//!   name is the issuer name of the last certificate (`a_changed_signature_byte_is_refused`,
//!   `a_chain_that_ends_in_no_anchor_is_refused`, `an_anchor_with_another_key_is_refused`,
//!   `the_recorded_chains_verify_at_the_time_they_were_recorded`).
//! - The name is a `dNSName` or `iPAddress` of the `subjectAltName` of the first certificate,
//!   and nothing else: no common name, no other name type
//!   (`a_name_is_matched_in_the_alternative_names_only`, `a_dns_name_is_matched_label_by_label`,
//!   `an_ip_address_is_matched_to_ip_entries_only`).
//! - Every certificate is valid at the time, both ends included (`a_certificate_is_valid_from_its_first_to_its_last_second`).
//!   A trust anchor's own validity is not looked at.
//! - Every certificate after the first is a CA: `basicConstraints` with `cA`, and `keyCertSign`
//!   if it has a key usage, and its path length limit counts the intermediates below it that are
//!   not self-issued (`a_certificate_that_is_not_a_ca_is_refused_as_an_issuer`,
//!   `a_path_length_limit_is_kept`).
//! - The first certificate has `serverAuth` (or any purpose) if it has an extended key
//!   usage, and `digitalSignature` if it has a key usage; a CA has `serverAuth` or any purpose if
//!   it has an extended key usage. A certificate with none of these extensions is taken as
//!   allowed (`the_usages_are_checked_when_they_are_there`).
//! - A certificate with a `nameConstraints` extension, a CA or not, is refused: this part does not
//!   apply constraints, so it does not trust a chain that has them (`name_constraints_are_not_trusted_yet`).
//!   (Constraints in a trust anchor are lost: an anchor is a name and a key and nothing more.)
//! - RSA keys of 2048 to 4096 bits with PKCS#1 v1.5 and SHA-256, 384 or 512, ECDSA with P-256
//!   and SHA-256, and ECDSA with P-384 and SHA-256 or SHA-384. Anything else, RSA-PSS and SHA-1
//!   included, is [`VerifyError::UnsupportedAlgorithm`] (`other_signature_algorithms_are_refused`,
//!   `an_rsa_key_below_2048_bits_is_refused`).
//! - At most 6 intermediates and 100 signature checks (`too_many_intermediates_are_refused`).
//! - No input makes it panic (`no_changed_byte_makes_it_panic`).
//!
//! Everything here handles public data (certificates, names, public keys), so the code is
//! plain and makes no claim to take constant time.

use std::net::IpAddr;

use crate::algorithm::{Curve, PublicKey, SignatureAlgorithm, SubjectPublicKeyInfo};
use crate::der::Reader;
use crate::error::Error;
use crate::hostname;
use crate::name::valid_dns_name;
use crate::Certificate;

/// The most intermediates (certificates between the first and the anchor) that a path may have.
pub const MAX_INTERMEDIATES: usize = 6;
/// The most signature checks that one call makes, the failed ones included.
pub const MAX_SIGNATURE_CHECKS: usize = 100;

/// Seconds since 1970-01-01 00:00:00 UTC, no leap seconds. The caller reads the clock once
/// for each handshake and passes it. (This is not `time::UnixTime`, a plain number for
/// the parser's results.)
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub struct UnixTime(pub i64);

/// Why a chain was refused. Each text is fixed and says what to fix.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum VerifyError {
    /// The server sent no certificate.
    EmptyChain,
    /// The text is not a host name that a certificate can name.
    InvalidName,
    /// A certificate that had to be read is not valid DER or not a certificate this crate takes.
    Malformed(Error),
    /// The chain does not end in a trust anchor, or a certificate is not followed by its issuer.
    UnknownIssuer,
    /// The certificate has no name that matches.
    NotValidForName,
    /// The certificate ended `by_seconds` before the given time.
    Expired { by_seconds: i64 },
    /// The certificate starts `in_seconds` after the given time.
    NotYetValid { in_seconds: i64 },
    /// A signature does not match the key of the issuer.
    BadSignature,
    /// A signature algorithm or a key that this crate does not accept.
    UnsupportedAlgorithm,
    /// An issuer is not a CA, or may not sign certificates.
    NotACa,
    /// More intermediates below a CA than its path length allows.
    PathTooLong,
    /// A certificate of the chain has name constraints, which this part does not apply.
    UnsupportedConstraint,
    /// The key usage or the extended key usage does not allow a TLS server.
    WrongUsage,
    /// More intermediates or signature checks than the limits allow.
    TooMuchWork,
}

impl VerifyError {
    pub fn text(self) -> &'static str {
        match self {
            VerifyError::EmptyChain => "the server sent no certificate",
            VerifyError::InvalidName => "the server name is not a host name that a certificate can name",
            VerifyError::Malformed(e) => e.text(),
            VerifyError::UnknownIssuer => "the certificate chain does not end in a trusted certificate authority",
            VerifyError::NotValidForName => "the certificate is not valid for the server name",
            VerifyError::Expired { .. } => "a certificate has expired",
            VerifyError::NotYetValid { .. } => "a certificate is not valid yet",
            VerifyError::BadSignature => "a certificate signature does not match its issuer's key",
            VerifyError::UnsupportedAlgorithm => "a certificate uses a signature algorithm or a key that is not supported",
            VerifyError::NotACa => "an issuer in the chain is not a certificate authority",
            VerifyError::PathTooLong => "the chain is longer than a certificate authority allows",
            VerifyError::UnsupportedConstraint => "a certificate in the chain has name constraints, which are not applied yet",
            VerifyError::WrongUsage => "a certificate in the chain is not allowed to be used for a TLS server",
            VerifyError::TooMuchWork => "the chain is longer, or needs more signature checks, than the limits allow",
        }
    }
}

impl std::fmt::Display for VerifyError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str(self.text())?;
        match self {
            VerifyError::Expired { by_seconds } => write!(f, " (by {by_seconds} seconds)"),
            VerifyError::NotYetValid { in_seconds } => write!(f, " (in {in_seconds} seconds)"),
            _ => Ok(()),
        }
    }
}

impl std::error::Error for VerifyError {}

/// The name that the client wants the server to prove. There is no way to say "any name".
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct ServerName<'a> {
    kind: Kind<'a>,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum Kind<'a> {
    Dns(&'a str),
    Ip(IpAddr),
}

impl<'a> ServerName<'a> {
    /// A host name, as letters, digits, hyphens and underscores in labels of at most 63
    /// bytes, with the A-label (`xn--`) form for a non-ASCII name. It must not look like an
    /// address: a last label that is all digits (`127.1`) or starts with `0x` is
    /// refused, and so is a trailing dot. Use [`ServerName::ip`] for an address.
    pub fn dns(name: &'a str) -> Result<ServerName<'a>, VerifyError> {
        let last = name.rsplit('.').next().unwrap_or("");
        let looks_like_address = last.bytes().all(|b| b.is_ascii_digit()) || last.starts_with("0x") || last.starts_with("0X");
        if !valid_dns_name(name.as_bytes(), false) || looks_like_address {
            return Err(VerifyError::InvalidName);
        }
        Ok(ServerName { kind: Kind::Dns(name) })
    }

    pub fn ip(address: IpAddr) -> ServerName<'static> {
        ServerName { kind: Kind::Ip(address) }
    }

    pub(crate) fn kind(&self) -> Kind<'a> {
        self.kind
    }
}

/// A trusted certificate authority, as the name and the key of a root certificate. Its
/// validity, its extensions and its own signature are not read.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct TrustAnchor<'a> {
    /// The DER of the subject `Name`, header included.
    pub subject: &'a [u8],
    /// The DER of the `SubjectPublicKeyInfo`, header included.
    pub spki: &'a [u8],
}

impl<'a> TrustAnchor<'a> {
    /// The name and the key of a certificate. The certificate has to parse, and that is all.
    pub fn from_certificate(der: &'a [u8]) -> Result<TrustAnchor<'a>, Error> {
        let cert = Certificate::parse(der)?;
        Ok(TrustAnchor { subject: cert.subject.der(), spki: cert.public_key.der })
    }

    fn key(&self) -> Result<SubjectPublicKeyInfo<'a>, VerifyError> {
        let mut r = Reader::new(self.spki);
        let tlv = r.read().map_err(VerifyError::Malformed)?;
        r.finish().map_err(VerifyError::Malformed)?;
        SubjectPublicKeyInfo::parse(tlv).map_err(VerifyError::Malformed)
    }
}

/// The verdict "this chain is good for this name at this time". Only [`Verifier::verify_server`]
/// makes one.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Verified {
    leaf_spki: Vec<u8>,
}

impl Verified {
    /// The `SubjectPublicKeyInfo` of the server's certificate, which signs the handshake.
    pub fn leaf_spki(&self) -> &[u8] {
        &self.leaf_spki
    }

    /// The same key, read.
    pub fn leaf_key(&self) -> Result<PublicKey<'_>, Error> {
        let mut r = Reader::new(&self.leaf_spki);
        let tlv = r.read()?;
        Ok(SubjectPublicKeyInfo::parse(tlv)?.key)
    }
}

/// Checks chains against a list of trust anchors.
#[derive(Clone, Copy, Debug)]
pub struct Verifier<'a> {
    anchors: &'a [TrustAnchor<'a>],
}

impl<'a> Verifier<'a> {
    pub fn new(anchors: &'a [TrustAnchor<'a>]) -> Verifier<'a> {
        Verifier { anchors }
    }

    /// `chain` is the certificates as the server sent them, the server's own first.
    pub fn verify_server(&self, chain: &[&[u8]], name: &ServerName<'_>, now: UnixTime) -> Result<Verified, VerifyError> {
        let first = *chain.first().ok_or(VerifyError::EmptyChain)?;
        let leaf = Certificate::parse(first).map_err(VerifyError::Malformed)?;
        if !hostname::matches(&leaf, name) {
            return Err(VerifyError::NotValidForName);
        }
        check_validity(&leaf, now)?;
        check_server_usage(&leaf)?;

        let leaf_spki = leaf.public_key.der;
        let mut current = leaf;
        let mut index = 0;
        let mut signature_checks = 0;
        // The intermediates passed so far that are not self-issued: what a path length limit counts.
        let mut below = 0u32;
        loop {
            let issuer = current.issuer.der();
            let mut anchor_error = None;
            for anchor in self.anchors.iter().filter(|a| a.subject == issuer) {
                signature_checks += 1;
                if signature_checks > MAX_SIGNATURE_CHECKS {
                    return Err(VerifyError::TooMuchWork);
                }
                let outcome = anchor.key().and_then(|k| check_signature(&current, &k.key));
                match outcome {
                    Ok(()) => return Ok(Verified { leaf_spki: leaf_spki.to_vec() }),
                    Err(e) => anchor_error = anchor_error.or(Some(e)),
                }
            }
            let unknown = || anchor_error.unwrap_or(VerifyError::UnknownIssuer);
            let Some(&next_der) = chain.get(index + 1) else {
                return Err(unknown());
            };
            if index + 1 > MAX_INTERMEDIATES {
                return Err(VerifyError::TooMuchWork);
            }
            let next = Certificate::parse(next_der).map_err(VerifyError::Malformed)?;
            if next.subject.der() != issuer {
                return Err(unknown());
            }
            check_validity(&next, now)?;
            check_ca(&next, below)?;
            signature_checks += 1;
            check_signature(&current, &next.public_key.key)?;
            if next.subject.der() != next.issuer.der() {
                below += 1;
            }
            current = next;
            index += 1;
        }
    }
}

/// The certificate is valid from `not_before` to `not_after`, both included.
fn check_validity(cert: &Certificate<'_>, now: UnixTime) -> Result<(), VerifyError> {
    if now.0 < cert.not_before {
        return Err(VerifyError::NotYetValid { in_seconds: cert.not_before.saturating_sub(now.0) });
    }
    if now.0 > cert.not_after {
        return Err(VerifyError::Expired { by_seconds: now.0.saturating_sub(cert.not_after) });
    }
    Ok(())
}

/// What the server's own certificate has to allow, if it says anything about it.
fn check_server_usage(cert: &Certificate<'_>) -> Result<(), VerifyError> {
    let ext = &cert.extensions;
    if ext.key_usage.is_some_and(|ku| !ku.digital_signature()) {
        return Err(VerifyError::WrongUsage);
    }
    if ext.ext_key_usage.as_ref().is_some_and(|eku| !eku.allows_server_auth()) {
        return Err(VerifyError::WrongUsage);
    }
    // RFC 5280 4.2.1.10: only a CA has them. Not applying them to a server's certificate, so not trusting it.
    if ext.name_constraints.is_some() {
        return Err(VerifyError::UnsupportedConstraint);
    }
    Ok(())
}

/// What an issuer in the chain has to be. `below` is the number of intermediates under it
/// that are not self-issued.
fn check_ca(cert: &Certificate<'_>, below: u32) -> Result<(), VerifyError> {
    let ext = &cert.extensions;
    let Some(bc) = ext.basic_constraints.filter(|bc| bc.ca) else {
        return Err(VerifyError::NotACa);
    };
    if ext.key_usage.is_some_and(|ku| !ku.key_cert_sign()) {
        return Err(VerifyError::NotACa);
    }
    if bc.path_len.is_some_and(|limit| below > limit) {
        return Err(VerifyError::PathTooLong);
    }
    if ext.ext_key_usage.as_ref().is_some_and(|eku| !eku.allows_server_auth()) {
        return Err(VerifyError::WrongUsage);
    }
    if ext.name_constraints.is_some() {
        return Err(VerifyError::UnsupportedConstraint);
    }
    Ok(())
}

/// Checks the signature of `cert` with the key of its issuer.
fn check_signature(cert: &Certificate<'_>, key: &PublicKey<'_>) -> Result<(), VerifyError> {
    use crypto::rsa::Hash;
    let (tbs, sig) = (cert.tbs, cert.signature);
    let outcome = match (cert.signature_algorithm.algorithm, key) {
        (SignatureAlgorithm::EcdsaSha256, PublicKey::Ec { curve: Curve::P256, point }) => {
            let key = crypto::p256::VerifyingKey::from_bytes(point).map_err(|_| VerifyError::Malformed(Error::BadPublicKey))?;
            let sig = crypto::p256::Signature::from_der(sig).map_err(|_| VerifyError::BadSignature)?;
            key.verify(tbs, &sig).is_ok()
        }
        (alg @ (SignatureAlgorithm::EcdsaSha256 | SignatureAlgorithm::EcdsaSha384), PublicKey::Ec { curve: Curve::P384, point }) => {
            let hash = if alg == SignatureAlgorithm::EcdsaSha256 { Hash::Sha256 } else { Hash::Sha384 };
            let key = crypto::p384::VerifyingKey::from_bytes(point).map_err(|_| VerifyError::Malformed(Error::BadPublicKey))?;
            key.verify(hash, tbs, sig).is_ok()
        }
        (alg @ (SignatureAlgorithm::RsaPkcs1Sha256 | SignatureAlgorithm::RsaPkcs1Sha384 | SignatureAlgorithm::RsaPkcs1Sha512), PublicKey::Rsa { modulus, exponent }) => {
            let hash = match alg {
                SignatureAlgorithm::RsaPkcs1Sha256 => Hash::Sha256,
                SignatureAlgorithm::RsaPkcs1Sha384 => Hash::Sha384,
                _ => Hash::Sha512,
            };
            let key = crypto::rsa::PublicKey::from_components(modulus, exponent).map_err(|_| VerifyError::UnsupportedAlgorithm)?;
            crypto::rsa::verify_pkcs1_v15(&key, hash, tbs, sig).is_ok()
        }
        // A signature of one family and a key of the other: the pair cannot match.
        (SignatureAlgorithm::EcdsaSha256 | SignatureAlgorithm::EcdsaSha384, PublicKey::Rsa { .. })
        | (SignatureAlgorithm::RsaPkcs1Sha256 | SignatureAlgorithm::RsaPkcs1Sha384 | SignatureAlgorithm::RsaPkcs1Sha512, PublicKey::Ec { curve: Curve::P256 | Curve::P384, .. }) => false,
        _ => return Err(VerifyError::UnsupportedAlgorithm),
    };
    if outcome {
        Ok(())
    } else {
        Err(VerifyError::BadSignature)
    }
}
