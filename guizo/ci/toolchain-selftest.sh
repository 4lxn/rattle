#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Tests the command `guizo`, install.sh and try.sh of guizo/toolchain, with a stand-in for the compiler.
# The stand-in reads its behavior from a file of the toolchain, so each of the three must succeed when it
# behaves, and fail on every way of misbehaving that is named here, with the words that belong to it.
# package.sh is not tested here: what it packs is tried by the run that packs it.
# Usage: toolchain-selftest.sh
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
kit=$here/../toolchain
example=$here/../examples/installments
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
failed=0
ok() { echo "ok: $1"; }
bad() {
  echo "error: $1" >&2
  failed=1
}

# A toolchain with the shape of the real one: three steps with blanks, a layout, two examples and a page.
name=guizo-x86_64-linux
home=$work/made/$name
mkdir -p "$home/bin" "$home/toolchain/root" "$home/toolchain/steps" "$home/examples" "$work/bin" "$work/user"
cp "$kit/guizo" "$home/bin/guizo"
# This one stands for the command that runs the tests of a program. It reads the answer in the source.
cat > "$home/bin/cargo-guizo" << 'EOF'
import pathlib, sys
home = pathlib.Path(__file__).resolve().parents[1]
wrong = (home / "wrong").read_text().strip() if (home / "wrong").exists() else ""
right = "== 750" in pathlib.Path("src/main.rt").read_text()
passes = {"passes-no-test": False, "passes-each-test": True}.get(wrong, right)
print(f"test result: {'ok' if passes else 'FAILED'}. {int(passes)} passed; {int(not passes)} failed")
sys.exit(0 if passes else 101)
EOF
cp "$kit/README.md" "$home/README.md"
cp -r "$example" "$home/examples/installments"
cp -r "$kit/new" "$home/new"
echo 'fn main() { println!("hello"); }' > "$home/examples/hello.rt"
printf '%s\n' BIN=built LIBRARY=core,alloc,std DEPS=alloc,std > "$home/toolchain/steps/layout"
printf '%s\n' bodies --crate-name @NAME@ --threads 1 --output @OUT@.rtb @ROOT@ > "$home/toolchain/steps/bodies.args"
printf '%s\n' theorem --crate-name @NAME@ --output @OUT@.theorem --threads 12 @EXTRA@ --untracked @ROOT@ > "$home/toolchain/steps/theorem.args"
printf '%s\n' verdict --crate-name @NAME@ --output @OUT@.verdict --threads 12 --bodies @OUT@.rtb @OUT@.theorem > "$home/toolchain/steps/verdict.args"

# The stand-in for the compiler. `wrong` in the toolchain names what it does wrong, and `calls` gets a
# line with the words of each call. A program that it makes splits a price if its source does, gives the
# change of `guizo new` if it does that, and says hello if not. It loses the cents that are left when the
# source has the mistake of mistake.diff.
cat > "$home/bin/rattle" << 'EOF'
#!/usr/bin/env bash
set -eu
home=$(dirname "$(dirname "$(readlink -f "$0")")")
wrong=$(cat "$home/wrong" 2> /dev/null || true)
if [ "$1" = --help ]; then [ "$wrong" != does-not-run ]; exit; fi
echo "$*" >> "$home/calls"

# refuse STATUS TEXT: ends as the compiler does when it has an error.
refuse() {
  printf '%s\n' "$2" '  where it is' >&2
  exit "$1"
}

output="" before=""
for word; do
  [ "$before" != --output ] || output=$word
  before=$word
done
reason='error: a promise is not proved
    goal returns-clause-nothing_is_lost, line 26 : the sum'

