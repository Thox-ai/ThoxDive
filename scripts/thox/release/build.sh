#!/usr/bin/env bash
# Copyright (c) 2026 THOX.ai LLC. Licensed under MIT OR Apache-2.0. See NOTICE.md.
#
# Build and package ThoxDive release archives, one per target.
#
#   scripts/thox/release/build.sh OUT_DIR TARGET...
#
# On a Mac:   aarch64-apple-darwin x86_64-apple-darwin
# On Linux:   x86_64-unknown-linux-gnu aarch64-unknown-linux-gnu x86_64-pc-windows-gnu
#             (needs `pip install ziglang cargo-zigbuild`; the Linux builds
#             target glibc 2.31 so they run on older distributions)
#
# macOS signing and notarization, both optional:
#   SIGN_IDENTITY="Developer ID Application: ..."   sign with hardened runtime
#   NOTARY_PROFILE=name                             submit with a stored profile
#
# Archive names match scripts/install.sh and scripts/install.ps1. Collect every
# archive in one folder, then write SHA256SUMS with checksums.sh.
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
here="$root/scripts/thox/release"
[ $# -ge 2 ] || { sed -n '4,20p' "$0" >&2; exit 2; }
mkdir -p "$1"; out="$(cd "$1" && pwd)"; shift
target_dir="${CARGO_TARGET_DIR:-$root/target}"
export CARGO_TARGET_DIR="$target_dir"
cd "$root"
[ -z "$(git status --porcelain)" ] || { echo "Commit or stash changes first." >&2; exit 1; }

for target in "$@"; do
  features=(); build=(cargo build); triple="$target"
  case "$target" in
    *-linux-gnu) features=(--features wayland); build=(cargo zigbuild); triple="$target.2.31" ;;
    *-windows-gnu) build=(cargo zigbuild) ;;
    *-apple-darwin) ;;
    *) echo "Unknown target: $target" >&2; exit 2 ;;
  esac
  "${build[@]}" --release --locked --bin thoxdive --target "$triple" ${features[@]+"${features[@]}"}
  exe=thoxdive; [[ "$target" == *windows* ]] && exe=thoxdive.exe
  stage="$(mktemp -d "$out/.stage.XXXXXX")"
  cp "$target_dir/$target/release/$exe" "$stage/"
  cp -R LICENSE-MIT LICENSE-APACHE NOTICE NOTICE.md THIRD_PARTY_LICENSES "$stage/"
  cp presets/thoxkey-text.toml "$stage/thoxkey-text.toml"
  if [[ "$target" == *apple* && -n "${SIGN_IDENTITY:-}" ]]; then
    codesign --force --timestamp --options runtime --identifier ai.thox.thoxdive \
      --entitlements "$here/entitlements.plist" --sign "$SIGN_IDENTITY" "$stage/$exe"
    codesign --verify --strict --verbose=2 "$stage/$exe"
    if [ -n "${NOTARY_PROFILE:-}" ]; then
      ditto -c -k "$stage/$exe" "$stage/notary.zip"
      xcrun notarytool submit "$stage/notary.zip" --keychain-profile "$NOTARY_PROFILE" --wait |
        tee "$out/notary-$target.txt"
      grep -q 'status: Accepted' "$out/notary-$target.txt"
      rm "$stage/notary.zip"
    fi
  fi
  # A signed binary can still fail to load. Start it where this host can.
  case "$(uname -s)-$target" in
    Darwin-aarch64-apple-darwin) "$stage/$exe" --version ;;
    Darwin-x86_64-apple-darwin) arch -x86_64 "$stage/$exe" --version ;;
    Linux-"$(uname -m)"-unknown-linux-gnu) "$stage/$exe" --version ;;
    *) echo "not started here: $target" ;;
  esac
  if [[ "$target" == *windows* ]]; then
    archive="$out/thoxdive-$target.zip"; rm -f "$archive"
    (cd "$stage" && zip -q -X "$archive" ./*)
  else
    archive="$out/thoxdive-$target.tar.gz"
    # Plain entry names: the documented `tar -x thoxdive` must match.
    (cd "$stage" && COPYFILE_DISABLE=1 tar -czf "$archive" -- *)
  fi
  rm -rf "$stage"
  echo "packaged $archive"
done
