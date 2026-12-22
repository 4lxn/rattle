#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Tests small-program.sh itself, as antt-broken-selftest.sh tests the gate of the broken versions.
# It runs the script in a small Rattle folder, with stand-ins for the compiler, for Bazel and for
# the programs. The script must succeed when they behave, and fail on every way of misbehaving that
# is named here, with the words that belong to it. No compiler is needed, so this runs in the fast
# checks.
# Usage: small-program-selftest.sh
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

programs=$work/rattle/tests/programs
source=$programs/cat/src/main.rt
mkdir -p "$programs/cat/src" "$programs/cat/specs" "$programs/cat/proofs" "$work/bin"
echo 'program_test(name = "cat")' > "$programs/cat/BUILD.bazel"
printf '%s\n' 'let written = write(bytes)?;' 'bytes = bytes.split_at(written).1;' > "$source"
cat > "$programs/variants.sh" << 'EOF'
check_dog() {
    fails dog 'a change to another program'
}
check_cat() {
    edit cat/src/main.rt 'one' 'two'
    proves cat 'a harmless change'
    fails cat 'a mistake' 'the reason'
    fails cat/vectored 'another mistake' 'the reason'
}
EOF
seq 1 30000 > "$work/compiler"
printf '{"compiler": {"sha256": "%s"}}\n' "$(sha256sum "$work/compiler" | cut -d' ' -f1)" > "$work/record.json"
echo '{"compiler": {"sha256": "of another compiler"}}' > "$work/other-record.json"

# The stand-in for Bazel. It decides by the source in the folder that it is asked about, so the
# script can succeed only if it really wrote the changes there. $MISBEHAVES names what it does wrong.
cat > "$work/bin/bazel" << 'EOF'
#!/usr/bin/env bash
set -eu
if [ "$1" = --version ]; then echo 'bazel 0'; exit 0; fi
label=${!#}
folder=${label#//}
folder=${folder%:*}

# refuse STATUS TEXT: ends as a build does when the compiler has an error.
refuse() {
  printf '%s\n' 'ERROR: BUILD.bazel:1:1: a step failed: (Exit 1)' "$2" '  where it is' 'Use --verbose_failures' >&2
  exit "$1"
}

if [ "$1" = test ]; then
  mkdir -p "bazel-testlogs/$folder/variants_test"
  {
    echo 'cat proves: a harmless change'
    echo 'cat fails:  a mistake'
    [ "$MISBEHAVES" = skips-a-change ] || echo 'cat/vectored fails:  another mistake'
  } > "bazel-testlogs/$folder/variants_test/test.log"
  [ "$MISBEHAVES" != fails-the-test ] || exit 3
  exit 0
fi

does='exec cat'
careless='cat 2> /dev/null || true'
reason='error: these do not join `drop count s` and the rest'
if grep -qF 'split_at(bytes.len())' "$folder/src/main.rt"; then
  if grep -qF 'proved = False' "$folder/BUILD.bazel"; then
    [ "$MISBEHAVES" != will-not-build-unproved ] || refuse 1 'error: no'
    [ "$MISBEHAVES" = loses-nothing ] || does=$careless
    [ "$MISBEHAVES" != fails-a-plain-test ] || does='head -c 100'
  else
    case $MISBEHAVES in
      accepts-everything) ;;
      refuses-for-another-reason) refuse 1 'error: this is something else' ;;
      says-it-second) refuse 1 "error: this is something else
$reason" ;;
      breaks-down) refuse 37 "$reason" ;;
      *) refuse 1 "$reason" ;;
    esac
  fi
else
  case $MISBEHAVES in
    refuses-everything) refuse 1 "$reason" ;;
    refuses-a-harmless-change) ! grep -qF _all "$folder/src/main.rt" || refuse 1 "$reason" ;;
    prints-more) does='echo more; cat' ;;
    copies-a-part) does='head -c 4096' ;;
    proves-a-careless-program) does=$careless ;;
  esac
fi
mkdir -p "bazel-bin/$folder"
rm -f "bazel-bin/$folder/cat"
printf '#!/bin/sh\n%s\n' "$does" > "bazel-bin/$folder/cat"
chmod 555 "bazel-bin/$folder/cat"
if [ "$1" = run ]; then exec "bazel-bin/$folder/cat"; fi
EOF
chmod +x "$work/bin/bazel"

# expect CASE MISBEHAVES [TEXT [RECORD]]: runs a case of the script with the stand-ins. It must
# succeed, or with a TEXT it must fail and say that. It must leave no changed copy behind.
expect() {
  local status=0
  MISBEHAVES=$2 PATH=$work/bin:$PATH "$here/small-program.sh" \
    "$1" "$work/compiler" "$work/out" "$work/rattle" "$work/${4:-record.json}" > "$work/said" 2>&1 || status=$?
  if [ -z "${3:-}" ] && [ "$status" -ne 0 ]; then
    cat "$work/said" >&2
    echo "error: with the stand-in '$2' the case '$1' must succeed, and it did not" >&2
    exit 1
  fi
  if [ -n "${3:-}" ] && { [ "$status" -eq 0 ] || ! grep '^error: ' "$work/said" | grep -qF "$3"; }; then
    cat "$work/said" >&2
    echo "error: with the stand-in '$2' the case '$1' must fail and say '$3', and it ended with status $status" >&2
    exit 1
  fi
  if [ -n "$(find "$programs" -maxdepth 1 -name 'guizo_cat_*')" ]; then
    echo "error: with the stand-in '$2' the case '$1' left a changed copy behind" >&2
    exit 1
  fi
  echo "ok: $1 with $2, the script must ${3:+fail and say: }${3:-succeed}"
}

expect program nothing
expect program prints-more 'did not print the text'
expect program copies-a-part 'did not copy a large file'
expect program proves-a-careless-program 'the proved program must end with status 1'
expect program refuses-everything 'was not proved, or did not run'
expect program refuses-a-harmless-change 'refused with a change that keeps its meaning'
expect program accepts-everything 'ended with 0'
expect program breaks-down 'ended with 37'
expect program refuses-for-another-reason 'the first error does not say'
expect program says-it-second 'the first error does not say'
expect program will-not-build-unproved 'was not built without a proof'
expect program loses-nothing 'must end with status 0 and 1024 bytes'
expect program fails-a-plain-test 'did not copy a small file'
expect program nothing 'the record of the compiler says' other-record.json
expect variants nothing
expect variants skips-a-change 'tried 2 changes, and its file has 3'
expect variants fails-the-test 'the test of upstream did not pass'

# The page of a run that went well has the three things that a reader comes for.
expect program nothing
for text in hello '-bytes = bytes.split_at(written).1;' '+bytes = bytes.split_at(bytes.len()).1;' 'error: these do not join'; do
  if ! grep -qF -- "$text" "$work/out/summary.md"; then
    echo "error: the page of the run does not have this text: $text" >&2
    exit 1
  fi
done
echo "ok: the page of the run has the text, the mistake and the first error"

# The text to change must stand once in the program, or the change would not be the one meant.
echo 'bytes = bytes.split_at(written).1;' >> "$source"
expect program nothing 'must have this text exactly once'
echo 'nothing to change' > "$source"
expect program nothing 'must have this text exactly once'
echo "selftest: ok"
