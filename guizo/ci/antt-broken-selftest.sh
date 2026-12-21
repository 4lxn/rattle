#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Tests antt-broken.sh itself, as antt-proofs-selftest.sh tests the gate of the proofs. It runs
# the gate against stand-ins for the checker that misbehave in known ways, and against proof
# folders that are wrong in known ways, and requires the gate to fail on each of them. No checker
# is needed, so this runs in the fast checks. The cases of a broken version with no `file` are
# the ones this test always had, so they show that `file` changes nothing when it is absent.
# Usage: antt-broken-selftest.sh
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

# The start of a checker's words for a statement that no longer holds. The backticks are part of
# the text and must not run anything.
# shellcheck disable=SC2016
refusal='src/Lib.antt:3:9: TypeMismatch: in `the-theorem`: expected type'
# shellcheck disable=SC2016
expected='in `the-theorem`'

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
# Writes a folder with one project at NAME/demo that mounts NAME/libs/spec one `..` away, and one
# broken version that rewrites that mounted spec. Each case has its own spec folder, so a case
# cannot change another one's baseline.
mounted_folder() {
  proofs_folder "$1"
  mkdir -p "$work/$1/libs/spec"
  echo '{"name": "demo", "mounts": {"spec": "../libs/spec"}}' > "$work/$1/demo/antt-project.json"
  echo 'the spec line' > "$work/$1/libs/spec/Literals.antt"
  echo '../libs/spec/Literals.antt' > "$work/$1/demo/broken/one/file"
  echo 'the spec line' > "$work/$1/demo/broken/one/find"
  echo 'the broken spec line' > "$work/$1/demo/broken/one/replace"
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
# The same, but for the file that the project mounts. It reads the mounted file at the path that
# the project gives, so it sees the copy and not the real tree. REL is the mount path as the
# project spells it, which differs when the copy root is further up.
mounted_stand_in() {
  local rel=${4:-../libs/spec/Literals.antt}
  printf '%s\n' "$3" > "$work/$1.txt"
  cat > "$work/$1" << EOF
#!/usr/bin/env bash
if grep -q 'the broken spec line' '$rel' && ! grep -q 'the spec line' '$rel'; then
  cat "$work/$1.txt"
  exit $2
fi
exit 0
EOF
  chmod +x "$work/$1"
}

# expect CHECKER FOLDER pass|fail
expect() {
  local got=pass
  "$here/antt-broken.sh" "$work/$1" "$work/$2" > /dev/null 2>&1 || got=fail
  if [ "$got" != "$3" ]; then
    echo "error: with the stand-in '$1' and the folder '$2' the gate must $3, and it did not" >&2
    exit 1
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

# The cases of the original selftest, unchanged.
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
# shellcheck disable=SC2016
echo 'in `another-theorem`' >> "$work/second-line-not-said/demo/broken/one/EXPECT"
mkdir -p "$work/empty"

# The new cases, for `file`.
mounted_folder mounted-good
mounted_folder mounted-file-missing
echo '../libs/spec/Absent.antt' > "$work/mounted-file-missing/demo/broken/one/file"
mounted_folder mounted-file-escapes
echo '../../../../../../../etc/hostname' > "$work/mounted-file-escapes/demo/broken/one/file"
mounted_folder mounted-file-outside-src
echo 'antt-project.json' > "$work/mounted-file-outside-src/demo/broken/one/file"
mounted_folder mounted-file-not-mounted
mkdir -p "$work/mounted-file-not-mounted/not-mounted"
echo 'not a mount' > "$work/mounted-file-not-mounted/not-mounted/Other.antt"
echo '../not-mounted/Other.antt' > "$work/mounted-file-not-mounted/demo/broken/one/file"
mounted_folder mounted-find-not-in-the-file
echo 'a line that the spec does not have' > "$work/mounted-find-not-in-the-file/demo/broken/one/find"
mounted_folder mounted-find-twice-in-the-file
printf 'the spec line\nthe spec line\n' > "$work/mounted-find-twice-in-the-file/libs/spec/Literals.antt"
mounted_folder mounted-empty-file
: > "$work/mounted-empty-file/demo/broken/one/file"
mounted_folder mounted-missing-mount
rm -r "$work/mounted-missing-mount/libs/spec"
mounted_folder mounted-bad-mount
echo '{"name": "demo", "mounts": {"spec": "libs/spec"}}' > "$work/mounted-bad-mount/demo/antt-project.json"
mounted_folder mounted-second-line-not-said
# shellcheck disable=SC2016
echo 'in `another-theorem`' >> "$work/mounted-second-line-not-said/demo/broken/one/EXPECT"

# One case two levels up, so the copy root is not the folder that holds the project.
mkdir -p "$work/two/demo/src" "$work/two/demo/broken/one" "$work/libs/spec"
echo '{"name": "demo", "mounts": {"spec": "../../libs/spec"}}' > "$work/two/demo/antt-project.json"
printf 'first line\nthe sound line\nlast line\n' > "$work/two/demo/src/Lib.antt"
echo 'the spec line' > "$work/libs/spec/Literals.antt"
echo '../../libs/spec/Literals.antt' > "$work/two/demo/broken/one/file"
echo 'the spec line' > "$work/two/demo/broken/one/find"
echo 'the broken spec line' > "$work/two/demo/broken/one/replace"
printf '%s\n' "$expected" > "$work/two/demo/broken/one/EXPECT"

expect sound good pass
expect accepts-everything good fail
expect refuses-for-another-reason good fail
expect meets-a-limit good fail
expect wrong-call good fail
expect sound no-broken-version fail
expect sound no-expect fail
expect sound no-replace fail
expect sound find-not-in-the-file fail
expect sound find-twice-in-the-file fail
expect sound second-line-not-said fail
expect sound empty fail

expect mounted-sound mounted-good pass
expect mounted-accepts-everything mounted-good fail
expect mounted-refuses-for-another-reason mounted-good fail
expect mounted-meets-a-limit mounted-good fail
expect mounted-sound mounted-file-missing fail
expect mounted-sound mounted-file-escapes fail
expect mounted-sound mounted-file-outside-src fail
expect mounted-sound mounted-file-not-mounted fail
expect mounted-sound mounted-find-not-in-the-file fail
expect mounted-sound mounted-find-twice-in-the-file fail
expect mounted-sound mounted-empty-file fail
expect mounted-sound mounted-missing-mount fail
expect mounted-sound mounted-bad-mount fail
expect mounted-sound mounted-second-line-not-said fail

mounted_stand_in deep-sound 1 "$refusal" '../../libs/spec/Literals.antt'
expect deep-sound two pass

# The gate must leave the project as it found it, and leave no copy behind.
if ! grep -q 'the sound line' "$work/good/demo/src/Lib.antt"; then
  echo "error: the gate changed the file of the project" >&2
  exit 1
fi
if ! grep -qx 'the spec line' "$work/mounted-good/libs/spec/Literals.antt"; then
  echo "error: the gate changed the file of the mount" >&2
  exit 1
fi
if ! grep -qx 'the spec line' "$work/libs/spec/Literals.antt"; then
  echo "error: the gate changed the file of the mount two levels up" >&2
  exit 1
fi
for folder in good mounted-good two; do
  if [ -n "$(find "$work/$folder" -maxdepth 1 -name '.broken.*')" ]; then
    echo "error: the gate left a copy behind in $folder" >&2
    exit 1
  fi
done
echo "ok: the project is as it was, and no copy is left"
echo "selftest: ok"
