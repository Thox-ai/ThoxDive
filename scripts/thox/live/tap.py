# Copyright (c) 2026 THOX.ai LLC. Licensed under MIT OR Apache-2.0. See NOTICE.md.
"""Pass-through tap between the agent and Ollama. Logs each /api/chat request
and the assembled reply so a session can be audited. Usage: tap.py LISTEN UPSTREAM LOG"""
import json, sys, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LISTEN, UPSTREAM, LOG = int(sys.argv[1]), sys.argv[2].rstrip("/"), sys.argv[3]

class Tap(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def _forward(self, body=None):
        req = urllib.request.Request(UPSTREAM + self.path, data=body, method=self.command,
                                     headers={"Content-Type": "application/json"} if body else {})
        started = time.time()
        with urllib.request.urlopen(req, timeout=600) as resp:
            self.send_response(resp.status)
            self.send_header("Content-Type", resp.headers.get("Content-Type", "application/json"))
            self.send_header("Transfer-Encoding", "chunked")
            self.send_header("Connection", "close")
            self.end_headers()
            lines = []
            for line in resp:
                lines.append(line)
                self.wfile.write(b"%x\r\n" % len(line) + line + b"\r\n")
                self.wfile.flush()
            self.wfile.write(b"0\r\n\r\n")
        return lines, time.time() - started
    def do_GET(self):
        self._forward()
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("content-length", "0")))
        lines, seconds = self._forward(body)
        if self.path == "/api/chat":
            text, thinking, calls, final = "", "", [], {}
            for line in lines:
                try: rec = json.loads(line)
                except Exception: continue
                msg = rec.get("message", {})
                text += msg.get("content", "") or ""
                thinking += msg.get("thinking", "") or ""
                calls += [c["function"] for c in msg.get("tool_calls", [])]
                if rec.get("done"): final = rec
            with open(LOG, "a") as log:
                log.write(json.dumps({"seconds": round(seconds, 1), "request": json.loads(body),
                    "reply": {"content": text, "thinking": thinking, "tool_calls": calls},
                    "prompt_tokens": final.get("prompt_eval_count"), "output_tokens": final.get("eval_count"),
                    "prompt_s": round((final.get("prompt_eval_duration") or 0) / 1e9, 1),
                    "output_s": round((final.get("eval_duration") or 0) / 1e9, 1)}) + "\n")

ThreadingHTTPServer(("127.0.0.1", LISTEN), Tap).serve_forever()
