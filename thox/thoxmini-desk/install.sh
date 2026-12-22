#!/bin/sh
# SPDX-License-Identifier: MIT OR Apache-2.0
# Copyright (c) 2026 Thox.ai LLC
#
# Install or remove DeskDive for ThoxMini Desk Edition.
#
#   sudo sh install.sh --binary <path-to-deskdive> [--display <number>] [--hold <path>]
#   sudo sh install.sh --uninstall [--purge]
#   sh install.sh --binary <path> --destdir <dir>      stage into a directory, no root needed
#
# What it puts where:
#   /usr/lib/thox/deskdive/deskdive          the binary
#   /usr/lib/thox/deskdive/MANIFEST          every path this installer wrote
#   /usr/local/bin/thox-deskdive             the command people and agents run
#   /etc/thox/deskdive/deskdive.toml         the profile (kept if you edited it)
#   /etc/thox/deskdive/settings.env          only with --display or --hold
#   /usr/share/doc/thox-deskdive/            licences and notices for the binary
#
# It starts no service and opens no port. Nothing runs until someone runs
# `thox-deskdive`.
#
# Removal reads MANIFEST and deletes exactly those paths, nothing else. The
# profile and settings stay unless --purge is given.
#
# Exit codes: 64 bad arguments, 66 an input file is missing, 65 the binary is
# wrong for this machine or fails its checksum, 77 needs root, 70 the installed
# command did not run.
set -eu

here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
repo=$(CDPATH='' cd -- "$here/../.." && pwd)

binary=
destdir=
display=
hold=
action=install
purge=no

usage() {
  sed -n '5,9p' "$0" | sed 's/^# \{0,1\}//' >&2
}

while [ $# -gt 0 ]; do
  case "$1" in
    --binary) [ $# -ge 2 ] || { usage; exit 64; }; binary=$2; shift 2 ;;
    --destdir) [ $# -ge 2 ] || { usage; exit 64; }; destdir=$2; shift 2 ;;
    --display) [ $# -ge 2 ] || { usage; exit 64; }; display=$2; shift 2 ;;
    --hold) [ $# -ge 2 ] || { usage; exit 64; }; hold=$2; shift 2 ;;
    --uninstall) action=uninstall; shift ;;
    --purge) purge=yes; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "install: unknown argument '$1'" >&2; usage; exit 64 ;;
  esac
done

case "$destdir" in
  ''|/*) : ;;
  *) echo "install: --destdir must be an absolute path" >&2; exit 64 ;;
esac
destdir=${destdir%/}

libdir=/usr/lib/thox/deskdive
bindir=/usr/local/bin
etcdir=/etc/thox/deskdive
docdir=/usr/share/doc/thox-deskdive
manifest=$destdir$libdir/MANIFEST

if [ -z "$destdir" ] && [ "$(id -u)" != 0 ]; then
  echo "install: run with sudo, or pass --destdir to stage without root" >&2
  exit 77
fi

if [ "$action" = uninstall ]; then
  if [ ! -r "$manifest" ]; then
    echo "install: no manifest at $manifest, so nothing is removed" >&2
    exit 66
  fi
  # Only paths this installer recorded, and only under the four directories it
  # owns. A manifest line pointing anywhere else is refused, not followed.
  while IFS= read -r path; do
    case "$path" in
      "$libdir"/*|"$bindir"/thox-deskdive|"$etcdir"/*|"$docdir"/*) : ;;
      *) echo "install: refusing to remove '$path' (outside the installed set)" >&2; continue ;;
    esac
    case "$path" in
      *..*) echo "install: refusing to remove '$path'" >&2; continue ;;
    esac
    case "$path" in
      "$etcdir"/*) [ "$purge" = yes ] || { echo "kept    $path"; continue; } ;;
    esac
    if [ -e "$destdir$path" ] || [ -L "$destdir$path" ]; then
      rm -f "$destdir$path"
      echo "removed $path"
    fi
  done < "$manifest"
  rm -f "$manifest"
  echo "removed $libdir/MANIFEST"
  for dir in "$docdir/THIRD_PARTY_LICENSES" "$docdir" "$libdir"; do
    rmdir "$destdir$dir" 2>/dev/null || true
  done
  if [ "$purge" = yes ]; then
    rmdir "$destdir$etcdir" 2>/dev/null || true
  fi
  echo "install: removed. Nothing else on this device was touched."
  exit 0
fi

if [ -z "$binary" ]; then
  echo "install: --binary <path-to-deskdive> is required" >&2
  usage
  exit 64
fi
if [ ! -s "$binary" ]; then
  echo "install: $binary does not exist or is empty" >&2
  exit 66
fi
case "$display" in
  '') : ;;
  *[!0-9]*) echo "install: --display must be a number" >&2; exit 64 ;;
esac
# The hold path lands in a file the wrapper reads as text. Keep it to plain
# path characters so nothing in it can be taken for shell or for a second line.
case "$hold" in
  '') : ;;
  /*)
    case "$hold" in
      *[!A-Za-z0-9/._-]*) echo "install: --hold may only contain letters, digits and / . _ -" >&2; exit 64 ;;
    esac
    ;;
  *) echo "install: --hold must be an absolute path" >&2; exit 64 ;;
esac
for needed in "$here/thox-deskdive" "$here/deskdive.toml" "$repo/LICENSE-MIT" "$repo/LICENSE-APACHE" "$repo/NOTICE" "$repo/NOTICE.md"; do
  if [ ! -r "$needed" ]; then
    echo "install: $needed is missing; run this from a complete checkout" >&2
    exit 66
  fi
done

# The checksum sidecar, when there is one, must match. A build that was copied
# badly should stop here, not on the first run.
if [ -r "$binary.sha256" ]; then
  want=$(sed -n '1s/[[:space:]].*//p' "$binary.sha256")
  have=$(sha256sum "$binary" | sed 's/[[:space:]].*//')
  if [ "$want" != "$have" ]; then
    echo "install: checksum mismatch for $binary" >&2
    echo "  expected $want" >&2
    echo "  found    $have" >&2
    exit 65
  fi
  echo "install: checksum ok ($have)"
