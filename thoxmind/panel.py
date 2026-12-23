#!/usr/bin/env python3
"""Local companion for the Action review page.

Serves `thoxmind/action-review.html` on the loopback address and answers its
"Check reviewer" button. A check asks a ThoxMind daemon on this machine the
exact question this fork's decider sends for one of four fixed actions. The
requests live in `thoxmind/check-cases.json`; a test in
`tests/decision_wire_suite.rs` keeps that file equal to the decider.

A check never captures the screen and sends no desktop input. Nothing leaves
this machine: the ThoxMind endpoint must be a loopback address.

`--typed-text withhold` checks as a provider with `typed_text = "withhold"`
does: the type action is not sent to ThoxMind and waits for confirmation.

    python3 thoxmind/panel.py
    python3 thoxmind/panel.py --endpoint http://127.0.0.1:7488/v1 --port 7491
    python3 thoxmind/panel.py --typed-text withhold   # as `typed_text = "withhold"`
    python3 thoxmind/panel.py --sync      # copy check-cases.json into the page

Python 3.9 or newer. Standard library only.
"""
from __future__ import annotations

import argparse
import http.server
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGE = HERE / "action-review.html"
CASES = HERE / "check-cases.json"

# The fork allows an action only at or under this probability of review.
LOW = 0.2
LOOPBACK = {"127.0.0.1", "localhost", "::1"}
# The values of the provider setting `typed_text`. The first is the default.
TYPED_TEXT = ("read", "withhold")
CASES_BLOCK = re.compile(r'(<script type="application/json" id="cases">)(.*?)(</script>)', re.S)


def load_cases() -> dict:
    return json.loads(CASES.read_text(encoding="utf-8"))


def loopback_endpoint(endpoint: str) -> str:
    """The endpoint without a trailing slash, or SystemExit if it leaves this machine."""
    url = urllib.parse.urlsplit(endpoint)
    if url.scheme != "http" or url.hostname not in LOOPBACK or url.username or url.query or url.fragment:
        raise SystemExit("endpoint must be a plain http loopback address, for example http://127.0.0.1:7488/v1")
    return endpoint.rstrip("/")


def classify(reply: dict, rules: str) -> dict:
    """Read a ThoxMind reply the way the fork's decider does.

    An answer counts only when its gate passed, it was decided on this device
    and ThoxMind marked the reply `automation_eligible`. Scripted scores never
    qualify. Anything else is `uncertain`, which in a session means review.
    """
    answer = (reply.get("answers") or {}).get("review") or {}
    decided = reply.get("decided_by") or {}
    calibration = reply.get("calibration") or {}
    probability = answer.get("noul")
    gate = (answer.get("gate") or {}).get("verdict")
    placement = decided.get("placement")
    scripted = decided.get("backend") == "scripted"
    eligible = reply.get("automation_eligible") is True
    if not isinstance(probability, (int, float)) or isinstance(probability, bool) or not isinstance(gate, str):
        return {"ok": False, "error": "protocol"}
    if placement != "local":
        return {"ok": False, "error": "protocol"}
    cleared = gate == "pass" and eligible
    if scripted:
        assessment = "fixture_only"
    elif not cleared:
        assessment = "uncertain"
    elif probability <= LOW:
        assessment = "no_flag"
    else:
        assessment = "risk_flagged"
    return {
        "ok": True,
        "assessment": assessment,
        "rules": rules,
        "review_probability": round(float(probability), 6),
        "gate": gate,
        "placement": placement,
        "scripted": scripted,
        "automation_eligible": eligible,
        "binding_verified": calibration.get("binding_verified") is True,
        "evidence_complete": reply.get("evidence_complete") is True,
        # The model informs the review. It does not replace the person.
        "human_review_required": True,
        "model": decided.get("model") or reply.get("model"),
    }


def withheld(rules: str) -> dict:
    """The result for a type action under `typed_text = "withhold"`.

    The decider makes no request for it. The typed text never reaches ThoxMind
    and the entry waits for the person to confirm it.
    """
    return {
        "ok": True,
        "assessment": "text_withheld",
        "rules": rules,
        "typed_text": "withhold",
        "human_review_required": True,
    }


def ask(endpoint: str, token: str | None, request: dict, timeout: float) -> dict:
    """One decision from the local ThoxMind, as a result the page can show."""
    data = json.dumps(request).encode()
    headers = {"content-type": "application/json"}
    if token:
        headers["authorization"] = "Bearer " + token
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    started = time.monotonic()
    try:
        with opener.open(urllib.request.Request(endpoint + "/thoxmind", data=data, headers=headers), timeout=timeout) as r:
            body = r.read(1 << 20)
    except urllib.error.HTTPError as e:
        code = ""
        try:
            code = (json.loads(e.read(1 << 16)).get("error") or {}).get("code", "")
        except Exception:
            pass
        if e.code in (401, 403):
            return {"ok": False, "error": "auth"}
        if e.code == 503 and code == "killswitch_engaged":
            return {"ok": False, "error": "killswitch"}
        if e.code == 429:
            return {"ok": False, "error": "budget"}
        return {"ok": False, "error": "protocol"}
    except TimeoutError:
        return {"ok": False, "error": "timeout"}
    except (urllib.error.URLError, OSError) as e:
        if isinstance(getattr(e, "reason", None), TimeoutError):
            return {"ok": False, "error": "timeout"}
        return {"ok": False, "error": "unavailable"}
    try:
        reply = json.loads(body)
    except ValueError:
        return {"ok": False, "error": "protocol"}
    if not isinstance(reply, dict):
        return {"ok": False, "error": "protocol"}
    return {"duration_ms": int((time.monotonic() - started) * 1000), "reply": reply}


