#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Tests antt-proofs.sh itself, as antt-smoke-selftest.sh tests the smoke test. It runs the gate
# against stand-ins for the checker that misbehave in known ways, and against proof folders that
# are wrong in known ways, and requires the gate to fail on each of them. No checker is needed, so
# this runs in the fast checks.
# Usage: antt-proofs-selftest.sh
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

# The start of a checker's words for a false statement. The backticks are part of the text and
# must not run anything.
# shellcheck disable=SC2016
refusal='src/Lib.antt:3:9: TypeMismatch: in `the-false-one`: expected type'
# shellcheck disable=SC2016
expected='TypeMismatch: in `the-false-one`'

# proofs_folder NAME
# Writes a folder with one project and its false twin, as the gate wants them.
proofs_folder() {
  mkdir -p "$work/$1/demo/src" "$work/$1/demo/false-twin/src"
  echo '{"name": "demo"}' > "$work/$1/demo/antt-project.json"
  echo '{"name": "demo_false"}' > "$work/$1/demo/false-twin/antt-project.json"
  printf '%s\n' "$expected" > "$work/$1/demo/false-twin/EXPECT"
}

# stand_in NAME STATUS_ON_PROOF STATUS_ON_TWIN TEXT_ON_TWIN
# Writes a fake checker that answers by the folder it is called in.
stand_in() {
  printf '%s\n' "$4" > "$work/$1.txt"
  cat > "$work/$1" <<EOF
#!/usr/bin/env bash
case \$PWD in
  */false-twin) cat "$work/$1.txt"; exit $3 ;;
  */demo) exit $2 ;;
esac
exit 2
EOF
  chmod +x "$work/$1"
}

# expect CHECKER FOLDER pass|fail
expect() {
  local got=pass
  "$here/antt-proofs.sh" "$work/$1" "$work/$2" > /dev/null 2>&1 || got=fail
  if [ "$got" != "$3" ]; then
    echo "error: with the stand-in '$1' and the folder '$2' the gate must $3, and it did not" >&2
    exit 1
  fi
  echo "ok: $1 on $2, the gate must $3"
}

stand_in sound 0 1 "$refusal"
stand_in accepts-everything 0 0 ""
stand_in refuses-everything 1 1 "$refusal"
stand_in refuses-for-another-reason 0 1 "src/Lib.antt:1:1: Parse: this is not the false statement"
stand_in meets-a-limit 0 3 "$refusal"
stand_in wrong-call 2 2 ""

proofs_folder good
proofs_folder no-twin
rm -r "$work/no-twin/demo/false-twin"
proofs_folder no-expect
rm "$work/no-expect/demo/false-twin/EXPECT"
proofs_folder with-axioms
echo '{"name": "demo", "axioms": ["anything"]}' > "$work/with-axioms/demo/antt-project.json"
proofs_folder twin-with-axioms
echo '{"name": "demo_false", "axioms": ["anything"]}' \
  > "$work/twin-with-axioms/demo/false-twin/antt-project.json"
mkdir -p "$work/empty"

expect sound good pass
expect accepts-everything good fail
expect refuses-everything good fail
expect refuses-for-another-reason good fail
expect meets-a-limit good fail
expect wrong-call good fail
expect sound no-twin fail
expect sound no-expect fail
expect sound with-axioms fail
expect sound twin-with-axioms fail
expect sound empty fail
echo "selftest: ok"
