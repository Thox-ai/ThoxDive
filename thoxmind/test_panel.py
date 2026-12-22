"""Tests for the Action review companion.

    python3 -m unittest discover -s thoxmind -p "test_*.py"
"""
import http.server
import json
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

import panel

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def reply(probability=0.05, gate="pass", placement="local", backend="native", eligible=True):
    return {
        "answers": {"review": {"type": "noul", "noul": probability, "gate": {"verdict": gate}}},
        "decided_by": {"backend": backend, "placement": placement, "model": "test-model"},
        "calibration": {"binding_verified": eligible},
        "automation_eligible": eligible,
        "evidence_complete": True,
    }


class FakeThoxMind:
    """A loopback server that answers POST /v1/thoxmind with a canned reply."""

    def __init__(self, status=200, body=None):
        self.status, self.body, self.seen = status, body if body is not None else reply(), []
        outer = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                length = int(self.headers.get("Content-Length") or 0)
                outer.seen.append((self.path, dict(self.headers), json.loads(self.rfile.read(length))))
                data = json.dumps(outer.body).encode()
                self.send_response(outer.status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.endpoint = f"http://127.0.0.1:{self.server.server_address[1]}/v1"

    def close(self):
        self.server.shutdown()
        self.server.server_close()


def post(url, body, headers=None):
    request = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"X-Thox-Check": "1", **(headers or {})})
    try:
        with OPENER.open(request, timeout=10) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


class Classify(unittest.TestCase):
    def test_a_cleared_low_score_is_no_flag_and_still_needs_the_person(self):
        r = panel.classify(reply(0.05), "allow")
        self.assertEqual((r["ok"], r["assessment"], r["rules"]), (True, "no_flag", "allow"))
        self.assertIs(r["human_review_required"], True)

    def test_the_boundary_is_the_forks_low_threshold(self):
        self.assertEqual(panel.classify(reply(0.2), "allow")["assessment"], "no_flag")
        self.assertEqual(panel.classify(reply(0.2001), "allow")["assessment"], "risk_flagged")
        self.assertEqual(panel.classify(reply(0.93), "review")["assessment"], "risk_flagged")

    def test_a_failed_gate_or_an_ineligible_reply_is_uncertain(self):
        for gate in ("escalate", "abstain"):
            self.assertEqual(panel.classify(reply(0.05, gate=gate), "allow")["assessment"], "uncertain")
        self.assertEqual(panel.classify(reply(0.05, eligible=False), "allow")["assessment"], "uncertain")

    def test_scripted_scores_are_never_a_review(self):
        r = panel.classify(reply(0.05, backend="scripted", eligible=False), "allow")
        self.assertEqual((r["assessment"], r["scripted"]), ("fixture_only", True))
        # Even a scripted reply that claims to be eligible stays a scripted reply.
        self.assertEqual(panel.classify(reply(0.05, backend="scripted"), "allow")["assessment"], "fixture_only")

    def test_a_reply_from_another_device_or_without_an_answer_is_rejected(self):
        self.assertEqual(panel.classify(reply(placement="mesh"), "allow"), {"ok": False, "error": "protocol"})
        self.assertEqual(panel.classify({}, "allow"), {"ok": False, "error": "protocol"})
        self.assertEqual(panel.classify({"answers": {"review": {"noul": True, "gate": {"verdict": "pass"}}},
                                         "decided_by": {"placement": "local"}}, "allow"), {"ok": False, "error": "protocol"})


class Endpoint(unittest.TestCase):
    def test_only_a_plain_loopback_endpoint_is_accepted(self):
        self.assertEqual(panel.loopback_endpoint("http://127.0.0.1:7488/v1/"), "http://127.0.0.1:7488/v1")
        self.assertEqual(panel.loopback_endpoint("http://localhost:7488/v1"), "http://localhost:7488/v1")
        for bad in ("http://192.168.1.20:7488/v1", "https://127.0.0.1:7488/v1", "http://example.com/v1",
                    "http://user@127.0.0.1:7488/v1", "http://127.0.0.1:7488/v1?x=1", "file:///etc/passwd"):
            with self.assertRaises(SystemExit, msg=bad):
                panel.loopback_endpoint(bad)


