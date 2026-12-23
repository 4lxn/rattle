#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Tests original-tests.sh itself: that its parts are the two commands of rattle/README.md, with no
# target in two parts and none in no part, and that it says which way Bazel ended. A stand-in takes
# the place of Bazel, so no compiler is needed and this runs in the fast checks.
# Usage: original-tests-selftest.sh
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
script=$here/original-tests.sh
readme=$here/../../rattle/README.md
build=$here/../../rattle/compiler/BUILD.bazel
work=$(mktemp -d)
trap 'rm -rf "${work:?}"' EXIT
mkdir -p "$work/bin" "$work/rattle"

failed=0
ok() { echo "ok: $1"; }
bad() {
  echo "FAILED: $1" >&2
  failed=1
}

# The commands that the README gives. When a later sync changes them, the parts have to follow.
for line in 'bazel test --define checked=off //... ' 'bazel test //compiler:proved //compiler:verdicts '; do
  if grep -qF "$line" "$readme"; then ok "the README still gives: $line"; else bad "the README no longer gives: $line"; fi
done

# The parts of the first command share out `//...`: the one that begins with it leaves folders out,
# each folder that a part leaves out is what one other part begins with, and there is no part but
# those. So a target is in the part of the longest folder that holds it, and in no other.
table=$(sed -n "/^  cat << 'END'\$/,/^END\$/p" "$script" | sed '1d;$d')
shared=$(awk -F '\t' '$2 == "tests" {
    n = split($3, word, " ")
    begins[word[1]]++
    for (i = 2; i <= n; i++) {
      if (word[i] !~ /^-\/\/.*\/\.\.\.$/) print "odd pattern " word[i] " in " $1
      left_out[substr(word[i], 2)]++
      # A part leaves out only what is inside its own folder.
      folder = substr(word[1], 1, length(word[1]) - 3)
      if (index(substr(word[i], 2), folder) != 1) print $1 " leaves out " word[i] ", which it does not have"
    }
  }
  END {
    if (begins["//..."] != 1) print "no part, or more than one, begins with //..."
    for (p in begins) if (begins[p] != 1) print p " begins " begins[p] " parts"
    for (p in begins) if (p != "//..." && left_out[p] != 1) print p " is left out by " left_out[p] + 0 " parts, not by one"
    for (p in left_out) if (!(p in begins)) print p " is left out, and no part has it"
  }' <<< "$table")
if [ -z "$shared" ]; then ok "the parts of the first command share out //..."; else bad "$shared"; fi

# The second target of the second command stands for a list. The parts have its first target and each
# one of that list, once.
listed=$(sed -n '/^    name = "verdicts",$/,/^)$/s/^        "\(.*\)",$/\1/p' "$build")
proofs=$(awk -F '\t' '$2 == "proofs" { print $3 }' <<< "$table" | tr ' ' '\n' | sort)
if [ -z "$listed" ]; then bad "there is no list of verdicts in $build"; elif
  [ "$proofs" = "$(printf '%s\n' //compiler:proved "$listed" | sort)" ]; then
  ok "the parts of the second command are its first target and each one that its second stands for"
else
  bad "the parts of the second command are not its targets: $(diff <(printf '%s\n' //compiler:proved "$listed" | sort) <(echo "$proofs") | grep '^[<>]' | paste -sd ' ')"
fi
if [ "$(cut -f 1 <<< "$table" | sort | uniq -d)" = "" ]; then ok "each part has its own name"; else bad "two parts have one name"; fi

all=$("$script" parts)
if [ "$(python3 -c 'import json, sys; print("\n".join(json.loads(sys.argv[1])))' "$all" | tr -d '\r')" = "$(cut -f 1 <<< "$table")" ]; then
  ok "without a name, all the parts are listed"
else
  bad "without a name, the list is $all"
fi
if [ "$("$script" parts verdicts rest)" = '["verdicts","rest"]' ]; then ok "the parts that were asked for are listed"; else bad "the list is not of the parts that were asked for"; fi
if said=$("$script" parts rest nothing 2>&1); then bad "a part that is not there was listed"; else
  case $said in
    *"there is no part called nothing"*) ok "a part that is not there is refused" ;;
    *) bad "the refusal of a part that is not there says: $said" ;;
  esac
fi

{ echo "#!/bin/sh"; seq 1 30000; } > "$work/compiler"
printf '{"compiler": {"sha256": "%s"}}\n' "$(sha256sum "$work/compiler" | cut -d' ' -f1)" > "$work/record.json"
printf '{"compiler": {"sha256": "%064d"}}\n' 0 > "$work/other-record.json"
printf '{"halves": [{"compiler": {"sha256": "%064d"}}, {"compiler": {"sha256": "%s"}}]}\n' 0 \
  "$(sha256sum "$work/compiler" | cut -d' ' -f1)" > "$work/halves-record.json"

