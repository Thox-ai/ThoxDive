#!/bin/bash
# Test the Terminal handoff without using a desktop, an installed engine or a model.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd -P)"
work="$(mktemp -d)"
trap 'rm -rf -- "$work"' EXIT
export TMPDIR="$work/temporary files"
app="$work/ThoxDive Preview.app/Contents"
export master="$app/Resources/thoxkey-text.toml"
mkdir -p "$TMPDIR" "$app/MacOS" "$app/Resources"
cp "$root/presets/thoxkey-text.toml" "$master"
cp "$root/macos/ThoxDive.command" "$app/Resources/"
cat > "$app/MacOS/thoxdive-engine" <<'ENGINE'
#!/bin/bash
set -euo pipefail
[[ $# -eq 5 && $1 = --config && $3 = run && $4 = --text-only && $5 = --dev ]]
[[ "$2" = "$TMPDIR"/ThoxDive.*/profile.toml && "$2" != "$master" ]]
[[ "$NO_PROXY" = 127.0.0.1,localhost,::1 && "$no_proxy" = "$NO_PROXY" ]]
cmp "$master" "$2"
# Simulate a panel preference write, including the sibling settings lock.
touch "$2.lock"
echo '# session only' >> "$2"
exit "$fixture_exit"
ENGINE
chmod 755 "$app/MacOS/thoxdive-engine"
for expected in 0 19 0; do
    status=0
    fixture_exit="$expected" zsh -f "$app/Resources/ThoxDive.command" || status=$?
    [[ $status -eq $expected ]]
    cmp "$root/presets/thoxkey-text.toml" "$master"
    [[ -z "$(ls -A "$TMPDIR")" ]]
done
echo 'Terminal handoff passed. No desktop session started.'
