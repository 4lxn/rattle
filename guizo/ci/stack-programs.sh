#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Asks three things of guizo/stack that its own tests do not:
#
# - The example of the page builds with the published compiler and with rustc, and says the same with both.
# - guizo/ci/stack.sh notices a test that fails, a crate that does not build, and a test that prints a line which
#   looks like a result.
# - Each program of guizo/stack/missing, which shows what the compiler lacks, still ends as its first lines say.
#   When the compiler learns one, this fails, and the program goes away with its row on the page.
#
# Usage: stack-programs.sh TOOLCHAIN NEW_OUTPUT_FOLDER
set -euo pipefail

usage="usage: stack-programs.sh TOOLCHAIN NEW_OUTPUT_FOLDER"
here=$(cd "$(dirname "$0")" && pwd)
stack=$(realpath "$here/../stack")
GUIZO_HOME=$(realpath -e "${1:?$usage}")
export GUIZO_HOME
[ ! -e "${2:?$usage}" ] || { echo "error: there is something at $2 already" >&2; exit 2; }
mkdir -p "$2"
out=$(realpath "$2")
work=$(mktemp -d)
failures=0
fail() {
  echo "error: $*" >&2
  failures=$((failures + 1))
}

# ---- the example ----------------------------------------------------------------------------------------
"$stack/build.sh" "$stack/examples/csv_to_json.rs" "$work/guizo" csv json
for name in csv json; do
  rustc --edition 2024 --crate-type rlib --crate-name "$name" "$stack/$name/src/lib.rs" -o "$work/lib$name.rlib"
done
rustc --edition 2024 --extern "csv=$work/libcsv.rlib" --extern "json=$work/libjson.rlib" "$stack/examples/csv_to_json.rs" -o "$work/rust"

# says NAME STATUS INPUT WANTED: both programs must end with the status, and print the wanted text.
says() {
  local name=$1 kind status
  for kind in guizo rust; do
    status=0
    printf '%b' "$3" | "$work/$kind" > "$out/$name.$kind.out" 2>&1 || status=$?
    [ "$status" = "$2" ] || fail "$name, $kind: it ended with $status, and not with $2"
    printf '%b' "$4" | cmp - "$out/$name.$kind.out" || fail "$name, $kind: it printed something else"
  done
}
says records 0 'name,said\nAna,"yes, ""now"""\nJosé,\n' '{"name":"Ana","said":"yes, \\"now\\""}\n{"name":"José","said":""}\n'
says no-last-line-break 0 'a,b\r\n1,2' '{"a":"1","b":"2"}\n'
says open-quote 1 'a,b\n1,"2\n' 'csv_to_json: line 3: UnterminatedQuote\n'
says one-name-twice 1 'a,a\n1,2\n' 'csv_to_json: record 1: two columns are called a\n'
says too-few 1 'a,b\n1,2\n3\n' 'csv_to_json: record 2: 1 fields under 2 columns\n'

# ---- the script that judges the crates ------------------------------------------------------------------
mkdir -p "$work"/crates/{good,bad,broken}/src
cat > "$work/crates/good/src/lib.rs" << 'END'
#[test]
fn passes() {
    println!("FAILED good::passes: no");
}
#[test]
#[should_panic(expected = "wanted")]
fn panics() {
    panic!("this is wanted");
}
END
cat > "$work/crates/bad/src/lib.rs" << 'END'
#[test]
fn fails() {
    println!("ok bad::fails");
    assert_eq!(1 + 1, 3);
}
END
echo 'pub fn number() -> u32 { "no" }' > "$work/crates/broken/src/lib.rs"
printf '%s\n' good:good: > "$work/good.txt"
printf '%s\n' good:good: bad:bad:good broken:broken: > "$work/all.txt"
"$here/stack.sh" "$GUIZO_HOME" "$work/crates" "$work/good.txt" "$out/good" > "$out/good.txt" 2>&1 ||
  fail "stack.sh refused a crate whose tests pass"
if "$here/stack.sh" "$GUIZO_HOME" "$work/crates" "$work/all.txt" "$out/all" > "$out/all.txt" 2>&1; then
  fail "stack.sh took a crate with a test that fails, and one that does not build"
fi
for wanted in "with the compiler of Guizo, bad::fails: panicked" "with rustc, bad::fails fails" \
  "broken with guizo: library refused" "broken with rust: library refused"; do
  grep -qF "$wanted" "$out/all/problems.txt" || fail "stack.sh does not say: $wanted"
done
! grep -q good "$out/all/problems.txt" || fail "stack.sh complains of the crate whose tests pass"

# ---- what the compiler lacks ----------------------------------------------------------------------------
for program in "$stack"/missing/*.rs; do
  name=$(basename "$program" .rs)
  rustc --edition 2024 "$program" -o "$work/$name.rust"
  "$work/$name.rust" 2> "$out/$name.rust.err" || fail "$name does not end well with rustc"
  says=$(sed -n 's/^\/\/ Guizo says: //p' "$program")
  ends=$(sed -n 's/^\/\/ Guizo ends with: //p' "$program")
  if [ -n "$says" ]; then
    if "$stack/build.sh" "$program" "$work/$name.guizo" > "$out/$name.guizo.err" 2>&1; then
      fail "the compiler takes $name now: take it out of guizo/stack/missing"
    elif ! grep -qF -- "$says" "$out/$name.guizo.err"; then
      fail "$name was refused, and not with: $says"
      cat "$out/$name.guizo.err" >&2
    fi
  else
    status=0
    "$stack/build.sh" "$program" "$work/$name.guizo" > "$out/$name.guizo.err" 2>&1 || fail "$name does not build"
    "$work/$name.guizo" >> "$out/$name.guizo.err" 2>&1 || status=$?
    [ "$status" = "${ends:?$name does not say how it ends}" ] || fail "$name ended with $status, and not with $ends"
  fi
  echo "missing/$name: $(grep -m1 '^error\|^panicked' "$out/$name.guizo.err" || true)"
done

[ "$failures" = 0 ] || { echo "$failures thing(s) went wrong" >&2; exit 1; }
echo "The example, the script and the list of what is missing are as they say."
