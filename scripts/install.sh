#!/bin/sh
set -eu

# Copyright (c) 2026 THOX.ai LLC (changes). Installs from Thox-ai/ThoxDive.
# THOX releases are prereleases, which GitHub's "latest" link skips, so the
# default names the release this script was published with.
version=${THOXDIVE_VERSION:-v0.4.2-thox.2}
bin=${THOXDIVE_INSTALL_DIR:-${XDG_BIN_HOME:-$HOME/.local/bin}}
repo=https://github.com/Thox-ai/ThoxDive
if [ "$version" = latest ]; then
    base=${THOXDIVE_BASE_URL:-$repo/releases/latest/download}
else
    base=${THOXDIVE_BASE_URL:-$repo/releases/download/$version}
fi

fail() {
    printf 'ThoxDive: %s\n' "$1" >&2
    exit 1
}

case "$(uname -s)" in
    Linux) platform=unknown-linux-gnu ;;
    Darwin) platform=apple-darwin ;;
    *) fail "Unsupported operating system: $(uname -s)" ;;
esac
case "$(uname -m)" in
    x86_64|amd64) arch=x86_64 ;;
    arm64|aarch64) arch=aarch64 ;;
    *) fail "Unsupported architecture: $(uname -m)" ;;
esac
asset=thoxdive-$arch-$platform.tar.gz
mkdir -p "$bin"
bin=$(CDPATH='' cd "$bin" && pwd)
[ ! -d "$bin/thoxdive" ] || fail "$bin/thoxdive is a directory"
stage=$(mktemp -d "$bin/.thoxdive.XXXXXXXX")
trap 'rm -rf "$stage"' 0
trap 'exit 1' HUP INT TERM

# Only an absent release asset permits a source build. A transport error or
# a missing checksum must never turn a failed verification into an install.
fetch() {
    url=${base%/}/$1
    if command -v curl >/dev/null 2>&1; then
        if code=$(curl -fsSL -o "$stage/$1" -w '%{http_code}' "$url"); then
            return 0
        fi
    elif command -v wget >/dev/null 2>&1; then
        if wget -S -O "$stage/$1" "$url" 2>"$stage/response"; then
            return 0
        fi
        code=$(awk '/^[[:space:]]*HTTP\// {code=$2} END {print code}' "$stage/response")
    else
        fail 'Install curl or wget to download ThoxDive.'
    fi
    case "$code" in
        404|410) return 44 ;;
        *) return 1 ;;
    esac
}

if fetch "$asset"; then
    fetch SHA256SUMS || fail 'Could not download SHA256SUMS.'
    expected=$(awk -v name="$asset" '
        { sub(/\r$/, ""); sub(/^\*/, "", $2); sub(/^\.\//, "", $2) }
        NF == 2 && $2 == name { n++; hash=tolower($1) }
        END { if (n != 1 || length(hash) != 64 || hash ~ /[^0-9a-f]/) exit 1; print hash }
    ' "$stage/SHA256SUMS") || fail "Missing or invalid SHA256SUMS entry for $asset."
    if command -v sha256sum >/dev/null 2>&1; then
        actual=$(sha256sum <"$stage/$asset")
    elif command -v shasum >/dev/null 2>&1; then
        actual=$(shasum -a 256 <"$stage/$asset")
    else
        fail 'Install sha256sum or shasum to verify the download.'
    fi
    [ "${actual%% *}" = "$expected" ] || fail "SHA256 mismatch for $asset."
    printf 'SHA256 verified: %s\n' "$asset"
    # Extract only the binary, whether at the root or in a release directory.
    tar -tzf "$stage/$asset" >"$stage/contents"
    entry=$(awk -F/ '$NF == "thoxdive" { n++; file=$0 } END { if (n != 1) exit 1; print file }' "$stage/contents") ||
        fail "Expected one thoxdive executable in $asset."
    tar -xOzf "$stage/$asset" -- "$entry" >"$stage/thoxdive"
else
    status=$?
    [ "$status" = 44 ] || fail "Could not download $asset."
    if [ "${THOXDIVE_NO_BUILD:-0}" = 1 ] || ! command -v cargo >/dev/null 2>&1; then
        fail "No prebuilt archive available for $arch-$platform at $version."
    fi
    printf 'No %s available. Building ThoxDive with Cargo.\n' "$asset" >&2
    set -- install --locked --git "$repo" --root "$stage/build"
    if [ "$version" != latest ]; then set -- "$@" --tag "$version"; fi
    cargo "$@"
    mv "$stage/build/bin/thoxdive" "$stage/thoxdive"
fi

[ -s "$stage/thoxdive" ] || fail 'The downloaded executable is empty.'
chmod 755 "$stage/thoxdive"
mv -f "$stage/thoxdive" "$bin/thoxdive"
printf 'Installed %s/thoxdive\n' "$bin"
case ":${PATH:-}:" in
    *":$bin:"*) ;;
    *)
        quoted=$(printf '%s' "$bin" | sed "s/'/'\\\\''/g")
        printf "Install directory is not on PATH. Run:\nexport PATH='%s':\$PATH\n" "$quoted" >&2
        ;;
esac
printf 'Next step: thoxdive doctor\n'
