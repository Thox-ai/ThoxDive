"""Run tests with python3 -B -m unittest -v, or serve synthetic replies with --fixture."""

import base64
import http.client
import http.server
import json
import os
import secrets
import socket
import socketserver
import ssl
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

import guide_host as host

MODEL = "fixture:vision"
ADVICE = "The File menu is at the upper left."
# Marker-only bytes exercise framing. No real image decoder or model runs in this fixture.
FRAME = base64.b64encode(b"\xff\xd8\xff\xe0fixture\xff\xd9").decode("ascii")
REQUEST = {"question": "Where is File?", "image": FRAME, "model": MODEL}
# This source trusts loopback only. A stand-in device link from the documentation range
# (RFC 5737) keeps the link rules under test without naming a real device's addresses.
LINK_DEVICE = "192.0.2.1"
LINK_WORKSTATIONS = frozenset(f"192.0.2.{i}" for i in range(2, 255))


class Fixture(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if payload.get("model") != MODEL:
            return self.send_error(404)
        if self.path == "/api/show":
            data = {"capabilities": ["vision", "completion"]}
        elif self.path == "/api/chat":
            if not payload["messages"][-1].get("images") or payload["stream"] is not False:
                return self.send_error(400)
            data = {
                "model": MODEL,
                "done": True,
                "message": {"role": "assistant", "content": ADVICE},
            }
        else:
            return self.send_error(404)
        body = json.dumps(data).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__" and sys.argv[1:] == ["--fixture"]:
    with http.server.HTTPServer((host.LOCAL, 11434), Fixture) as server:
        print(f"Loopback-only simulated Ollama ready. Use --model {MODEL}.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    sys.exit()


class HostTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for name, value in (("LINK_DEVICE", LINK_DEVICE), ("LINK_WORKSTATIONS", LINK_WORKSTATIONS)):
            stand_in = patch.object(host, name, value)
            stand_in.start()
            cls.addClassCleanup(stand_in.stop)

    @unittest.skipUnless(host._MESH is None, "this build carries the MeshStack check")
    def test_the_mesh_check_is_refused_in_this_build(self):
        with self.assertRaisesRegex(host.Unavailable, "no MeshStack check"):
            host._mesh_local("192.0.2.8", MODEL)

    def run_server(self, server):
        self.addCleanup(server.server_close)
        thread = threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(server.shutdown)
        return server.server_address[1]

    def test_tls_private_pair_and_synthetic_round_trip(self):
        backend = self.run_server(http.server.HTTPServer((host.LOCAL, 0), Fixture))
        context, cert = host.certificate(host.LOCAL)
        token = secrets.token_hex(32)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "pair.json"
            host.write_pair(path, host.LOCAL, MODEL, cert, token)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(
                json.loads(path.read_text()),
                {"host": host.LOCAL, "certificate": cert, "model": MODEL, "token": token},
            )
            with self.assertRaises(FileExistsError):
                host.write_pair(path, host.LOCAL, MODEL, cert, "bad")
        client = ssl.create_default_context(cadata=cert)
        with (
            patch.object(host, "PORT", 0),
            patch.object(host, "OLLAMA_PORT", backend),
            patch.dict(os.environ, {"HTTP_PROXY": "http://127.0.0.1:1", "NO_PROXY": ""}),
        ):
            server = host.Server(host.LOCAL, MODEL, token, context)
            port = self.run_server(server)
            self.assertEqual(server.peer, host.LOCAL)

            def post(raw, expected, route="/v1/guide", auth=token, **headers):
                conn = http.client.HTTPSConnection(host.LOCAL, port, timeout=3, context=client)
                try:
                    conn.request(
                        "POST",
                        route,
                        raw,
                        {
                            "Content-Type": "application/json",
                            "Authorization": "Bearer " + auth,
                            **headers,
                        },
                    )
                    response = conn.getresponse()
                    self.assertEqual(response.status, expected)
                    self.assertEqual(response.getheader("Cache-Control"), "no-store")
                    return json.loads(response.read())
                finally:
                    conn.close()

            def ready(expected, route="/v1/ready", auth=token, body=None, **headers):
                conn = http.client.HTTPSConnection(host.LOCAL, port, timeout=3, context=client)
                try:
                    conn.request("GET", route, body, {"Authorization": "Bearer " + auth, **headers})
                    with conn.getresponse() as response:
                        self.assertEqual(response.status, expected)
                        self.assertEqual(response.getheader("Cache-Control"), "no-store")
                        return json.loads(response.read())
                finally:
                    conn.close()

            with patch.object(host, "probe") as probe:
                ready(401, auth="bad")
                ready(404, route="/v1/ready?extra")
                ready(404, Host="other.invalid")
                ready(400, body=b"unexpected")
                ready(400, **{"Transfer-Encoding": "chunked"})
                probe.assert_not_called()
                self.assertEqual(ready(200), {"model": MODEL, "ready": True})
                probe.assert_called_once_with(MODEL)
            with patch.object(host, "probe", side_effect=host.Unavailable("Model unavailable.")):
                ready(502)
            self.assertEqual(ready(200), {"model": MODEL, "ready": True})
            body = json.dumps(REQUEST)
            self.assertEqual(post(body, 200), {"advice": ADVICE})
            post(body, 401, auth="wrong")
            post(body, 404, route="/v1/guide?debug=1")
            post(body, 404, Host="other.invalid")
            post(body, 413, **{"Content-Length": str(host.MAX_BODY + 1)})
            post(body, 400, **{"Content-Type": "text/plain"})
            post(body, 400, **{"Transfer-Encoding": "chunked"})
            post("{}", 400)
            with self.assertRaises(ssl.SSLCertVerificationError):
                http.client.HTTPSConnection(host.LOCAL, port, timeout=3).connect()

    def test_verify_response_model(self):
        def run(requested, reported):
            reply = {"done": True, "message": {"role": "assistant", "content": ADVICE}, **reported}
            with patch.object(host, "ollama", side_effect=[{"capabilities": ["vision"]}, reply]):
                return host.guide(requested, REQUEST["question"], FRAME)

        for requested, reported in (
            (MODEL, MODEL),
            ("vision", "vision:latest"),
            ("vision:latest", "vision"),
        ):
            self.assertEqual(run(requested, {"model": reported}), ADVICE)
        for result in (
            {},
            {"model": None},
            {"model": "fixture:other"},
            {"model": "fixture:latest"},
            {"model": "fixture:vision:latest"},
        ):
            with self.assertRaisesRegex(host.Unavailable, "requested local model"):
                run(MODEL, result)
        for key in ("model", "name"):
            with patch.object(
                host, "ollama", return_value={"capabilities": ["vision"], key: "other"}
            ) as check:
                with self.assertRaisesRegex(host.Unavailable, "identity"):
                    host.guide(MODEL, REQUEST["question"], FRAME)
                self.assertEqual(check.call_count, 1)

    def test_usb_peer_filter_before_handshake(self):
        with patch.object(host.Server, "server_bind"), patch.object(host.Server, "server_activate"):
            server = host.Server("192.0.2.22", MODEL, "test", None)
        self.addCleanup(server.server_close)
        self.assertEqual(server.peer, "192.0.2.1")
        with socket.socket() as sock:
            with (
                patch.object(
                    socketserver.TCPServer, "get_request", return_value=(sock, ("192.0.2.3", 10000))
                ),
                self.assertRaises(ConnectionRefusedError),
            ):
                server.get_request()
            self.assertEqual(sock.fileno(), -1)

    def test_binding_and_model_boundaries(self):
        for value in [
            "0.0.0.0",
            "::",
            "192.0.2.1",
            "192.0.2.02",
            "192.0.2.255",
            "localhost",
            "10.0.0.2",
        ]:
            self.assertFalse(host.valid_host(value))
        for value in [host.LOCAL, "192.0.2.2", "192.0.2.254"]:
            self.assertTrue(host.valid_host(value))
        for value in [
            "name:CLOUD",
            "remote-model",
            "https://example.invalid",
            "a" * 129,
            "a/b/c",
            "..",
        ]:
            self.assertFalse(host.valid_model(value))
        self.assertTrue(host.valid_model("Thox-ai/vision-0.1:q4_0"))

    def test_strict_request_schema(self):
        for patch_fields in [
            {"question": " "},
            {"question": "é" * 257},
            {"image": FRAME + "$"},
            {"image": "ZGF0YQ=="},
            {"image": "A" * (host.MAX_IMAGE + 1)},
            {"model": "other"},
            {"tool": "click"},
            {"image": None},
        ]:
            with self.assertRaises(ValueError):
                host.parse_request(json.dumps({**REQUEST, **patch_fields}).encode(), MODEL)
        with self.assertRaises(ValueError):
            host.parse_request(b'{"model":"invalid",' + json.dumps(REQUEST).encode()[1:], MODEL)
        valid = json.dumps({**REQUEST, "question": "é" * 256}).encode()
        self.assertEqual(host.parse_request(valid, MODEL), ("é" * 256, FRAME))

    def test_no_frames_to_unverified_backends(self):
        for result in [
            {"capabilities": ["completion"]},
            {"capabilities": "vision"},
            {"capabilities": ["vision"], "remote_host": "example.invalid"},
            {"capabilities": ["vision"], "details": {"remote_model": "name"}},
        ]:
            with patch.object(host, "ollama", return_value=result) as mock:
                with self.assertRaises(host.Unavailable):
                    host.guide(MODEL, "question", FRAME)
                mock.assert_called_once_with("/api/show", {"model": MODEL}, 2 << 20, 10)

    def test_cloud_manifests_rejected_behind_local_alias(self):
        for metadata in [
            {"modelfile": "FROM hidden:cloud"},
            {"modelfile": "FROM https://example.invalid"},
            {"modelfile": "FROM alias\nPARAMETER remote_host example.invalid"},
            {"name": "example:Cloud"},
            {"model_info": {"general.architecture": "remote"}},
            {"details": {"family": "cloud"}},
            {"cloud": True},
        ]:
            with patch.object(
                host, "ollama", return_value={"capabilities": ["vision"], **metadata}
            ) as mock:
                with self.assertRaisesRegex(host.Unavailable, "Remote"):
                    host.guide(MODEL, "question", FRAME)
                self.assertEqual(mock.call_count, 1)

    def test_no_tool_calls_or_unfinished_or_unsafe_replies(self):
        for content in [
            "",
            "a" * 4097,
            "é" * 2049,
            "\x1b[0mtext",
            '{"click":1}',
            "(17, 33)",
            "```code```",
        ]:
            self.reject({"done": True, "message": {"role": "assistant", "content": content}})
        self.reject(
            {"done": True, "message": {"role": "assistant", "content": ADVICE, "tool_calls": [{}]}}
        )
        self.reject(
            {
                "done": True,
                "done_reason": "length",
                "message": {"role": "assistant", "content": ADVICE},
            }
        )
        self.reject({"done": False, "message": {"role": "assistant", "content": ADVICE}})

    def reject(self, response):
        response = {"model": MODEL, **response}
        with (
            patch.object(host, "ollama", side_effect=[{"capabilities": ["vision"]}, response]),
            self.assertRaises(host.Unavailable),
        ):
            host.guide(MODEL, REQUEST["question"], FRAME)

    def test_no_redirects_or_unbounded_model_data(self):
        class Broken(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                self.rfile.read(int(self.headers["Content-Length"]))
                if self.path == "/redirect":
                    self.send_response(307)
                    self.send_header("Location", "http://127.0.0.1:1/other")
                else:
                    self.send_response(200)
                self.end_headers()
                self.wfile.write(b'{"text":"123456"}')

        port = self.run_server(http.server.HTTPServer((host.LOCAL, 0), Broken))
        with patch.object(host, "OLLAMA_PORT", port):
            with self.assertRaisesRegex(host.Unavailable, "rejected"):
                host.ollama("/redirect", {}, 100, 2)
            with self.assertRaisesRegex(host.Unavailable, "size limit"):
                host.ollama("/oversize", {}, 5, 2)


if __name__ == "__main__":
    unittest.main()
