import json
import os
import socket
import subprocess
import sys
import unittest
from http.client import HTTPConnection
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import mentor
import windows_launcher as launcher


class DesktopTests(unittest.TestCase):
    def test_examples_source_folder_and_png_hint_do_not_depend_on_cwd(self):
        with patch.object(sys, "frozen", False, create=True), patch.object(os, "startfile", create=True) as op:
            result = launcher.open_examples()
            op.assert_called_once_with(str(Path(launcher.__file__).resolve().parent / "examples/guided-plans"), "open")
            self.assertIn("web/practice/files/mentor.png", result)

    def test_frozen_examples_use_only_intact_sibling_directory(self):
        with TemporaryDirectory() as tmp, patch.object(sys, "frozen", True, create=True):
            base = Path(tmp).resolve()
            exe = base / "CTFVisionMentor.exe"
            exe.touch()
            folder = base / "examples"
            folder.mkdir()
            with patch.object(sys, "executable", str(exe)), patch.object(os, "startfile", create=True) as op:
                for name in ("challenge.txt", "reference.md"):
                    (folder / name).touch()
                self.assertIn("未能打开", launcher.open_examples())
                op.assert_not_called()
                (folder / "mentor.png").touch()
                self.assertIn("同目录", launcher.open_examples())
                op.assert_called_once_with(str(folder), "open")
                op.side_effect = OSError("private machine detail")
                self.assertNotIn("private", launcher.open_examples())

    @unittest.skipUnless(os.name == "nt", "exercise native Tk on a Windows desktop")
    def test_folder_button_requires_an_explicit_click(self):
        import tkinter as tk
        from tkinter import ttk
        from types import SimpleNamespace
        try:
            root = tk.Tk()
        except (ImportError, tk.TclError) as exc:
            self.skipTest(f"No local Tk desktop: {exc}")
        try:
            root.withdraw()
            def descendants(widget):
                for child in widget.winfo_children():
                    yield child
                    yield from descendants(child)
            with patch.object(os, "startfile", create=True) as op:
                launcher.launcher_view(root, SimpleNamespace(server_port=8765), 8765)
                op.assert_not_called()
                button, = [w for w in descendants(root) if isinstance(w, ttk.Button) and
                           w.cget("text") == "打开示例文件夹"]
                button.invoke()
                op.assert_called_once_with(str(launcher.example_folder()), "open")
        finally:
            root.destroy()

    def test_optional_pi_hint_matches_distribution_and_does_not_affect_compatible(self):
        profile = {"secret": {"api_key_env": "TEST_KEY"}, "transport": "pi", "model": "test",
                   "base_url": "https://example.invalid"}
        with patch.dict(os.environ, {"TEST_KEY": "fixture-only"}), patch("mentor.pi_ready", return_value=False):
            for frozen, prefix in ((True, r".\_internal\pi-bridge"), (False, "pi-bridge")):
                with patch.object(sys, "frozen", frozen, create=True):
                    self.assertIn(f"npm ci --prefix {prefix} --ignore-scripts", mentor.profile_issue(profile))
                    self.assertEqual("", mentor.profile_issue({**profile, "transport": "compatible"}))

    def test_pi_bridge_uses_pipes_without_a_windows_console(self):
        config = {"provider": "openai", "model": "fixture", "api_key": "fixture-only"}
        with patch("mentor.subprocess.Popen") as start:
            start.return_value.communicate.return_value = (b'{"reply":"ok"}', b"")
            self.assertEqual("ok", mentor.coach_pi([], config))
            opts = start.call_args.kwargs
            self.assertEqual(opts["creationflags"], subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
            self.assertFalse(opts["shell"])
            self.assertEqual(opts["stdin"], subprocess.PIPE)
            self.assertNotIn("fixture-only", start.call_args.args[0])

    def test_full_self_check_and_shutdown_without_model_browser_or_persistent_state(self):
        with patch.dict(os.environ, {}, clear=True), patch("mentor.coach", side_effect=AssertionError):
            with launcher.running_service(0) as server:
                self.assertEqual(mentor.HOST, server.socket.getsockname()[0])
                port = server.server_port
                launcher.check_workbench(port)
                connection = HTTPConnection(mentor.HOST, port, timeout=3)
                try:
                    connection.request("GET", "/api/status")
                    status = json.loads(connection.getresponse().read())
                    self.assertFalse(status["configured"])
                finally:
                    connection.close()
            with self.assertRaises(OSError):
                socket.create_connection((mentor.HOST, port), timeout=0.5)

    def test_conflict_never_contacts_or_reuses_the_other_listener(self):
        with patch.dict(os.environ, {}, clear=True), socket.socket() as other:
            if os.name == "nt":
                other.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            other.bind((mentor.HOST, 0))
            other.listen(1)
            occupied = other.getsockname()[1]
            with launcher.running_service(occupied) as server:
                self.assertNotEqual(server.server_port, occupied)
                launcher.check_workbench(server.server_port)
                other.setblocking(False)
                with self.assertRaises(BlockingIOError):
                    other.accept()

    def test_desktop_requires_assets_and_valid_config_before_binding(self):
        with TemporaryDirectory() as tmp, patch("mentor.WEB", Path(tmp)), patch.dict(os.environ, {}, clear=True):
            with patch("windows_launcher.DesktopServer") as bind:
                with self.assertRaisesRegex(ValueError, "不完整"), launcher.running_service():
                    self.fail("unexpected server start")
                bind.assert_not_called()
        with patch.dict(os.environ, {"MENTOR_DEFAULT_PROFILE": "invalid"}, clear=True):
            with patch("windows_launcher.DesktopServer") as bind:
                with self.assertRaisesRegex(ValueError, "MENTOR_DEFAULT_PROFILE"), launcher.running_service():
                    self.fail("unexpected server start")
                bind.assert_not_called()


if __name__ == "__main__":
    unittest.main()