# make_program SOURCE: writes the program of a source.
make_program() {
  {
    echo '#!/usr/bin/env bash'
    if grep -q 'fn split' "$1"; then
      more=1
      if grep -qF 'let left = 0;' "$1" && [ "$wrong" != loses-nothing ]; then more=0; fi
      echo "more=$more first=$([ "$wrong" != prints-more ] || echo 1)"
      cat << 'END'
[ $# -eq 2 ] && [ "$2" -gt 0 ] || exit 2
for ((i = 0; i < $2; i++)); do
  part=$(($1 / $2 + (i < $1 % $2 ? more : 0) + (i == 0 ? first : 0)))
  printf '%d.%02d\n' $((part / 100)) $((part % 100))
done
END
    elif grep -q 'fn change' "$1"; then
      echo 'echo 750'
    else
      echo 'echo hello'
    fi
  } > "$output"
}

case $1 in
  build)
    source=${word%%,*}
    make_program "${source#*=}"
    ;;
  bodies)
    [ "$wrong" != does-not-compile ] || refuse 1 'error: this is no program'
    cp "$word" "$output"
    ;;
  theorem)
    # The proofs import the goals and the specs of the crate by its name, and those of the library.
    crate=$(sed -E 's/.* --crate-name ([^ ]+) .*/\1/' <<< " $* ")
    for word; do
      if [[ $word == *.antt=* ]] && grep -oE 'Rattle\.[a-z_]+\.(crate|specs)' "${word#*=}" | grep -qvE "Rattle\.($crate|core)\."; then
        refuse 1 'error: the proofs import a module that is not there'
      fi
    done
    trial=no only="" axiom="" before=""
    for word; do
      case $before in
        --only) only=$word ;;
        --axiom) axiom=$word ;;
      esac
      [ "$word" != --trial ] || trial=yes
      if [[ $word == *.antt=* ]] && [ "$axiom$wrong" != takes-an-axiom ] && [ -z "$axiom" ] && grep -q 'Prim\.Axiom' "${word#*=}"; then
        refuse 1 'error: this rests on the axiom `Prim.Axiom.lem`'
      fi
      before=$word
    done
    [ ! -e "$output.cache" ] || echo "it held before" >> "$home/calls"
    mkdir -p "$output.cache"
    if [ "$trial" = yes ] && [ "$wrong" = checks-nothing ]; then exit 0; fi
    if grep -q 'fn change' "$word"; then
      grep -q requires "$word" || refuse 1 'error: `change` has goals that its tactic does not prove
    goal overflow_sub-result, line 6 : args.price ≤ args.paid'
      ! grep -qF 'change(1250, 1000)' "$word" || refuse 1 'error: `main` has goals that its tactic does not prove
    goal println!change-requires, line 14 : ⟦price ≤ paid⟧'
    fi
    if grep -qF 'let left = 0;' "$word" && [ "$only" != numbers ]; then
      case $wrong in
        accepts-everything) ;;
        refuses-for-another-reason) refuse 1 'error: this is something else' ;;
        says-it-second) refuse 1 "error: this is something else
$reason" ;;
        *) refuse 1 "$reason" ;;
      esac
    fi
    [ "$wrong" != refuses-everything ] || refuse 1 "$reason"
    if [ "$wrong" = refuses-a-harmless-change ] && grep -qF '1 + least' "$word"; then refuse 1 "$reason"; fi
    [ "$trial" = yes ] || echo proved > "$output"
    ;;
  verdict)
    [ "$wrong" != gives-no-verdict ] || refuse 1 'error: there is no verdict'
    [ "$wrong" != writes-no-program ] || exit 0
    make_program "${output%.verdict}.rtb"
    ;;
esac
EOF
chmod +x "$home/bin/rattle" "$home/bin/guizo"

# A checkout with the three folders of sources, and the proofs that were recorded for them.
git init -q -b main "$work/checkout"
mkdir -p "$work/checkout/rattle" "$work/checkout/antt" "$work/checkout/x86-model" "$work/recorded/checked"
echo 'module(name = "rattle")' > "$work/checkout/rattle/MODULE.bazel"
printf '%s\n' /build /user.bazelrc > "$work/checkout/rattle/.gitignore"
echo antt > "$work/checkout/antt/one"
echo model > "$work/checkout/x86-model/one"
commit() { git -C "$work/checkout" add -A && git -C "$work/checkout" -c user.name=test -c user.email=test@example.com commit -qm "$1"; }
commit one
echo recorded > "$work/recorded/checked/one.tar"
tar -C "$work/recorded" -czf "$work/recorded.tar.gz" checked
{
  echo "version: v9.9.9"
  for folder in rattle antt x86-model; do echo "git_object_of_$folder: $(git -C "$work/checkout" rev-parse "HEAD:$folder")"; done
  echo "recorded_proofs_sha256: $(sha256sum "$work/recorded.tar.gz" | cut -d ' ' -f 1)"
} > "$home/BUILD-INFO"
echo 0123456 > "$home/COMMIT"

