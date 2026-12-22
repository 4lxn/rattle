# auth

Password hashes, bearer tokens, passkeys and one-time codes for the Rattle back end, with no I/O but one: `otp::generate_secret` reads the OS random source. The time, the salts and the keys are arguments, so nothing else here reads a clock or a random source. Tracking: [#278](https://github.com/openrattleorg/rattle/issues/278). It uses [`crypto`](../crypto/README.md) for PBKDF2, HMAC (SHA-1, SHA-256 and SHA-512), the random source and the constant-time compare, [`session`](../session/README.md) for strict base64url, [`json`](../json/README.md) for the claims and [`http`](../http/README.md) for `Request` and `Response`.

| Module | What it does |
|---|---|
| `password` | `hash(password, salt, RECOMMENDED_ITERATIONS)` gives `$pbkdf2-sha256$i=600000$SALT$HASH`; `verify(password, &stored, max_iterations)` and `needs_rehash(&stored, iterations)` |
| `bearer` | `token(&request)` reads one `Authorization: Bearer` field (RFC 6750); `unauthorized(realm, error)` writes the `401` and its `WWW-Authenticate` challenge |
| `token` | JSON Web Tokens with HS256: `issue(&keys, &claims, now, lifetime)` and `verify(&keys, &jwt, now, &policy)`, with key rotation, `exp`, `nbf` and `aud` |
| `jwk` | `KeySet::from_json(text)` reads the public keys a sign-in provider publishes at its `jwks_uri` (RFC 7517) |
| `id_token` | `verify(&keys, id_token, now, &Expected::new(issuer, client_id, nonce))` checks an OpenID Connect ID token signed with RS256 or ES256 and gives its `subject()` and claims |
| `providers` | Addresses, scopes and quirks of Google, Apple, Microsoft, GitHub, Facebook, Amazon, X, Discord, LinkedIn and GitLab, each with a link to the provider's own page; `Profile::subject(body)`; `steam_id(claimed_id)` |
| `discovery` | `url(issuer)` and `read(text, issuer)`: the same settings for any OpenID Connect provider, from its discovery document |
| `passkey` | `register(client_data, attestation_object, &expected)` gives the `Credential` to store; `sign_in(&credential, client_data, authenticator_data, signature, &expected)` checks a sign-in with it (WebAuthn Level 3) |
| `otp` | `Totp::default().verify(&secret, code, now, DEFAULT_WINDOW, last_step)` checks a TOTP code (RFC 6238); `hotp`, `hotp_verify` (RFC 4226); `generate_secret(len)`; `uri(issuer, account, &secret, &totp)` writes the `otpauth://totp/` link of a QR code |
| `base32` | `encode(bytes)` and `decode(text)`: RFC 4648 without padding, the secret as an app shows it |

```rust
// sign up: a 16-byte salt from the OS
let stored = password::hash(form_password, &salt, password::RECOMMENDED_ITERATIONS)?;
// log in
if password::verify(form_password, &stored, 1_000_000)? {
    let keys = Keys::new(&[&key_from_the_os])?;      // 32 bytes or more, newest first
    let jwt = token::issue(&keys, &[("sub", Value::String(user_id))], now, 3600)?;
}
// later requests
match bearer::token(&request).map(|t| token::verify(&keys, t, now, &Policy::new())) {
    Ok(Ok(claims)) => { /* claims.get("sub") */ }
    Ok(Err(_)) => bearer::unauthorized("api", Some(Error::InvalidToken)),
    Err(Refused::Missing) => bearer::unauthorized("api", None),
    Err(Refused::Malformed) => bearer::unauthorized("api", Some(Error::InvalidRequest)),
}
```

## Sign in with a provider

After the sign-in the provider sends an ID token. The app fetches the provider's key set over HTTPS, and this crate checks the token; it fetches nothing itself.

```rust
let keys = KeySet::from_json(&jwks_text)?;                 // from the provider's jwks_uri; keep it for a while
let expected = Expected::new("https://accounts.example.com", client_id, &nonce_of_this_browser);
match id_token::verify(&keys, &id_token, now, &expected) {
    Ok(token) => { /* the account is (token.issuer(), token.subject()) */ }
    Err(Failure::UnknownKey) => { /* the keys may have changed: fetch them again, at most once in a while */ }
    Err(why) => { /* log why; tell the person only that it did not work */ }
}
```

- **Find the account by issuer and `subject()`, never by the email address.** An address can change hands, and not every provider checks it.
- **Use a nonce once.** Make it from `crypto::random` for each sign-in, tie it to the browser's session, and forget it once a token was taken. This crate does not remember nonces.
- **What is refused:** any `alg` but RS256 and ES256, any `crit` header, a `typ` other than `JWT`, a second audience, and an `azp` that is not this client or one listed in `authorized_parties`. A key inside the token's header is never looked at.
- **Not checked:** `at_hash`, `c_hash` and `acr`; read them with `claim(name)` if you need them. Encrypted ID tokens are not read.

### Which provider

`providers` holds the settings as constants; your own `client_id`, secret and redirect address come from the provider's console. The crate makes no request. Read the notes above each constant in `src/providers.rs`: they name what is unusual about that provider.

| Provider | Who signed in | Unusual |
|---|---|---|
| Google | ID token | Two spellings of the issuer |
| Apple | ID token | The answer comes as a cross-site POST; the secret is a JWT you sign; the name comes once |
| Microsoft | ID token | One issuer for each organization (`Issuer::PerTenant`) |
| LinkedIn | ID token | Guide and discovery document name different issuers |
| GitLab | ID token | Your own server: `discovery` |
| GitHub | profile | Ask for `Accept: application/json`; send a `User-Agent` |
| Facebook | profile | The secret goes in the address of a GET; the addresses carry a version that expires |
| Amazon | profile | |
| X | profile | PKCE required; Basic client authentication; a code lives 30 seconds |
| Discord | profile | Send a `User-Agent` |
| Steam | OpenID 2.0 | No OAuth; `steam_id` reads the id, and you have to ask Steam whether the answer is real |
| Any other | ID token | `discovery` |

```rust
let Identity::IdToken { issuer, jwks_uri } = providers::GOOGLE.identity else { unreachable!() };
let expected = Expected::new(issuer, client_id, &nonce_of_this_browser);
let id = id_token::verify(&keys_from(jwks_uri), &id_token, now, &expected)?;
// the account is (id.issuer(), id.subject())
```

- **A profile is only as good as its access token.** Use one that your server got for its own code, never one that a browser or a mobile app hands in: it may have been given to another app.
- **The issuer for `discovery` is a setting, never a visitor's input.** Whoever names it decides who may sign in and which addresses your server calls.
- **Providers change.** The values were read on 22 December 2026, and no test asks the providers again.

## Passkeys

A passkey is a key pair on the person's phone, computer or security key. The server keeps the public half and checks a signature over its own challenge. There is no shared secret to steal, and the browser signs the address of the page with it, so a look-alike site gets nothing.

```rust
let expected = Expected::new(&challenge, &["https://example.com"], "example.com"); // the challenge of this browser's session
// add a passkey to an account that is signed in
let credential = passkey::register(&client_data_json, &attestation_object, &expected)?;
// later: find the credential by the answer's rawId, then
let signed_in = passkey::sign_in(&credential, &client_data_json, &authenticator_data, &signature, &expected)?;
// store signed_in.sign_count and signed_in.backed_up; the account is the one the credential was stored with
```

In the browser, ask with `attestation: "none"`, `userVerification: "required"` and the two algorithms of `passkey::ALGORITHMS`. This crate has no code for the page.

- **Use a challenge once.** Make 16 bytes or more with `crypto::random` for each request, keep them with the browser's session on the server, and forget them at the first answer, right or wrong. This crate does not remember challenges.
- **One credential, one account.** Refuse a registration whose `id` is stored already. At a sign-in check that the credential belongs to the account that was named, or to the one in `userHandle`.
- **`counter_stuck` is a hint.** The device's counter did not go up: the key may have been copied. Most synced passkeys always send 0, which is not reported. What to do about it is the app's choice.
- **User verification is on.** Turn it off (`user_verification: false`) only where the passkey is a second step after a password.
- **What is refused:** a page in another site's frame unless you list that site in `framed_by`, an origin that is not byte for byte in the list, and an answer without user presence, which also rules out a passkey made silently after a password sign-in (conditional create).
- **Not checked:** which make of device it is. An attestation with a certificate is refused, not read, and `aaguid` is only what the device says. Extension results are read past. Ed25519 keys are not taken: `crypto` has no Ed25519.
- **Keep another way in.** A lost device can be the only one with the key; `backed_up` tells whether it was copied to the person's other devices.

## Two-step sign in

An authenticator app and the server work out the same short number from a shared secret and the time. The server keeps the secret and the last step it accepted; the app holds the secret from a QR code that carries the link.

```rust
// turn it on: make a secret, show the link as a QR code, keep the secret once a first code is right
let secret = otp::generate_secret(otp::RECOMMENDED_SECRET)?;          // 20 bytes from the OS
let link = otp::uri("Example", "alice@example.com", &secret, &Totp::default())?;
// or show base32::encode(&secret) to be typed in

// sign in, after the password: the code, the time and the step stored for this person
match Totp::default().verify(&secret, form_code, now, otp::DEFAULT_WINDOW, stored_last_step)? {
    Some(step) => { /* store step as the new last_step, then sign in */ }
    None => { /* wrong, or used already: count the try, say "code not right" */ }
}
```

- **A code is used once.** `verify` returns the step that matched. Store it, and pass it back as `last_step`: a code of that step, or of an earlier one, is then refused, so a code that was seen on the wire or over a shoulder cannot be used again (RFC 6238, section 5.2). The store and its update have to be one step that two requests cannot both win (a database `UPDATE ... WHERE last_step < ?`), or the same code works twice.
- **The window.** A step is 30 seconds. `DEFAULT_WINDOW` (1) takes the step before and the one after as well, which forgives a clock up to 30 seconds off. A larger window gives an attacker more codes to hit with each guess: stay at 1 unless you have a reason.
- **Limit the tries.** A code of six digits has a million values. This crate does not count wrong codes: the caller must, per person, and lock or slow down after a few (RFC 4226, section 7.3).
- **A wrong code is `None`.** A code that is too short or too long, or has a letter, a space or any other character, is `None` like any wrong one; so is a code with a leading zero left out. `Err(Refused)` is for a call that cannot be right: a secret under 16 bytes, digits outside 6 to 8, a window over 10.
- **Hashes.** SHA-1 is what every app does, and some apps ignore `algorithm=` in the link and use SHA-1 whatever it says, so `Totp::default()` is SHA-1. Use SHA-256 or SHA-512 only for an app that you know reads it. HMAC-SHA-1 is not weakened by the collisions found in SHA-1, but SHA-1 is in `crypto` for this and nothing else.
- **Keep the secret secret.** The link holds it in base32; do not log it, and store the secret as you store a key (encrypted, or at least apart from the password hashes). `base32::decode` is strict, so remove spaces or dashes from a typed secret first.
- **Recovery codes** (for a lost phone) are not here: make them from `crypto::random` and store them as password hashes.

## What it is not

- **Not Argon2.** Passwords use PBKDF2-HMAC-SHA-256, which needs only the hash this stack already has. Argon2id is memory-hard and better against GPUs; it needs BLAKE2b and is open work. The stored text names its algorithm, so a second one can be added beside it.
- **HS256 only, for the server's own tokens.** `token` signs and reads with a shared key. `id_token` checks RS256 and ES256 but signs nothing, and EdDSA is not read. In `token`, a token with any other `alg`, with `none`, or with a `crit` header is refused.
- **Tested, not proved.** The tests are in `src/tests.rs` and the `tests.rs` of `jwk`, `id_token`, `discovery`, `providers`, `passkey` and `cbor` (`stack/test.sh auth`), with the vectors of RFC 7515 (appendices A.1 to A.3 and E), RFC 7517 (appendix A.1), the signed ID tokens of OpenID Connect Core 1.0 (appendix A), six of the registrations and sign-ins of WebAuthn Level 3 (section 16), all of RFC 4226 appendix D and RFC 6238 appendix B (the three hashes, each with its own seed), RFC 4648 section 10, and hashes from Python's `hashlib`. `stack/controls.py auth` plants a bug in each guard and requires that its test fails. No theorem covers any of it, and nothing checks by machine that the time it takes does not depend on secrets.
