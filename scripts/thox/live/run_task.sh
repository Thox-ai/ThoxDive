#!/usr/bin/env bash
# Copyright (c) 2026 THOX.ai LLC. Licensed under MIT OR Apache-2.0. See NOTICE.md.
# Usage: run_task.sh ID "prompt" [config]
# One real session on the live display. Saves a screenshot every 1.5 s, the
# final screen and the terminal transcript under $LIVE_DIR/runs/ID.
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
id="$1"; prompt="$2"; cfg="${3:-$LIVE_DIR/standard.toml}"
out="$LIVE_DIR/runs/$id"; mkdir -p "$out/frames"
export DISPLAY="$LIVE_DISPLAY" HOME="$LIVE_DIR/home"
# xdg-open on this display hands URLs to the test browser (see xdg-open).
export PATH="$LIVE_SRC/bin:$PATH"
( n=0; while [ ! -f "$out/done" ]; do import -window root "$out/frames/$(printf %03d $n).png" 2>/dev/null; n=$((n+1)); sleep 1.5; done ) &
timeout "${TIMEOUT:-420}" "$THOXDIVE_BIN" --config "$cfg" run --prompt "$prompt" --text-only --dev \
  < /dev/null > "$out/transcript.txt" 2> "$out/stderr.txt"
echo "exit $?" > "$out/exit"
sleep 2; import -window root "$out/final.png"; touch "$out/done"
