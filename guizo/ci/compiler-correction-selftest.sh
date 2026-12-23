#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Tests compiler-correction.sh itself. It runs the script in a small repository that has a base, a
# correction and a commit under test, with stand-ins for the script that builds the compiler and for
# Bazel. The script must succeed when they behave, and fail on every way of misbehaving that is
# named here, with the words that belong to it. No compiler is needed, so this runs in the fast
# checks.
# Usage: compiler-correction-selftest.sh
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

repository=$work/repository
code=rattle/compiler/syntax/expand/src/splice/eager.rt
test=rattle/tests/dialect/scopes/src/literals.rs

# in_repository COMMAND...: runs git in the repository, whoever runs the test.
in_repository() { git -C "$repository" -c user.name=test -c user.email=test@example.com "$@"; }

# commit MESSAGE: commits everything in the repository.
commit() {
  in_repository add .
  in_repository commit --quiet -m "$1"
}

mkdir -p "$repository/guizo/ci" "$repository/$(dirname "$code")" "$repository/$(dirname "$test")" \
  "$repository/antt" "$repository/x86-model" "$work/bin"
git init --quiet "$repository"
git -C "$repository" config core.autocrlf false
cp "$here/compiler-correction.sh" "$repository/guizo/ci/"

# The stand-in for the script that builds the compiler. What it builds is the text of the sources,
# so the stand-in for Bazel can tell which sources a compiler came from.
cat > "$repository/guizo/ci/bootstrap-resumable.sh" << 'EOF'
#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/../../rattle"
[ -f "$GIVEN_COMPILER" ]
mkdir -p build/guizo-bootstrap
printf 'now\tstage0\t1\tfinished\n' > build/guizo-bootstrap/timings.tsv
[ "$MISBEHAVES" != runs-out-of-time ] || exit 75
cat compiler/syntax/expand/src/splice/eager.rt ../antt/file ../x86-model/file > build/rattle
case $MISBEHAVES in
  builds-other-bytes) echo more >> build/rattle ;;
  builds-the-given-one) cp "$GIVEN_COMPILER" build/rattle ;;
esac
EOF

echo /build > "$repository/rattle/.gitignore"
echo 'refuses 0007f64' > "$repository/$code"
echo 'fn literals() {' > "$repository/$test"
echo 'the checker of the base' > "$repository/antt/file"
echo 'the model of the base' > "$repository/x86-model/file"
commit base
in_repository tag rattle-base-3237c149
in_repository branch correction
in_repository branch under-test

# A file that the base does not have, and a checker that is not the one of the base. The control has
# to take both back.
in_repository checkout --quiet under-test
echo 'a checker with another correction' > "$repository/antt/file"
echo 'a file of this commit' > "$repository/rattle/compiler/more"
commit 'another correction'

in_repository checkout --quiet correction
echo 'keeps 0007f64' > "$repository/$code"
echo '    assert!(concat!(0007f64, " ") == "0007 ");' >> "$repository/$test"
commit correction
correction=$(git -C "$repository" rev-parse HEAD)

in_repository checkout --quiet -b merged under-test
in_repository merge --quiet --no-edit correction
in_repository checkout --quiet -b third under-test
echo 'fn another() {' > "$repository/$test"
commit 'a third version of the test'
in_repository checkout --quiet under-test

printf '%s\n' 'refuses 0007f64' 'the checker of the base' 'the model of the base' > "$work/compiler"
printf '{"compiler": {"sha256": "%s"}}\n' "$(sha256sum "$work/compiler" | cut -d' ' -f1)" > "$work/record.json"
echo '{"compiler": {"sha256": "of another compiler"}}' > "$work/other-record.json"

# The stand-in for Bazel. It decides by the compiler that was built and by the test in the working
# tree, so the script can succeed only if it really laid the sources of the half. $MISBEHAVES names
# what it does wrong.
cat > "$work/bin/bazel" << 'EOF'
#!/usr/bin/env bash
set -eu
if [ "$1" = --version ]; then echo 'bazel 0'; exit 0; fi
if [ "$1" = build ]; then
  [ "$MISBEHAVES" != cannot-plan ] || exit 1
  exit 0
fi
target=${!#}
test=tests/dialect/scopes/src/literals.rs
defect='error: `concat!` takes strings, characters, numbers and booleans, as literals'

# refuse STATUS LINE...: ends as a build does when the compiler has an error.
refuse() {
  local status=$1
  shift
  printf '%s\n' 'ERROR: BUILD.bazel:1:1: a step failed: (Exit 1)' "$@" 'Use --verbose_failures' >&2
  exit "$status"
}

if [ "$target" = //compiler/syntax/expand:expansion_test ]; then
  [ "$MISBEHAVES" != fails-the-proof ] || refuse 1 'error: no proof'
elif ! grep -qF 'concat!(0007f64,' "$test"; then
  refuse 1 'error: this is not the test of the correction'
elif grep -qF 'refuses 0007f64' build/rattle; then
  case $MISBEHAVES in
    accepts-everything) ;;
    refuses-for-another-reason) refuse 1 'error: this is something else' "  --> $test:2:13" ;;
    says-it-second) refuse 1 'error: this is something else' "  --> $test:2:13" "$defect" "  --> $test:2:13" ;;
    refuses-another-file) refuse 1 "$defect" '  --> tests/dialect/scopes/src/main.rs:2:13' ;;
    refuses-another-line) refuse 1 "$defect" "  --> $test:21:13" ;;
    breaks-down) refuse 37 "$defect" "  --> $test:2:13" ;;
    *) refuse 1 "$defect" "  --> $test:2:13" ;;
  esac
