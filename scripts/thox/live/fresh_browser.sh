#!/usr/bin/env bash
# Copyright (c) 2026 THOX.ai LLC. Licensed under MIT OR Apache-2.0. See NOTICE.md.
# Restart the test browser in a known state: one window, one tab at the given page.
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
# BROWSER_EXTRA_ARGS: optional extra browser switches, for example the blank new-tab page in blank-newtab/.
pkill -f -- "--user-data-dir=$BROWSER_PROFILE" 2>/dev/null; sleep 2; rm -rf "$BROWSER_PROFILE"
(DISPLAY="$LIVE_DISPLAY" "$BROWSER_BIN" --no-sandbox --test-type --user-data-dir="$BROWSER_PROFILE" \
  --no-first-run --no-default-browser-check --disable-gpu --disable-dev-shm-usage --password-store=basic \
  --remote-debugging-port="$DEBUG_PORT" --remote-allow-origins='*' \
  ${BROWSER_EXTRA_ARGS:-} \
  --window-position=0,0 --window-size=1280,800 "${1:-about:blank}" >"$LIVE_DIR/browser.log" 2>&1 &)
sleep 6
