#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Asks of an installed toolchain what its README says that it does: it builds a program, proves one, and
# refuses the same program with a mistake. The commands of the README are run as they are written there.
# Each command runs with nothing of the caller in its environment but a folder for its files and the path
# of the system's own programs.
#
# package.sh runs this on what it packs, and the workflow `toolchain` on what guizo/toolchain/install.sh
# installed on another machine.
#
# Usage: try.sh TOOLCHAIN OUTPUT_FOLDER
set -euo pipefail

usage="usage: try.sh TOOLCHAIN OUTPUT_FOLDER"
home=$(realpath "${1:?$usage}")
mkdir -p "${2:?$usage}"
out=$(realpath "$2")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
failures=0
rm -f "$out/tried.tsv" "$out/failures.txt"
sed -n 's/^PRETTY_NAME="\{0,1\}\([^"]*\)"\{0,1\}$/\1/p' /etc/os-release > "$out/system.txt" 2> /dev/null || uname -sr > "$out/system.txt"
uname -sr > "$out/kernel.txt"

# What the first error of the program with the mistake must say: that nothing_is_lost, the promise that
# the installments add up to the price, was not proved.
reason='goal returns-clause-nothing_is_lost,'

fail() {
  echo "error: $1" >&2
  echo "$1" >> "$out/failures.txt"
  failures=$((failures + 1))
}

# keep NAME PATH WORD...: runs the words with that path, and ends with their exit status. What they
# printed goes to NAME.out and NAME.log, and tried.tsv gets a line with the name, the seconds and the
# exit status.
keep() {
  local name=$1 path=$2 status=0 began
  shift 2
  began=$(date +%s)
  (cd "$work/page" && env -i HOME="$work/home" PATH="$path" "$@") > "$out/$name.out" 2> "$out/$name.log" || status=$?
  printf '%s\t%s\t%s\n' "$name" "$(($(date +%s) - began))" "$status" >> "$out/tried.tsv"
  tail -n 25 "$out/$name.log"
  echo "== $name: exit status $status"
  return "$status"
}

# guizo NAME WORD...: runs the command, and keeps what it says under the name.
guizo() {
  local name=$1
  shift
  echo "== $name: guizo $*"
  keep "$name" /usr/bin:/bin "$home/bin/guizo" "$@"
}

# page NAME PATH HEADING: runs the commands that the README has under a heading, in the words that it has
# them in, as someone would who has the toolchain in ~/.guizo. It stops at the first one that fails.
page() {
  local script=$work/$1.sh
  awk -v heading="## $3" '
    /^## / { here = $0 == heading }
    /^```$/ { code = 0 }
    here && code
    /^```sh$/ { code = 1 }' "$home/README.md" > "$script"
  if [ ! -s "$script" ]; then
    fail "the README has no commands under $3"
    return 1
  fi
  echo "== $1: the commands under $3"
  cat "$script"
  keep "$1" "$2" bash -e "$script"
}

# refused NAME TEXT WORD...: the command must fail, and say the text.
refused() {
  local name=$1 text=$2
  shift 2
  if guizo "$name" "$@"; then
    fail "guizo $* must end with a refusal"
  elif ! grep -qF -- "$text" "$out/$name.log"; then
    fail "guizo $* was refused, and does not say: $text"
  fi
}

# names_the_promise NAME: the first error of that command must say which promise the mistake breaks.
names_the_promise() {
  awk '/^error/ { count++ } count == 1' "$out/$1.log" | grep -qF "$reason" ||
    fail "$1: the example with a mistake was refused, and the first error does not say: $reason"
}

# answers NAME WANTED STATUS WORD...: the command must print the wanted lines and end with the status.
answers() {
  local name=$1 wanted=$2 ends=$3 status=0 said
  shift 3
  guizo "$name" "$@" || status=$?
  said=$(cat "$out/$name.out")
  [ "$status $said" = "$ends $wanted" ] ||
    fail "guizo $* must print '$wanted' and end with $ends, and it printed '$said' and ended with $status"
}

mkdir "$work/home" "$work/page" "$work/harmless"
ln -s "$home" "$work/home/.guizo"
three=$'33.34\n33.33\n33.33'

answers version "$(cat "$home/BUILD-INFO")" 0 version
answers run hello 0 run "$home/examples/hello.rt"
grep -q 'none of its proofs was checked' "$out/run.log" || fail "a build without proofs must say that it is one"
answers run-release hello 0 run --release "$home/examples/hello.rt"
answers run-proved hello 0 run --proved "$home/examples/hello.rt"
answers run-status "" 2 run "$home/examples/installments" 10000 0
answers run-proved-crate "$three" 0 run --proved --release "$home/examples/installments" 10000 3

