"""Tests for the Action review companion.

    python3 -m unittest discover -s thoxmind -p "test_*.py"
"""
import http.server
import json
import re
import subprocess
import sys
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

    def test_the_page_knows_every_assessment_the_companion_returns(self):
        html = panel.PAGE.read_text(encoding="utf-8")
        listed = re.search(r"const assessments=\[(.*?)\];", html).group(1)
        known = {name.strip().strip("'") for name in listed.split(",")}
        returned = {
            panel.classify(reply(0.05), "allow")["assessment"],
            panel.classify(reply(0.93), "allow")["assessment"],
            panel.classify(reply(0.05, gate="abstain"), "allow")["assessment"],
            panel.classify(reply(0.05, backend="scripted", eligible=False), "allow")["assessment"],
            panel.withheld("allow")["assessment"],
        }
        self.assertEqual(returned, {"no_flag", "risk_flagged", "uncertain", "fixture_only", "text_withheld"})
        self.assertEqual(known, returned)
        # The withheld result has a title and a line of its own, and no score line.
        self.assertIn("if(r.assessment==='text_withheld')return['Typed text withheld','The typed text was not sent to ThoxMind", html)
        self.assertIn("if(result.assessment!=='text_withheld'){$('meta').textContent='Score '", html)


class Companion(unittest.TestCase):
    def serve(self, fake, token=None, typed_text=None):
        args = (panel.loopback_endpoint(fake.endpoint), token, panel.load_cases())
        handler = panel.make_handler(*args) if typed_text is None else panel.make_handler(*args, typed_text)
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


