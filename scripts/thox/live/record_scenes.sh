#!/usr/bin/env bash
# Record one real ThoxDive session per scene, each from a fresh test browser.
#
# THOX tooling for the live harness in this folder. Run setup.sh first (virtual
# display, page server, model tap) and have the model served by Ollama. Every
# scene is a separate session: nothing is staged between the request and the
# recording, and the recording keeps the full wait.
#
#   LIVE_DIR=/tmp/thoxdive-live OUT=/tmp/thoxdive-scenes \
#     scripts/thox/live/record_scenes.sh page tab reload confirm close
#
# Needs two profiles in $LIVE_DIR: standard.toml (execution_mode = "standard")
# and confirm.toml (execution_mode = "step_confirm"), both pointing at the tap.
# The browser gets a blank local new-tab page and no route to remote hosts, so
# a recording never shows remote content.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
: "${LIVE_DIR:?set LIVE_DIR to the harness state folder}"
: "${OUT:=$LIVE_DIR/scenes}"
export LIVE_DIR
# shellcheck source=/dev/null
source "$HERE/env.sh"
export BROWSER_EXTRA_ARGS="--load-extension=$HERE/blank-newtab --proxy-server=http://127.0.0.1:9"
mkdir -p "$OUT"
NOTES="http://127.0.0.1:${PAGE_PORT}/notes.html"

state() {
  curl -s "http://127.0.0.1:${DEBUG_PORT}/json" |
    python3 -c "import json,sys; print([t['url'] for t in json.load(sys.stdin) if t.get('type')=='page'])"
}

# scene <id> <profile> <start url> <request> [second tab url]
scene() {
  local id="$1" cfg="$2" start="$3" prompt="$4" second="${5:-}" ff
  "$HERE/fresh_browser.sh" "$start" >/dev/null 2>&1
  sleep 3
  if [ -n "$second" ]; then
    curl -s -X PUT "http://127.0.0.1:${DEBUG_PORT}/json/new?$second" >/dev/null
    sleep 2
  fi
  rm -f "$OUT/$id.mkv"
  ffmpeg -loglevel error -y -f x11grab -framerate 12 -video_size 1280x800 -i "$LIVE_DISPLAY" \
    -c:v libx264 -preset ultrafast -crf 16 -pix_fmt yuv420p "$OUT/$id.mkv" &
  ff=$!
  sleep 2
  rm -rf "$LIVE_DIR/runs/s-$id"
  TIMEOUT=120 "$HERE/run_task.sh" "s-$id" "$prompt" "$LIVE_DIR/$cfg"
  sleep 3
  kill -INT "$ff"
  wait "$ff" 2>/dev/null
  echo "$id | $(cat "$LIVE_DIR/runs/s-$id/exit") | tabs $(state) | said: $(tr '\n' ' ' < "$LIVE_DIR/runs/s-$id/transcript.txt" | cut -c1-90)" >> "$OUT/scenes.log"
}

for id in "$@"; do
  case "$id" in
    page)    scene page    standard.toml about:blank "Go to 127.0.0.1:${PAGE_PORT}/notes.html in this browser." ;;
    tab)     scene tab     standard.toml "$NOTES" "Open a new browser tab." ;;
    reload)  scene reload  standard.toml "$NOTES" "Reload this page." ;;
    history) scene history standard.toml "$NOTES" "Open the browser history page." ;;
    confirm) scene confirm confirm.toml  "$NOTES" "Open a new browser tab." ;;
    close)   scene close   standard.toml "$NOTES" "Close the current browser tab." "$NOTES" ;;
    *) echo "unknown scene: $id" >&2; exit 2 ;;
  esac
done
echo "DONE $*" >> "$OUT/scenes.log"
