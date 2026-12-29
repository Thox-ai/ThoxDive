#!/usr/bin/env bash
# Copyright (c) 2026 THOX.ai LLC. Licensed under MIT OR Apache-2.0. See NOTICE.md.
# Start what a live session needs: a virtual X11 display, the local test page,
# and the audit tap in front of Ollama. Ollama itself must already be running
# with the model pulled. Writes the session config to $LIVE_DIR/standard.toml.
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
curl -fsS -m 5 --retry 10 --retry-delay 1 --retry-connrefused "$OLLAMA_URL/api/version" >/dev/null || { echo "Ollama is not answering at $OLLAMA_URL" >&2; exit 2; }
[ -x "$THOXDIVE_BIN" ] || { echo "build first: cargo build --locked" >&2; exit 2; }
pgrep -f "Xvfb $LIVE_DISPLAY " >/dev/null || (Xvfb "$LIVE_DISPLAY" -screen 0 1280x800x24 -nolisten tcp >"$LIVE_DIR/xvfb.log" 2>&1 &)
pgrep -f "http.server $PAGE_PORT" >/dev/null || (cd "$LIVE_SRC" && python3 -m http.server "$PAGE_PORT" --bind 127.0.0.1 >"$LIVE_DIR/page.log" 2>&1 &)
pgrep -f "tap.py $TAP_PORT" >/dev/null || (python3 "$LIVE_SRC/tap.py" "$TAP_PORT" "$OLLAMA_URL" "$LIVE_DIR/tap.jsonl" >"$LIVE_DIR/tap.log" 2>&1 &)
# The shipped preset, pointed at the tap. Standard mode: a virtual display has
# nobody to click Confirm, and injected input cannot approve it.
sed -e "s#http://127.0.0.1:11434#http://127.0.0.1:$TAP_PORT#" \
    -e 's#execution_mode = "step_confirm"#execution_mode = "standard"#' \
    "$REPO_ROOT/thoxdive.thox.toml" > "$LIVE_DIR/standard.toml"
sleep 2
echo "ready: display $LIVE_DISPLAY, page http://127.0.0.1:$PAGE_PORT/notes.html, tap :$TAP_PORT, work dir $LIVE_DIR"
