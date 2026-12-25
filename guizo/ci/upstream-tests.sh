#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Runs the tests that six items of the upstream tracker bring, and those of a correction that comes
# from another fork, and keeps what each of them does. Four of the items are the ones that
# guizo/docs/research/04-upstream-defects-in-the-fork.md names with a line of code and a test:
# issues 193 and 376, and pull requests 174 and 1440. The other two items are pull requests 303 and
# 307, whose corrections the fork took later.
#
# No file of the tree is changed. The script unpacks the commit's `antt` and
# `rattle/compiler/antt-facade` into a folder of its own and works there. A case is one of:
#
#   facade     Copies antt-facade in as a member of antt's Cargo workspace, because upstream builds
#              it with Bazel only. The fork took corrections of issues 376 and 193, and one of what
#              a pattern in a contract matches, each with its tests (records 0006 and 0007 in
#              guizo/docs/DECISIONS). The case runs the two files that have the tests, twice: on the
#              copy as it is (`whole`), and with the sources of the base below the same tests
#              (`tests-only`), where the tests of the corrections must fail and no other. The three
#              go together, because the third refuses what the first refuses too.
#   formats    The fork took the corrections of pull requests 303 and 307, each with its test (record
#              0006 in guizo/docs/DECISIONS). The case runs the tests of antt-formats twice: on the
#              copy as it is (`whole`), and with both corrections taken out and the tests left in
#              (`tests-only`), where those two tests must fail and no other.
#   elab       The fork took the correction of fault E302 of upstream's record from Open Rattle, with
#              its tests, and added a part and a test of its own (record 0006 in
#              guizo/docs/DECISIONS). The case runs the files that have these tests, and the test
#              that upstream has of the formatter between operators, three times: on the copy as it
#              is (`whole`), with the correction as its authors wrote it (`as-written`), where only
#              the fork's test must fail, and with the correction taken out and the tests left in
#              (`tests-only`), where tests of the correction must fail.
#   pull-174  Takes the commit of the pull request from upstream by its hash, and runs the tests of
#              antt-proved three times: on the copy as it is (`base`), with only the test that the
#              pull request adds (`tests-only`), and with the whole pull request (`whole`).
#   pull-1440  The fork took the code and the tests of this pull request, with a change and a test
#              of its own (record 0006 in guizo/docs/DECISIONS). The case runs the two modules of
#              antt-elab that have the three tests, three times: on the copy as it is (`whole`), with
#              the correction taken out and the tests left in (`tests-only`), where the three must
#              fail, and with the correction as the pull request has it (`as-upstream`), where only
#              the fork's test must fail.
#
# A test that fails or does not compile is a measurement here, not an error: the workflow compares
# what the tests did with the record that it names, and fails when they differ. The script keeps the
# command, the output and the exit status of every run in OUTPUT_FOLDER, and
# `guizo/tools/run.py upstream-tests` reads them into a record. The script fails only when it could
# not measure: the changes of a pull request are not the ones that were read when its hash was
# written here, a patch does not apply, or a run goes over its time.
#
# Usage: upstream-tests.sh facade|formats|elab|pull-174|pull-1440 OUTPUT_FOLDER
set -euo pipefail

usage='usage: upstream-tests.sh facade|formats|elab|pull-174|pull-1440 OUTPUT_FOLDER'
name=${1:?$usage}
mkdir -p "${2:?$usage}"
out=$(cd "$2" && pwd)
root=$(cd "$(dirname "$0")/../.." && pwd)
base=rattle-base-3237c149
upstream=https://github.com/anthropics/rattle.git
# The longest that one run of cargo may take.
limit=${UPSTREAM_TESTS_LIMIT:-30m}
over=0

case $name in
  facade | formats | elab | pull-174 | pull-1440) ;;
  *)
    echo "$usage" >&2
    exit 2
    ;;
esac

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git -C "$root" archive HEAD antt rattle/compiler/antt-facade | tar -x -C "$work"

# tool COMMAND ARGUMENT...
tool() {
  python3 "$root/guizo/tools/run.py" "$@"
}

# fact NAME VALUE
fact() {
  printf '%s\t%s\n' "$1" "$2" >> "$out/facts.tsv"
}

