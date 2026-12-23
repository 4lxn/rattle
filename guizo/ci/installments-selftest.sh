#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Tests installments.sh itself, as small-program-selftest.sh tests the script of the small program.
# It runs the script on a copy of the examples, with stand-ins for the compiler, for Bazel and for
# the program. The script must succeed when they behave, and fail on every way of misbehaving that is
# named here, with the words that belong to it. The two changes are the real ones, so this also sees
# whether they still fit the program. No compiler is needed, so this runs in the fast checks.
# Usage: installments-selftest.sh
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

examples=$work/guizo/examples
mkdir -p "$work/guizo" "$work/rattle" "$work/bin"
cp -r "$here/../examples" "$examples"
seq 1 30000 > "$work/compiler"
printf '{"compiler": {"sha256": "%s"}}\n' "$(sha256sum "$work/compiler" | cut -d' ' -f1)" > "$work/record.json"
echo '{"compiler": {"sha256": "of another compiler"}}' > "$work/other-record.json"

# The stand-in for the program. It adds $more to each of the first parts, and $first to the first one.
cat > "$work/program" << 'EOF'
[ $# -eq 2 ] && [ "$2" -gt 0 ] || exit "$refusal"
for ((i = 0; i < $2; i++)); do
  part=$(($1 / $2 + (i < $1 % $2 ? more : 0) + (i == 0 ? first : 0)))
  printf '%d.%02d\n' $((part / 100)) $((part % 100))
done
EOF

# The stand-in for Bazel. It decides by the source in the folder that it is asked about, so the
# script can succeed only if it really wrote the changes there. $MISBEHAVES names what it does wrong.
cat > "$work/bin/bazel" << 'EOF'
#!/usr/bin/env bash
set -eu
if [ "$1" = --version ]; then echo 'bazel 0'; exit 0; fi
folder=${2#//}
folder=${folder%:*}

# refuse STATUS TEXT: ends as a build does when the compiler has an error.
refuse() {
  printf '%s\n' 'ERROR: BUILD.bazel:1:1: a step failed: (Exit 1)' "$2" '  where it is' 'Use --verbose_failures' >&2
  exit "$1"
}

more=1 first=0 refusal=2
reason='error: a promise is not proved
    given left : 0
    goal returns-clause-nothing_is_lost, line 26 : the sum
    if a goal is false, fix the code'
if grep -qF 'let left = 0;' "$folder/src/main.rt"; then
  more=0
  if grep -qF 'proved = False' "$folder/BUILD.bazel"; then
    [ "$MISBEHAVES" != will-not-build-unproved ] || refuse 1 'error: no'
    [ "$MISBEHAVES" != loses-nothing ] || more=1
    [ "$MISBEHAVES" != fails-a-plain-test ] || first=1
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
    refuses-a-harmless-change) ! grep -qF '1 + least' "$folder/src/main.rt" || refuse 1 "$reason" ;;
    prints-more) first=1 ;;
    takes-no-installments) refusal=0 ;;
  esac
fi
mkdir -p "bazel-bin/$folder"
rm -f "bazel-bin/$folder/installments"
{
  printf '#!/usr/bin/env bash\nmore=%s first=%s refusal=%s\n' "$more" "$first" "$refusal"
  cat "$PROGRAM"
} > "bazel-bin/$folder/installments"
chmod 555 "bazel-bin/$folder/installments"
if [ "$1" = run ]; then exec "bazel-bin/$folder/installments" "${@:4}"; fi
EOF
chmod +x "$work/bin/bazel"

# expect MISBEHAVES [TEXT [RECORD]]: runs the script with the stand-ins. It must succeed, or with a
# TEXT it must fail and say that. It must leave no changed copy behind.
expect() {
  local status=0
  MISBEHAVES=$1 PROGRAM=$work/program PATH=$work/bin:$PATH "$here/installments.sh" \
    "$work/compiler" "$work/out" "$examples" "$work/${3:-record.json}" > "$work/said" 2>&1 || status=$?
  if [ -z "${2:-}" ] && [ "$status" -ne 0 ]; then
    cat "$work/said" >&2
    echo "error: with the stand-in '$1' the script must succeed, and it did not" >&2
    exit 1
  fi
  if [ -n "${2:-}" ] && { [ "$status" -eq 0 ] || ! grep '^error: ' "$work/said" | grep -qF "$2"; }; then
    cat "$work/said" >&2
    echo "error: with the stand-in '$1' the script must fail and say '$2', and it ended with status $status" >&2
    exit 1
  fi
  if [ -n "$(find "$examples" -maxdepth 1 -name 'installments_*')" ]; then
    echo "error: with the stand-in '$1' the script left a changed copy behind" >&2
    exit 1
  fi
  echo "ok: with $1 the script must ${2:+fail and say: }${2:-succeed}"
}

expect nothing
expect prints-more 'did not split 100.00 in three'
expect takes-no-installments "must answer '10000 0' with '' and the exit status 2"
expect refuses-everything 'was not proved, or did not run'
expect refuses-a-harmless-change 'refused with a change that keeps its meaning'
expect accepts-everything 'ended with 0'
expect breaks-down 'ended with 37'
expect refuses-for-another-reason 'the first error does not say'
expect says-it-second 'the first error does not say'
expect will-not-build-unproved 'was not built without a proof'
expect loses-nothing "the unproved program must answer '10000 3' with '33.33 33.33 33.33'"
expect fails-a-plain-test "the unproved program must answer '10000 4' with '25.00 25.00 25.00 25.00'"
expect nothing 'the record of the compiler says' other-record.json

# The page of a run that went well has the three things that a reader comes for.
expect nothing
for text in 33.34 '+    let left = 0;' 'goal returns-clause-nothing_is_lost,'; do
  if ! grep -qF -- "$text" "$work/out/summary.md"; then
    echo "error: the page of the run does not have this text: $text" >&2
    exit 1
  fi
done
echo "ok: the page of the run has the amounts, the mistake and the promise that was not proved"
echo "selftest: ok"
