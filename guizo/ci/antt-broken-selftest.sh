#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Tests antt-broken.sh itself, as antt-proofs-selftest.sh tests the gate of the proofs. It runs
# the gate against stand-ins for the checker that misbehave in known ways, and against proof
# folders that are wrong in known ways, and requires the gate to fail on each of them with the
# error that the case plants. No checker is needed, so this runs in the fast checks. The cases of
# a broken version with no `file` are the ones this test always had, so they show that `file`
# changes nothing when it is absent.
# Usage: antt-broken-selftest.sh
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
# The gate makes its temporary folders here, so that the last check sees one that is left.
mkdir "$work/tmp"
export TMPDIR=$work/tmp

# The start of a checker's words for a statement that no longer holds. The backticks are part of
# the text and must not run anything.
# shellcheck disable=SC2016
refusal='src/Lib.antt:3:9: TypeMismatch: in `the-theorem`: expected type'
# shellcheck disable=SC2016
expected='in `the-theorem`'
# shellcheck disable=SC2016
other='in `another-theorem`'
printf '%s\n' "$refusal" > "$work/refusal.txt"

# proofs_folder NAME
# Writes a folder with one project and one broken version of it, as the gate wants them.
proofs_folder() {
  mkdir -p "$work/$1/demo/src" "$work/$1/demo/broken/one"
  echo '{"name": "demo"}' > "$work/$1/demo/antt-project.json"
  printf 'first line\nthe sound line\nlast line\n' > "$work/$1/demo/src/Lib.antt"
  echo 'the sound line' > "$work/$1/demo/broken/one/find"
  echo 'the broken line' > "$work/$1/demo/broken/one/replace"
  printf '%s\n' "$expected" > "$work/$1/demo/broken/one/EXPECT"
}

# mounted_folder NAME
# Writes a folder with one project at NAME/demo that mounts NAME/libs/spec one `..` away, and two
# broken versions: `one` rewrites src/Lib.antt, as every project needs, and `two` rewrites that
# mounted spec. Each case has its own spec folder, so a case cannot change another one's baseline.
mounted_folder() {
  proofs_folder "$1"
  mkdir -p "$work/$1/libs/spec" "$work/$1/demo/broken/two"
  echo '{"name": "demo", "mounts": {"spec": "../libs/spec"}}' > "$work/$1/demo/antt-project.json"
  echo 'the spec line' > "$work/$1/libs/spec/Literals.antt"
  echo '../libs/spec/Literals.antt' > "$work/$1/demo/broken/two/file"
  echo 'the spec line' > "$work/$1/demo/broken/two/find"
  echo 'the broken spec line' > "$work/$1/demo/broken/two/replace"
  printf '%s\n' "$expected" > "$work/$1/demo/broken/two/EXPECT"
}

# stand_in NAME STATUS TEXT
# Writes a fake checker. It answers with STATUS and TEXT when the file it is asked about holds
# the broken line in place of the sound one, and it accepts any other file. So the gate can pass
# only if it really wrote the change.
stand_in() {
  printf '%s\n' "$3" > "$work/$1.txt"
  cat > "$work/$1" << EOF
#!/usr/bin/env bash
if grep -q 'the broken line' src/Lib.antt && ! grep -q 'the sound line' src/Lib.antt; then
  cat "$work/$1.txt"
  exit $2
fi
exit 0
EOF
  chmod +x "$work/$1"
}

# mounted_stand_in NAME STATUS TEXT [REL]
# The same, but for the file that the broken version `two` names. It reads that file at the path
# that the project gives, so it sees the copy and not the real tree. REL is that path, which is
# the mounted spec unless it is given. It refuses the broken src/Lib.antt as a sound checker does,
# so the answer about the other file decides the case.
mounted_stand_in() {
  local rel=${4:-../libs/spec/Literals.antt}
  printf '%s\n' "$3" > "$work/$1.txt"
  cat > "$work/$1" << EOF
#!/usr/bin/env bash
if grep -q 'the broken line' src/Lib.antt; then
  cat "$work/refusal.txt"
  exit 1
fi
if grep -q 'the broken spec line' '$rel' && ! grep -q 'the spec line' '$rel'; then
  cat "$work/$1.txt"
  exit $2
fi
exit 0
EOF
  chmod +x "$work/$1"
}

# expect CHECKER FOLDER pass
# expect CHECKER FOLDER fail TEXT
# TEXT is a part of the error that the case plants. A gate that fails for another reason did not
# notice what was planted.
expect() {
  local got=pass said
  if [ "$3" = fail ] && [ -z "${4-}" ]; then
    echo "error: the case of '$1' and '$2' does not say which error it plants" >&2
    exit 1
  fi
  said=$("$here/antt-broken.sh" "$work/$1" "$work/$2" 2>&1) || got=fail
  if [ "$got" != "$3" ]; then
    printf '%s\n' "$said" >&2
    echo "error: with the stand-in '$1' and the folder '$2' the gate must $3, and it did not" >&2
    exit 1
  fi
  if [ "$3" = fail ]; then
    case $said in
      *"$4"*) ;;
      *)
        printf '%s\n' "$said" >&2
        echo "error: with the stand-in '$1' and the folder '$2' the gate did not say: $4" >&2
        exit 1
        ;;
    esac
  fi
  echo "ok: $1 on $2, the gate must $3"
}

