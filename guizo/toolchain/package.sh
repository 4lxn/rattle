#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0
#
# Adapted by the Guizo project from `package.sh` of rattleup (https://github.com/mikamika06/rattleup) at
# commit 42b966a2ca8f69924090d3b66606c5a963564931, Copyright 2026 the rattleup authors, under Apache-2.0.
# The order of the steps is theirs. What changed: the compiler comes from a run of this fork, and has to be
# of these sources; the recorded proofs, which only Bazel reads, are a file of their own; what is tried on
# the archive is in try.sh, with a program that has to be refused; and each step leaves its time and what
# it printed.

# Makes the archive that install.sh installs: a compiler that an earlier run of this fork built, the
# library in compiled form with its contracts and theorems, and the command `guizo`. Beside it goes the
# file with the recorded proofs, for those who build with Bazel in a checkout.
#
# The compiler is only taken here, not built. FACTS is what guizo/ci/compiler-correction.sh wrote when it
# built it, and the script stops unless the sha256 of the compiler, and the git objects of the three
# folders of sources, are the ones there. So the logic and the library are the ones that the compiler was
# built with, and that compiler proves them here.
#
# Usage: package.sh PATH_TO_COMPILER FACTS URL_OF_ITS_RUN VERSION OUTPUT_FOLDER
# It adds files to the working tree, so it runs only where CI=true.
set -euo pipefail
shopt -s inherit_errexit
export LC_ALL=C

