#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Tests programs.sh itself, as installments-selftest.sh tests the script of that example. It runs the
# script on a copy of the programs, with stand-ins for the compiler, for Bazel, for Cargo, for the
# programs that were proved, and for their comparisons, which have tests of their own. The script must
# succeed when they behave, and fail on every way of misbehaving that is named here, with the words
# that belong to it. The mistakes are the real ones, so this also sees whether they still fit the
# programs, and whether each one is in the function that its file names. No compiler is needed, so
# this runs in the fast checks.
# Usage: programs-selftest.sh
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "${work:?}"' EXIT

programs=$work/guizo/programs
written=$work/as-written
mkdir -p "$work/guizo" "$work/bin"
cp -r "$here/../programs" "$programs"
cp -r "$here/../programs" "$written"
# These two comparisons build a program in Rust and ask it thousands of times. These lines stand for them.
for folder in "$programs" "$written"; do
  cat > "$folder/read_messages/compare.sh" << 'EOF'
#!/usr/bin/env bash
said=$(for name in read_to_agent read_from_agent write_to_agent write_from_agent; do "$1/bazel-bin/$name/$name"; done | paste -s -d /)
[ "$said" = 'lines/lines/frames/frames' ]
EOF
  printf '%s\n' '#!/usr/bin/env bash' '[ "$("$1/bazel-bin/keep_registry/keep_registry")" = registry ]' \
    > "$folder/keep_registry/compare.sh"
done
seq 1 30000 > "$work/compiler"
printf '{"compiler": {"sha256": "%s"}}\n' "$(sha256sum "$work/compiler" | cut -d' ' -f1)" > "$work/record.json"
printf '{"compiler": {"sha256": "%064d"}}\n' 0 > "$work/other-record.json"
echo '{"compiler": {"sha256": "not known"}}' > "$work/no-record.json"

# The stand-in for Bazel. It decides by the sources in the folder where it is started, so the script
# can succeed only if it really puts each mistake there. $MISBEHAVES names what it does wrong.
cat > "$work/bin/bazel" << 'EOF'
#!/usr/bin/env bash
set -eu

# refuse STATUS TEXT: ends as a build does when the compiler has an error.
refuse() {
  printf '%s\n' 'ERROR: BUILD.bazel:1:1: a step failed: (Exit 1)' "$2" '  where it is' 'Use --verbose_failures' >&2
  exit "$1"
}

# builds PROGRAM TEXT: puts a program there that says the text.
builds() {
  mkdir -p "bazel-bin/$1"
  printf '#!/bin/sh\necho "%s"\n' "$2" > "bazel-bin/$1/$1"
  chmod +x "bazel-bin/$1/$1"
}

case $1 in
  query) echo //windows_paths:windows_paths.dev && exit ;;
  run) echo "the goals that are open in ${!#}" && exit ;;
  test)
    [ "$MISBEHAVES" != fails-a-test ] || refuse 3 'FAILED  digest_abc: returned an error'
    exit
    ;;
esac
# The crate that has another text, the module, and the function or the table where it is.
read -r crate module function < <(diff -r -U0 -F '\(fn\|static\) ' -x 'bazel-*' "$AS_WRITTEN" . |
  sed -n 's,^+++ \./\([^/]*\)/src/\([a-z0-9_]*\)\.rt.*,\1 \2,p; s/^@@.* \(fn\|static\) \([A-Za-z0-9_]*\)[(:<].*/\2/p' |
  head -n 2 | paste -s -d ' ') || true
if [ -z "$crate" ]; then
  [ "$MISBEHAVES" != proves-nothing ] || refuse 1 'error: a goal is open'
  answers='the answers of the rule'
  [ "$MISBEHAVES" != answers-otherwise ] || answers='other answers'
  digests='the digests of the standard'
  [ "$MISBEHAVES" != digests-otherwise ] || digests='other digests'
  facts='the facts'
  [ "$MISBEHAVES" != facts-otherwise ] || facts='other facts'
  builds check_windows_paths "$answers"
  builds print_sha256 "$digests"
  builds report_host "$facts"
  builds report_usage 'the use'
  lines=lines
  [ "$MISBEHAVES" != messages-otherwise ] || lines='other lines'
  builds read_to_agent "$lines"
  builds read_from_agent lines
  builds write_to_agent frames
  builds write_from_agent frames
  limits='what timeout does'
  [ "$MISBEHAVES" != limits-otherwise ] || limits='something else'
  builds run_with_limit "$limits"
  registry=registry
  [ "$MISBEHAVES" != registry-otherwise ] || registry='half a registry'
  builds keep_registry "$registry"
  found='the lines of grep'
  [ "$MISBEHAVES" != lines-otherwise ] || found='other lines'
  builds print_matching_lines "$found"
  exit
