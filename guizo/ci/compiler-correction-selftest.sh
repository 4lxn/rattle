#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Tests compiler-correction.sh itself. It runs the script in a small repository that has a base and a
# commit with two corrections, with stand-ins for the script that builds the compiler and for Bazel.
# The script must succeed when they behave, and fail on every way of misbehaving that is named here,
# with the words that belong to it. No compiler is needed, so this runs in the fast checks.
# Usage: compiler-correction-selftest.sh
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
export PYTHONDONTWRITEBYTECODE=1

repository=$work/repository

# commit MESSAGE: commits everything in the repository, whoever runs the test.
commit() {
  git -C "$repository" add .
  git -C "$repository" -c user.name=test -c user.email=test@example.com commit --quiet -m "$1"
}

# test_file LABEL LINE [WORDS]: writes a test. It passes with a compiler that has the LINE, and
# otherwise it fails and says the WORDS.
test_file() {
  local path=$repository/rattle/${1#//}
  path=${path/://}
  mkdir -p "$(dirname "$path")"
  printf '%s\n%s' "$2" "${3:-}" > "$path"
}

mkdir -p "$repository/guizo/ci" "$repository/guizo/registry" "$repository/rattle/compiler" \
  "$repository/antt" "$repository/x86-model" "$work/bin"
git init --quiet "$repository"
git -C "$repository" config core.autocrlf false
cp "$here/compiler-correction.sh" "$repository/guizo/ci/"
cp -r "$here/../tools" "$repository/guizo/"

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
cat compiler/code ../antt/file ../x86-model/file > build/rattle
case $MISBEHAVES in
  builds-other-bytes) echo more >> build/rattle ;;
  builds-the-given-one) cp "$GIVEN_COMPILER" build/rattle ;;
esac
EOF

cat > "$repository/guizo/registry/corrections.toml" << 'EOF'
schema = 1

[[correction]]
id = "mended-one"
fault = "A fault."
title = "A line that the compiler lost"
part = "The compiler"
base = "It is not there."
here = "It is there."
credit = "The correction by somebody."
author = "Somebody"
from = []
patch_ids = []
commit = "0000000000000000000000000000000000000001"
asks = "bazel"
tests = "//tests/one:one_test //tests/one:kept_test"
fails = ["//tests/one:one_test wrong one"]

[[correction]]
id = "mended-two"
fault = "Another fault."
title = "Another line that it lost"
part = "The compiler"
base = "It is not there."
here = "It is there."
credit = "The correction by somebody."
author = "Somebody"
from = []
patch_ids = []
commit = "0000000000000000000000000000000000000002"
asks = "bazel"
tests = "//tests/errors:two_test //compiler/part/tests:deep_test"
fails = ["//tests/errors:two_test is not refused", "//compiler/part/tests:deep_test wrong two"]
EOF

echo /build > "$repository/rattle/.gitignore"
echo 'the compiler' > "$repository/rattle/compiler/code"
echo 'the checker' > "$repository/antt/file"
echo 'the model' > "$repository/x86-model/file"
test_file //tests/one:one_test 'the compiler'
test_file //tests/one:kept_test 'the compiler'
test_file //tests/one:gone_test 'the compiler'
commit base
git -C "$repository" tag rattle-base-3237c149

# The corrections, each with a test. The checker is another one too, so the control has to take it
# back, and a file is new and another is gone.
printf '%s\n' 'the compiler' 'mended one' 'mended two' > "$repository/rattle/compiler/code"
echo 'the checker, with another correction' > "$repository/antt/file"
echo 'a file of this commit' > "$repository/rattle/compiler/more"
rm "$repository/rattle/tests/one/gone_test"
test_file //tests/one:one_test 'mended one' 'wrong one'
test_file //tests/errors:two_test 'mended two'
test_file //compiler/part/tests:deep_test 'mended two' 'wrong two'
commit corrections

printf '%s\n' 'the compiler' 'the checker' 'the model' > "$work/compiler"
printf '{"compiler": {"sha256": "%s"}}\n' "$(sha256sum "$work/compiler" | cut -d' ' -f1)" > "$work/record.json"
echo '{"compiler": {"sha256": "of another compiler"}}' > "$work/other-record.json"

# The stand-in for Bazel. It runs the tests that stand in the working tree with the compiler that is
# there, and refuses sources that are not those of the compiler, so the script can succeed only if it
# really laid the sources of the half. $MISBEHAVES names what it does wrong.
cat > "$work/bin/bazel" << 'EOF'
#!/usr/bin/env python3
import json
import os
import sys
from pathlib import Path

misbehaves = os.environ["MISBEHAVES"]
labels = [it for it in sys.argv[2:] if it.startswith("//")]
options = dict(it.split("=", 1) for it in sys.argv[2:] if it.startswith("--") and "=" in it)
if sys.argv[1] == "--version":
    print("bazel 0")
    sys.exit(0)
if sys.argv[1] == "build":
    sys.exit(1 if misbehaves == "cannot-plan" else 0)
if misbehaves == "breaks-down":
    sys.exit(37)
compiler = Path("build/rattle").read_text(encoding="utf-8")
if Path("compiler/code").read_text(encoding="utf-8") + Path("../antt/file").read_text(encoding="utf-8") not in compiler:
    if misbehaves != "builds-the-given-one":
        sys.exit("error: these are not the sources of this compiler")