stand_in sound 1 "$refusal"
stand_in accepts-everything 0 ""
stand_in refuses-for-another-reason 1 "src/Lib.antt:1:1: Parse: this is not the statement"
stand_in meets-a-limit 3 "$refusal"
stand_in wrong-call 2 ""

mounted_stand_in mounted-sound 1 "$refusal"
mounted_stand_in mounted-accepts-everything 0 ""
mounted_stand_in mounted-refuses-for-another-reason 1 "src/Lib.antt:1:1: Parse: this is not the statement"
mounted_stand_in mounted-meets-a-limit 3 "$refusal"

# The cases of the original selftest.
proofs_folder good
proofs_folder no-broken-version
rm -r "$work/no-broken-version/demo/broken"
proofs_folder no-expect
rm "$work/no-expect/demo/broken/one/EXPECT"
proofs_folder no-replace
rm "$work/no-replace/demo/broken/one/replace"
proofs_folder find-not-in-the-file
echo 'a line that the file does not have' > "$work/find-not-in-the-file/demo/broken/one/find"
proofs_folder find-twice-in-the-file
printf 'the sound line\nthe sound line\n' > "$work/find-twice-in-the-file/demo/src/Lib.antt"
proofs_folder second-line-not-said
echo "$other" >> "$work/second-line-not-said/demo/broken/one/EXPECT"
mkdir -p "$work/empty"

# The new cases, for `file`.
mounted_folder mounted-good
mounted_folder mounted-only
rm -r "$work/mounted-only/demo/broken/one"
mounted_folder mounted-file-missing
echo '../libs/spec/Absent.antt' > "$work/mounted-file-missing/demo/broken/two/file"
mounted_folder mounted-file-escapes
echo '../../../../../../../etc/passwd' > "$work/mounted-file-escapes/demo/broken/two/file"
mounted_folder mounted-file-outside-src
echo 'antt-project.json' > "$work/mounted-file-outside-src/demo/broken/two/file"
mounted_folder mounted-file-not-mounted
mkdir -p "$work/mounted-file-not-mounted/not-mounted"
echo 'not a mount' > "$work/mounted-file-not-mounted/not-mounted/Other.antt"
echo '../not-mounted/Other.antt' > "$work/mounted-file-not-mounted/demo/broken/two/file"
mounted_folder mounted-no-mounts
echo '{"name": "demo"}' > "$work/mounted-no-mounts/demo/antt-project.json"
mounted_folder mounted-find-not-in-the-file
echo 'a line that the spec does not have' > "$work/mounted-find-not-in-the-file/demo/broken/two/find"
mounted_folder mounted-find-twice-in-the-file
printf 'the spec line\nthe spec line\n' > "$work/mounted-find-twice-in-the-file/libs/spec/Literals.antt"
mounted_folder mounted-empty-file
: > "$work/mounted-empty-file/demo/broken/two/file"
mounted_folder mounted-file-is-a-folder
rm "$work/mounted-file-is-a-folder/demo/broken/two/file"
mkdir "$work/mounted-file-is-a-folder/demo/broken/two/file"
mounted_folder mounted-missing-mount
echo '{"name": "demo", "mounts": {"spec": "../libs/spec", "absent": "../libs/absent"}}' \
  > "$work/mounted-missing-mount/demo/antt-project.json"
mounted_folder mounted-bad-mount
echo '{"name": "demo", "mounts": {"spec": "libs/spec"}}' > "$work/mounted-bad-mount/demo/antt-project.json"
mounted_folder mounted-second-line-not-said
echo "$other" >> "$work/mounted-second-line-not-said/demo/broken/two/EXPECT"

# Files under src/ that are not src/Lib.antt, and links. The change has to reach the file that the
# checker reads at the place that `file` names, and leave the file behind a link as it is.
mounted_folder other-file
echo 'the spec line' > "$work/other-file/demo/src/Other.antt"
echo 'src/Other.antt' > "$work/other-file/demo/broken/two/file"
mounted_folder file-in-a-subfolder
mkdir "$work/file-in-a-subfolder/demo/src/Deep"
echo 'the spec line' > "$work/file-in-a-subfolder/demo/src/Deep/Other.antt"
echo 'src/Deep/Other.antt' > "$work/file-in-a-subfolder/demo/broken/two/file"
mounted_folder src-link
mkdir "$work/src-link/elsewhere"
echo 'the spec line' > "$work/src-link/elsewhere/Real.antt"
ln -s ../../elsewhere/Real.antt "$work/src-link/demo/src/Other.antt"
echo 'src/Other.antt' > "$work/src-link/demo/broken/two/file"
mounted_folder mounted-link
mkdir "$work/mounted-link/elsewhere"
echo 'the spec line' > "$work/mounted-link/elsewhere/Real.antt"
ln -s ../../elsewhere/Real.antt "$work/mounted-link/libs/spec/Link.antt"
echo '../libs/spec/Link.antt' > "$work/mounted-link/demo/broken/two/file"

