#!/usr/bin/env bash
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

# Checks that the statements of each proof project notice a broken model. A project of
# guizo/proofs keeps broken versions of itself in its folder `broken`, one folder each, with three
# files. `find` holds a piece of text that stands exactly once in src/Lib.antt. `replace` holds
# the text that takes its place. `EXPECT` holds, one per line, what the refusal must say: each
# line names a declaration that can no longer be proved.
#
# The gate writes the changed project beside the real one and runs the checker on it. The checker
# must refuse it with exit status 1, and the refusal must contain every line of EXPECT.
#
# A broken version that is accepted means that no statement of the project notices that defect:
# the statements say less than they seem to, and the gate fails. It also fails when the text of
# `find` stands in the file no times or more than once, because then the file moved on and the
# broken version has to follow it. And it fails for a project that has no broken version.
#
# A broken version may hold a fourth file, `file`, with one path relative to the project. The
# change is then made to that file instead of src/Lib.antt. A path inside the project has to be
# under src/. A path under a folder that antt-project.json mounts makes the gate copy the project
# and every folder it mounts into one temporary folder, keeping their places relative to each
# other, and change the copy. Any other path fails. At least one broken version of each project
# has to change a file under src/, because a change to a mounted file breaks what the project
# uses and not its own model.
#
# The real folders are never written to. A path is compared as it is written, before links are
# followed, and a copy holds a regular file where the real folder has a link. So a change to a
# link reaches the file that the checker reads at that place, and not the one behind the link.
#
# Every broken version is tried before the gate gives its verdict, so one run shows them all.
#
# Every run passes --no-cache, for the reason given in antt-smoke.sh.
#
# Usage: antt-broken.sh PATH_TO_ANTT [PROOFS_FOLDER]
set -euo pipefail
# A `&` in the text of `replace` must stay a `&`.
shopt -u patsub_replacement 2> /dev/null || true

antt=$(realpath "${1:?usage: antt-broken.sh PATH_TO_ANTT [PROOFS_FOLDER]}")
here=$(cd "$(dirname "$0")" && pwd)
proofs=$(realpath "${2:-$here/../proofs}")
ANTT_CACHE_DIR=$(mktemp -d)
export ANTT_CACHE_DIR
# The copies of a project alone stand beside the projects, so that the paths of a project file
# still lead to the libraries. Their names start with a dot, and the gate of the proofs does not
# see them. A copy that holds the libraries too needs nothing around it, so it stands here.
shadows=$(mktemp -d)
trap 'rm -rf "$ANTT_CACHE_DIR" "$shadows" "$proofs"/.broken.??????' EXIT

projects=0
versions=0
failures=0

# fail TEXT
fail() {
  echo "error: $1" >&2
  failures=$((failures + 1))
}

# shadow PROJECT TARGET CASE SHADOW_ROOT
# Builds SHADOW_ROOT as a tree that mirrors the paths from the common ancestor of PROJECT and
# every directory that its antt-project.json mounts, copies PROJECT and every mount into it, and
# rewrites TARGET (which must be under a mount) with CASE/find -> CASE/replace. It prints the
# project's folder in the shadow. TARGET and the mounts are paths as they are written, with no
# link followed. It fails, with a message on stderr, when a mount does not start
# with `..` components, when TARGET is not under a mount, or when `find` does not stand exactly
# once in TARGET. The rewrite follows the fast path: trailing newlines are trimmed from both
# texts, and one newline is written at the end.
shadow() {
  python3 - "$1" "$2" "$3" "$4" <<'PY'
import json, os, shutil, sys

project, target, case, root = sys.argv[1:5]

def die(message):
    sys.stderr.write("error: %s\n" % message)
    sys.exit(1)

with open(os.path.join(project, "antt-project.json"), encoding="utf-8") as it:
    mounts = json.load(it).get("mounts") or {}
if not mounts:
    die("the file is outside the project, and the project mounts nothing")

folders = []
depth = 0
for name, rel in mounts.items():
    parts = rel.split("/")
    if parts[0] != "..":
        die("mount %s has to start with .. components, not %s" % (name, rel))
    up = 0
    while up < len(parts) and parts[up] == "..":
        up += 1
    depth = max(depth, up)
    folder = os.path.normpath(os.path.join(project, rel))
    if not os.path.isdir(folder):
        die("mount %s names %s, and no such folder exists" % (name, rel))
    folders.append(folder)

ancestor = project
for _ in range(depth):
    ancestor = os.path.dirname(ancestor)

if not any(target.startswith(folder + os.sep) for folder in folders):
    die("the file is neither in the project nor under a mount: %s" % target)

def rel_to_ancestor(path):
    rel = os.path.relpath(path, ancestor)
    if rel.split(os.sep)[0] == "..":
        die("the path is not under the copy root: %s" % path)
    return rel

shadow_project = os.path.join(root, rel_to_ancestor(project))
os.makedirs(shadow_project)
shutil.copy2(os.path.join(project, "antt-project.json"), shadow_project)
shutil.copytree(os.path.join(project, "src"), os.path.join(shadow_project, "src"))
for folder in folders:
    destination = os.path.join(root, rel_to_ancestor(folder))
    os.makedirs(os.path.dirname(destination), exist_ok=True)
    shutil.copytree(folder, destination, dirs_exist_ok=True)

with open(os.path.join(case, "find"), encoding="utf-8") as it:
    find = it.read().rstrip("\n")
with open(os.path.join(case, "replace"), encoding="utf-8") as it:
    replace = it.read().rstrip("\n")
path = os.path.join(root, rel_to_ancestor(target))
with open(path, encoding="utf-8") as it:
    text = it.read().rstrip("\n")
count = text.count(find)
if count != 1:
    die("the text of find stands %d times in %s, and once was expected" % (count, rel_to_ancestor(target)))
with open(path, "w", encoding="utf-8") as out:
    out.write(text.replace(find, replace, 1) + "\n")

print(shadow_project)
PY
}

