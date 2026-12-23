# Copyright (c) 2026 THOX.ai LLC. Licensed under MIT OR Apache-2.0. See NOTICE.md.
# Shared settings for the live-session harness. Source this file.
LIVE_SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$LIVE_SRC/../../.." && pwd)"
export LIVE_DIR="${LIVE_DIR:-${TMPDIR:-/tmp}/thoxosdive-live}"          # runs, logs, browser profile
export THOXDIVE_BIN="${THOXDIVE_BIN:-$REPO_ROOT/target/debug/thoxdive}"
export BROWSER_BIN="${BROWSER_BIN:-google-chrome}"
export LIVE_DISPLAY="${LIVE_DISPLAY:-:99}"
export OLLAMA_URL="${OLLAMA_URL:-http://127.0.0.1:11434}"
export TAP_PORT="${TAP_PORT:-11435}" PAGE_PORT="${PAGE_PORT:-8080}" DEBUG_PORT="${DEBUG_PORT:-9222}"
export BROWSER_PROFILE="$LIVE_DIR/browser-profile"
mkdir -p "$LIVE_DIR/runs"
