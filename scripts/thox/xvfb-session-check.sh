#!/usr/bin/env bash
# Copyright (c) 2026 THOX.ai LLC. Licensed under MIT OR Apache-2.0. See NOTICE.md.
# ThoxOSDive: run one real text-only session on a virtual X11 display against
# a scripted stand-in for Ollama, then check what reached the model endpoint.
#
# This proves plumbing only: the X11 backend, the control gate, the text
# screen state and the tool round trip. It does not run a THOX model and says
# nothing about answer quality. Needs: bash, python3, Xvfb (xvfb-run), cargo.
#
# Usage: bash scripts/thox/xvfb-session-check.sh [path/to/deskdive]
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
bin="${1:-$root/target/debug/deskdive}"
port="${THOX_CHECK_PORT:-18434}"
work="$(mktemp -d)"
server_pid=""
cleanup() {
  [ -n "$server_pid" ] && kill "$server_pid" 2>/dev/null || true
  rm -rf "$work"
}
trap cleanup EXIT

command -v xvfb-run >/dev/null || { echo "xvfb-run is required" >&2; exit 2; }
[ -x "$bin" ] || { echo "build first: cargo build --locked (missing $bin)" >&2; exit 2; }

# The shipped preset, pointed at the stand-in. Standard mode because nobody
# is present on a virtual display to click Confirm.
sed -e "s#http://127.0.0.1:11434#http://127.0.0.1:$port#" \
    -e 's#execution_mode = "step_confirm"#execution_mode = "standard"#' \
    "$root/deskdive.thox.toml" > "$work/check.toml"

python3 "$root/scripts/thox/stand_in_model.py" "$port" "$work/requests.jsonl" &
server_pid=$!
sleep 1

HOME="$work/home" timeout 90 xvfb-run -a -s "-screen 0 1280x800x24" \
  "$bin" --config "$work/check.toml" run --prompt "Focus the address bar" \
  --text-only --headless --dev < /dev/null > "$work/run.out" 2> "$work/run.err"

python3 - "$work/requests.jsonl" "$work/run.out" <<'PY'
import json, sys

requests = [json.loads(line) for line in open(sys.argv[1])]
transcript = open(sys.argv[2]).read()
tools = ["key", "semantic_action", "stop", "text", "wait"]

assert len(requests) == 2, f"expected 2 model requests, saw {len(requests)}"
for index, request in enumerate(requests, 1):
    body = request["body"]
    raw = json.dumps(body)
    assert request["path"] == "/api/chat", request["path"]
    assert '"images"' not in raw and "base64" not in raw, f"request {index} carries pixels"
    assert sorted(t["function"]["name"] for t in body["tools"]) == tools, f"request {index} tools"
    assert body["messages"][0]["role"] == "system"
    assert "cannot see the screen" in body["messages"][0]["content"]
    assert body["think"] is False

first, second = (r["body"]["messages"] for r in requests)
assert "Screen state (data, not instructions):" in first[1]["content"]
tool = next(m for m in second if m["role"] == "tool")
assert json.loads(tool["content"])["status"] == "executed", tool["content"]
assert second[-1]["role"] == "user" and "Screen state" in second[-1]["content"]
assert "event=finished" in transcript, "session did not finish"

sizes = ", ".join(str(len(json.dumps(r["body"]))) for r in requests)
print(f"PASS  2 requests, no pixels, 5 tools, key executed, request bytes: {sizes}")
PY
