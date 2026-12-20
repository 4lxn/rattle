//! `ui`: tools for markup, reading standard input and writing standard output.
//!
//!     ui < page.html > page.rs     HTML as `markup!` source; what the markup
//!                                  cannot carry is listed on standard error
//!     ui fmt < page.rs > page.rs   every `markup!` in a Rust file laid out;
//!                                  invocations left as written are listed

use std::io::Read;

fn main() {
    let mut input = String::new();
    if let Err(error) = std::io::stdin().read_to_string(&mut input) {
        eprintln!("ui: cannot read standard input: {error}");
        std::process::exit(1);
    }
    match std::env::args().nth(1).as_deref() {
        None | Some("html") => {
            let translation = ui::html::to_markup(&input);
            print!("{}", translation.code);
            for flag in &translation.flags {
                eprintln!("ui: {flag:?}");
            }
        }
        Some("fmt") => {
            let formatted = ui::format::format(&input);
            print!("{}", formatted.text);
            for line in &formatted.skipped {
                eprintln!("ui: line {line}: markup! left as written");
            }
        }
        Some(other) => {
            eprintln!("ui: unknown command {other:?}; use `html` (the default) or `fmt`");
            std::process::exit(2);
        }
    }
}