# One case two levels up, so the copy root is not the folder that holds the project.
mounted_folder two
mkdir "$work/libs"
mv "$work/two/libs/spec" "$work/libs/spec"
echo '{"name": "demo", "mounts": {"spec": "../../libs/spec"}}' > "$work/two/demo/antt-project.json"
echo '../../libs/spec/Literals.antt' > "$work/two/demo/broken/two/file"

expect sound good pass
expect accepts-everything good fail 'demo/broken/one was accepted, so no statement notices this defect'
expect refuses-for-another-reason good fail "the refusal does not say: $expected"
expect meets-a-limit good fail 'demo/broken/one got exit status 3, and 1 (refused) was expected'
expect wrong-call good fail 'demo/broken/one got exit status 2, and 1 (refused) was expected'
expect sound no-broken-version fail 'demo has no broken version'
expect sound no-expect fail 'demo/broken/one needs the files find, replace and EXPECT'
expect sound no-replace fail 'demo/broken/one needs the files find, replace and EXPECT'
expect sound find-not-in-the-file fail 'stands 0 times in src/Lib.antt, and once was expected'
expect sound find-twice-in-the-file fail 'stands 2 times in src/Lib.antt, and once was expected'
expect sound second-line-not-said fail "the refusal does not say: $other"
expect sound empty fail 'no proof project was found'

expect mounted-sound mounted-good pass
expect mounted-accepts-everything mounted-good fail 'demo/broken/two was accepted, so no statement notices this defect'
expect mounted-refuses-for-another-reason mounted-good fail "demo/broken/two was refused, but the refusal does not say: $expected"
expect mounted-meets-a-limit mounted-good fail 'demo/broken/two got exit status 3, and 1 (refused) was expected'
expect mounted-sound mounted-only fail 'demo has no broken version of its own model, because each one changes a mounted file'
expect mounted-sound mounted-file-missing fail 'names ../libs/spec/Absent.antt, and no such file exists'
expect mounted-sound mounted-file-escapes fail 'the file is neither in the project nor under a mount: /etc/passwd'
expect mounted-sound mounted-file-outside-src fail 'names antt-project.json, and a file inside the project has to be under src/'
expect mounted-sound mounted-file-not-mounted fail 'the file is neither in the project nor under a mount'
expect mounted-sound mounted-no-mounts fail 'the file is outside the project, and the project mounts nothing'
expect mounted-sound mounted-find-not-in-the-file fail 'stands 0 times in libs/spec/Literals.antt, and once was expected'
expect mounted-sound mounted-find-twice-in-the-file fail 'stands 2 times in libs/spec/Literals.antt, and once was expected'
expect mounted-sound mounted-empty-file fail 'has an empty file, and it names the file to rewrite'
expect mounted-sound mounted-file-is-a-folder fail 'has a file that is not a regular file'
expect mounted-sound mounted-missing-mount fail 'mount absent names ../libs/absent, and no such folder exists'
expect mounted-sound mounted-bad-mount fail 'mount spec has to start with .. components, not libs/spec'
expect mounted-sound mounted-second-line-not-said fail "the refusal does not say: $other"

mounted_stand_in deep-sound 1 "$refusal" '../../libs/spec/Literals.antt'
expect deep-sound two pass
mounted_stand_in other-file-sound 1 "$refusal" 'src/Other.antt'
expect other-file-sound other-file pass
expect other-file-sound src-link pass
mounted_stand_in subfolder-sound 1 "$refusal" 'src/Deep/Other.antt'
expect subfolder-sound file-in-a-subfolder pass
mounted_stand_in link-sound 1 "$refusal" '../libs/spec/Link.antt'
expect link-sound mounted-link pass

# The gate must leave the real files as it found them, and leave no copy behind.
if ! grep -qx 'the sound line' "$work/good/demo/src/Lib.antt"; then
  echo "error: the gate changed the file of the project" >&2
  exit 1
fi
for file in mounted-good/libs/spec/Literals.antt libs/spec/Literals.antt \
  other-file/demo/src/Other.antt src-link/elsewhere/Real.antt mounted-link/elsewhere/Real.antt; do
  if ! grep -qx 'the spec line' "$work/$file"; then
    echo "error: the gate changed $file, and it may change only its copy" >&2
    exit 1
  fi
done
if [ -n "$(find "$work" -name '.broken.*')" ] || [ -n "$(find "$work/tmp" -mindepth 1)" ]; then
  echo "error: the gate left a copy behind" >&2
  exit 1
fi
echo "ok: the real files are as they were, and no copy is left"
echo "selftest: ok"