# run VARIANT COMMAND...: runs the command in the copy of antt, and keeps what it printed and how it ended.
run() {
  local variant=$1 status=0
  shift
  printf '%s\n' "$*" > "$out/$variant.command"
  echo "== $name, $variant: $*"
  (cd "$work/antt" && timeout --kill-after=30 "$limit" "$@") > "$out/$variant.log" 2>&1 || status=$?
  cat "$out/$variant.log"
  echo "$status" > "$out/$variant.status"
  echo "== $name, $variant: exit status $status"
  case $status in
    124 | 137) over=$((over + 1)) ;;
  esac
}

# take_pull NUMBER COMMIT PATCH_ID: writes the changes of the pull request to OUTPUT_FOLDER/pull.diff.
# The commit is asked for by its hash. Its changes must have the patch id that they had when they
# were read, so that what runs here is what was read.
take_pull() {
  local number=$1 commit=$2 patch_id=$3 got
  git -C "$root" fetch --quiet --no-tags "$upstream" "$commit"
  git -C "$root" diff --no-color --no-ext-diff "$base" "$commit" > "$out/pull.diff"
  got=$(git patch-id --stable < "$out/pull.diff" | cut -d' ' -f1)
  if [ "$got" != "$patch_id" ]; then
    echo "error: the changes of upstream pull request $number at $commit have the patch id $got, and $patch_id was expected" >&2
    exit 1
  fi
  fact pull "$number"
  fact pull_commit "$commit"
  fact pull_patch_id "$patch_id"
}

# lay PATCH and lift PATCH: put the changes over the copy, and take them out again.
lay() {
  (cd "$work" && git apply --whitespace=nowarn "$1")
}
lift() {
  (cd "$work" && git apply --whitespace=nowarn -R "$1")
}

