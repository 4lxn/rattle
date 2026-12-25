#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Asks of `guizo test`, `bench`, `coverage` and `fuzz`, and of the other commands of `cargo guizo`, what
# guizo/cargo/README.md says that they do, with a real compiler on two small projects: a program as
# `guizo new` makes it, and a package with a library. Some of them have to fail: a test that is wrong, a
# program that does not compile, and a mistake that the tests do not see and the proof does.
#
# Each command runs with nothing of the caller in its environment. What it printed goes to OUTPUT/NAME.txt,
# and one line for each goes to OUTPUT/cases.tsv: the name, the command, the exit status that it has to
# have, the one that it had, and the verdict.
#
# Usage: cargo.sh INSTALLATION OUTPUT_FOLDER
# INSTALLATION is a folder that guizo/toolchain/install.sh made, with cargo-guizo in its bin.
set -euo pipefail

usage="usage: cargo.sh INSTALLATION OUTPUT_FOLDER"
home=$(realpath "${1:?$usage}")
root=$(git -C "$(dirname "${BASH_SOURCE[0]}")" rev-parse --show-toplevel)
mkdir -p "${2:?$usage}"
out=$(realpath "$2")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/home" "$work/bin"
ln -s "$home/bin/guizo" "$work/bin/guizo"
ln -s "$home/bin/cargo-guizo" "$work/bin/cargo-guizo"
failures=0
rm -f "$out/cases.tsv"

