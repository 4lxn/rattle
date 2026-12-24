#!/bin/sh
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0
#
# Adapted by the Guizo project from `install.sh` of rattleup (https://github.com/mikamika06/rattleup) at
# commit 42b966a2ca8f69924090d3b66606c5a963564931, Copyright 2026 the rattleup authors, under Apache-2.0.
# What changed: the version and the two sums stand here, and not beside what is downloaded, an archive
# that is on the machine already can be named, and an earlier installation stays until the new one works.

# Installs the Guizo toolchain, an unofficial build of the compiler with its proved library, in ~/.guizo.
# It writes nowhere else, asks for no password, and stops unless the archive has the sum that stands here.
#
# GUIZO_HOME     another folder, which has to be new, empty or an earlier installation
# GUIZO_ARCHIVE  an archive on this machine, instead of the download
# GUIZO_SHA256   the sum that the archive has to have, when it is not of the version below
set -eu

version=@VERSION@
sum_of_zst=@SHA256_ZST@
sum_of_gz=@SHA256_GZ@

name=guizo-x86_64-linux
home=${GUIZO_HOME:-$HOME/.guizo}

die() {
  printf 'guizo: %s\n' "$*" >&2
  exit 1
}

have() { command -v "$1" > /dev/null 2>&1; }

[ "$(uname -s)" = Linux ] || die "the compiler runs on Linux, and this is $(uname -s). On Windows, run this inside WSL 2."
case $(uname -m) in
  x86_64 | amd64) ;;
  *) die "the compiler runs on x86-64, and this processor is $(uname -m)" ;;
esac
# What x86-64-v3 has over the first processors of the kind, by the names that Linux gives it.
for feature in avx2 bmi1 bmi2 f16c fma abm movbe; do
  grep -qw "$feature" /proc/cpuinfo ||
    die "the compiler needs a processor of the level x86-64-v3, and /proc/cpuinfo does not name $feature"
done
for tool in bash sha256sum tar; do
  have "$tool" || die "$tool is needed"
done
if [ -n "$(ls -A "$home" 2> /dev/null)" ] && [ ! -f "$home/BUILD-INFO" ]; then
  die "$home has files and is no installation of Guizo. Move it away, or name another folder in GUIZO_HOME."
fi

if [ -n "${GUIZO_ARCHIVE:-}" ]; then
  archive=$GUIZO_ARCHIVE
elif have zstd; then
  archive=$name.tar.zst
else
  archive=$name.tar.gz
fi
case $archive in
  *.tar.zst) sum=$sum_of_zst unpacker=zstd ;;
  *.tar.gz) sum=$sum_of_gz unpacker=gzip ;;
  *) die "$archive is no .tar.zst and no .tar.gz" ;;
esac
have "$unpacker" || die "$unpacker is needed to unpack $archive"
sum=${GUIZO_SHA256:-$sum}

mkdir -p "$(dirname "$home")"
work=$(mktemp -d "$(dirname "$home")/.guizo.XXXXXX")
trap 'rm -rf "$work"' EXIT
trap 'exit 1' INT TERM

if [ -z "${GUIZO_ARCHIVE:-}" ]; then
  url=https://github.com/cfigueiroa/guizo/releases/download/$version/$archive
  archive=$work/$archive
  echo "Downloading $url"
  if have curl; then
    curl -fsSL --retry 3 -o "$archive" "$url" || die "$url cannot be downloaded"
  elif have wget; then
    wget -q -O "$archive" "$url" || die "$url cannot be downloaded"
  else
    die "curl or wget is needed"
  fi
fi

found=$(sha256sum "$archive" | cut -d ' ' -f 1)
[ "$found" = "$sum" ] || die "the sha256 of $archive is $found, and it has to be $sum. Nothing was installed."
echo "The sha256 is $sum, as it has to be."

mkdir "$work/new"
"$unpacker" -dc "$archive" | tar -xf - -C "$work/new"
"$work/new/$name/bin/rattle" --help > /dev/null 2>&1 || die "the compiler does not run on this machine. Nothing was installed."
if [ -e "$home" ]; then mv "$home" "$work/old"; fi
mv "$work/new/$name" "$home"

cat << END
Guizo is in $home. It is not made or endorsed by Anthropic.

To find it by its name:

  export PATH="$home/bin:\$PATH"

A program that is proved and then splits 100.00 in three, and the same with a mistake, which is refused:

  guizo run --proved $home/examples/installments 10000 3
  cp -r $home/examples/installments .
  sed -i 's/total % count/0/' installments/src/main.rt
  guizo prove installments
END
