#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Tests antt-smoke.sh itself. It runs the smoke test against stand-ins for the checker that
# misbehave in known ways, and requires the smoke test to fail on each of them. A gate that has
# never been seen to fail is not trusted. No checker is needed, so this runs in the fast checks.
# Usage: antt-smoke-selftest.sh
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

# stand_in NAME STATUS_ON_ACCEPT STATUS_ON_REJECT TEXT_ON_REJECT
# Writes a fake checker that answers by the folder it is called in.
stand_in() {
  printf '%s\n' "$4" > "$work/$1.txt"
  cat > "$work/$1" <<EOF
#!/usr/bin/env bash
case \$PWD in
  */accept) exit $2 ;;
  */reject) cat "$work/$1.txt"; exit $3 ;;
esac
exit 2
EOF
  chmod +x "$work/$1"
}

# expect NAME pass|fail
expect() {
  local got=pass
  "$here/antt-smoke.sh" "$work/$1" > /dev/null 2>&1 || got=fail
  if [ "$got" != "$2" ]; then
    echo "error: with the stand-in '$1' the smoke test must $2, and it did not" >&2
    exit 1
  fi
  echo "ok: $1, the smoke test must $2"
}

# The start of the checker's own words for the false statement, as a real run printed them. The
# backticks are part of the text and must not run anything.
# shellcheck disable=SC2016
refusal='src/Lib.antt:8:16: TypeMismatch: in `two-plus-two`: expected type'

stand_in sound 0 1 "$refusal"
stand_in accepts-everything 0 0 ""
stand_in refuses-everything 1 1 "$refusal"
stand_in refuses-for-another-reason 0 1 "src/Lib.antt:1:1: Parse: this is not the false statement"
stand_in meets-a-limit 0 3 "$refusal"
stand_in wrong-call 2 2 ""

expect sound pass
expect accepts-everything fail
expect refuses-everything fail
expect refuses-for-another-reason fail
expect meets-a-limit fail
expect wrong-call fail
echo "selftest: ok"
