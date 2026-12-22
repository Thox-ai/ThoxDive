# SPDX-License-Identifier: MIT
"""What this source is without a device build's additions: loopback only, no Desk client,
no MeshStack check. Each test steps aside when the matching device file is present."""

import importlib.util
import unittest
from pathlib import Path

import guide_client as client

APP = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("guide_host", APP.parent / "host/guide_host.py")
host = importlib.util.module_from_spec(spec)
spec.loader.exec_module(host)


class PublicBuild(unittest.TestCase):
    @unittest.skipUnless(client._USB is None, "this build names a device link")
    def test_the_guide_pairs_on_loopback_only(self):
        self.assertEqual(client._HOSTS, {"127.0.0.1"})
        self.assertIsNone(host.LINK_DEVICE)
        self.assertEqual(host.LINK_WORKSTATIONS, frozenset())
        for address in ("192.0.2.2", "10.0.0.2", "0.0.0.0", "localhost", "::1"):
            self.assertFalse(host.valid_host(address), address)
        self.assertTrue(host.valid_host("127.0.0.1"))

    @unittest.skipIf((APP / "mesh_directory.py").exists(), "this build carries the MeshStack check")
    def test_the_mesh_check_fails_closed(self):
        self.assertIsNone(client._MESH)
        self.assertIsNone(host._MESH)
        with self.assertRaises(client.GuideError):
            client._mesh_get("/anything")
        with self.assertRaises(host.Unavailable):
            host._mesh_get("/anything")

    @unittest.skipIf((APP / "desk_api.py").exists(), "this build carries the Desk client")
    def test_there_is_no_desk_client_to_launch_apps_with(self):
        try:
            import tkinter  # noqa: F401
        except ImportError:
            self.skipTest("Tk is not installed")
        import desk_guide

        self.assertFalse(desk_guide.HAVE_DESK)
        with self.assertRaisesRegex(desk_guide.DeskError, "no Desk app launcher"):
            desk_guide.launch("files", approved=True)


if __name__ == "__main__":
    unittest.main()