fi
# A proof has the name of its function, after that of the module when the function is not at the top of the crate.
name=$module-$function
case $module in lib | main) name=$function ;; esac
# Where the proof is the program's own, the first error is about a line of that proof.
case $crate/$function in
  check_windows_paths/main) reason='error: no proof was found
15 | main-returns known _ ends' ;;
  windows_paths/tell) reason='error: this is not what was expected
23 | equal_appends {originals = known.args.path.now}' ;;
  print_sha256/main) reason='error: no proof was found
81 | main-returns-else-answer known _ ends
the goal fails, where it asks for `◌≡◌ {A = ℕ} 0 2`' ;;
  print_sha256/hex_line) reason='error: no proof was found
65 | grind_qf (step, known.loop-byte.invariant)
72 | grind_qf (done)' ;;
  sha256/feed_forward) reason='error: the two types differ only where one has `known.element-v-8.value` (expected) and the other has `known.element-v-7.value` (found)
151 | known.element-v-8.is' ;;
  print_matching_lines/matching_lines) reason="error: \`matching_lines\` has goals that its tactic doesn't prove
one has \`known.loop-byte.line\` (expected) and the other has \`way.new-line-then-not-is_empty.result\` (found)" ;;
  print_matching_lines/main) reason='error: expected type `◌≡◌ {A = ℕ} 0 2`
expected type `◌≡◌ {A = ℕ} 1 2`
expected type `known.if-is_empty.value ≡ 1`' ;;
  report_host/print) reason='error: `grind` stopped at its own limit
70 | std::fs::remove_file uses `std::fs::remove::remove_file`, which may do any IO, under clauses about IO' ;;
  report_host/read_all) reason='error: this is not what was expected
45 | (IsOpenBy known.borrow-read.new)' ;;
  report_usage/main) reason='error: `grind` found no proof' ;;
  sha256/K) reason='error: the two types differ: expected type `K ≡ k`, but this has type `K ≡ K`' ;;
  read_to_agent/main | write_to_agent/main) reason='error: no proof was found
the goal fails, list a lemma about the terms that it did not look into' ;;
  read_messages/report) reason="error: \`report\` has goals that its tactic doesn't prove
the record has no field \`after-if-is_fine\`" ;;
  postcard/read_u16) reason='error: the two types differ: expected type `none ≡ u16 known.args.bytes.now`' ;;
  run_with_limit/follow) reason="error: \`follow\` has goals that its tactic doesn't prove
a value that can't be dropped is lost here" ;;
  run_with_limit/ask | run_with_limit/finish | run_with_limit/look | run_with_limit/signal | run_with_limit/wait)
    reason="error: \`child-impl-Child-$function\` has goals that its tactic doesn't prove" ;;
  # The options of the file are above every function.
  run_with_limit/) reason='error: the two types differ: expected type `Own {0} (Appends (request "open" (524610 ∷ 384 ∷ []))' ;;
  machines/place) reason="error: \`telling-place\` has goals that its tactic doesn't prove