# The command `guizo`.

# ask WRONG STATUS TEXT WORD...: runs the command with the stand-in. It must end with the status, and
# standard error must have the text.
ask() {
  local status=0 wrong=$1 ends=$2 text=$3
  shift 3
  echo "$wrong" > "$home/wrong"
  rm -f "$home/calls"
  env HOME="$work/user" XDG_CACHE_HOME= "$home/bin/guizo" "$@" > "$work/out" 2> "$work/log" || status=$?
  if [ "$status" != "$ends" ] || ! grep -qF -- "$text" "$work/log"; then
    cat "$work/out" "$work/log" >&2
    bad "\`guizo $*\` with the stand-in '$wrong' must end with $ends and say '$text', and it ended with $status"
    return 0
  fi
  ok "\`guizo ${*/#$work*\//}\` with the stand-in '$wrong' ends with $ends and says: $text"
}

# calls TEXT WHAT: the calls of the compiler, with short names for the folders, must be the text.
calls() {
  local said
  said=$(sed -E "s#$work/user/\.cache/guizo/[a-z_]+-[0-9a-f]{16}/#CACHE/#g; s#$home/#HOME/#g; s#$work/#WORK/#g" "$home/calls" 2> /dev/null || true)
  if [ "$said" = "$1" ]; then ok "$2"; else bad "$2: the compiler was called with: $said"; fi
}

hello=$home/examples/hello.rt split=$home/examples/installments
ask nothing 2 'usage: guizo prove'
ask nothing 2 'there is no command nothing' nothing
ask nothing 2 'needs a program' prove
ask nothing 2 'is no file and no folder' prove "$work/nowhere"
ask nothing 2 'has no src/main.rt' prove "$work/user"
ask nothing 2 'there is no option --fast' run --fast "$hello"
ask nothing 2 'gives a program arguments' build "$hello" more
ask nothing 2 '--axiom is for a build that checks proofs' build --axiom Prim.Axiom.lem "$hello"
ask nothing 2 'a crate of the library is called std' prove --name std "$hello"

ask nothing 0 'none of its proofs was checked' build -o "$work/program" "$hello"
calls "build --unproved --crate-name hello --output CACHE/hello.bin --library-crates core,alloc,std core=HOME/toolchain/root/built/library/core/core.rti alloc=HOME/toolchain/root/built/library/alloc/alloc.rti std=HOME/toolchain/root/built/library/std/std.rti hello=HOME/examples/hello.rt,alloc,std" "a build names the library and the program"
if [ "$(cat "$work/out")" = "$work/program" ] && [ "$("$work/program")" = hello ]; then ok "the program is where it was asked for"; else bad "the program is not where it was asked for"; fi

ask nothing 0 'installments is proved' prove --release --threads 3 --axiom Prim.Axiom.lem "$split"
calls "bodies --crate-name installments --threads 1 --output CACHE/installments.rtb HOME/examples/installments/src/main.rt
theorem --axiom Prim.Axiom.lem --crate-name installments --output CACHE/installments.theorem --threads 3 --antt Invariants.antt=HOME/examples/installments/proofs/Invariants.antt --antt Lib.antt=HOME/examples/installments/proofs/Lib.antt --spec Lib.antt=HOME/examples/installments/specs/Lib.antt --untracked HOME/examples/installments/src/main.rt
verdict --axiom Prim.Axiom.lem -O3 --crate-name installments --output CACHE/installments.verdict --threads 3 --bodies CACHE/installments.rtb CACHE/installments.theorem" "a proof has its three steps, with the files and the options of the program"
program=$(cat "$work/out")
if [ -x "$program" ]; then ok "a proved program is there"; else bad "a proved program is not there"; fi