else
  echo "install: no $binary.sha256 beside the binary, so the checksum was not checked"
fi

# ELF machine field, read from the file itself: 0xB7 aarch64, 0x3E x86_64.
elf_machine() {
  od -An -tu1 -j18 -N1 "$1" 2>/dev/null | tr -d ' \n'
}
magic=$(od -An -c -N4 "$binary" 2>/dev/null | tr -d ' \n')
if [ "$magic" != '177ELF' ]; then
  echo "install: $binary is not an ELF program" >&2
  exit 65
fi
case "$(elf_machine "$binary")" in
  183) built_for=aarch64 ;;
  62) built_for=x86_64 ;;
  *) built_for=unknown ;;
esac
host=$(uname -m)
if [ -z "$destdir" ] && [ "$built_for" != "$host" ]; then
  echo "install: this binary is built for $built_for and this machine is $host" >&2
  exit 65
fi

written=$(mktemp)
trap 'rm -f "$written"' EXIT
put() {
  # put MODE SOURCE DEST
  install -D -m "$1" "$2" "$destdir$3"
  echo "$3" >> "$written"
  echo "wrote   $3"
}

put 0755 "$binary" "$libdir/deskdive"
put 0755 "$here/thox-deskdive" "$bindir/thox-deskdive"
if [ -e "$destdir$etcdir/deskdive.toml" ] && ! cmp -s "$here/deskdive.toml" "$destdir$etcdir/deskdive.toml"; then
  # An edited profile is the owner's. The new one goes beside it.
  put 0644 "$here/deskdive.toml" "$etcdir/deskdive.toml.new"
  echo "$etcdir/deskdive.toml" >> "$written"
  echo "kept    $etcdir/deskdive.toml (edited; compare with deskdive.toml.new)"
else
  put 0644 "$here/deskdive.toml" "$etcdir/deskdive.toml"
fi
if [ -n "$display" ] || [ -n "$hold" ]; then
  tmp=$(mktemp)
  printf '# Written by install.sh.\n' > "$tmp"
  if [ -n "$display" ]; then
    printf '# The display the desktop stream uses.\nTHOX_DESKDIVE_DISPLAY=%s\n' "$display" >> "$tmp"
  fi
  if [ -n "$hold" ]; then
    printf '# Kept fresh while a session runs, so the device does not stop the desktop under an agent.\nTHOX_DESKDIVE_HOLD=%s\n' "$hold" >> "$tmp"
  fi
  put 0644 "$tmp" "$etcdir/settings.env"
  rm -f "$tmp"
elif [ -e "$destdir$etcdir/settings.env" ]; then
  echo "$etcdir/settings.env" >> "$written"
fi
put 0644 "$repo/LICENSE-MIT" "$docdir/LICENSE-MIT"
put 0644 "$repo/LICENSE-APACHE" "$docdir/LICENSE-APACHE"
put 0644 "$repo/NOTICE" "$docdir/NOTICE"
put 0644 "$repo/NOTICE.md" "$docdir/NOTICE.md"
for licence in "$repo"/THIRD_PARTY_LICENSES/*; do
  [ -f "$licence" ] || continue
  put 0644 "$licence" "$docdir/THIRD_PARTY_LICENSES/$(basename "$licence")"
done

mkdir -p "$destdir$libdir"
sort -u "$written" > "$manifest"
chmod 0644 "$manifest"
echo "wrote   $libdir/MANIFEST ($(wc -l < "$manifest" | tr -d ' ') paths)"

if [ -n "$destdir" ]; then
  echo "install: staged under $destdir. Nothing was run."
  exit 0
fi

if ! version=$("$bindir/thox-deskdive" --version 2>&1); then
  echo "install: the installed command did not run:" >&2
  echo "  $version" >&2
  echo "install: if it names a GLIBC version, this binary was built for a newer system." >&2
  exit 70
fi
echo "install: $version is installed."
echo "install: next, with the desktop running: thox-deskdive doctor"
