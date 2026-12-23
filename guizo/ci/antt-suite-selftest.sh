#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Tests guizo/ci/antt-suite.sh in a small repository of its own, with a stand-in for cargo that behaves
# or misbehaves as each case asks. Nothing is built, so this is one of the fast checks.
# Usage: antt-suite-selftest.sh
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

repo=$work/repo
mkdir -p "$repo/guizo/ci" "$repo/antt" "$work/bin"
cp "$here/antt-suite.sh" "$repo/guizo/ci/"
cat > "$work/record.json" << 'END'
{"suites": {"fork": {"passed": 5}, "base": {"passed": 4}}}
END

git -C "$repo" init -q
commit() {
  printf 'channel = "a-channel"\n' > "$repo/antt/rust-toolchain.toml"
  printf '%s\n' "$1" > "$repo/antt/whose.txt"
  git -C "$repo" add antt
  git -C "$repo" -c user.name=t -c user.email=t@example.com commit -q -m "$1"
}
commit "the base"
git -C "$repo" tag rattle-base-3237c149
commit "the fork"
# What nobody committed is not what is tested.
echo "a change by hand" > "$repo/antt/whose.txt"

# cargo test --no-run builds, and without it cargo runs two programs of tests.
cat > "$work/bin/cargo" << 'END'
#!/usr/bin/env bash
case " $* " in
  *" --no-run "*)
    [ "$CASE" != unbuilt ] || { echo "error[E0308]: mismatched types"; exit 101; }
    exit 0 ;;
esac
cat whose.txt
[ "$CASE" != slow ] || { sleep 60; exit 0; }
last="ok. 2 passed; 0 failed; 1 ignored"
status=0
case $CASE in
  failing) last="FAILED. 1 passed; 1 failed; 1 ignored"; status=101 ;;
  # As many pass as the record says, so nothing but the count of failures tells.
  quiet) last="FAILED. 2 passed; 1 failed; 1 ignored" ;;
  fewer) last="ok. 1 passed; 0 failed; 1 ignored" ;;
  broken) last="ok. 2 passed; 0 failed; 1 ignored"; status=101 ;;
esac
[ "$CASE" != none ] || exit 0
echo "test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.10s"
[ "$last" = "${last#FAILED}" ] || echo "test a_test ... FAILED"
echo "test result: $last; 0 measured; 0 filtered out; finished in 0.10s"
exit "$status"
END
printf '#!/usr/bin/env bash\nexit 0\n' > "$work/bin/rustup"
printf '#!/usr/bin/env bash\necho "rustc of the selftest"\n' > "$work/bin/rustc"
chmod +x "$work/bin/"*

failures=0
# run WHAT CASE SUITE WANTED TEXT: the script ends with the status that is wanted (0, or 1 for any
# other) and prints TEXT.
run() {
  local status=0
  CASE=$2 ANTT_SUITE_LIMIT=2s PATH="$work/bin:$PATH" \
    "$repo/guizo/ci/antt-suite.sh" "$3" "$work/out" "$work/record.json" > "$work/printed" 2>&1 || status=1
  if [ "$status" = "$4" ] && grep -qF -- "$5" "$work/printed"; then
    echo "ok: $1"
  else
    echo "FAILED: $1 (status $status)"
    sed 's/^/    /' "$work/printed"
    failures=$((failures + 1))
  fi
}
# holds WHAT FILE TEXT: the last run left a file with that line.
holds() {
  if grep -qxF -- "$3" "$work/out/$2"; then
    echo "ok: $1"
  else
    echo "FAILED: $1"
    failures=$((failures + 1))
  fi
}

run "every test passes" good fork 0 "every test passed: 5, and the record has 5"
holds "the counts are added up" facts.tsv "ignored"$'\t'"1"
holds "the sources are those of the commit" tests.log "the fork"
run "the base has its own count" good base 0 "every test passed: 5, and the record has 4"
holds "the sources are those of the base" tests.log "the base"
run "a test fails" failing fork 1 "test a_test ... FAILED"
run "a test fails and cargo does not say so" quiet fork 1 "error: a test failed, and cargo ended with 0"
run "a test is gone" fewer fork 1 "error: 4 tests passed, and the record has 5"
run "no test runs" none fork 1 "error: 0 tests passed, and the record has 5"
run "cargo fails with no test that failed" broken fork 1 "error: cargo ended with 101"
run "the tests do not build" unbuilt fork 1 "error: the tests did not build"
run "the tests take too long" slow fork 1 "error: cargo ended with 124"
run "there is no such suite" good other 1 "usage: antt-suite.sh fork|base OUTPUT_FOLDER [RECORD]"

if [ "$failures" != 0 ]; then
  echo "$failures case(s) failed" >&2
  exit 1
fi
echo "antt-suite.sh does what it says in every case"
