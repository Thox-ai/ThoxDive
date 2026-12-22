#!/bin/sh
# SPDX-License-Identifier: MIT OR Apache-2.0
# Copyright (c) 2026 Thox.ai LLC
#
# Build the ARM64 binary for ThoxMini Desk Edition.
#
# Why this exists: upstream's prebuilt aarch64 archive is linked against glibc
# 2.39 (Ubuntu 24.04). A board whose userland is older fails in the dynamic
# linker before main() with "version `GLIBC_2.39' not found". Only the MAXIMUM
# required glibc version matters, so this links against an older one on
# purpose: older is portable, newer is fatal.
#
#   THOX_GLIBC      oldest glibc the binary must start on   (default 2.35)
#   THOX_OUT        where the result goes                   (default thox/build/out)
#   THOX_FEATURES   extra cargo features, e.g. "wayland"    (default none: X11 only)
#   CARGO_TARGET_DIR is honoured.
#
# Needs: cargo, rustup, python3 with the `ziglang` wheel (or `zig` on PATH),
# and cargo-zigbuild. It prints the one command that installs a missing tool
# and stops; it installs nothing itself.
#
# Exit codes: 64 bad setting, 69 tool missing, 70 build failed, 78 the binary
# needs a newer glibc than asked for.
set -eu

glibc=${THOX_GLIBC:-2.35}
case "$glibc" in
  ''|*[!0-9.]*|*.*.*|.*|*.) echo "build-aarch64: THOX_GLIBC must look like 2.35" >&2; exit 64 ;;
esac
case "$glibc" in *.*) : ;; *) echo "build-aarch64: THOX_GLIBC must look like 2.35" >&2; exit 64 ;; esac

here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
repo=$(CDPATH='' cd -- "$here/../.." && pwd)
out=${THOX_OUT:-$here/out}
target=aarch64-unknown-linux-gnu

need() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "build-aarch64: $1 is missing. Install it with: $2" >&2
    exit 69
  fi
}
need cargo "https://rustup.rs"
need rustup "https://rustup.rs"
need cargo-zigbuild "cargo install --locked cargo-zigbuild"
if ! command -v zig >/dev/null 2>&1 && ! python3 -c 'import ziglang' >/dev/null 2>&1; then
  echo "build-aarch64: zig is missing. Install it with: pip install ziglang" >&2
  exit 69
fi
if ! rustup target list --installed | grep -qx "$target"; then
  echo "build-aarch64: the Rust target is missing. Install it with: rustup target add $target" >&2
  exit 69
fi

set -- zigbuild --locked --release --manifest-path "$repo/Cargo.toml" --target "$target.$glibc"
if [ -n "${THOX_FEATURES:-}" ]; then
  set -- "$@" --features "$THOX_FEATURES"
fi
echo "build-aarch64: cargo $*"
if ! cargo "$@"; then
  echo "build-aarch64: the build failed" >&2
  exit 70
fi

tdir=${CARGO_TARGET_DIR:-$repo/target}
bin=$tdir/$target/release/deskdive
if [ ! -s "$bin" ]; then
  echo "build-aarch64: no binary at $bin" >&2
  exit 70
fi

# A gate has to prove it looked. Read the versioned glibc symbols the binary
# imports and fail when there are none to read (a tool that cannot parse the
# file prints nothing and exits 0) or when one is newer than asked for.
if command -v python3 >/dev/null 2>&1; then
  python3 "$here/check-glibc.py" "$bin" "$glibc" || exit 78
else
  echo "build-aarch64: python3 is missing, so the glibc ceiling was NOT checked" >&2
  exit 69
fi

mkdir -p "$out"
cp "$bin" "$out/deskdive"
chmod 0755 "$out/deskdive"
( cd "$out" && sha256sum deskdive > deskdive.sha256 )
echo "build-aarch64: wrote $out/deskdive"
cat "$out/deskdive.sha256"