rm -f "$out"/*.command "$out"/*.log "$out"/*.status "$out/facts.tsv"
fact case "$name"
fact commit "$(git -C "$root" rev-parse HEAD)"
fact antt_tree "$(git -C "$root" rev-parse HEAD:antt)"
fact antt_tree_of_the_base "$(git -C "$root" rev-parse "$base:antt")"
fact facade_tree "$(git -C "$root" rev-parse HEAD:rattle/compiler/antt-facade)"
fact facade_tree_of_the_base "$(git -C "$root" rev-parse "$base:rattle/compiler/antt-facade")"

cd "$work/antt"
channel=$(sed -n 's/^channel = "\(.*\)"$/\1/p' rust-toolchain.toml)
[ -n "$channel" ] || { echo "error: no channel in antt/rust-toolchain.toml" >&2; exit 1; }
rustup toolchain install "$channel" --profile minimal >&2
fact toolchain "$(rustc --version)"

case $name in
  facade)
    facade=$work/antt/crates/antt-facade
    mkdir "$facade"
    cp -r "$work/rattle/compiler/antt-facade/src" "$work/rattle/compiler/antt-facade/tests" "$facade/"
    # The crates are the ones that the rule of upstream's BUILD.bazel names.
    cat > "$facade/Cargo.toml" << 'END'
[package]
name = "antt-facade"
edition.workspace = true
publish.workspace = true

[dependencies]
antt-elab = { path = "../antt-elab" }
antt-meter = { path = "../antt-meter" }
antt-native = { path = "../antt-native" }
antt-process-sys = { path = "../antt-process-sys" }
antt-terms = { path = "../antt-terms" }
antt-text = { path = "../antt-text" }
END
    run whole cargo test --no-fail-fast -p antt-facade --test check --test terms
    mkdir "$work/base"
    git -C "$root" archive "$base" rattle/compiler/antt-facade/src | tar -x -C "$work/base"
    rm -r "$facade/src"
    cp -r "$work/base/rattle/compiler/antt-facade/src" "$facade/src"
    run tests-only cargo test --no-fail-fast -p antt-facade --test check --test terms
    ;;
  formats)
    archive=antt/crates/antt-formats/src/archive.rs
    rows=antt/crates/antt-formats/src/rows.rs
    # One line of context keeps each correction apart from the test that stands just below it. The
    # first hunk of each file is the notice that the fork changed it, and the last is the test. In
    # rows.rs the hunks between are those of correction 1452, but for the 14th.
    git -C "$root" diff --no-color --no-ext-diff -U1 "$base" HEAD -- "$archive" "$rows" \
      > "$out/fork.diff"
    tool upstream-hunks --diff "$out/fork.diff" --out "$out/correction.diff" "$archive:2" "$rows:14"
    run whole cargo test -p antt-formats
    lift "$out/correction.diff"
    run tests-only cargo test -p antt-formats
    ;;
  elab)
    scope=antt/crates/antt-elab/src/scope
    operators=antt/crates/antt-elab/src/session/operators.rs
    # The tests stand in files of their own, so what the fork changed in these four files is the
    # correction and its notices, and in operators.rs the correction 1517 too, which none of
    # the tests here asks for.
    git -C "$root" diff --no-color --no-ext-diff "$base" HEAD -- \
      "$scope/expr.rs" "$scope/ops.rs" "$scope/paths.rs" "$operators" > "$out/correction.diff"
    # The first hunk of operators.rs is the notice, and the second is the fork's own part.
    tool upstream-hunks --diff "$out/correction.diff" --out "$out/own.diff" "$operators:2"
    # The last of the files is upstream's own test of the formatter between operators, which asks
    # what the fork's part changed.
    files=(--test qualified_operators_in_one_sequence --test qualified_operators_behind_package
      --test parentheses_behind_an_escaped_module --test cli_fmt_operators)
    run whole cargo test --no-fail-fast -p antt-elab -p antt "${files[@]}"
    lift "$out/own.diff"
    run as-written cargo test --no-fail-fast -p antt-elab -p antt "${files[@]}"
    lay "$out/own.diff"
    lift "$out/correction.diff"
    run tests-only cargo test --no-fail-fast -p antt-elab -p antt "${files[@]}"
    ;;
  pull-174)
    take_pull 174 10ec159b83f9dcef08edebea348ee5efe28f20ce ab814dbfeb341538a1b3f86148d9343b6e63048b
    # The ninth hunk of grammar.rs is the module of tests that the pull request adds.
    tool upstream-hunks --diff "$out/pull.diff" --out "$out/tests-only.diff" antt/kernels/proved/src/grammar.rs:9
    run base cargo test -p antt-proved
    lay "$out/tests-only.diff"
    run tests-only cargo test -p antt-proved --lib counts_beyond_u32_are_refused
    lift "$out/tests-only.diff"
    lay "$out/pull.diff"
    run whole cargo test -p antt-proved
    ;;
  pull-1440)
    take_pull 1440 353ea9abf4700b66ea6975b7c599fb224e4d89f1 930073a91795942b79866e8572fa791d3f9b4c5e
    below=antt/crates/antt-elab/src/session/below.rs
    prelude=antt/crates/antt-elab/src/session/prelude.rs
    # The correction as the fork has it. The first hunk of each file is the notice that the fork
    # changed it, the third hunk of below.rs is tests, and the second of prelude.rs is correction E291.
    git -C "$root" diff --no-color --no-ext-diff "$base" HEAD -- "$below" "$prelude" > "$out/fork.diff"
    tool upstream-hunks --diff "$out/fork.diff" --out "$out/correction.diff" "$below:2" "$prelude:3"
    # The correction as the pull request has it. Its second hunk of below.rs is a test.
    tool upstream-hunks --diff "$out/pull.diff" --out "$out/as-upstream.diff" "$below:1" "$prelude:1"
    modules=(cargo test -p antt-elab --lib -- session::below::tests:: tests::carried::linked::)
    run whole "${modules[@]}"
    lift "$out/correction.diff"
    run tests-only "${modules[@]}"
    lay "$out/as-upstream.diff"
    run as-upstream "${modules[@]}"
    ;;
esac

# The versions that the lock file names must be the ones that ran: the copy's lock may differ from
# the commit's only by the member that the case `facade` adds.
git -C "$root" show HEAD:antt/Cargo.lock | diff - "$work/antt/Cargo.lock" > "$out/lock.diff" || true
fact lock_lines_removed "$(grep -c '^<' "$out/lock.diff" || true)"
fact lock_lines_added "$(grep -c '^>' "$out/lock.diff" || true)"

tool upstream-tests "$out" --markdown "$out/summary.md" --out "$out/case.json"
cat "$out/summary.md"

if [ "$over" != 0 ]; then
  echo "error: $over run(s) of $name went over $limit" >&2
  exit 1
fi
echo "upstream tests: measured, $name"