# The stand-in for Bazel ends as $ENDS says, and tells what it was asked for.
cat > "$work/bin/bazel" << 'EOF'
#!/usr/bin/env bash
if [ "$1" = --version ]; then echo "bazel 0.0.0" && exit; fi
[ -x build/rattle ] || { echo "there is no compiler" && exit 99; }
echo "asked: $*"
echo "::warning::a test printed this"
for word; do case $word in --build_event_json_file=*) echo '{}' > "${word#*=}" ;; esac; done
exit "$ENDS"
EOF
# And the one for `timeout` tells the limit, and runs the command without one.
cat > "$work/bin/timeout" << 'EOF'
#!/usr/bin/env bash
echo "limit: $1 $2 $3"
shift 3
exec "$@"
EOF
chmod +x "$work/bin/bazel" "$work/bin/timeout"

# run NAME ENDS PART [RECORD]: the script with the stand-ins; its output goes to NAME.said.
run() {
  local name=$1 ends=$2 part=$3 record=${4:-$work/record.json}
  ENDS=$ends PATH="$work/bin:$PATH" "$script" run "$work/compiler" "$work/$name" "$part" 7 "$work/rattle" "$record" \
    > "$work/$name.said" 2>&1
}

# fact FOLDER NAME: the value of a fact that a run left.
fact() { awk -F '\t' -v name="$2" '$1 == name { print $2 }' "$work/$1/facts.tsv"; }

if run whole 0 tests; then ok "a part where all passed is no error"; else bad "a part where all passed is an error"; fi
if grep -qxF "limit: --signal=INT --kill-after=600 7m" "$work/whole/log"; then ok "Bazel is told to stop at the limit"; else bad "Bazel is not told to stop at the limit"; fi
if grep -q -- '^asked: test --define checked=off .* -- //tests/\.\.\. -//tests/dialect/\.\.\. -//tests/language/\.\.\. -//tests/programs/\.\.\.$' "$work/whole/log"; then
  ok "Bazel is asked for the targets of the part, as the README asks"
else
  bad "Bazel was asked for something else: $(grep '^asked' "$work/whole/log")"
fi
if [ "$(fact whole part) $(fact whole kind) $(fact whole exit_status)" = "tests tests 0" ] && [ -n "$(fact whole seconds)" ]; then
  ok "the run keeps its facts"
else
  bad "the facts of the run are $(paste -sd ' ' "$work/whole/facts.tsv")"
fi
if [ -s "$work/whole/events.json" ]; then ok "the run keeps what Bazel said of each target"; else bad "the run does not keep what Bazel said of each target"; fi
stop=$(grep -n '^::stop-commands::' "$work/whole.said" | cut -d: -f1)
warned=$(grep -n '^::warning::' "$work/whole.said" | cut -d: -f1)
if [ -n "$stop" ] && [ "$stop" -lt "${warned:-0}" ]; then ok "what a test prints is no command to the forge"; else bad "what a test prints is a command to the forge"; fi

run proofs 0 proved || bad "the part of the proofs is an error"
if grep -q -- '^asked: test --build_event.* -- //compiler:proved$' "$work/proofs/log"; then ok "the second command is asked for without a define"; else bad "the second command was asked for as: $(grep '^asked' "$work/proofs/log")"; fi

for ends in 1 3 4; do
  if run "ends-$ends" "$ends" library && [ "$(fact "ends-$ends" exit_status)" = "$ends" ]; then
    ok "the status $ends of Bazel is an answer, and it is kept"
  else
    bad "the status $ends of Bazel is not kept as an answer"
  fi
done
for ends in 2 8 37 124 137; do
  if run "ends-$ends" "$ends" library; then bad "the status $ends of Bazel passes for an answer"; elif
    grep -q "Bazel did not get to the end of library" "$work/ends-$ends.said"; then ok "the status $ends of Bazel is an error"; else
    bad "the status $ends of Bazel is an error without the words for it"; fi
done

rm -rf "$work/rattle/build"
if run other 0 library "$work/other-record.json"; then bad "another compiler was used"; elif
  grep -q "the sha256 of the compiler is" "$work/other.said" && [ ! -e "$work/rattle/build/rattle" ]; then ok "another compiler is refused, and is not put in place"; else
  bad "another compiler was refused with: $(cat "$work/other.said")"; fi
if run halves 0 library "$work/halves-record.json"; then ok "a record with halves gives the compiler of the last one"; else
  bad "a record with halves was refused with: $(cat "$work/halves.said")"; fi
if run nowhere 0 nowhere; then bad "a part that is not there was run"; else ok "a part that is not there is not run"; fi

if [ "$failed" -ne 0 ]; then
  echo "selftest: FAILED" >&2
  exit 1
fi
echo "selftest: ok"
