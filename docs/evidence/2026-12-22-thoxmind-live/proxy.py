"""Counting pass-through between the engine and a ThoxMind daemon.
usage: proxy.py LISTEN_PORT UPSTREAM_PORT LOG.jsonl
Logs one line per request: path, request bytes, status, seconds. Bodies are not logged."""
import http.server, json, sys, time, urllib.request, urllib.error
LISTEN, UP, LOG = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _pass(self, method):
        n = int(self.headers.get("content-length") or 0)
        body = self.rfile.read(n) if n else None
        req = urllib.request.Request(f"http://127.0.0.1:{UP}{self.path}", data=body, method=method)
        for k in ("content-type", "authorization"):
            if self.headers.get(k): req.add_header(k, self.headers[k])
        t0 = time.time()
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                status, data, ctype = r.status, r.read(), r.headers.get("content-type", "application/json")
        except urllib.error.HTTPError as e:
            status, data, ctype = e.code, e.read(), e.headers.get("content-type", "application/json")
        secs = round(time.time() - t0, 3)
        info = {"t": round(t0, 3), "method": method, "path": self.path, "request_bytes": n, "status": status, "secs": secs}
        if self.path.endswith("/thoxmind") and status == 200:
            try:
                v = json.loads(data)
                info["automation_eligible"] = v.get("automation_eligible")
                info["questions"] = list((v.get("answers") or {}).keys())
            except Exception: pass
        try:
            self.send_response(status); self.send_header("content-type", ctype); self.send_header("content-length", str(len(data))); self.end_headers(); self.wfile.write(data)
            info["delivered"] = True
        except Exception:
            info["delivered"] = False
        with open(LOG, "a") as f: f.write(json.dumps(info) + "\n")
    def do_POST(self): self._pass("POST")
    def do_GET(self): self._pass("GET")
http.server.ThreadingHTTPServer(("127.0.0.1", LISTEN), H).serve_forever()