ask does-not-compile 1 'installments does not compile' prove "$split"
if [ -e "$program" ]; then bad "the program of an earlier proof stays when the source is refused"; else ok "the program of an earlier proof goes when the source is refused"; fi
ask refuses-everything 1 'is refused: not every proof holds' prove "$split"
ask gives-no-verdict 1 'is refused: there is no verdict' prove "$split"
ask writes-no-program 1 'the last step wrote no program' prove "$split"
rm -f "$work/program"
ask refuses-everything 1 'is refused' run --proved -o "$work/program" "$split" 10000 3
if [ -s "$work/out" ] || [ -e "$work/program" ]; then bad "a refused program ran or was written"; else ok "a refused program neither runs nor is written"; fi
cp -r "$split" "$work/another"
ask nothing 1 'a module that is not there' prove "$work/another"
ask nothing 0 'installments is proved' prove --name installments "$work/another"
ask nothing 0 'is proved' run --proved "$split" 10000 3
if [ "$(paste -sd ' ' "$work/out")" = "33.34 33.33 33.33" ]; then ok "a program gets its arguments"; else bad "a program did not get its arguments: $(cat "$work/out")"; fi
ask nothing 2 'none of its proofs was checked' run "$split" 10000 0

# `guizo check` stops before the verdict, and only the next check finds what it kept.
theorem="--threads 12 --antt Invariants.antt=HOME/examples/installments/proofs/Invariants.antt --antt Lib.antt=HOME/examples/installments/proofs/Lib.antt --spec Lib.antt=HOME/examples/installments/specs/Lib.antt --untracked HOME/examples/installments/src/main.rt"
bodies="bodies --crate-name installments --threads 1 --output CACHE/installments.rtb HOME/examples/installments/src/main.rt"
ask nothing 0 'Only `guizo prove` gives a verdict' check "$split"
calls "$bodies
theorem --trial --crate-name installments --output CACHE/installments.theorem $theorem" "a check has two steps, and the second is a trial"
if [ -s "$work/out" ]; then bad "a check says where a program is"; else ok "a check names no program"; fi
ask nothing 0 'Only `guizo prove` gives a verdict' check --only numbers "$split"
calls "$bodies
theorem --trial --only numbers --crate-name installments --output CACHE/installments.theorem $theorem
it held before" "a second check finds what the first one kept, and asks for what it is told to"
ask nothing 0 'installments is proved' prove "$split"
if grep -qF 'it held before' "$home/calls"; then bad "a proof took what was kept before it"; else ok "a proof takes nothing that was kept before it"; fi
program=$(cat "$work/out")
ask refuses-everything 1 'not every proof of installments holds' check "$split"
if [ -x "$program" ]; then ok "a check leaves the program of a proof"; else bad "a check took the program of a proof away"; fi
ask nothing 2 '--only is an option of `guizo check`' prove --only split "$split"
ask nothing 2 '`guizo check` writes no program' check -o "$work/program" "$split"

# `guizo new`.
ask nothing 2 'takes the folder to make' new
ask nothing 0 "Try: guizo run --proved $work/own/change" new "$work/own/change"
if diff -r "$kit/new" "$work/own/change"; then ok "a new program is the one of the toolchain"; else bad "a new program is not the one of the toolchain"; fi
echo mine > "$work/own/change/src/main.rt"
ask nothing 2 'there is something at' new "$work/own/change"
if [ "$(cat "$work/own/change/src/main.rt")" = mine ]; then ok "a program that is there stays"; else bad "\`guizo new\` wrote over a program"; fi

# `guizo bazel`.
export GUIZO_RECORDED_PROOFS=$work/recorded.tar.gz
tree=$work/checkout/rattle
ask nothing 2 'is no checkout of Guizo' bazel "$work/user"
echo 'build --jobs=2' > "$tree/user.bazelrc"
ask nothing 0 'the compiler and the recorded proofs are in' bazel "$work/checkout"
ask nothing 0 'the compiler and the recorded proofs are in' bazel "$work/checkout"
if [ -x "$tree/build/rattle" ] && [ -f "$tree/build/checked/one.tar" ] &&
  [ "$(paste -sd ' ' "$tree/user.bazelrc")" = 'build --jobs=2 build --define checked=take' ]; then
  ok "a checkout gets the compiler, the recorded proofs and one line of options"
else
  bad "a checkout did not get what it must: $(cat "$tree/user.bazelrc")"