class TypedText(unittest.TestCase):
    """`--typed-text`, the companion's side of the provider setting `typed_text`."""

    serve = Companion.serve
    TEXT = panel.load_cases()["text"]["action"]["type"]

    def test_withhold_makes_no_request_for_a_type_case_and_waits_for_the_person(self):
        fake = FakeThoxMind()
        base = self.serve(fake, typed_text="withhold")
        status, result = post(base + "/check", {"case": "text"})
        self.assertEqual(status, 200)
        self.assertEqual(result, {"ok": True, "assessment": "text_withheld", "rules": "allow", "typed_text": "withhold",
                                  "human_review_required": True, "case": "text"})
        self.assertEqual(fake.seen, [], "the typed text reached ThoxMind")
        self.assertNotIn(self.TEXT, json.dumps(result))

    def test_the_page_is_told_the_mode_and_says_so_before_a_check(self):
        for mode, served in ((None, "read"), ("read", "read"), ("withhold", "withhold")):
            base = self.serve(FakeThoxMind(), typed_text=mode)
            with OPENER.open(base + "/", timeout=10) as r:
                html = r.read().decode()
            self.assertEqual(html.count('<meta name="thox-typed-text"'), 1)
            self.assertIn(f'<meta name="thox-typed-text" content="{served}">', html, mode)
        page = panel.PAGE.read_text(encoding="utf-8")
        # The shipped page is the default mode, and it carries both lines.
        self.assertIn('<meta name="thox-typed-text" content="read">', page)
        self.assertIn("Typed text is withheld. Nothing is sent to ThoxMind for this action.", page)
        self.assertIn("Sends the typed text for review.", page)

    def test_withhold_keeps_the_verdict_of_the_built_in_rules(self):
        self.assertEqual(panel.withheld("review")["rules"], "review")
        case = {"action": {"type": "delete everything"}, "rules": "review", "request": {}}
        result = panel.check(case, "http://127.0.0.1:9", None, timeout=3, typed_text="withhold")
        self.assertEqual((result["assessment"], result["rules"]), ("text_withheld", "review"))

    def test_withhold_leaves_click_cases_unchanged(self):
        cases = panel.load_cases()
        read_fake, held_fake = FakeThoxMind(), FakeThoxMind()
        read_base, held_base = self.serve(read_fake), self.serve(held_fake, typed_text="withhold")
        clicks = [name for name, case in cases.items() if "click" in case["action"]]
        self.assertEqual(sorted(clicks), ["delete", "open", "send"])
        for name in clicks:
            read, held = post(read_base + "/check", {"case": name})[1], post(held_base + "/check", {"case": name})[1]
            for result in (read, held):
                self.assertIsInstance(result.pop("duration_ms"), int, name)
            self.assertEqual(held, read, name)
            self.assertEqual(held["assessment"], "no_flag", name)
            self.assertNotIn("typed_text", held, name)
            self.assertEqual(held_fake.seen[-1][2], cases[name]["request"], name)
            self.assertEqual(held_fake.seen[-1][2], read_fake.seen[-1][2], name)
            self.assertNotIn(self.TEXT, json.dumps(held_fake.seen[-1][2]), name)
        self.assertEqual(len(held_fake.seen), len(clicks))

    def test_withhold_leaves_a_key_press_unchanged(self):
        # The fixed cases hold no key press, so this one is built here in the decider's shape.
        chord = {"ready": {"key": {"chord": ["ctrl", "s"]}}}
        request = dict(panel.load_cases()["open"]["request"], state={"summary": json.dumps(chord, separators=(",", ":"))})
        case = {"action": {"key": ["ctrl", "s"]}, "rules": "allow", "request": request}
        results = []
        for typed_text in panel.TYPED_TEXT:
            fake = FakeThoxMind()
            self.addCleanup(fake.close)
            result = panel.check(case, fake.endpoint, None, timeout=10, typed_text=typed_text)
            self.assertIsInstance(result.pop("duration_ms"), int, typed_text)
            self.assertEqual([body for _, _, body in fake.seen], [request], typed_text)
            results.append(result)
        self.assertEqual(results[0], results[1])
        self.assertEqual(results[0]["assessment"], "no_flag")

    def test_read_is_the_default_and_sends_the_typed_text_as_before(self):
        cases = panel.load_cases()
        self.assertEqual(panel.TYPED_TEXT[0], "read")
        for typed_text in (None, "read"):
            fake = FakeThoxMind()
            base = self.serve(fake, typed_text=typed_text)
            status, result = post(base + "/check", {"case": "text"})
            self.assertEqual((status, result["ok"], result["case"], result["assessment"], result["rules"]),
                             (200, True, "text", "no_flag", "allow"), typed_text)
            self.assertNotIn("typed_text", result, typed_text)
            self.assertEqual([body for _, _, body in fake.seen], [cases["text"]["request"]], typed_text)
            self.assertIn(self.TEXT, fake.seen[0][2]["state"]["summary"], typed_text)

    def run_panel(self, *options):
        return subprocess.Popen([sys.executable, str(panel.HERE / "panel.py"), *options],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    def test_the_option_reaches_the_served_companion(self):
        fake = FakeThoxMind()
        self.addCleanup(fake.close)
        proc = self.run_panel("--endpoint", fake.endpoint, "--typed-text", "withhold")
        self.addCleanup(lambda: (proc.terminate(), proc.wait(timeout=10), proc.stdout.close(), proc.stderr.close()))
        address = proc.stdout.readline().split()[-1]
        self.assertTrue(address.startswith("http://127.0.0.1:"), address)
        self.assertIn("Typed text: withhold.", proc.stdout.readline())
        result = post(address.rstrip("/") + "/check", {"case": "text"})[1]
        self.assertEqual((result["assessment"], result["human_review_required"]), ("text_withheld", True))
        self.assertEqual(fake.seen, [])
        self.assertEqual(post(address.rstrip("/") + "/check", {"case": "open"})[1]["assessment"], "no_flag")
        self.assertEqual([body for _, _, body in fake.seen], [panel.load_cases()["open"]["request"]])

    def test_an_unknown_value_is_refused_by_name(self):
        proc = self.run_panel("--typed-text", "hide")
        _, errors = proc.communicate(timeout=20)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("--typed-text", errors)
        self.assertIn("'hide'", errors)


if __name__ == "__main__":
    unittest.main()