# The program is written only after its proofs.
if guizo prove prove -o "$work/split" "$home/examples/installments"; then
  [ "$("$work/split" 10000 3)" = "$three" ] || fail "the proved program did not split 100.00 in three"
  [ "$("$work/split" 1 2)" = $'0.01\n0.00' ] || fail "the proved program did not split a cent in two"
else
  fail "the example was not proved"
fi

# A change that keeps the meaning is taken. Without this, the refusal below could come from the copy.
cp -r "$home/examples/installments" "$work/harmless"
patch --fuzz=0 --no-backup-if-mismatch -s -p1 -d "$work/harmless/installments" < "$home/examples/installments/harmless.diff"
guizo harmless prove "$work/harmless/installments" ||
  fail "the example was refused with a change that keeps its meaning"

# What the README tells its reader to do.
if ! page page-use /usr/bin:/bin Use || [ "$(cat "$out/page-use.out")" != "$three" ]; then
  fail "the commands under Use must split 100.00 in three"
fi
if page page-mistake "$work/home/.guizo/bin:/usr/bin:/bin" "See a proof fail"; then
  fail "the commands under See a proof fail must end with a refusal"
else
  names_the_promise page-mistake
fi

# Those commands left a copy with the mistake.
mistaken=$work/page/installments
if guizo mistake prove -o "$work/lossy" "$mistaken"; then
  fail "the example was proved with a mistake in it"
elif [ -e "$work/lossy" ]; then
  fail "the example with a mistake was refused, and its program was written"
else
  names_the_promise mistake
fi
# Nobody checks it here, so the mistake shows only when it runs: a cent is lost.
answers mistake-unproved $'33.33\n33.33\n33.33' 0 run "$mistaken" 10000 3

# The quick answer is the same, for all of the program and for what does not touch the mistake.
refused check-mistake "$reason" check "$mistaken"
guizo check-only check --only numbers "$mistaken" || fail "a function without the mistake was refused"
[ ! -s "$out/check-only.out" ] || fail "\`guizo check\` must write no program"
guizo check check "$home/examples/installments" || fail "the example was refused by \`guizo check\`"

# The reader's own program, and the two changes that the README names.
if ! page page-write "$work/home/.guizo/bin:/usr/bin:/bin" "Write your own" || [ "$(cat "$out/page-write.out")" != 750 ]; then
  fail "the commands under Write your own must print 750"
fi
own=$work/page/change
if [ -f "$own/src/main.rt" ]; then
  cp -r "$own" "$work/careless"
  sed -i '/requires/d' "$work/careless/src/main.rt"
  refused own-careless 'goal overflow_sub-result,' check "$work/careless"
  cp -r "$own" "$work/short"
  sed -i 's/2000/1000/' "$work/short/src/main.rt"
  refused own-short 'goal println!change-requires,' check "$work/short"

  # A test of it that is right passes and one that is wrong does not. `guizo test` needs a newer Python
  # than one of the systems has, and none is there on others. Then it has to say what it needs.
  cp -r "$own" "$work/tested"
  cat >> "$work/tested/src/main.rt" << 'END'

#[cfg(test)]
mod tests {
    #[test]
    fn a_note_of_twenty() {
        assert!(super::change(1250, 2000) == 750);
    }
}
END
  cp -r "$work/tested" "$work/untrue"
  sed -i 's/== 750/== 751/' "$work/untrue/src/main.rt"
  if env -i PATH=/usr/bin:/bin python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2> /dev/null; then
    if ! guizo own-test test "$work/tested" || ! grep -qF '1 passed; 0 failed' "$out/own-test.out" "$out/own-test.log"; then
      fail "the test of the new program did not pass"
    fi
    if guizo own-test-untrue test "$work/untrue"; then
      fail "a test that asks for the wrong change must not pass"
    elif ! grep -qF '0 passed; 1 failed' "$out/own-test-untrue.out" "$out/own-test-untrue.log"; then
      fail "guizo test ended with an error, and does not say that one test failed"
    fi
  else
    refused own-test-python 'needs python3, of version 3.11 or later' test "$work/tested"
  fi

  # A proof cannot lean on an axiom that nobody named: neither the logic's nor one of the program itself.
  cp -r "$own" "$work/classical"
  cat >> "$work/classical/proofs/Lib.antt" << 'END'

from Prim.Axiom use lem
from Prim.Native.Nat use ◌≤◌
from native.Bridge use le_prop

pub classically : 1 ≤ 9
classically = elim (lem (1 ≤ 9) le_prop) [ yes it ↦ it | no _ ↦ omega ]
END
  refused own-axiom 'rests on the axiom `Prim.Axiom.lem`' prove "$work/classical"
  answers own-axiom-named 750 0 run --proved --axiom Prim.Axiom.lem "$work/classical"
fi

if [ "$failures" -gt 0 ]; then
  echo "$failures thing(s) went wrong:"
  cat "$out/failures.txt"
  exit 1
fi
echo "The toolchain in $home does what it says."
