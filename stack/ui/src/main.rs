//! `ui`: reads HTML on standard input and prints it as `markup!` source.
//! What the markup cannot carry as written is listed on standard error.
//!
//!     ui < page.html > page.rs

use std::io::Read;

fn main() {
    let mut html = String::new();
    if let Err(error) = std::io::stdin().read_to_string(&mut html) {
        eprintln!("ui: cannot read standard input: {error}");
        std::process::exit(1);
    }
    let translation = ui::html::to_markup(&html);
    print!("{}", translation.code);
    for flag in &translation.flags {
        eprintln!("ui: {flag:?}");
    }
}
