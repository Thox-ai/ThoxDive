# Copyright (c) 2026 THOX.ai LLC. Licensed under MIT OR Apache-2.0. See NOTICE.md.
"""Scripted stand-in for Ollama's /api/chat, used by xvfb-session-check.sh.

It proposes one routine, then a final answer if asked again. It logs
each request body. It is not a model and proves plumbing only.

Usage: python3 stand_in_model.py PORT REQUEST_LOG
"""
import json, sys
from http.server import BaseHTTPRequestHandler, HTTPServer

LOG = sys.argv[2]
SCRIPT = [
    {"role": "assistant", "content": "", "tool_calls": [
        {"function": {"name": "routine", "arguments": {"name": "address_bar"}}}]},
    {"role": "assistant", "content": "Focused the address bar."},
]
state = {"n": 0}

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass
    def do_GET(self):
        body = json.dumps({"models": [], "version": "0.17.1"}).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("content-length", "0")))
        with open(LOG, "a") as log:
            log.write(json.dumps({"path": self.path, "body": json.loads(raw or b"{}")}) + "\n")
        message = SCRIPT[min(state["n"], len(SCRIPT) - 1)]
        state["n"] += 1
        body = (json.dumps({"message": message, "done": True,
                            "prompt_eval_count": 10, "eval_count": 5}) + "\n").encode()
        self.send_response(200); self.send_header("Content-Type", "application/x-ndjson")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

HTTPServer(("127.0.0.1", int(sys.argv[1])), Handler).serve_forever()
