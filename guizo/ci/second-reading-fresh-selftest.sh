#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Tests antt/tools/second-reading/fresh.sh, which checks a folder twice and compares the files that
# the two checks leave in their caches. The script of the base does not look at how the checks ended,
# so it passes two checks that were refused, if they left the same files. The fork corrected that.
#
# The script is run against a stand-in for AnTT, so nothing is built and this is one of the fast
# checks. The script of the base is run on the same folders and must pass the ones that hold a refused
# check: a test that the base does not fail would not have seen the defect.
# Usage: second-reading-fresh-selftest.sh
set -euo pipefail

root=$(cd "$(dirname "$0")/../.." && pwd)
script=antt/tools/second-reading/fresh.sh
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

mkdir "$work/scripts"
cp "$root/$script" "$work/scripts/fork"
if ! git -C "$root" show "rattle-base-3237c149:$script" > "$work/scripts/base"; then
  echo "error: the base of the fork is not in this clone, and the test needs its script" >&2
  exit 1
fi

# The stand-in for AnTT. A check writes into the cache the files that the folder lists for it, and
# ends with the status that the folder gives it.
cat > "$work/antt" << 'EOF'
#!/usr/bin/env bash
case ${ANTT_FLIP-} in
  '') how=kept ;;
  fresh) how=fresh ;;
  *) echo "no flip is called $ANTT_FLIP"; exit 2 ;;
esac
mkdir -p "$ANTT_CACHE_DIR"
while read -r name text; do
  echo "$text" > "$ANTT_CACHE_DIR/$name.oantt"
done < "$how.files"
echo "the last line of the $how check"
exit "$(cat "$how.status")"
EOF
# One that was built without the flips does not know the variable.
printf '#!/usr/bin/env bash\nexit 0\n' > "$work/antt-without-flips"
chmod +x "$work/antt" "$work/antt-without-flips"

# folder NAME STATUS_OF_KEPT STATUS_OF_FRESH
# A folder whose two checks leave the same two files.
folder() {
  mkdir "$work/$1"
  echo "$2" > "$work/$1/kept.status"
  echo "$3" > "$work/$1/fresh.status"
  printf 'Nat one\nList two\n' | tee "$work/$1/kept.files" > "$work/$1/fresh.files"
}

# expect SCRIPT ANTT STATUS TEXT FOLDER...
# The script must end with STATUS and say TEXT.
expect() {
  local which=$1 antt=$2 wanted=$3 text=$4 status=0 said
  shift 4
  said=$(cd "$work" && bash "scripts/$which" "$work/$antt" "$work/caches" "$@" 2>&1) || status=$?
  if [ "$status" != "$wanted" ]; then
    printf '%s\n' "$said" >&2
    echo "error: the script of the $which on '$*' must end with $wanted, and it ended with $status" >&2
    exit 1
  fi
  case $said in
    *"$text"*) ;;
    *)
      printf '%s\n' "$said" >&2
      echo "error: the script of the $which on '$*' did not say: $text" >&2
      exit 1
      ;;
  esac
  echo "ok: the script of the $which on '$*' with '$antt' ends with $wanted"
}

folder sound 0 0
folder both-refused 1 1
folder kept-refused 1 0
folder fresh-refused 0 1
folder files-differ 0 0
printf 'Nat one\nList other\n' > "$work/files-differ/fresh.files"
folder no-files 0 0
: > "$work/no-files/kept.files"
: > "$work/no-files/fresh.files"

# What the two scripts say alike.
for which in fork base; do
  expect "$which" antt 0 'sound: 2 files, 0 differ' sound
  expect "$which" antt 1 'files-differ: 2 files, 1 differ' files-differ
  expect "$which" antt 1 'no-files: 0 files, 0 differ' no-files
  expect "$which" antt-without-flips 2 'has no flips' sound
done

# The defect. The base passes every folder with a refused check.
expect base antt 0 'both-refused: 2 files, 0 differ' both-refused
expect base antt 0 'kept-refused: 2 files, 0 differ' kept-refused
expect base antt 0 'fresh-refused: 2 files, 0 differ' fresh-refused

# The correction. It says which check failed, and shows the end of its log.
expect fork antt 1 'both-refused: the kept check failed' both-refused
expect fork antt 1 'both-refused: the fresh check failed' both-refused
expect fork antt 1 'kept-refused: the kept check failed' kept-refused
expect fork antt 1 'fresh-refused: the fresh check failed' fresh-refused
expect fork antt 1 'the last line of the fresh check' fresh-refused
# A sound folder after a refused one does not take the failure back.
expect fork antt 1 'sound: 2 files, 0 differ' both-refused sound

echo "selftest: ok"