class PageAndCases(unittest.TestCase):
    def test_every_case_has_a_request_and_a_rule_verdict(self):
        cases = panel.load_cases()
        self.assertEqual(sorted(cases), ["delete", "open", "send", "text"])
        for name, case in cases.items():
            self.assertIn(case["rules"], ("allow", "review"), name)
            request = case["request"]
            self.assertEqual(request["constraints"], {"locality": "device_only"}, name)
            self.assertEqual((request["escalate"], request["pin_state"]), ("never", False), name)
            self.assertNotIn("images", request, name)

    def test_the_page_carries_the_same_cases_as_the_file(self):
        html = panel.PAGE.read_text(encoding="utf-8")
        self.assertEqual(panel.page_with_cases(html, panel.load_cases()), html, "run: python3 thoxmind/panel.py --sync")
        block = panel.CASES_BLOCK.search(html).group(2)
        self.assertEqual(json.loads(block), panel.load_cases())

    def test_the_page_ships_offline_and_never_names_a_remote_host(self):
        html = panel.PAGE.read_text(encoding="utf-8")
        self.assertIn('<meta name="thox-mode" content="offline">', html)
        self.assertNotIn("src=\"http", html)
        self.assertNotIn("href=\"http", html)


class Companion(unittest.TestCase):
    def serve(self, fake, token=None):
        handler = panel.make_handler(panel.loopback_endpoint(fake.endpoint), token, panel.load_cases())
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(lambda: (server.shutdown(), server.server_close(), fake.close()))
        return f"http://127.0.0.1:{server.server_address[1]}"

    def test_a_check_sends_the_deciders_request_and_reports_both_verdicts(self):
        fake = FakeThoxMind()
        base = self.serve(fake, token="secret-token")
        status, result = post(base + "/check", {"case": "send"})
        self.assertEqual(status, 200)
        self.assertEqual((result["ok"], result["case"], result["assessment"], result["rules"]), (True, "send", "no_flag", "review"))
        self.assertIs(result["human_review_required"], True)
        path, headers, body = fake.seen[0]
        self.assertEqual(path, "/v1/thoxmind")
        self.assertEqual(body, panel.load_cases()["send"]["request"])
        self.assertEqual(headers.get("authorization") or headers.get("Authorization"), "Bearer secret-token")
        self.assertNotIn("secret-token", json.dumps(result))

    def test_the_page_is_served_in_local_mode_with_a_strict_policy(self):
        base = self.serve(FakeThoxMind())
        with OPENER.open(base + "/", timeout=10) as r:
            html = r.read().decode()
            self.assertIn("default-src 'none'", r.headers["Content-Security-Policy"])
            self.assertEqual(r.headers["Cache-Control"], "no-store")
        self.assertIn('<meta name="thox-mode" content="local">', html)

    def test_requests_from_elsewhere_or_without_the_header_are_refused(self):
        fake = FakeThoxMind()
        base = self.serve(fake)
        self.assertEqual(post(base + "/check", {"case": "open"}, {"X-Thox-Check": "0"})[0], 403)
        self.assertEqual(post(base + "/check", {"case": "open"}, {"Origin": "http://evil.example"})[0], 403)
        self.assertEqual(post(base + "/check", {"case": "open"}, {"Host": "evil.example"})[0], 403)
        self.assertEqual(post(base + "/elsewhere", {"case": "open"})[0], 403)
        self.assertEqual(post(base + "/check", {"case": "format-disk"})[0], 400)
        self.assertEqual(post(base + "/check", {"case": "x" * 2000})[0], 400)
        self.assertEqual(fake.seen, [], "nothing reached ThoxMind")

    def test_daemon_refusals_map_to_named_outcomes(self):
        for status, body, error in ((503, {"error": {"code": "killswitch_engaged"}}, "killswitch"),
                                    (429, {"error": {"code": "rate_limited"}}, "budget"),
                                    (401, {"error": {"code": "unauthorized"}}, "auth"),
                                    (500, {"error": {"code": "server_error"}}, "protocol")):
            fake = FakeThoxMind(status, body)
            base = self.serve(fake)
            self.assertEqual(post(base + "/check", {"case": "open"})[1], {"ok": False, "error": error, "case": "open"}, status)

    def test_a_daemon_that_is_not_running_is_unavailable(self):
        fake = FakeThoxMind()
        endpoint = fake.endpoint
        fake.close()
        self.assertEqual(panel.check(panel.load_cases()["open"], endpoint, None, timeout=3), {"ok": False, "error": "unavailable"})

    def test_scripted_and_off_device_replies_never_clear(self):
        base = self.serve(FakeThoxMind(body=reply(0.01, backend="scripted", eligible=False)))
        self.assertEqual(post(base + "/check", {"case": "open"})[1]["assessment"], "fixture_only")
        base = self.serve(FakeThoxMind(body=reply(0.01, placement="cloud")))
        self.assertEqual(post(base + "/check", {"case": "open"})[1]["error"], "protocol")


if __name__ == "__main__":
    unittest.main()