for file in "$proofs"/*/antt-project.json; do
  [ -f "$file" ] || continue
  project=$(dirname "$file")
  name=$(basename "$project")
  projects=$((projects + 1))
  found=0
  mounted=0

  for broken in "$project"/broken/*/; do
    [ -d "$broken" ] || continue
    broken=${broken%/}
    label=$name/broken/$(basename "$broken")
    found=$((found + 1))
    versions=$((versions + 1))

    if [ ! -s "$broken/find" ] || [ ! -f "$broken/replace" ] || [ ! -s "$broken/EXPECT" ]; then
      fail "$label needs the files find, replace and EXPECT"
      continue
    fi

    # `file` is optional. Absent means src/Lib.antt, which is what the gate always rewrote.
    named=src/Lib.antt
    if [ -e "$broken/file" ]; then
      if [ ! -f "$broken/file" ]; then
        fail "$label has a file that is not a regular file, and it names the file to rewrite"
        continue
      fi
      named=$(< "$broken/file")
      if [ -z "$named" ]; then
        fail "$label has an empty file, and it names the file to rewrite"
        continue
      fi
    fi
    target=$(realpath -ms "$project/$named")
    if [ ! -f "$target" ]; then
      fail "$label names $named, and no such file exists in the project or where it mounts"
      continue
    fi
    case "$target" in
      "$project"/*)
        case "$target" in
          "$project"/src/*) ;;
          *)
            fail "$label names $named, and a file inside the project has to be under src/"
            continue
            ;;
        esac
        ;;
      *) mounted=$((mounted + 1)) ;;
    esac

    echo "$label: the checker must exit 1 and say every line of EXPECT"
    status=0
    case "$target" in
      "$project"/*)
        text=$(< "$target")
        find=$(< "$broken/find")
        replace=$(< "$broken/replace")
        without=${text//"$find"/}
        count=$(((${#text} - ${#without}) / ${#find}))
        if [ "$count" != 1 ]; then
          fail "the text of $label/find stands $count times in $named, and once was expected"
          continue
        fi
        copy=$(mktemp -d "$proofs/.broken.XXXXXX")
        cp "$project/antt-project.json" "$copy/"
        cp -rL "$project/src" "$copy/src"
        printf '%s\n' "${text/"$find"/"$replace"}" > "$copy/src/${target#"$project"/src/}"
        said=$(cd "$copy" && "$antt" check --no-cache src 2>&1) || status=$?
        printf '%s\n' "$said"
        rm -rf "$copy"
        ;;
      *)
        shadow_root=$(mktemp -d "$shadows/XXXXXX")
        if ! shadow_project=$(shadow "$project" "$target" "$broken" "$shadow_root"); then
          fail "$label cannot be tried, see above"
          rm -rf "$shadow_root"
          continue
        fi
        said=$(cd "$shadow_project" && "$antt" check --no-cache src 2>&1) || status=$?
        printf '%s\n' "$said"
        rm -rf "$shadow_root"
        ;;
    esac

    if [ "$status" = 0 ]; then
      fail "$label was accepted, so no statement notices this defect"
      continue
    fi
    if [ "$status" != 1 ]; then
      fail "$label got exit status $status, and 1 (refused) was expected"
      continue
    fi
    while IFS= read -r expected || [ -n "$expected" ]; do
      [ -n "$expected" ] || continue
      case $said in
        *"$expected"*) ;;
        *) fail "$label was refused, but the refusal does not say: $expected" ;;
      esac
    done < "$broken/EXPECT"
  done

  if [ "$found" = 0 ]; then
    fail "$name has no broken version"
  elif [ "$mounted" = "$found" ]; then
    fail "$name has no broken version of its own model, because each one changes a mounted file"
  fi
done

if [ "$projects" = 0 ]; then
  echo "error: no proof project was found in $proofs" >&2
  exit 1
fi
if [ "$failures" != 0 ]; then
  echo "error: $failures failure(s) in $versions broken version(s)" >&2
  exit 1
fi
echo "broken versions: ok, $versions in $projects project(s)"
