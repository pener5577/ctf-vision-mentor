import io
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout

import user_paths as up


class UserPathTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.config = self.base / "user A" / "CTFVisionMentor" / "paths.json"
        self.practice = self.base / "练习 有空格"
        self.practice.mkdir()
        self.tool = self.base / "我的 viewer.exe"
        self.tool.write_bytes(b"just a file, never run")

    def prefs(self):
        return {"version": 1, "practice_dir": str(self.practice), "tools": {"我的查看器": str(self.tool)}}

    def test_accounts_are_isolated_and_reading_fresh_account_never_writes(self):
        cfg2 = self.base / "user B" / "CTFVisionMentor" / "paths.json"
        self.assertEqual(up.load_settings(config_file=self.config), up.default_settings())
        self.assertFalse(self.config.parent.exists())
        self.assertEqual(up.save_settings(self.prefs(), config_file=self.config), self.prefs())
        with patch("user_paths.check_path", side_effect=AssertionError("unrequested tool inspection")):
            self.assertEqual(up.load_settings(config_file=self.config), self.prefs())
        self.assertEqual(up.load_settings(config_file=cfg2), up.default_settings())
        self.assertFalse(cfg2.parent.exists())
        neighbor = self.config.parent / "keep"
        neighbor.write_text("keep")
        up.reset_settings(config_file=self.config)
        self.assertFalse(self.config.exists())
        self.assertTrue(neighbor.exists())
        self.assertTrue(self.tool.exists())
        self.assertTrue(self.practice.is_dir())

    def test_storage_location_not_based_on_install_executable_or_repo(self):
        with patch.object(up.sys, "platform", "win32"), patch.dict(os.environ, {"LOCALAPPDATA": str(self.base)}), \
             patch.object(sys, "frozen", True, create=True):
            self.assertEqual(up.settings_file(), self.base / "CTFVisionMentor/paths.json")
        with patch.object(up.sys, "platform", "linux"), patch.dict(os.environ, {"XDG_CONFIG_HOME": str(self.base)}):
            self.assertEqual(up.settings_file(), self.base / "ctf-vision-mentor/paths.json")
        with patch.object(up.Path, "home", return_value=self.base):
            with patch.object(up.sys, "platform", "darwin"):
                self.assertEqual(up.settings_file(), self.base / "Library/Application Support/CTFVisionMentor/paths.json")
            with patch.object(up.sys, "platform", "linux"), patch.dict(os.environ, {"XDG_CONFIG_HOME": "relative"}):
                self.assertEqual(up.settings_file(), self.base / ".config/ctf-vision-mentor/paths.json")

    def test_wrong_type_and_invalid_targets_reject_without_touching_prior_settings(self):
        up.save_settings(self.prefs(), config_file=self.config)
        original = self.config.read_bytes()
        for val in (str(self.practice), str(self.tool) + " --option", "", "relative", 7):
            data = self.prefs()
            data["tools"]["坏项目"] = val
            with self.subTest(val=val), self.assertRaises(up.PathSettingsError):
                up.save_settings(data, config_file=self.config)
        with self.assertRaises(up.PathSettingsError):
            up.check_path(str(self.tool), "directory")
        self.assertEqual(self.config.read_bytes(), original)
        self.tool.unlink()
        self.assertEqual(up.load_settings(config_file=self.config), self.prefs())
        data = self.prefs()
        data["practice_dir"] = ""
        self.assertEqual(up.save_settings(data, config_file=self.config), data)
        with self.assertRaises(up.PathSettingsError) as caught:
            up.check_path(str(self.tool))
        self.assertNotIn(str(self.base), str(caught.exception))

    def test_unc_urls_traversal_and_devices_rejected_before_inspection(self):
        values = [r"\\server\private\tool.exe", "//server/share", r"\\?\UNC\server\share",
                  "https://invalid.local/a", "file:///etc/hosts", str(self.base / ".." / "tool"),
                  "python --version", str(self.base / "foo") + "\nurl"]
        if os.name == "nt":
            values += ["C:local.exe", r"\\.\NUL", r"C:\AUX.txt", r"C:\foo.txt:bar"]
        with patch("user_paths._inspect", side_effect=AssertionError("must not probe unsafe path")):
            for value in values:
                with self.subTest(value=value), self.assertRaises(up.PathSettingsError):
                    up.check_path(value)

    @unittest.skipUnless(os.name == "nt", "Windows drive mapping")
    def test_mapped_drives_rejected_before_any_stat(self):
        import ctypes
        with patch.object(ctypes.windll.kernel32, "GetDriveTypeW", return_value=4), \
             patch.object(Path, "lstat", side_effect=AssertionError("remote metadata access")), \
             self.assertRaises(up.PathSettingsError):
            up.check_path(r"Z:\folder\app.exe")

    def test_failed_atomic_replace_keeps_original_and_cleans_staging(self):
        up.save_settings(self.prefs(), config_file=self.config)
        old = self.config.read_bytes()
        with patch("user_paths.os.replace", side_effect=OSError("private username")):
            with self.assertRaises(up.PathSettingsError) as caught:
                up.save_settings(up.default_settings(), config_file=self.config)
        self.assertNotIn("private username", str(caught.exception))
        self.assertEqual(self.config.read_bytes(), old)
        self.assertEqual(list(self.config.parent.iterdir()), [self.config])

    def test_corrupt_oversized_unknown_and_duplicate_configs_require_explicit_reset(self):
        self.config.parent.mkdir(parents=True)
        invalids = [b'{', b' '* (up.MAX_BYTES+1), b'\xff',
                    b'{"version":1,"version":1,"practice_dir":"","tools":{}}',
                    b'{"version":true,"practice_dir":"","tools":{}}',
                    b'{"version":1,"practice_dir":"","tools":{},"api_key":"never accepted"}',
                    b'{"version":2,"practice_dir":"","tools":{}}']
        for raw in invalids:
            self.config.write_bytes(raw)
            with self.assertRaises(up.PathSettingsError):
                up.load_settings(config_file=self.config)
            with self.assertRaises(up.PathSettingsError):
                up.save_settings(self.prefs(), config_file=self.config)
            self.assertEqual(self.config.read_bytes(), raw)
        up.reset_settings(config_file=self.config)
        self.assertEqual(up.load_settings(config_file=self.config), up.default_settings())

    def test_local_cli_actions_never_launch_tools(self):
        with patch.object(up, "settings_file", return_value=self.config), redirect_stdout(io.StringIO()):
            up.main(["--set-tool", "程序", str(self.tool)])
            up.main(["--set-practice", str(self.practice)])
            output = io.StringIO()
            with redirect_stdout(output):
                up.main(["--list"])
            saved = json.loads(output.getvalue())
            self.assertEqual(saved["tools"], {"程序": str(self.tool)})
            self.assertEqual(saved["practice_dir"], str(self.practice))
            up.main(["--remove-tool", "程序"])
            up.main(["--clear-practice"])
            self.assertEqual(up.load_settings(), up.default_settings())
            up.main(["--reset"])
            self.assertFalse(self.config.exists())


if __name__ == "__main__":
    unittest.main()
