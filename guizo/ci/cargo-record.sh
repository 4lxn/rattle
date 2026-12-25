#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Writes the record of a run of the workflow `cargo` from what the run left: the cases of guizo/ci/cargo.sh,
# and the tests that guizo/cargo/tests/real_compiler.py ran. `passed` has the names of those that passed.
# The compiler is the one that guizo/toolchain/released.toml named at the commit of the run, which is where
# the workflow reads it. A run that did not succeed gets no record.
#
# Usage: cargo-record.sh RUN
# It needs `gh`, signed in, and `jq`, and the commit of the run in this checkout.
set -euo pipefail

run=${1:?usage: cargo-record.sh RUN}
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

gh run view "$run" --json conclusion,createdAt,databaseId,event,headBranch,headSha,url,workflowName > "$work/run.json"
[ "$(jq -r '.workflowName + " " + .conclusion' "$work/run.json" | tr -d '\r')" = "cargo success" ] || {
  echo "cargo-record: $run is not a run of the workflow cargo that succeeded" >&2
  exit 1
}
gh run download "$run" --name cargo --dir "$work/out"
commit=$(jq -r .headSha "$work/run.json" | tr -d '\r')
released=guizo/measurements/$(git show "$commit:guizo/toolchain/released.toml" | sed -n 's/^record = "\(.*\)"$/\1/p')
git show "$commit:$released" > "$work/released.json"
sed -n 's/^\(test_[a-z0-9_]*\) (\([A-Za-z0-9_.]*\)).*/\2/p' "$work/out/real-compiler.txt" > "$work/tests.txt"
sed -n 's/^real compiler: //p' "$work/out/real-compiler.txt" > "$work/verdict.txt"

record=guizo/measurements/cargo-run-$run.json
jq -n --slurpfile run "$work/run.json" --slurpfile released "$work/released.json" --arg record "$released" \
  --rawfile cases "$work/out/cases/cases.tsv" --rawfile tests "$work/tests.txt" --rawfile verdict "$work/verdict.txt" '
  def lines: split("\n") | map(rtrimstr("\r") | select(. != ""));
  ($cases | lines | map(split("\t") | {name: .[0], command: .[1], exit_status: (.[3] | tonumber), verdict: .[4]})) as $cases
  | ($tests | lines) as $tests
  | if ($verdict | lines) != ["\($tests | length) run, 0 failed, 0 skipped"] then error("the tests with the compiler: \($verdict)") else . end
  | {
      schema: 1,
      what: "The commands of guizo/cargo, with the compiler that was published at that commit: the cases of guizo/ci/cargo.sh on small projects, and the tests that came with the command and need a compiler. None of it is a proof",
      label: "MEASURED",
      run: $run[0],
      command: "guizo/ci/cargo.sh INSTALLATION OUTPUT_FOLDER",
      compiler: {
        record: $record,
        version: $released[0].build_info.version,
        sha256: $released[0].build_info.compiler_sha256
      },
      cases: $cases,
      tests_with_the_compiler: $tests,
      passed: (($cases | map(select(.verdict == "ok") | .name)) + $tests)
    }' | tr -d '\r' > "$record"
echo "$record: $(jq '.passed | length' "$record" | tr -d '\r') passed of $(jq '(.cases | length) + (.tests_with_the_compiler | length)' "$record" | tr -d '\r')"