the goal does not follow from what it read. All of that holds, and the goal fails, at \`length known.args.machines.now\` = 1, \`known.loop-i.i\` = 0" ;;
  keep_registry/main) reason='error: expected type `Ends (arguments known.this-call.ends) known.keep.io 2`, but this has type `Ends (arguments known.this-call.ends) known.keep.io 0`' ;;
  keep_registry/refusal) reason='error: the two types differ only where one has `digits_within known.args.number known.args.number`
the other has `digits_within known.wrapping_add.result known.wrapping_add.result`' ;;
  keep_registry/write_all) reason='error: as printed, the two types first differ where one has `known.in-Ok.field-0` (expected), right after `drop`, and the other has `known.len-2.result` (found)' ;;
  keep_registry/save) reason='error: `file-save` has goals that its tactic doesn'"'"'t prove
expected type `pos 0 ≤ℤ known.open-opened.result`
the two types first differ where one has `known.args.text.now` (expected), right after `Drafts known.args.draft.now`, and the other has `known.index.result.now` (found)' ;;
  # Here too the options of the file are above every function.
  keep_registry/) reason='error: the two types differ only where one has `524737` (expected) and the other has `524865` (found)' ;;
  *) reason="error: \`$name\` has goals that its tactic doesn't prove" ;;
esac
case $MISBEHAVES in
  accepts-everything) ;;
  breaks-down) refuse 37 "$reason" ;;
  refuses-for-another-reason) refuse 1 'error: this is something else' ;;
  says-it-second) refuse 1 "error: this is something else
$reason" ;;
  *) refuse 1 "$reason" ;;
esac
EOF

# The stand-in for Cargo, which builds the program that asks sysinfo.
cat > "$work/bin/cargo" << 'EOF'
#!/usr/bin/env bash
set -eu
[ "$MISBEHAVES" != builds-no-sysinfo ] || exit 101
[[ " $* " == *' --locked --manifest-path '*'/report_host/original/Cargo.toml '* ]]
mkdir -p "${!#}/release"
printf '#!/bin/sh\necho "the facts of sysinfo"\n' > "${!#}/release/report_host_sysinfo"
chmod +x "${!#}/release/report_host_sysinfo"
EOF

# The stand-in for the comparisons. Anything else that is asked of Python goes to Python.
cat > "$work/bin/python3" << EOF
#!/usr/bin/env bash
case " \$* " in
  *' same-answers '*) wanted='the answers of the rule' ;;
  *' same-digests '*) wanted='the digests of the standard' ;;
  *' same-limits '*) wanted='what timeout does' ;;
  *' same-lines '*) wanted='the lines of grep' ;;
  *' same-facts '*)
    said=\$(for program in "\${@: -3}"; do "\$program"; done | paste -s -d /)
    [ "\$said" = 'the facts/the use/the facts of sysinfo' ]
    exit
    ;;
  *) exec "$(command -v python3)" "\$@" ;;
esac
[ "\$("\${!#}")" = "\$wanted" ]
EOF
chmod +x "$work/bin/bazel" "$work/bin/cargo" "$work/bin/python3"

# expect MISBEHAVES [TEXT [RECORD]]: runs the script with the stand-ins. It must succeed, or with a
# TEXT it must fail and say that. It must leave the programs as they were.
expect() {
  local status=0
  MISBEHAVES=$1 AS_WRITTEN=$written PATH=$work/bin:$PATH "$here/programs.sh" prove \
    "$work/compiler" "$work/out" "$work/cache" "$programs" "$work/${3:-record.json}" > "$work/said" 2>&1 || status=$?
  if [ -z "${2:-}" ] && [ "$status" -ne 0 ]; then
    cat "$work/said" >&2
    echo "error: with the stand-in '$1' the script must succeed, and it did not" >&2
    exit 1
  fi
  if [ -n "${2:-}" ] && { [ "$status" -eq 0 ] || ! grep '^error: ' "$work/said" | grep -qF -- "$2"; }; then
    cat "$work/said" >&2
    echo "error: with the stand-in '$1' the script must fail and say '$2', and it ended with status $status" >&2
    exit 1
  fi
  if ! diff -r -x 'bazel-*' "$written" "$programs" >&2; then
    echo "error: with the stand-in '$1' the script left a mistake in the programs" >&2
    exit 1
  fi
  echo "ok: with $1 the script must ${2:+fail and say: }${2:-succeed}"
}

# says FILE TEXT: the file has to have the text.
says() {
  if ! grep -qF -- "$2" "$1"; then
    cat "$1" >&2
    echo "error: this text is not in $(basename "$1"): $2" >&2
    exit 1
  fi
  echo "ok: $(basename "$1") says: $2"
}

expect nothing
says "$work/out/summary.md" "each of the $(find "$written" -name '*.diff' | wc -l | tr -d ' ') mistakes"

# One mistake in each program is enough for the rest.
find "$programs" "$written" -name '*.diff' ! -name space-at-the-end.diff ! -name wrong-status.diff -delete
expect proves-nothing 'the programs were not proved'
says "$work/said" 'the goals that are open in //windows_paths:windows_paths.dev'
expect answers-otherwise 'do not give the same answers'
expect digests-otherwise 'do not give the same digests'
expect facts-otherwise 'do not say the same as sysinfo'
expect lines-otherwise 'print_matching_lines and grep do not print the same lines'
expect fails-a-test 'a test of the library coilregex failed'
expect builds-no-sysinfo 'the program that asks sysinfo was not built'
expect fails-a-test 'a test of the library sha256 failed'
expect fails-a-test 'a test of the library host_facts failed'
expect fails-a-test 'a test of the libraries for messages failed'
expect messages-otherwise 'the programs for messages and the one in Rust do not give the same answers'
expect fails-a-test 'a test of the library time_limit failed'
expect limits-otherwise 'run_with_limit does not do with a command what timeout does'
expect fails-a-test 'a test of the library machines failed'
expect registry-otherwise 'keep_registry and the program in Rust do not leave the same registry'
expect accepts-everything 'with mistake-space-at-the-end it ended with 0'
expect accepts-everything 'with mistake-wrong-status it ended with 0'
expect breaks-down 'it ended with 37'
expect refuses-for-another-reason 'the first error with mistake-space-at-the-end does not say'
expect says-it-second 'the first error with mistake-space-at-the-end does not say'
expect nothing 'and the record has 0000' other-record.json
expect nothing 'has no sha256 of a compiler' no-record.json

# A mistake that the script cannot use is an error, and not one mistake less.
for folder in "$programs" "$written"; do
  mistake=$folder/windows_paths/mistakes/space-at-the-end.diff
  sed -i '/^Refused with: /d' "$mistake"
  sed 's/^-/-not in the program /' "$folder/check_windows_paths/mistakes/wrong-status.diff" > "$folder/check_windows_paths/mistakes/old.diff"
done
expect nothing 'mistake-space-at-the-end does not say what it is refused with'
expect nothing 'mistake-old does not fit the program'
find "$programs" "$written" -name '*.diff' -delete
expect nothing 'no mistake was refused'

# The names that say what may be kept: the same ones for the same sources, and another one for another
# library, for other uses of it and for other programs.
library=(antt/lib rattle/antt rattle/bazel rattle/examples/zlib rattle/library rattle/logic)
git -C "$work" init -q
for folder in "${library[@]}"; do
  mkdir -p "$work/$folder"
  echo one > "$work/$folder/file"
done
# names TEXT: commits what is there, and says in one line the names of the library, of its uses and of
# the programs.
names() {
  git -C "$work" add -- "${library[@]}" guizo/programs
  git -C "$work" -c user.name=selftest -c user.email=selftest@example.com commit -q -m "$1"
  "$here/programs.sh" key "$programs" "$work/record.json" | cut -d= -f2 | tr '\n' ' '
}
# changed BEFORE AFTER: which of the three names are others.
changed() {
  local before after
  read -r -a before <<< "$1"
  read -r -a after <<< "$2"
  [ "${#before[@]} ${#after[@]}" = "3 3" ] || { echo "not three names: $1 and $2" && return; }
  [ "${before[0]}" = "${after[0]}" ] || printf 'library '
  [ "${before[1]}" = "${after[1]}" ] || printf 'uses '
  [ "${before[2]}" = "${after[2]}" ] || printf 'programs '
}
first=$(names first)
echo two > "$work/rattle/library/file"
library_changed=$(names library)
echo '# another use' >> "$programs/MODULE.bazel"
uses_changed=$(names uses)
echo '// another program' > "$programs/another.rt"
programs_changed=$(names programs)
said=$(changed "$first" "$library_changed")/$(changed "$library_changed" "$uses_changed")/$(changed "$uses_changed" "$programs_changed")
if [ "$said" != "library /uses programs /programs " ]; then
  echo "error: another library, another use and another program change these names: $said" >&2
  exit 1
fi
echo "ok: another library has another name, and so have other uses of it and other programs"
echo "selftest: ok"