usage="usage: package.sh PATH_TO_COMPILER FACTS URL_OF_ITS_RUN VERSION OUTPUT_FOLDER"
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../.." && pwd)
rattle=$root/rattle
[ $# = 5 ] || { echo "$usage" >&2; exit 2; }
[ "${CI:-}" = true ] || { echo "error: this adds files to the working tree, so it runs only where CI=true" >&2; exit 2; }
compiler=$(realpath "$1")
facts=$(realpath "$2")
built_by=$3
version=$4
mkdir -p "$5"
out=$(realpath "$5")

name=guizo-x86_64-linux
recorded=guizo-recorded-proofs.tar.gz
# The crates of the library, and two that a crate of someone else can ask for.
crates=(core os access heap global alloc std bump arena)
# A program whose three steps are kept, with what they read, to prove other programs without Bazel.
probe=guizo_probe
base=$(sed -n 's/^base_commit = "\(.*\)"$/\1/p' "$here/../registry/policy.toml")
flags=(--//bazel:rattle=//:bootstrapped)
take=("${flags[@]}" --define checked=take)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

die() {
  echo "error: $*" >&2
  exit 1
}

# fact NAME: what FACTS says of it.
fact() { awk -F '\t' -v name="$1" '$1 == name { print $2 }' "$facts"; }

# step NAME COMMAND...: runs the command in the Rattle folder. What it printed goes to NAME.out and
# NAME.log, and steps.tsv gets a line with its seconds, its exit status and the free room on the disk.
step() {
  local step=$1 status=0 began
  shift
  echo "== $step: $*"
  began=$(date +%s)
  (cd "$rattle" && "$@") > "$out/$step.out" 2> "$out/$step.log" || status=$?
  printf '%s\t%s\t%s\t%s\n' "$step" "$(($(date +%s) - began))" "$status" "$(df --output=avail -BM "$rattle" | tail -n 1 | tr -d ' ')" >> "$out/steps.tsv"
  tail -n 40 "$out/$step.log"
  echo "== $step: exit status $status"
  [ "$status" = 0 ] || die "the step $step ended with $status"
}

[[ $version =~ ^v[0-9]+\.[0-9]+\.[0-9]+(-(alpha|beta|rc)\.[0-9]+)?$ ]] || die "$version is no version"
sum=$(sha256sum "$compiler" | cut -d ' ' -f 1)
[ "$sum" = "$(fact built_sha256)" ] || die "the sha256 of the compiler is $sum, and its run built $(fact built_sha256)"
for folder in rattle antt x86-model; do
  object=$(git -C "$root" rev-parse "HEAD:$folder")
  [ "$object" = "$(fact "git_object_of_$folder")" ] ||
    die "$folder is $object here, and the compiler was built from $(fact "git_object_of_$folder")"
done
[ -z "$(git -C "$root" status --porcelain)" ] || die "the working tree is not the commit"

rm -f "$out/steps.tsv"
cp "$facts" "$out/compiler-facts.tsv"
install -D -m 755 "$compiler" "$rattle/build/rattle"

# One crate that AnTT's lock file names was withdrawn from the registry after upstream chose it. What is
# locked can still be fetched, and what is asked for by its version cannot. The change makes the script
# look among what it fetched.
patch --fuzz=0 --no-backup-if-mismatch -p1 -d "$root" < "$here/withdrawn-crate.patch"
step notices bootstrap/notices.sh
git -C "$root" restore rattle/bootstrap/notices.sh

step proofs env BAZEL_TEST="bazel test ${flags[*]}" bootstrap/pack-checked.sh
tar -xzf "$rattle/build/checked.tar.gz" -C "$rattle/build"
mv "$rattle/build/checked.tar.gz" "$out/$recorded"
step library bazel build "${take[@]}" "${crates[@]/#///library/}"
step code bazel build "${take[@]}" --output_groups=code "${crates[@]/#///library/}"

mkdir -p "$rattle/$probe/src"
cp "$rattle/tests/programs/hello/src/main.rt" "$rattle/$probe/src/main.rt"
cat > "$rattle/$probe/BUILD.bazel" << 'END'
load("//bazel:rules.bzl", "rattle_binary")

rattle_binary(
    name = "probe",
    deps = [
        "//library/access",
        "//library/alloc",
        "//library/os",
        "//library/std",
    ],
)
END
step probe bazel build "${take[@]}" "//$probe:probe"
[ "$("$rattle/bazel-bin/$probe/probe")" = hello ] || die "the probe did not say hello"
step actions bazel aquery "${take[@]}" --output=jsonproto "mnemonic(\"Rattle(Bodies|Theorem|Verdict)\", //$probe:probe)"
step place bazel info "${take[@]}" execution_root

stage=$work/$name
mkdir -p "$stage/bin" "$stage/examples"
python3 "$root/guizo/tools/run.py" toolchain-freeze --actions "$out/actions.out" --execroot "$(cat "$out/place.out")" \
  --package "$probe" --name probe --out "$stage/toolchain"
chmod -R u+w "$stage/toolchain"
rm -rf "${rattle:?}/$probe"
install -m 755 "$compiler" "$stage/bin/rattle"
install -m 755 "$here/guizo" "$stage/bin/guizo"
install -m 755 "$root/guizo/cargo/cargo-guizo" "$stage/bin/cargo-guizo"
cp -r "$rattle/build/notices" "$stage/notices"
cp "$root/LICENSE" "$stage/LICENSE"
cp "$rattle/tests/programs/hello/src/main.rt" "$stage/examples/hello.rt"
cp -r "$root/guizo/examples/installments" "$stage/examples/installments"
# These two speak of Bazel and of other pages of the repository.
rm "$stage/examples/installments/BUILD.bazel" "$stage/examples/installments/README.md"
cp -r "$here/new" "$stage/new"
cp "$here/README.md" "$stage/README.md"
awk -v upstream="$root/NOTICE" '$0 == "@NOTICE@" { while ((getline line < upstream) > 0) print line; next } { print }' \
  "$here/NOTICE.in" > "$stage/NOTICE"
commit=$(git -C "$root" rev-parse HEAD)
echo "$commit" > "$stage/COMMIT"
echo "$base" > "$stage/UPSTREAM_COMMIT"
{
  echo "version: $version"
  echo "source: https://github.com/cfigueiroa/guizo"
  echo "commit: $commit"
  for folder in rattle antt x86-model; do echo "git_object_of_$folder: $(fact "git_object_of_$folder")"; done
  echo "based_on: https://github.com/anthropics/rattle at commit $base"
  echo "compiler_sha256: $sum"
  echo "compiler_built_by: $built_by"
  echo "recorded_proofs_sha256: $(sha256sum "$out/$recorded" | cut -d ' ' -f 1)"
  echo "packed_by: ${GITHUB_SERVER_URL:-}/${GITHUB_REPOSITORY:-}/actions/runs/${GITHUB_RUN_ID:-}"
  echo "packed: $(date -u +%FT%TZ)"
  echo "rust: $(cd "$root/antt" && rustc --version)"
  echo "bazel: $(cd "$rattle" && bazel --version)"
  echo "system: $(. /etc/os-release && echo "$PRETTY_NAME"), $(uname -sr)"
} > "$stage/BUILD-INFO"
python3 "$root/guizo/tools/run.py" toolchain-sbom "$stage" --lock "$root/antt/Cargo.lock" --out "$stage/SBOM.cdx.json"
chmod -R go=rX "$stage"

python3 "$root/guizo/tools/run.py" toolchain-check "$stage"
"$here/try.sh" "$stage" "$out/try"
(cd "$stage" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum) > "$work/SHA256SUMS"
mv "$work/SHA256SUMS" "$stage/SHA256SUMS"

# `guizo bazel` is tried on a new checkout, where nothing was built yet.
git -C "$root" worktree add --quiet --detach "$work/checkout" HEAD
GUIZO_RECORDED_PROOFS=$out/$recorded "$stage/bin/guizo" bazel "$work/checkout"
(
  rattle=$work/checkout/rattle
  step checkout bazel build //tests/programs/cat
  [ "$(cd "$rattle" && echo hello | bazel run //tests/programs/cat 2> /dev/null)" = hello ] ||
    die "the program cat of a checkout did not say hello"
  cd "$rattle" && bazel clean --expunge
)
git -C "$root" worktree remove --force "$work/checkout"

# The same files give the same archive: in one order, with one time and with nobody's name.
pack() {
  tar --sort=name --mtime="@$(git -C "$root" log -1 --format=%ct)" --owner=0 --group=0 --numeric-owner -C "$work" -cf - "$name"
}
cp -r "$stage/toolchain/steps" "$out/steps"
(cd "$stage" && du -ak . | sort -rn > "$work/sizes")
head -n 200 "$work/sizes" > "$out/sizes.txt"
cp "$stage/SBOM.cdx.json" "$out/$name.cdx.json"
echo "== the two archives"
pack | zstd -q -T0 -19 --long=27 -o "$out/$name.tar.zst"
pack | gzip -n -9 > "$out/$name.tar.gz"
(cd "$out" && sha256sum "$name.tar.zst" "$name.tar.gz" "$recorded" "$name.cdx.json") | tee "$out/SHA256SUMS"
while read -r sum file; do
  printf '%s\t%s\t%s\n' "$file" "$(stat -c %s "$out/$file")" "$sum"
done < "$out/SHA256SUMS" > "$out/files.tsv"
cp "$stage/BUILD-INFO" "$out/BUILD-INFO"
sed "s/@VERSION@/$version/; s/@SHA256_ZST@/$(sha256sum < "$out/$name.tar.zst" | cut -d ' ' -f 1)/; s/@SHA256_GZ@/$(sha256sum < "$out/$name.tar.gz" | cut -d ' ' -f 1)/" \
  "$here/install.sh" > "$out/install.sh"
ls -l "$out"
