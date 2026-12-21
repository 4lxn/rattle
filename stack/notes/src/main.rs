//! Runs the notes example: `notes [ADDRESS] [--tls CHAIN KEY]`, by default 0.0.0.0:8080 (the
//! port can also come from `PORT`, as container platforms set it). With `--tls` it speaks
//! HTTPS, with the certificate chain and the key read from those PEM files.
//!
//! `NOTES_DB` is the database file (default `notes.db` in the current
//! folder). `NOTES_KEY` is the key that signs cookies, 32 bytes or more; without
//! it a new key is made at each start, and everyone signs in again after a
//! restart. `NOTES_SECURE=1` says that a proxy ends TLS in front of the app
//! (with `--tls` the app knows it is secure).

use notes::store::Store;
use notes::Config;
use session::signed::Keys;
use std::net::TcpListener;
use std::path::PathBuf;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let options = match notes::parse_args(&args, std::env::var("PORT").ok().as_deref()) {
        Ok(options) => options,
        Err(message) => {
            eprintln!("notes: {message}");
            std::process::exit(2);
        }
    };
    let tls = match &options.tls {
        Some((chain, key)) => match https::Tls::from_pem_files(chain, key) {
            Ok(tls) => Some(tls),
            Err(error) => {
                eprintln!("notes: {error}");
                std::process::exit(1);
            }
        },
        None => None,
    };
    let path = PathBuf::from(std::env::var("NOTES_DB").unwrap_or_else(|_| "notes.db".into()));
    let key = match std::env::var("NOTES_KEY") {
        Ok(key) => key.into_bytes(),
        Err(_) => {
            eprintln!("notes: no NOTES_KEY, so sessions end when the program does");
            crypto::random::array::<32>().map_err(|e| e.to_string())?.to_vec()
        }
    };
    let keys = Keys::new(&[&key]).map_err(|e| format!("NOTES_KEY: {e:?}"))?;
    let store = Store::open(&path, notes::MAX_USERS, notes::MAX_NOTES)?;
    let listener = TcpListener::bind(&options.address)?;
    let behind_tls = std::env::var("NOTES_SECURE").is_ok_and(|v| v == "1");
    let scheme = if tls.is_some() { "https" } else { "http" };
    eprintln!("notes: listening on {scheme}://{}, database {}", options.address, path.display());
    notes::serve(listener, tls, Config::new(keys, behind_tls), store)
}