else
  case $MISBEHAVES in
    fails-the-test) echo "$target   FAILED in 0.1s" && exit 3 ;;
    runs-no-test) echo "$target   NO STATUS" && exit 0 ;;
  esac
fi
echo "$target   PASSED in 0.1s"
EOF
chmod +x "$work/bin/bazel" "$repository/guizo/ci/"*.sh

# run HALF [RECORD]: runs a half of the script with the stand-ins, from the sources of the commit
# that is checked out. Leaves its exit status in "status" and its words in "said".
status=0
run() {
  status=0
  git -C "$repository" reset --quiet --hard
  rm -rf "$repository/rattle/build"
  chmod +x "$repository/guizo/ci/"*.sh
  CI=${in_ci-true} CORRECTION_COMMIT=$correction PATH=$work/bin:$PATH "$repository/guizo/ci/compiler-correction.sh" \
    pull-21 "$1" "$work/compiler" "$work/out" "$work/${2:-record.json}" > "$work/said" 2>&1 || status=$?
}

# expect HALF MISBEHAVES [TEXT [RECORD]]: the half must succeed, or with a TEXT it must fail and say
# that.
expect() {
  export MISBEHAVES=$2
  run "$1" "${4:-}"
  if [ -z "${3:-}" ] && [ "$status" -ne 0 ]; then
    cat "$work/said" >&2
    echo "error: with the stand-in '$2' the half '$1' must succeed, and it did not" >&2
    exit 1
  fi
  if [ -n "${3:-}" ] && { [ "$status" -eq 0 ] || ! grep '^error: ' "$work/said" | grep -qF -- "$3"; }; then
    cat "$work/said" >&2
    echo "error: with the stand-in '$2' the half '$1' must fail and say '$3', and it ended with status $status" >&2
    exit 1
  fi
  echo "ok: $1 with $2, the script must ${3:+fail and say: }${3:-succeed}"
}

# expect_page TEXT: the page of the last run has this text.
expect_page() {
  if ! grep -qF -- "$1" "$work/out/summary.md"; then
    cat "$work/out/summary.md" >&2
    echo "error: the page of the run does not have this text: $1" >&2
    exit 1
  fi
}

expect control nothing
expect_page 'comes out again, byte for byte'
expect control builds-other-bytes 'has to come out again'
expect control runs-out-of-time 'ended with 75'

expect without nothing
expect_page 'refuses the test, because of the defect'
expect_page 'error: `concat!` takes strings, characters, numbers and booleans, as literals'
expect_page "| git_object_of_$test | \`$(git -C "$repository" rev-parse "$correction:$test")\` |"
expect_page "| git_object_of_$code | \`$(git -C "$repository" rev-parse "rattle-base-3237c149:$code")\` |"
expect without runs-out-of-time 'ended with 75'
expect without builds-the-given-one 'is the given one, byte for byte'
expect without cannot-plan 'nothing was tested'
expect without accepts-everything 'ended with 0'
expect without breaks-down 'ended with 37'
expect without refuses-for-another-reason 'the first error is not the defect'
expect without says-it-second 'the first error is not the defect'
expect without refuses-another-file 'the first error is not at line 2'
expect without refuses-another-line 'the first error is not at line 2'

expect with nothing
expect_page 'the test passes, and so does the proof'
expect_page "| git_object_of_$code | \`$(git -C "$repository" rev-parse "$correction:$code")\` |"
expect with builds-the-given-one 'is the given one, byte for byte'
expect with cannot-plan 'nothing was tested'
expect with fails-the-test 'the test did not pass'
expect with runs-no-test 'the test did not pass'
expect with fails-the-proof 'the proof of the crate did not pass'
expect with nothing 'its record says' other-record.json

# The halves mean the same once the correction is in.
in_repository checkout --quiet merged
expect control nothing
expect without nothing
expect with nothing

# A third version of the test means that somebody has to read the script again.
in_repository checkout --quiet third
expect with nothing 'neither as in the base nor as in the correction'

# Outside continuous integration the script changes nothing.
in_repository checkout --quiet under-test
in_ci='' MISBEHAVES=nothing run with
if [ "$status" -ne 2 ] || [ -n "$(git -C "$repository" status --porcelain -- rattle antt x86-model)" ]; then
  cat "$work/said" >&2
  echo "error: outside continuous integration the script must end with 2 and change nothing, and it ended with $status" >&2
  exit 1
fi
echo "ok: outside continuous integration the script changes nothing"

# The checkout of a workflow has one commit and no tags, so the script has to fetch the other two.
# Where the path of a folder starts with a drive, git needs it in that form.
origin=$(cd "$repository" && { pwd -W 2> /dev/null || pwd; })
git clone --quiet --depth 1 -c core.autocrlf=false "file://$origin" "$work/shallow"
repository=$work/shallow
if git -C "$repository" rev-parse --quiet --verify "$correction^{commit}" > /dev/null 2>&1; then
  echo "error: the shallow copy has the correction, so it does not test the fetch" >&2
  exit 1
fi
expect with nothing
expect control nothing
echo "selftest: ok"
