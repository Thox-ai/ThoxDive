"""Exercise private pairing and live loopback TLS without real inference or display access."""

import base64
import importlib.util
import io
import json
import os
import secrets
import ssl
import tempfile
import threading
import unittest
from dataclasses import FrozenInstanceError, replace
from email.message import Message
from pathlib import Path
from unittest.mock import patch

import guide_client as client

spec = importlib.util.spec_from_file_location(
    "guide_host", Path(__file__).resolve().parents[1] / "host/guide_host.py"
)
host = importlib.util.module_from_spec(spec)
spec.loader.exec_module(host)
LOCAL = "127.0.0.1"
MODEL = "fixture:vision"
QUESTION = "Where is File?"
# Synthetic JPEG markers test transport, not the image decoder.
FRAME = base64.b64encode(b"\xff\xd8\xff\xe0fixture\xff\xd9").decode("ascii")
ADVICE = "The File menu is at the upper left."
# This source trusts loopback only. A stand-in device link from the documentation range
# (RFC 5737) keeps the link rules under test without naming a real device's addresses.
LINK_DEVICE = "192.0.2.1"
LINK_WORKSTATIONS = frozenset(f"192.0.2.{i}" for i in range(2, 255))


class GuideClientTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for target, name, value in (
            (client, "_USB", LINK_DEVICE),
            (client, "_HOSTS", {LOCAL} | LINK_WORKSTATIONS),
            (host, "LINK_DEVICE", LINK_DEVICE),
            (host, "LINK_WORKSTATIONS", LINK_WORKSTATIONS),
        ):
            stand_in = patch.object(target, name, value)
            stand_in.start()
            cls.addClassCleanup(stand_in.stop)
        cls.ctx, cls.cert = host.certificate(LOCAL)
        cls.token = secrets.token_hex(32)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "pair.json"
        host.write_pair(self.path, LOCAL, MODEL, self.cert, self.token)
        self.pair = client.read_pair(self.path)

    def start_host(self, ctx=None):
        with patch.object(host, "PORT", 0):
            server = host.Server(LOCAL, MODEL, self.token, ctx or self.ctx)
        self.addCleanup(server.server_close)
        port = patch.object(client, "_PORT", server.server_address[1])
        port.start()
        self.addCleanup(port.stop)
        thread = threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(server.shutdown)

    @unittest.skipUnless(client._MESH is None, "this build carries the MeshStack check")
    def test_a_pair_that_asks_for_the_mesh_check_is_refused_and_nothing_is_sent(self):
        address = "192.0.2.20"
        mesh_file = self.path.with_name("mesh.json")
        host.write_pair(mesh_file, address, MODEL, self.cert, self.token, "workstation-A1B2C3")
        pair = client.read_pair(mesh_file)
        self.assertEqual(pair.mesh_device_id, "workstation-A1B2C3")
        with patch.object(client, "_exchange") as exchange:
            with self.assertRaisesRegex(client.GuideError, "no MeshStack check"):
                client.verify(pair)
            with self.assertRaises(client.NotSent):
                client.ask(pair, QUESTION, FRAME)
        exchange.assert_not_called()

    def test_private_pair(self):
        self.assertEqual((self.pair.host, self.pair.model), (LOCAL, MODEL))
        self.assertNotIn(self.token, repr(self.pair))
        self.assertNotIn(self.cert, repr(self.pair))
        with self.assertRaises(FrozenInstanceError):
            self.pair.host = "192.0.2.2"
        self.path.chmod(0o400)
        self.assertEqual(client.read_pair(self.path), self.pair)

    def test_refuse_exposed_or_nonregular_files(self):
        link = self.path.with_name("link")
        link.symlink_to(self.path)
        fifo = self.path.with_name("fifo")
        os.mkfifo(fifo, 0o600)
        for path in (link, fifo, self.path.parent):
            with self.assertRaises(client.GuideError):
                client.read_pair(path)
        with (
            patch.object(os, "geteuid", return_value=os.geteuid() + 1),
            self.assertRaises(client.GuideError),
        ):
            client.read_pair(self.path)
        self.path.chmod(0o640)
        with self.assertRaises(client.GuideError):
            client.read_pair(self.path)
        self.path.chmod(0o600)
        os.link(self.path, self.path.with_name("alias"))
        with self.assertRaises(client.GuideError):
            client.read_pair(self.path)

    def test_refuse_malformed_pair(self):
        raw = self.path.read_text()
        for malformed in [
            "",
            "x" * 8193,
            '{"host":"127.0.0.1",' + raw[1:],
            '{"extra":1,' + raw[1:],
            raw.replace(self.token, "abc"),
            raw.replace(LOCAL, "localhost"),
            raw.replace(MODEL, "bad:cloud"),
            raw.replace("BEGIN", "BROKEN"),
            json.dumps({**json.loads(raw), "certificate": self.cert + self.cert}),
        ]:
            self.path.write_text(malformed)
            with self.assertRaises(client.GuideError) as failed:
                client.read_pair(self.path)
            self.assertNotIn(self.token, str(failed.exception))

    def test_no_proxy_authenticated_round_trip(self):
        self.start_host()
        result = {"model": MODEL, "done": True, "message": {"role": "assistant", "content": ADVICE}}
        with (
            patch.dict(os.environ, {"HTTPS_PROXY": "http://127.0.0.1:1", "NO_PROXY": ""}),
            patch.object(
                host,
                "ollama",
                side_effect=[{"capabilities": ["vision"]}, {"capabilities": ["vision"]}, result],
            ) as fake,
        ):
            self.assertEqual(client.ask(self.pair, QUESTION, FRAME), ADVICE)
            self.assertEqual(
                [c.args[0] for c in fake.call_args_list], ["/api/show", "/api/show", "/api/chat"]
            )
            request = fake.call_args.args[1]
            self.assertEqual(request["model"], MODEL)
            self.assertEqual(
                request["messages"][-1], {"role": "user", "content": QUESTION, "images": [FRAME]}
            )

    def test_verify_no_content_and_no_inference(self):
        self.start_host()
        observations = []
        original = host.Handler.do_GET

        def checked_get(handler):
            observations.append(
                (
                    handler.path,
                    handler.headers.get("Content-Length"),
                    handler.headers.get("Transfer-Encoding"),
                )
            )
            return original(handler)

        with (
            patch.object(host.Handler, "do_GET", checked_get),
            patch.object(host, "ollama", return_value={"capabilities": ["vision"]}) as backend,
        ):
            self.assertEqual(client.verify(self.pair), MODEL)
            backend.assert_called_once_with("/api/show", {"model": MODEL}, 2 << 20, 10)
        self.assertEqual(observations, [("/v1/ready", None, None)])

    def test_stale_readiness_never_sends_frame(self):
        self.start_host()
        with (
            patch.object(host.Handler, "do_POST") as post,
            patch.object(
                host,
                "ollama",
                side_effect=[{"capabilities": ["vision"]}, {"capabilities": ["completion"]}],
            ) as fake,
        ):
            self.assertEqual(client.verify(self.pair), MODEL)
            with self.assertRaises(client.NotSent):
                client.ask(self.pair, QUESTION, FRAME)
            self.assertEqual([c.args[0] for c in fake.call_args_list], ["/api/show", "/api/show"])
            post.assert_not_called()

    def test_invalid_readiness_does_not_post(self):
        for status in (
            {"ready": 1, "model": MODEL},
            {"ready": False, "model": MODEL},
            {"ready": True, "model": "other"},
            {"ready": True, "model": MODEL, "extra": 1},
        ):
            with patch.object(client, "_exchange", return_value=status) as request:
                with self.assertRaises(client.NotSent):
                    client.ask(self.pair, QUESTION, FRAME)
                self.assertEqual(request.call_count, 1)
                self.assertEqual(len(request.call_args.args), 2)

    def test_wrong_token_and_model_fail_before_inference(self):
        self.start_host()
        with patch.object(host, "probe") as probe, patch.object(host, "guide") as fake:
            for pair in (
                replace(self.pair, token=secrets.token_hex(32)),
                replace(self.pair, model="other"),
            ):
                with self.assertRaises(client.GuideError) as failed:
                    client.ask(pair, QUESTION, FRAME)
                self.assertNotIn(pair.token, str(failed.exception))
            fake.assert_not_called()
            probe.assert_called_once_with(MODEL)

    def test_reject_wrong_certificate_even_if_in_system_override(self):
        self.start_host()
        other = host.certificate(LOCAL)[1]
        roots = self.path.with_name("roots.pem")
        roots.write_text(self.cert)
        with (
            patch.dict(os.environ, {"SSL_CERT_FILE": str(roots)}),
            patch.object(host.Handler, "do_POST") as post,
        ):
            with self.assertRaisesRegex(client.GuideError, "verify"):
                client.ask(replace(self.pair, certificate=other), QUESTION, FRAME)
            post.assert_not_called()

    def test_reject_wrong_ip_even_if_certificate_matches(self):
        ctx, cert = host.certificate("192.0.2.2")
        self.start_host(ctx)
        with patch.object(host.Handler, "do_POST") as post:
            with self.assertRaisesRegex(client.GuideError, "verify"):
                client.ask(replace(self.pair, certificate=cert), QUESTION, FRAME)
            post.assert_not_called()

    def test_no_connection_for_bad_input(self):
        with patch.object(client.http.client, "HTTPSConnection") as conn:
            for ip in (
                "localhost",
                "0.0.0.0",
                "127.0.0.2",
                "192.0.2.1",
                "192.0.2.255",
                "192.0.2.02",
            ):
                with self.assertRaises(client.GuideError):
                    client.ask(replace(self.pair, host=ip), QUESTION, FRAME)
            for question in ("", "  ", "é" * 257, "\x1b[0m", None):
                with self.assertRaises(client.GuideError):
                    client.ask(self.pair, question, FRAME)
            for frame in (None, "AA", "ZGF0YQ==", FRAME + "!", "A" * (host.MAX_IMAGE + 1)):
                with self.assertRaises(client.GuideError):
                    client.ask(self.pair, QUESTION, frame)
            conn.assert_not_called()

    def test_usb_source_and_exact_leaf_before_credentials(self):
        for ip in ("192.0.2.2", "192.0.2.254"):
            with patch.object(client.http.client, "HTTPSConnection") as conn:
                conn.return_value.sock.getpeercert.return_value = b"different leaf"
                with self.assertRaisesRegex(client.GuideError, "verify"):
                    client.ask(replace(self.pair, host=ip), QUESTION, FRAME)
                self.assertEqual(conn.call_args.args, (ip, 8743))
                self.assertEqual(conn.call_args.kwargs["source_address"], ("192.0.2.1", 0))
                context = conn.call_args.kwargs["context"]
                self.assertTrue(context.check_hostname)
                self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
                # Some managed Python builds add a CA to even a fresh context.
                # Only the exact paired leaf may ever receive the credential.
                fresh = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
                self.assertEqual(
                    context.cert_store_stats()["x509"], fresh.cert_store_stats()["x509"] + 1
                )
                conn.return_value.request.assert_not_called()

    def test_no_redirect_or_retry(self):
        self.start_host()
        calls = []

        def redirect(handler):
            calls.append(handler.path)
            handler.rfile.read(int(handler.headers["Content-Length"]))
            handler.send_response(307)
            handler.send_header("Location", "https://" + handler.server.endpoint + "/other")
            handler.end_headers()

        with (
            patch.object(host, "probe"),
            patch.object(host.Handler, "do_POST", redirect),
            self.assertRaises(client.GuideError),
        ):
            client.ask(self.pair, QUESTION, FRAME)
            self.assertEqual(calls, ["/v1/guide"])

    def test_reject_malformed_advice(self):
        def reject(raw, size=None, header=None):
            response = io.BytesIO(raw)
            response.status = 200
            response.headers = Message()
            response.headers["Content-Type"] = "application/json"
            response.headers["Content-Length"] = str(size or len(raw))
            if header:
                response.headers[header] = "1"
            with self.assertRaises(client.GuideError):
                client._advice(response)

        reject(b'{"advice":"ok","advice":"different"}')
        reject(b'{"advice":"ok","tool_calls":[]}')
        reject(b'{"advice":"ok"}', 100)
        reject(b'{"advice":"ok"}', 9217)
        for header in ("Content-Encoding", "Transfer-Encoding", "Content-Length", "Content-Type"):
            reject(b'{"advice":"ok"}', header=header)
        for advice in (None, [], "  ", "é" * 2049, "\x1b[0mtest", "(12, 42)", '{"key": 1}'):
            reject(json.dumps({"advice": advice}, ensure_ascii=False).encode())


if __name__ == "__main__":
    unittest.main()
