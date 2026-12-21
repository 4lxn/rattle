#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Tests antt-broken.sh itself, as antt-proofs-selftest.sh tests the gate of the proofs. It runs
# the gate against stand-ins for the checker that misbehave in known ways, and against proof
# folders that are wrong in known ways, and requires the gate to fail on each of them. No checker
# is needed, so this runs in the fast checks.
# Usage: antt-broken-selftest.sh
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

# The start of a checker's words for a statement that no longer holds. The backticks are part of
# the text and must not run anything.
# shellcheck disable=SC2016
refusal='src/Lib.antt:3:9: TypeMismatch: in `the-theorem`: expected type'
# shellcheck disable=SC2016
expected='in `the-theorem`'

# proofs_folder NAME
# Writes a folder with one project and one broken version of it, as the gate wants them.
proofs_folder() {
  mkdir -p "$work/$1/demo/src" "$work/$1/demo/broken/one"
  echo '{"name": "demo"}' > "$work/$1/demo/antt-project.json"
  printf 'first line\nthe sound line\nlast line\n' > "$work/$1/demo/src/Lib.antt"
  echo 'the sound line' > "$work/$1/demo/broken/one/find"
  echo 'the broken line' > "$work/$1/demo/broken/one/replace"
  printf '%s\n' "$expected" > "$work/$1/demo/broken/one/EXPECT"
}

# stand_in NAME STATUS TEXT
# Writes a fake checker. It answers with STATUS and TEXT when the file it is asked about holds
# the broken line in place of the sound one, and it accepts any other file. So the gate can pass
# only if it really wrote the change.
stand_in() {
  printf '%s\n' "$3" > "$work/$1.txt"
  cat > "$work/$1" << EOF
#!/usr/bin/env bash
if grep -q 'the broken line' src/Lib.antt && ! grep -q 'the sound line' src/Lib.antt; then
  cat "$work/$1.txt"
  exit $2
fi
exit 0
EOF
  chmod +x "$work/$1"
}

# expect CHECKER FOLDER pass|fail
expect() {
  local got=pass
  "$here/antt-broken.sh" "$work/$1" "$work/$2" > /dev/null 2>&1 || got=fail
  if [ "$got" != "$3" ]; then
    echo "error: with the stand-in '$1' and the folder '$2' the gate must $3, and it did not" >&2
    exit 1
  fi
  echo "ok: $1 on $2, the gate must $3"
}

stand_in sound 1 "$refusal"
stand_in accepts-everything 0 ""
stand_in refuses-for-another-reason 1 "src/Lib.antt:1:1: Parse: this is not the statement"
stand_in meets-a-limit 3 "$refusal"
stand_in wrong-call 2 ""

proofs_folder good
proofs_folder no-broken-version
rm -r "$work/no-broken-version/demo/broken"
proofs_folder no-expect
rm "$work/no-expect/demo/broken/one/EXPECT"
proofs_folder no-replace
rm "$work/no-replace/demo/broken/one/replace"
proofs_folder find-not-in-the-file
echo 'a line that the file does not have' > "$work/find-not-in-the-file/demo/broken/one/find"
proofs_folder find-twice-in-the-file
printf 'the sound line\nthe sound line\n' > "$work/find-twice-in-the-file/demo/src/Lib.antt"
proofs_folder second-line-not-said
# shellcheck disable=SC2016
echo 'in `another-theorem`' >> "$work/second-line-not-said/demo/broken/one/EXPECT"
mkdir -p "$work/empty"

expect sound good pass
expect accepts-everything good fail
expect refuses-for-another-reason good fail
expect meets-a-limit good fail
expect wrong-call good fail
expect sound no-broken-version fail
expect sound no-expect fail
expect sound no-replace fail
expect sound find-not-in-the-file fail
expect sound find-twice-in-the-file fail
expect sound second-line-not-said fail
expect sound empty fail

# The gate must leave the project as it found it, and leave no copy behind.
if ! grep -q 'the sound line' "$work/good/demo/src/Lib.antt"; then
  echo "error: the gate changed the file of the project" >&2
  exit 1
fi
if [ -n "$(find "$work/good" -maxdepth 1 -name '.broken.*')" ]; then
  echo "error: the gate left a copy of the project behind" >&2
  exit 1
fi
echo "ok: the project is as it was, and no copy is left"
echo "selftest: ok"