# try NAME STATUS WORD... [== TEXT...]: runs the words in the current folder. They have to end with the
# status, and print each of the texts.
try() {
  local name=$1 wanted=$2 status=0 verdict=ok text words=()
  shift 2
  while (($#)) && [ "$1" != == ]; do
    words+=("$1")
    shift
  done
  [ $# = 0 ] || shift
  echo "\$ ${words[*]}" > "$out/$name.txt"
  env -i HOME="$work/home" PATH="$work/bin:/usr/bin:/bin" LANG=C.UTF-8 PYTHONUNBUFFERED=1 "${words[@]}" >> "$out/$name.txt" 2>&1 || status=$?
  # The folder of this run says nothing to a reader.
  sed -i "s|$work|/work|g; s|$home|~/.guizo|g; s|$root|CHECKOUT|g" "$out/$name.txt"
  [ "$status" = "$wanted" ] || verdict="the status is $status"
  for text; do
    grep -qF -- "$text" "$out/$name.txt" || verdict="$verdict, and it does not say: $text"
  done
  printf '%s\t%s\t%s\t%s\t%s\n' "$name" "$(sed -n '1s/^. //p' "$out/$name.txt")" "$wanted" "$status" "$verdict" >> "$out/cases.tsv"
  echo "== $name: $verdict"
  if [ "$verdict" != ok ]; then
    tail -n 60 "$out/$name.txt"
    failures=$((failures + 1))
  fi
}

no_proof='nothing was proved'

# --- A program as `guizo new` makes it, with two tests.
cd "$work"
try new 0 guizo new change
try no-tests 1 guizo test change == 'there is no test in'
cat >> change/src/main.rt << 'END'

#[cfg(test)]
mod tests {
    use super::change;

    #[test]
    fn a_note_of_twenty() {
        assert!(change(1250, 2000) == 750);
    }

    #[test]
    fn the_exact_price() {
        assert!(change(1250, 1250) == 0);
    }
}
END
try test 0 guizo test change == 'test result: ok. 2 passed; 0 failed' "$no_proof"
try test-filter 0 guizo test change exact == '1 passed; 0 failed; 0 ignored; 1 filtered out'
try test-nothing-matches 1 guizo test change nothing-like-this == 'no test here matches'
try coverage-test 0 guizo coverage change --test == 'src/main.rt' 'Total' "$no_proof"
try coverage 0 guizo coverage change == '750' 'Total' "$no_proof"
try prove 0 guizo prove change == 'change is proved'

# A test that is wrong: the command has to say so with its status.
cp -r change wrong
sed -i 's/change(1250, 1250) == 0/change(1250, 1250) == 1/' wrong/src/main.rt
try test-fails 101 guizo test wrong == 'the_exact_price ... FAILED' '1 passed; 1 failed' 'error: 1 test failed'
try coverage-test-fails 101 guizo coverage wrong --test == '1 passed; 1 failed'

# A mistake that both tests pass: with less than 10.00 paid too much, nothing comes back wrong.
cp -r change mistake
sed -i 's/    paid - price$/    if paid - price > 1000 { 1000 } else { paid - price }/' mistake/src/main.rt
grep -q 'paid - price > 1000' mistake/src/main.rt
try mistake-test 0 guizo test mistake == 'test result: ok. 2 passed; 0 failed' "$no_proof"
try mistake-prove 1 guizo prove --name change mistake == 'nothing_is_kept' 'is refused'

# More is asked than was paid. The contract forbids that, no test looks at the contract, and in a program
# that was not proved the subtraction goes below zero and nothing stops it.
cp -r change forbidden
sed -i 's/change(1250, 1250) == 0/change(2000, 1250) > 1000000/' forbidden/src/main.rt
try forbidden-test 0 guizo test forbidden == 'test result: ok. 2 passed; 0 failed' "$no_proof"

# A program that does not compile.
cp -r change broken
sed -i 's/change(1250, 1250) == 0/change(1250) == 0/' broken/src/main.rt
try test-broken 101 guizo test broken == 'could not compile'

# The same commands from a checkout, with an installation that does not have them: the one that GUIZO_HOME
# names, or the one in ~/.guizo.
cd change
try checkout-test 0 env GUIZO_HOME="$home" "$root/guizo/cargo/cargo-guizo" test == '2 passed; 0 failed' "$no_proof"
try checkout-coverage 0 env GUIZO_HOME="$home" "$root/guizo/cargo/cargo-guizo" coverage --test == 'Total' "$no_proof"
try checkout-nothing 1 "$root/guizo/cargo/cargo-guizo" test
ln -s "$home" "$work/home/.guizo"
try checkout-test-home 0 "$root/guizo/cargo/cargo-guizo" test == '2 passed; 0 failed'
rm "$work/home/.guizo"
cd "$work"

# --- A package with a library, a program, and the folders that Cargo has names for.
mkdir -p fare/src fare/app/src fare/tests fare/benches fare/examples fare/fuzz/fuzz_targets
cat > fare/Rattle.json << 'END'
{
  "name": "fare",
  "version": "0.1.0",
  "crates": {
    "fare": {"path": ".", "deps": ["std"]},
    "fareapp": {"path": "app", "deps": ["std", "fare"]}
  }
}
END
cat > fare/src/lib.rt << 'END'
//! What a ride costs.
#![dialect(Rust)]

/// The price of a ride in cents: 4.50, and 0.75 for each stop after the third.
///
/// ```
/// assert!(fare::price(2) == 450);
/// assert!(fare::price(5) == 600);
/// ```
pub fn price(stops: u32) -> u32 {
    if stops <= 3 {
        return 450;
    }
    450 + (stops - 3) * 75
}

/// The number of stops in a text such as `12 stops`.
pub fn stops_in(text: &[u8]) -> Option<u32> {
    let mut number: u32 = 0;
    let mut read = 0;
    while read < text.len() && text[read] >= b'0' && text[read] <= b'9' {
        number = number * 10 + (text[read] - b'0') as u32;
        read += 1;
    }
    if read == 0 || text[read] != b' ' {
        return None;
    }
    Some(number)
}

#[cfg(test)]
mod tests {
    use super::{price, stops_in};

    #[test]
    fn a_short_ride() {
        assert!(price(1) == 450);
    }

    #[test]
    fn a_long_ride() {
        assert!(price(10) == 975);
    }

    #[test]
    fn a_number_before_a_word() {
        assert!(stops_in(b"12 stops") == Some(12));
    }

    #[test]
    #[should_panic]
    fn too_many_stops() {
        price(4000000000);
    }
}
END
cat > fare/app/src/main.rt << 'END'
fn main() {
    println!("{}", fare::price(5));
}
END
cat > fare/tests/prices.rt << 'END'
fn main() {
    let mut stops = 0;
    while stops < 50 {
        assert!(fare::price(stops) <= fare::price(stops + 1));
        stops += 1;
    }
}
END
cat > fare/benches/many.rt << 'END'
fn main() {
    let mut total: u64 = 0;
    let mut stops = 0;
    while stops < 100000 {
        total += fare::price(stops % 100) as u64;
        stops += 1;
    }
    assert!(total > 0);
}
END
cat > fare/fuzz/fuzz_targets/number.rt << 'END'
fn main() {
    let path = std::env::args().nth(1).unwrap();
    let text = std::fs::read(path).unwrap();
    fare::stops_in(&text);
}
END
cd fare
try package-test 0 guizo test == '4 passed; 0 failed' 'test tests/prices.rt ... ok' '1 passed; 0 failed' "$no_proof"
try package-test-cargo 0 cargo-guizo guizo test long == '1 passed; 0 failed'
try package-coverage 0 guizo coverage --test --counts == 'src/lib.rt'
try package-coverage-lcov 0 guizo coverage --lcov ran.info == '600'
grep -q '^SF:' ran.info
try bench 0 guizo bench --sample-size 10 --warm-up-time 0 == 'many' 'time:' "$no_proof"
try checkout-bench 0 env GUIZO_HOME="$home" "$root/guizo/cargo/cargo-guizo" bench --sample-size 10 --warm-up-time 0 == 'time:'
try bench-again 0 guizo bench --sample-size 10 --warm-up-time 0 == 'change:'
# A text that is only a number has nothing at the place that the function looks at next. No test tried one.
try fuzz 101 guizo fuzz run number --seed 1 --max-len 24 --max-total-time 300 == 'panicked'
try checkout-fuzz 0 env GUIZO_HOME="$home" "$root/guizo/cargo/cargo-guizo" fuzz run number --seed 1 --runs 20 == 'Done 20 runs' "$no_proof"
try fuzz-list 0 guizo fuzz list == number
try build 0 cargo-guizo build == 'Finished' "$no_proof"
try build-release 0 cargo-guizo build --release == '[optimized]' "$no_proof"
try run 0 cargo-guizo run == '600' "$no_proof"
try check 0 cargo-guizo check == "$no_proof"
try pack 0 cargo-guizo pack == 'fare-0.1.0.zip'
sed -i 's/450 + (stops - 3) \* 75/449 + (stops - 3) * 75/' src/lib.rt
try package-test-fails 101 guizo test == 'a_long_ride ... FAILED'
sed -i 's/assert!(price(10) == 975);/assert!(price(10) > 0);/' src/lib.rt
try package-doc-test-fails 101 guizo test == 'Doc-tests fare' 'FAILED'

# --- A program with that package, from a folder and from an archive. No address is asked.
cd "$work"
sha=$(sha256sum fare/fare-0.1.0.zip | cut -d ' ' -f 1)
try package-new 0 cargo-guizo new ride == 'Created'
cd ride
try add-path 0 cargo-guizo add --path ../fare == 'added fare 0.1.0'
try tree 0 cargo-guizo tree == 'fare v0.1.0'
try metadata 0 cargo-guizo metadata --pretty == '"format_version": 1'
try add-archive 0 cargo-guizo add "file://$work/fare/fare-0.1.0.zip" == "$sha"
try lock 0 cargo-guizo lock
try lock-locked 0 cargo-guizo lock --locked
try vendor 0 cargo-guizo vendor == '"path": "vendor/fare"'
jq '.crates.ride.deps = ["std", "fare"]' Rattle.json > "$work/manifest" && cp "$work/manifest" Rattle.json
sed -i 's/double(21)/fare::price(5)/; s/Twice 21 is/Five stops cost/' src/main.rt
try run-with-package 0 cargo-guizo run --offline == 'Five stops cost 600'
try remove 0 cargo-guizo remove fare == 'removing fare'
jq '.crates.ride.deps = ["std"]' Rattle.json > "$work/manifest" && cp "$work/manifest" Rattle.json
sed -i 's/fare::price(5)/double(21)/; s/Five stops cost/Twice 21 is/' src/main.rt
try toolchain-link 0 cargo-guizo toolchain link other "$home" == 'linked the toolchain other'
try toolchain-which 0 cargo-guizo +other toolchain which == '/bin/rattle'
try run-with-toolchain 0 cargo-guizo +other run == 'Twice 21 is'
try no-index 1 cargo-guizo search json == 'Guizo has no package index'

{
  echo "| Case | Command | Ends with | Verdict |"
  echo "|---|---|---|---|"
  awk -F '\t' '{ printf "| %s | `%s` | %s | %s |\n", $1, $2, $4, $5 }' "$out/cases.tsv"
} > "$out/summary.md"
echo "$(wc -l < "$out/cases.tsv") cases, $failures not as they have to be"
[ "$failures" = 0 ]
