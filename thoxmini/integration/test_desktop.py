# SPDX-License-Identifier: MIT
"""All writes go to disposable fixture homes. No session or global configuration changes."""

import hashlib
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET

import desktop as installer

RC = b"<openbox_config><menu><file>/etc/xdg/openbox/menu.xml</file></menu></openbox_config>"
MENU = b'<openbox_menu><menu id="root-menu"><item label="Workspace"/><separator/></menu></openbox_menu>'


class Installer(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.base = Path(d.name).resolve()
        self.home = self.base / "Desk User"
        self.home.mkdir(mode=0o700)
        self.desktop = self.home / "Desktop"
        self.folder = self.home / "new app 'v1' $(echo never)"
        (self.folder / "app").mkdir(parents=True)
        (self.folder / "start").write_text(
            "#!/bin/sh\ntest \"$#\" -eq 0 && printf 'local-launch'\n"
        )
        (self.folder / "start").chmod(0o700)
        (self.folder / "app/thoxmini-capture").touch(mode=0o700)
        (self.folder / "app/desk_guide.py").touch()
        (self.folder / "app/brand").mkdir()
        shutil.copyfile(
            installer.PACKAGE / "app/brand/mark.png", self.folder / "app/brand/mark.png"
        )
        self.system_menu = self.base / "system-menu.xml"
        self.system_menu.write_bytes(MENU)
        self.paths = installer.user_paths(self.home, self.desktop, True, True)
        self.paths["rc"].write_bytes(RC)
        self.original = installer.fingerprint(self.paths["rc"])
        self.pins = patch.multiple(
            installer,
            SYSTEM_MENU=self.system_menu,
            RC_SHA=hashlib.sha256(RC).hexdigest(),
            MENU_SHA=hashlib.sha256(MENU).hexdigest(),
        )
        self.pins.start()
        self.addCleanup(self.pins.stop)

    def install(self, menu=True):
        installer.install(self.folder, self.home, self.desktop, menu)

    def test_menu_desktop_and_restore(self):
        self.install()
        p = self.paths
        self.assertEqual(ET.parse(p["rc"]).find(".//file").text, str(p["menu"]))
        action = ET.parse(p["menu"]).find(".//item[@label='Ask THOXY']/action/command")
        self.assertEqual(action.text, f'"{p["launcher"]}"')
        self.assertEqual(p["app"].read_text(), p["desktop"].read_text())
        self.assertIn(f'Exec="{p["launcher"]}"', p["app"].read_text())
        self.assertIn(
            f"Icon={self.folder}/app/brand/mark.png", p["desktop"].read_text()
        )
        self.assertTrue(os.access(p["desktop"], os.X_OK))
        self.assertEqual(subprocess.check_output([str(p["launcher"])]), b"local-launch")
        if shutil.which("desktop-file-validate"):
            subprocess.run(
                ["desktop-file-validate", str(p["app"]), str(p["desktop"])], check=True
            )
        with self.assertRaises(installer.Conflict):
            self.install()
        self.assertTrue(installer.remove(self.home, self.desktop))
        self.assertEqual(installer.fingerprint(p["rc"]), self.original)
        self.assertEqual(self.system_menu.read_bytes(), MENU)
        self.assertFalse(any(path.exists() for key, path in p.items() if key != "rc"))

    def test_custom_desktop_policy_and_no_autostart(self):
        self.paths["rc"].write_text("custom")
        with self.assertRaises(installer.Conflict):
            self.install()
        with self.assertRaises(installer.Conflict):
            installer.install(self.folder, self.home, self.home / ".config/autostart")
        self.install(menu=False)
        self.assertFalse(installer.remove(self.home, self.desktop))
        self.assertEqual(self.paths["rc"].read_text(), "custom")

    def test_no_overwrite_or_traversal(self):
        self.paths["desktop"].symlink_to(self.system_menu)
        with self.assertRaises(installer.Conflict):
            self.install()
        self.assertFalse(self.paths["launcher"].exists())
        self.paths["desktop"].unlink()
        self.desktop.rmdir()
        self.desktop.symlink_to(self.base)
        with self.assertRaises(installer.Conflict):
            self.install()
        self.assertFalse((self.base / installer.NAME).exists())

    def test_changed_or_replaced_files_prevent_partial_removal(self):
        self.install()
        p = self.paths
        p["app"].write_text("operator settings")
        with self.assertRaises(installer.Conflict):
            installer.remove(self.home, self.desktop)
        self.assertTrue(all(path.exists() for path in p.values()))
        self.assertEqual(p["app"].read_text(), "operator settings")
        other = self.base / "other"
        other.write_bytes(p["desktop"].read_bytes())
        other.chmod(0o600)
        os.replace(other, p["app"])
        with self.assertRaises(installer.Conflict):
            installer.remove(self.home, self.desktop)

    def test_wrong_mark_is_rejected(self):
        (self.folder / "app/brand/mark.png").write_bytes(b"unknown mark")
        with self.assertRaises(installer.Conflict):
            self.install()
        self.assertFalse(self.paths["launcher"].exists())

    def test_rollback_if_receipt_fails(self):
        p = self.paths
        original_open = Path.open

        def fail(path, *args, **kwargs):
            if path == p["receipt"]:
                raise OSError("simulated storage fault")
            return original_open(path, *args, **kwargs)

        with patch.object(Path, "open", fail), self.assertRaises(OSError):
            self.install()
        self.assertEqual(installer.fingerprint(p["rc"]), self.original)
        self.assertFalse(any(path.exists() for key, path in p.items() if key != "rc"))

    def test_missing_package_fails_visibly(self):
        self.install()
        self.folder.rename(self.base / "moved")
        result = subprocess.run(
            [str(self.paths["launcher"])],
            env={"DISPLAY": ""},
            check=False,
            capture_output=True,
            timeout=4,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"Restore the extracted Ask THOXY folder", result.stderr)
        installer.remove(self.home, self.desktop)


if __name__ == "__main__":
    unittest.main()
