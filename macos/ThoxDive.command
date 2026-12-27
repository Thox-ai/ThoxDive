#!/bin/zsh -f
# Copyright (c) 2026 THOX.ai LLC. MIT OR Apache-2.0. See NOTICE.md.
set -eu
resources="${0:A:h}"
# The panel can save runtime settings. Keep the signed master read-only,
# and always start the next session with the reviewed confirmation policy.
umask 077
session="$(/usr/bin/mktemp -d "${TMPDIR:-/tmp}/ThoxDive.XXXXXXXX")"
trap '/bin/rm -f -- "$session/profile.toml" "$session/profile.toml.lock"; /bin/rmdir "$session" || true' EXIT
/bin/cp "$resources/thoxkey-text.toml" "$session/profile.toml"
/bin/chmod 600 "$session/profile.toml"
# The bundled profile uses loopback. Keep requests out of inherited proxies.
export NO_PROXY=127.0.0.1,localhost,::1
export no_proxy="$NO_PROXY"
print -r -- "ThoxDive · Engineering preview"
print -r -- "Check the active field before you confirm. Press Esc twice to stop."
# --dev refuses to join an existing daemon with a different policy.
"$resources/../MacOS/thoxdive-engine" \
  --config "$session/profile.toml" run --text-only --dev