if Path("compiler/more").exists() != ("mended" in compiler) or Path("tests/one/gone_test").exists():
    if misbehaves != "builds-the-given-one":
        sys.exit("error: a file is there that should not be, or the other way round")

events, failed = [], 0
for place, label in enumerate(labels):
    line, words = Path(label[2:].replace(":", "/")).read_text(encoding="utf-8").split("\n", 1)
    passes = line in compiler.split("\n")
    if (misbehaves, place) in (("passes-anyway", 0), ("fails-another", 1)):
        passes = not passes
    if misbehaves == "fails-a-test" and place == 2:
        passes = False
    if misbehaves == "says-something-else":
        words = "something else"
    failed += not passes
    log = Path(f"build/log-{place}")
    log.write_text("Executing tests\n" + "-" * 77 + "\n" + ("" if passes else words), encoding="utf-8")
    if misbehaves == "forgets-a-test" and place == 3:
        continue
    events += [
        {"id": {"testResult": {"label": label}},
         "testResult": {"testActionOutput": [{"name": "test.log", "uri": log.resolve().as_uri()}]}},
        {"id": {"testSummary": {"label": label}}, "testSummary": {"overallStatus": "PASSED" if passes else "FAILED"}},
    ]
if misbehaves != "writes-no-events":
    Path(options["--build_event_json_file"]).write_text("".join(json.dumps(it) + "\n" for it in events), encoding="utf-8")
if misbehaves == "ends-well-anyway":
    failed = 0
sys.exit(3 if failed else 0)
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
  CI=${in_ci-true} PATH=$work/bin:$PATH "$repository/guizo/ci/compiler-correction.sh" \
    "$1" "$work/compiler" "$work/out" "$work/${2:-record.json}" > "$work/said" 2>&1 || status=$?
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
  if [ -n "${3:-}" ] && { [ "$status" -eq 0 ] || ! grep -qF -- "$3" "$work/said"; }; then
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
expect_page "| git_object_of_rattle | \`$(git -C "$repository" rev-parse rattle-base-3237c149:rattle)\` |"
expect control builds-other-bytes 'has to come out again'
expect control runs-out-of-time 'ended with 75'

expect without nothing
expect_page 'the tests fail, each by the fault'
expect_page "| mended-one | \`//tests/one:one_test\` FAILED<br>\`//tests/one:kept_test\` PASSED | as it has to be |"
expect_page "| git_object_of_antt | \`$(git -C "$repository" rev-parse rattle-base-3237c149:antt)\` |"
expect_page "| tests_laid | \`4\` |"
expect without cannot-plan 'nothing was tested'
expect without breaks-down 'without the corrections the tests ended with the exit status 37'
expect without ends-well-anyway 'without the corrections the tests ended with the exit status 0'
expect without writes-no-events 'Bazel wrote no events'
expect without passes-anyway 'mended-one: without it, //tests/one:one_test has to fail, and it is PASSED'
expect without fails-another 'mended-one: without it, //tests/one:kept_test has to pass, and it is FAILED'
expect without says-something-else "mended-two: without it, //compiler/part/tests:deep_test fails, and does not say 'wrong two'"
expect without forgets-a-test 'mended-two: without it, //compiler/part/tests:deep_test has to fail, and it is not run'

expect with nothing
expect_page 'With the corrections every one of their tests passes'
expect_page "| git_object_of_rattle | \`$(git -C "$repository" rev-parse HEAD:rattle)\` |"
expect with runs-out-of-time 'ended with 75'
expect with builds-the-given-one 'is the given one, byte for byte'
expect with cannot-plan 'nothing was tested'
expect with breaks-down 'with the corrections the tests ended with the exit status 37'
expect with fails-a-test 'mended-two: with it, //tests/errors:two_test has to pass, and it is FAILED'
expect with forgets-a-test 'mended-two: with it, //compiler/part/tests:deep_test has to pass, and it is not run'
expect with nothing 'its record says' other-record.json

# Outside continuous integration the script changes nothing.
in_ci='' MISBEHAVES=nothing run without
if [ "$status" -ne 2 ] || [ -n "$(git -C "$repository" status --porcelain -- rattle antt x86-model)" ]; then
  cat "$work/said" >&2
  echo "error: outside continuous integration the script must end with 2 and change nothing, and it ended with $status" >&2
  exit 1
fi
echo "ok: outside continuous integration the script changes nothing"

# The checkout of a workflow has one commit and no tags, so the script has to fetch the base.
# Where the path of a folder starts with a drive, git needs it in that form.
origin=$(cd "$repository" && { pwd -W 2> /dev/null || pwd; })
git clone --quiet --depth 1 --no-tags -c core.autocrlf=false "file://$origin" "$work/shallow"
repository=$work/shallow
if git -C "$repository" rev-parse --quiet --verify "rattle-base-3237c149^{commit}" > /dev/null 2>&1; then
  echo "error: the shallow copy has the base, so it does not test the fetch" >&2
  exit 1
fi
expect without nothing
expect with nothing

# A registry without a correction of the compiler has nothing to test.
sed -i 's/^asks = "bazel"$/asks = "cargo"/' "$repository/guizo/registry/corrections.toml"
commit 'no correction of the compiler'
expect with nothing 'the registry has no correction of the compiler'
echo "selftest: ok"
