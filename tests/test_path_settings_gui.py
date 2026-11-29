"""Real Tk controls + temporary per-account files; never open Explorer or any tool."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import path_settings_gui as ui
import user_paths


class PrivateLocations(unittest.TestCase):
    def test_open_saved_practice_never_falls_back_or_opens_tool(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(os, "startfile", create=True) as shell:
            config = Path(tmp) / "test-account" / "paths.json"
            with patch.object(user_paths, "settings_file", return_value=config):
                self.assertIn("先", ui.open_practice_folder())
                shell.assert_not_called()
                folder = Path(tmp) / "我的 练习"
                folder.mkdir()
                data = ui.prefs.default_settings()
                data["practice_dir"] = str(folder)
                ui.prefs.save_settings(data)
                self.assertIn("已打开", ui.open_practice_folder())
                shell.assert_called_once_with(str(folder), "open")
                shell.reset_mock()
                folder.rmdir()
                self.assertIn("未能", ui.open_practice_folder())
                shell.assert_not_called()


@unittest.skipUnless(os.name == "nt", "desktop launcher is distributed for Windows")
class PathDialogTests(unittest.TestCase):
    def setUp(self):
        try:
            import tkinter as tk
        except ImportError:
            self.skipTest("Python without Tk")
        try:
            self.root = tk.Tk()
        except tk.TclError:
            self.skipTest("No local Tk desktop")
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.temp = Path(tmp.name)
        self.config = self.temp / "config" / "paths.json"
        name_patch = patch.object(user_paths, "settings_file", return_value=self.config)
        name_patch.start()
        self.addCleanup(name_patch.stop)
        open_patch = patch.object(os, "startfile", create=True)
        self.open = open_patch.start()
        self.addCleanup(open_patch.stop)
        self.notify = Mock()

    def dialog(self):
        return ui.PathSettingsDialog(self.root, self.notify)

    def test_real_form_save_reopen_change_cancel_clear_and_locate_only_parent(self):
        samples = self.temp / "样本 with spaces"
        samples.mkdir()
        program = self.temp / "my viewer.exe"
        program.write_bytes(b"not an executable")
        dlg = self.dialog()
        with patch("tkinter.filedialog.askdirectory", return_value=str(samples)):
            dlg.choose_dir.invoke()
        dlg.alias.set("My viewer")
        with patch("tkinter.filedialog.askopenfilename", return_value=str(program)):
            dlg.choose_file.invoke()
        self.assertEqual(str(samples), dlg.folder.get())
        self.assertEqual(str(program), dlg.path.get())
        self.assertFalse(self.config.exists())
        self.open.assert_not_called()
        dlg.open_parent.invoke()
        self.open.assert_called_once_with(str(program.parent), "open")
        dlg.save_button.invoke()
        self.assertEqual({"My viewer":str(program)}, ui.prefs.load_settings()["tools"])

        dlg = self.dialog()
        dlg.alias.set("my VIEWER")
        self.assertEqual(str(program), dlg.path.get())
        dlg.remove_tool.invoke()
        dlg.clear_dir.invoke()
        dlg.cancel()
        self.assertEqual(str(samples), ui.prefs.load_settings()["practice_dir"])
        self.assertEqual({"My viewer":str(program)}, ui.prefs.load_settings()["tools"])
        dlg = self.dialog()
        dlg.remove_tool.invoke()
        dlg.clear_dir.invoke()
        dlg.save_button.invoke()
        self.assertEqual(ui.prefs.default_settings(), ui.prefs.load_settings())
        self.assertTrue(program.is_file() and samples.is_dir())

    def test_tool_location_checked_again_before_opening_directory(self):
        prog = self.temp / "viewer.exe"
        prog.touch()
        d = self.dialog()
        with patch("tkinter.filedialog.askopenfilename", return_value=str(prog)):
            d.choose_file.invoke()
        prog.unlink()
        d.open_parent.invoke()
        self.assertIn("找不到", d.status.get())
        self.open.assert_not_called()
        d.save_button.invoke()
        self.assertTrue(d.win.winfo_exists())
        self.assertFalse(self.config.exists())
        self.assertNotIn(str(self.temp), d.status.get())

    def test_cancelled_dialog_and_invalid_json_leave_original_bytes(self):
        self.config.parent.mkdir()
        self.config.write_bytes(b"bad file")
        d = self.dialog()
        self.assertTrue(d.save_button.instate(["disabled"]))
        with patch("tkinter.messagebox.askyesno", return_value=False):
            d.reset()
        d.cancel()
        self.assertEqual(b"bad file", self.config.read_bytes())
        d = self.dialog()
        with patch("tkinter.messagebox.askyesno", return_value=True):
            d.reset()
        self.assertFalse(self.config.exists())
        self.assertFalse(d.save_button.instate(["disabled"]))
        self.open.assert_not_called()

    def test_changed_configuration_is_not_overwritten_from_stale_dialog(self):
        d = self.dialog()
        changed = ui.prefs.default_settings()
        changed["practice_dir"] = str(self.temp)
        ui.prefs.save_settings(changed)
        d.save_button.invoke()
        self.assertIn("其他窗口", d.status.get())
        self.assertEqual(changed, ui.prefs.load_settings())


if __name__ == "__main__":
    unittest.main()
