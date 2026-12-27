#!/bin/bash
# Copyright (c) 2026 THOX.ai LLC. MIT OR Apache-2.0. See NOTICE.md.
set -euo pipefail
if [[ $# -lt 1 || $# -gt 2 || "$(uname -s)" != Darwin ]]; then
    echo 'Usage on macOS: bash macos/build-preview.sh <built thoxdive> [output/ThoxDive.app]' >&2
    exit 2
fi
root="$(cd "$(dirname "$0")/.." && pwd -P)"
engine="$1"
out="${2:-$root/dist/ThoxDive.app}"
[[ "$out" = /* ]] || out="$PWD/$out"
if [[ ! -x "$engine" || ! -f "$engine" || "$out" != *.app || -e "$out" || -L "$out" ]]; then
    echo 'Supply an executable Mac engine and an unused .app output path.' >&2
    exit 2
fi
export MACOSX_DEPLOYMENT_TARGET=11.0
xcrun lipo "$engine" -verify_arch "$(uname -m)"
if [[ "$("$engine" --version)" != 'thoxdive 0.4.2' ]]; then
    echo 'Expected a ThoxDive 0.4.2 engine. Review the bundle version before packaging.' >&2
    exit 1
fi
parent="$(dirname "$out")"
mkdir -p "$parent"
work="$(mktemp -d "$parent/.ThoxDive.XXXXXXXX")"
trap 'rm -rf -- "$work"' EXIT
app="$work/ThoxDive.app"
bin="$app/Contents/MacOS"
res="$app/Contents/Resources"
icons="$work/ThoxDive.iconset"
mkdir -p "$bin" "$res" "$icons"
install -m 644 "$root/macos/Info.plist" "$app/Contents/Info.plist"
plutil -lint "$app/Contents/Info.plist"
install -m 755 "$engine" "$bin/thoxdive-engine"
install -m 755 "$root/macos/ThoxDive.command" "$res/ThoxDive.command"
install -m 644 "$root/presets/thoxkey-text.toml" "$res/thoxkey-text.toml"
cmp "$root/thoxdive.thox.toml" "$res/thoxkey-text.toml"
for line in 'vision = false' 'grounded_steps = true' 'execution_mode = "step_confirm"' \
    'endpoint = "http://127.0.0.1:11434"' 'speech = "disabled"'; do
    grep -Fxq "$line" "$res/thoxkey-text.toml"
done
for file in LICENSE-MIT LICENSE-APACHE NOTICE NOTICE.md; do
    install -m 644 "$root/$file" "$res/$file"
done
cp -R "$root/THIRD_PARTY_LICENSES" "$res/"
png="$root/assets/thoxdive/AppIcon-1024.png"
for n in 16 32 128 256 512; do
    sips -z "$n" "$n" "$png" --out "$icons/icon_${n}x${n}.png" >/dev/null
    px=$((n * 2))
    sips -z "$px" "$px" "$png" --out "$icons/icon_${n}x${n}@2x.png" >/dev/null
done
iconutil --convert icns --output "$res/ThoxDive.icns" "$icons"
codesign --force --sign - --timestamp=none --identifier ai.thox.ThoxDive.preview.engine "$bin/thoxdive-engine"
# Build the exact expected bytes into the launcher. Do not trust an editable
# manifest next to the user-invoked script. Ad hoc signing is local only.
{
    echo 'let payloadSHA256 = ['
    for item in MacOS/thoxdive-engine Resources/{ThoxDive.command,ThoxDive.icns,thoxkey-text.toml}; do
        hash="$(shasum -a 256 < "$app/Contents/$item" | awk '{print $1}')"
        printf '    "%s": "%s",\n' "$item" "$hash"
    done
    echo ']'
} > "$work/Payload.swift"
xcrun swiftc -swift-version 5 -parse-as-library -O -framework AppKit -framework CryptoKit \
    "$root/macos/Launcher.swift" "$work/Payload.swift" -o "$bin/ThoxDive"
codesign --force --sign - --timestamp=none "$app"
codesign --verify --deep --strict --verbose=2 "$app"
"$bin/ThoxDive" --self-check
mv "$app" "$out"
printf 'Local preview built at %s\n' "$out"
