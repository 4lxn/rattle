//! Runs the notes example: `notes [ADDRESS] [--tls CHAIN KEY]`, by default 0.0.0.0:8080 (the
//! port can also come from `PORT`, as container platforms set it). With `--tls` it speaks
//! HTTPS, with the certificate chain and the key read from those PEM files.

use std::net::TcpListener;
use std::sync::{Arc, Mutex};

fn main() -> std::io::Result<()> {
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
    let listener = TcpListener::bind(&options.address)?;
    let scheme = if tls.is_some() { "https" } else { "http" };
    eprintln!("notes: listening on {scheme}://{}", listener.local_addr()?);
    notes::serve(listener, Arc::new(Mutex::new(Vec::new())), tls)
}