fi
echo other > "$work/other.tar.gz"
GUIZO_RECORDED_PROOFS=$work/other.tar.gz ask nothing 2 'and it has to be' bazel "$work/checkout"
if [ "$(cat "$work/other.tar.gz")" = other ]; then ok "a file that GUIZO_RECORDED_PROOFS names stays"; else bad "a file that GUIZO_RECORDED_PROOFS names was changed"; fi

# Without GUIZO_RECORDED_PROOFS the proofs are downloaded. The folder `tools` has what the command needs and
# nothing to download with, and the stand-ins for curl and wget give the file `served`, or fail without it.
unset GUIZO_RECORDED_PROOFS
kept=$home/recorded-proofs.tar.gz
mkdir "$work/tools" "$work/with-curl" "$work/with-wget"
for tool in bash cat cp cut dirname env git grep gzip install mkdir mv readlink rm sed sha256sum tar touch; do
  ln -s "$(command -v "$tool")" "$work/tools/$tool"
done
cat > "$work/with-curl/curl" << EOF
#!/usr/bin/env bash
while [ \$# -gt 1 ]; do case \$1 in -o | -O) to=\$2 ;; esac; shift; done
echo "\$1" >> "$work/asked"
if [ -f "$work/served" ]; then cp "$work/served" "\$to"; else echo part > "\$to"; exit 22; fi
EOF
chmod +x "$work/with-curl/curl"
cp "$work/with-curl/curl" "$work/with-wget/wget"

# download WITH STATUS TEXT TIMES: runs `guizo bazel` with the tools of that folder too. It must ask for the
# file so many times, and leave the right file or none.
download() {
  local asked
  rm -f "$work/asked"
  PATH=$work/$1:$work/tools ask nothing "$2" "$3" bazel "$work/checkout"
  asked=$(grep -cxF https://github.com/cfigueiroa/guizo/releases/download/v9.9.9/guizo-recorded-proofs.tar.gz "$work/asked" 2> /dev/null || true)
  if [ "${asked:-0}" = "$4" ]; then ok "the recorded proofs were asked for $4 times"; else bad "the recorded proofs must be asked for $4 times, and it was ${asked:-0}"; fi
  if [ -e "$kept.new" ]; then bad "a download that was not finished stays"; else ok "no download stays unfinished"; fi
}

download tools 2 'curl or wget is needed' 0
for with in with-curl with-wget; do
  rm -f "$kept" "$work/served"
  download "$with" 2 'cannot be downloaded' 1
  cp "$work/other.tar.gz" "$work/served"
  download "$with" 2 'It was not kept, so you can run this again.' 1
  if [ -e "$kept" ]; then bad "a damaged download was kept"; else ok "a damaged download is not kept"; fi
  cp "$work/recorded.tar.gz" "$work/served"
  download "$with" 0 'the compiler and the recorded proofs are in' 1
  download "$with" 0 'the compiler and the recorded proofs are in' 0
done
# An earlier version of the command kept a damaged file.
cp "$work/other.tar.gz" "$kept"
download with-curl 0 'so it is downloaded again' 1
if cmp -s "$work/recorded.tar.gz" "$kept"; then ok "a damaged file of the installation is replaced"; else bad "a damaged file of the installation stays"; fi
rm -f "$kept"
export GUIZO_RECORDED_PROOFS=$work/recorded.tar.gz

echo changed > "$work/checkout/antt/one"
ask nothing 0 'has other sources, so Bazel will check the library again' bazel "$work/checkout"
commit two
ask nothing 0 'has other sources, so Bazel will check the library again' bazel "$work/checkout"
if [ -x "$tree/build/rattle" ] && [ ! -e "$tree/build/checked" ] && [ "$(cat "$tree/user.bazelrc")" = 'build --jobs=2' ]; then
  ok "a checkout with other sources gets no recorded proof"
else
  bad "a checkout with other sources got a recorded proof: $(cat "$tree/user.bazelrc")"
fi
unset GUIZO_RECORDED_PROOFS

# try.sh.

# tried WRONG [TEXT]: asks the toolchain with that stand-in. It must do what its page says, or with a
# TEXT it must fail and say that.
tried() {
  local status=0 page=${page:+, and the page with $page,}
  echo "$1" > "$home/wrong"
  rm -rf "$work/tried"
  "$kit/try.sh" "$home" "$work/tried" > "$work/log" 2>&1 || status=$?
  if [ -z "${2:-}" ] && [ "$status" != 0 ]; then
    cat "$work/log" >&2
    bad "with the stand-in '$1'$page the toolchain must do what its page says, and it did not"
  elif [ -n "${2:-}" ] && { [ "$status" = 0 ] || ! grep '^error: ' "$work/log" | grep -qF -- "$2"; }; then
    cat "$work/log" >&2
    bad "with the stand-in '$1'$page try.sh must fail and say '$2', and it ended with $status"
  else
    ok "with the stand-in '$1'$page try.sh must ${2:+fail and say: }${2:-succeed}"
  fi
}

tried nothing
tried prints-more 'did not split 100.00 in three'
tried refuses-everything 'the example was not proved'
tried refuses-a-harmless-change 'was refused with a change that keeps its meaning'
tried accepts-everything 'the example was proved with a mistake in it'
tried accepts-everything 'the commands under See a proof fail must end with a refusal'
tried refuses-for-another-reason 'the first error does not say'
tried says-it-second 'the first error does not say'
tried loses-nothing 'page/installments 10000 3 must print'
tried writes-no-program 'the example was not proved'
tried checks-nothing '/careless must end with a refusal'
tried takes-an-axiom '/classical must end with a refusal'
tried passes-no-test 'the test of the new program did not pass'
tried passes-each-test 'a test that asks for the wrong change must not pass'

# with_page WHAT SCRIPT TEXT: the page after that change by sed has commands that do not work, so try.sh
# must fail and say the text.
with_page() {
  sed "$2" "$kit/README.md" > "$home/README.md"
  if cmp -s "$kit/README.md" "$home/README.md"; then bad "$1: the page is as it was"; fi
  page=$1 tried nothing "$3"
  cp "$kit/README.md" "$home/README.md"
}

with_page 'another name for the copy' 's/installments \.$/installments mistaken/; s/ installments\(.src.main.rt\)\{0,1\}$/ mistaken\1/' \
  'page-mistake: the example with a mistake was refused, and the first error does not say'
with_page 'no mistake in the copy' '/^sed -i/d' 'the commands under See a proof fail must end with a refusal'
with_page 'another folder in the path' '/^export PATH/s/\.guizo/guizo/' 'the commands under Use must split 100.00 in three'
with_page 'another heading' 's/^## See a proof fail$/## A proof that fails/' 'the README has no commands under See a proof fail'
with_page 'another name for the new program' 's/^guizo new change$/guizo new changed/' 'the commands under Write your own must print 750'

# install.sh, with the version and the sums that package.sh would write in it.

echo nothing > "$home/wrong"
tar -C "$work/made" -czf "$work/$name.tar.gz" "$name"
sum=$(sha256sum "$work/$name.tar.gz" | cut -d ' ' -f 1)
sed "s/@VERSION@/v9.9.9/; s/@SHA256_ZST@/$(printf '%064d' 0)/; s/@SHA256_GZ@/$sum/; s#/proc/cpuinfo#$work/cpuinfo#g" "$kit/install.sh" > "$work/install.sh"

# The machine that the script sees, and what it downloads with.
cat > "$work/bin/uname" << 'EOF'
#!/bin/sh
if [ "$1" = -s ]; then echo "${SYSTEM:-Linux}"; else echo "${MACHINE:-x86_64}"; fi
EOF
cat > "$work/bin/curl" << EOF
#!/bin/sh
while [ \$# -gt 1 ]; do [ "\$1" != -o ] || to=\$2; shift; done
echo "\$1" > "$work/address"
cp "$work/$name.tar.gz" "\$to"
EOF
# The archive that comes is packed with gzip, whatever its name says.
printf '#!/bin/sh\nexec gzip "$@"\n' > "$work/bin/zstd"
chmod +x "$work/bin/uname" "$work/bin/curl" "$work/bin/zstd"

# install STATUS TEXT: runs the script for the folder $work/home. What it prints must have the text.
install() {
  local status=0
  PATH=$work/bin:$PATH HOME=$work/user GUIZO_HOME=$work/home sh "$work/install.sh" > "$work/log" 2>&1 || status=$?
  if [ "$status" != "$1" ] || ! grep -qF -- "$2" "$work/log"; then
    cat "$work/log" >&2
    bad "install.sh must end with $1 and say '$2', and it ended with $status"
  elif [ -n "$(find "$work" -maxdepth 1 -name '.guizo.*')" ]; then
    bad "install.sh left its working folder behind"
  else
    ok "install.sh ends with $1 and says: $2"
  fi
}

SYSTEM=Darwin install 1 'the compiler runs on Linux, and this is Darwin'
MACHINE=aarch64 install 1 'the compiler runs on x86-64, and this processor is aarch64'
for missing in avx2 movbe; do
  echo "flags : fpu abm avx avx2 bmi1 bmi2 f16c fma movbe sse4_2" | sed "s/ $missing / /" > "$work/cpuinfo"
  install 1 "cpuinfo does not name $missing"
done
echo "flags : fpu abm avx avx2 bmi1 bmi2 f16c fma movbe sse4_2" > "$work/cpuinfo"
export GUIZO_ARCHIVE=$work/$name.tar.gz
GUIZO_SHA256=$(printf '%064d' 1) install 1 'Nothing was installed.'
if [ -e "$work/home" ]; then bad "an archive with another sum was installed"; else ok "an archive with another sum is not installed"; fi
install 0 "Guizo is in $work/home."
# It ends with commands to try, and they are run as it prints them.
sed -n 's/^  //p' "$work/log" > "$work/printed.sh"
mkdir "$work/printed"
status=0
(cd "$work/printed" && env -i HOME="$work/user" PATH=/usr/bin:/bin bash -e "$work/printed.sh") > "$work/out" 2> "$work/log" || status=$?
if [ "$status" = 1 ] && [ "$(paste -sd ' ' "$work/out")" = "33.34 33.33 33.33" ] && grep -qF nothing_is_lost "$work/log"; then
  ok "the commands that install.sh prints split a price, and then a mistake is refused"
else
  cat "$work/printed.sh" "$work/out" "$work/log" >&2
  bad "the commands that install.sh prints must split a price and then have a mistake refused, and they ended with $status"
fi
if [ "$("$work/home/bin/guizo" version)" = "$(cat "$home/BUILD-INFO")" ]; then ok "the installed command says which build it is"; else bad "the installed command does not say which build it is"; fi
echo old > "$work/home/old"
install 0 "Guizo is in $work/home."
if [ -e "$work/home/old" ]; then bad "an earlier installation was not replaced"; else ok "an earlier installation is replaced"; fi

echo does-not-run > "$home/wrong"
tar -C "$work/made" -czf "$work/broken.tar.gz" "$name"
GUIZO_ARCHIVE=$work/broken.tar.gz GUIZO_SHA256=$(sha256sum "$work/broken.tar.gz" | cut -d ' ' -f 1) install 1 'the compiler does not run on this machine'
if [ "$("$work/home/bin/guizo" run "$work/home/examples/hello.rt" 2> /dev/null)" = hello ]; then ok "a compiler that does not run leaves the earlier installation as it was"; else bad "a compiler that does not run took the earlier installation with it"; fi

rm -rf "${work:?}/home"
mkdir "$work/home"
echo "of someone" > "$work/home/file"
install 1 'has files and is no installation of Guizo'
if [ "$(cat "$work/home/file")" = "of someone" ]; then ok "the files of someone else stay"; else bad "the files of someone else are gone"; fi
rm -rf "${work:?}/home"

unset GUIZO_ARCHIVE
install 1 "it has to be $(printf '%064d' 0)"
GUIZO_SHA256=$sum install 0 "Guizo is in $work/home."
if [ "$(cat "$work/address")" = "https://github.com/cfigueiroa/guizo/releases/download/v9.9.9/$name.tar.zst" ]; then
  ok "the archive is asked for by its version"
else
  bad "the archive was asked for at $(cat "$work/address")"
fi

if [ "$failed" -ne 0 ]; then
  echo "selftest: FAILED" >&2
  exit 1
fi
echo "selftest: ok"