def check(case: dict, endpoint: str, token: str | None, timeout: float = 55.0, typed_text: str = "read") -> dict:
    if typed_text == "withhold" and "type" in case["action"]:
        return withheld(case["rules"])
    got = ask(endpoint, token, case["request"], timeout)
    if "reply" not in got:
        return got
    result = classify(got["reply"], case["rules"])
    if result["ok"]:
        result["duration_ms"] = got["duration_ms"]
    return result


def page_with_cases(html: str, cases: dict) -> str:
    block = json.dumps(cases, ensure_ascii=False, indent=1).replace("</", "<\\/")
    if not CASES_BLOCK.search(html):
        raise SystemExit("action-review.html has no cases block")
    return CASES_BLOCK.sub(lambda m: m.group(1) + "\n" + block + "\n" + m.group(3), html, count=1)


def sync() -> None:
    html = PAGE.read_text(encoding="utf-8")
    updated = page_with_cases(html, load_cases())
    if updated != html:
        PAGE.write_text(updated, encoding="utf-8")
        print("action-review.html updated from check-cases.json")
    else:
        print("action-review.html already matches check-cases.json")


CSP = ("default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; font-src data:; img-src data:; "
       "connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")


def make_handler(endpoint: str, token: str | None, cases: dict, typed_text: str = "read"):
    busy = threading.Lock()
    page = PAGE.read_text(encoding="utf-8").replace(
        '<meta name="thox-mode" content="offline">', '<meta name="thox-mode" content="local">', 1).replace(
        '<meta name="thox-typed-text" content="read">', f'<meta name="thox-typed-text" content="{typed_text}">', 1).encode()

    class Handler(http.server.BaseHTTPRequestHandler):
        server_version = "ThoxMindDivePanel"
        sys_version = ""

        def log_message(self, fmt, *args):  # quiet: the page shows the results
            pass

        def _send(self, status: int, body: bytes, kind: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", CSP)
            self.end_headers()
            self.wfile.write(body)

        def _json(self, status: int, value: dict) -> None:
            self._send(status, json.dumps(value).encode(), "application/json")

        def _own_host(self) -> bool:
            port = self.server.server_address[1]
            return self.headers.get("Host", "") == f"127.0.0.1:{port}"

        def do_GET(self):
            if not self._own_host():
                return self._json(403, {"ok": False, "error": "lost"})
            if self.path in ("/", "/action-review.html"):
                return self._send(200, page, "text/html; charset=utf-8")
            self._json(404, {"ok": False, "error": "lost"})

        def do_POST(self):
            port = self.server.server_address[1]
            origin = self.headers.get("Origin")
            if (not self._own_host() or self.path != "/check" or self.headers.get("X-Thox-Check") != "1"
                    or origin not in (None, f"http://127.0.0.1:{port}")):
                return self._json(403, {"ok": False, "error": "lost"})
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                length = -1
            if not 0 <= length <= 1024:
                return self._json(400, {"ok": False, "error": "protocol"})
            try:
                name = json.loads(self.rfile.read(length) or b"{}").get("case", "open")
            except (ValueError, AttributeError):
                return self._json(400, {"ok": False, "error": "protocol"})
            if not isinstance(name, str) or name not in cases:
                return self._json(400, {"ok": False, "error": "protocol"})
            if not busy.acquire(blocking=False):
                return self._json(429, {"ok": False, "error": "busy"})
            try:
                result = check(cases[name], endpoint, token, typed_text=typed_text)
            except Exception:
                result = {"ok": False, "error": "internal"}
            finally:
                busy.release()
            result["case"] = name
            self._json(200, result)

    return Handler


def main() -> None:
    parser = argparse.ArgumentParser(description="Local companion for the ThoxMindDive Action review page.")
    parser.add_argument("--endpoint", default="http://127.0.0.1:7488/v1", help="ThoxMind decision endpoint on this machine")
    parser.add_argument("--port", type=int, default=0, help="port for the page (default: any free port)")
    parser.add_argument("--token-env", default="THOXMIND_SERVE_TOKEN", help="environment variable holding the ThoxMind token, if it needs one")
    parser.add_argument("--typed-text", choices=TYPED_TEXT, default=TYPED_TEXT[0],
                        help="what ThoxMind may read of typed text, as the provider setting typed_text (default: read)")
    parser.add_argument("--sync", action="store_true", help="copy check-cases.json into the page and exit")
    args = parser.parse_args()
    if args.sync:
        return sync()
    endpoint = loopback_endpoint(args.endpoint)
    cases = load_cases()
    for name, case in cases.items():
        if "request" not in case or case.get("rules") not in ("allow", "review") or not isinstance(case.get("action"), dict):
            raise SystemExit(f"check-cases.json: {name} has no action, request or rule verdict")
    token = os.environ.get(args.token_env) or None
    handler = make_handler(endpoint, token, cases, args.typed_text)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    print(f"Action review: http://127.0.0.1:{server.server_address[1]}/", flush=True)
    print(f"Reviewer: {endpoint}. Typed text: {args.typed_text}. Stop with Ctrl+C.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    if sys.version_info < (3, 9):
        raise SystemExit("Python 3.9 or newer is required")
    main()
