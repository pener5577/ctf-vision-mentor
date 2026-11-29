"""Shared Tk appearance, including keyboard visibility and system-contrast fallback."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import mentor_tk_theme as theme


class StandaloneAppearance(unittest.TestCase):
    @unittest.skipUnless(sys.platform == "win32", "Windows floating-control entry point")
    def test_standalone_help_from_unrelated_directory(self):
        entry = Path(__file__).resolve().parents[1] / "tools" / "visual_control.pyw"
        with tempfile.TemporaryDirectory() as tmp:
            env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME")}
            completed = subprocess.run([sys.executable, str(entry), "--help"], cwd=tmp, env=env,
                                       capture_output=True, timeout=15)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn(b"--session-dir", completed.stdout)


class NativeThemeTests(unittest.TestCase):
    def setUp(self):
        try:
            import tkinter as tk
            from tkinter import ttk
        except ImportError:
            self.skipTest("Tk not available")
        try:
            self.root = tk.Tk()
        except tk.TclError:
            self.skipTest("No local desktop")
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.style = ttk.Style(self.root)

    def test_semantic_widget_states_and_popup_colors(self):
        from tkinter import ttk
        with patch.object(theme, "system_contrast", return_value=False):
            self.assertTrue(theme.apply_theme(self.root))
            self.assertTrue(theme.apply_theme(self.root))
        self.assertEqual(self.root.cget("background"), theme.CANVAS)
        style = self.style.lookup
        self.assertEqual(style("TFrame", "background"), theme.PANEL)
        self.assertEqual(style("Hint.TLabel", "foreground"), theme.MUTED)
        self.assertEqual(style("Primary.TButton", "background"), theme.ACCENT)
        self.assertEqual(style("Primary.TButton", "foreground"), theme.INK)
        for name in ("Primary.TButton", "TButton", "TEntry", "TCombobox"):
            self.assertEqual(style(name, "bordercolor", ("focus",)), theme.FOCUS)
            self.assertEqual(style(name, "foreground", ("disabled",)), theme.DISABLED)
        self.assertEqual(style("TEntry", "fieldbackground", ("readonly",)), theme.FIELD)
        combo = ttk.Combobox(self.root, values=("一", "二"))
        theme.style_combo_popup(combo)
        pop = combo.tk.call("ttk::combobox::PopdownWindow", str(combo))
        box = f"{pop}.f.l"
        if combo.tk.call("winfo", "exists", box):
            self.assertEqual(str(combo.tk.call(box, "cget", "-selectforeground")), theme.INK)
            self.assertEqual(str(combo.tk.call(box, "cget", "-selectbackground")), theme.ACCENT)

    def test_optional_icon_survives_missing_or_damaged_asset_and_is_shared(self):
        import tkinter as tk
        with tempfile.TemporaryDirectory() as tmp:
            mark = Path(tmp) / "带空格的 图标.png"
            with patch.object(theme, "APP_ICON", mark), patch.object(theme, "system_contrast", return_value=True):
                self.assertFalse(theme.apply_theme(self.root))
                mark.write_bytes(b"not a png")
                self.assertFalse(theme.apply_theme(self.root))
                self.assertFalse(hasattr(self.root, "_mentor_app_icon"))
                tk.PhotoImage(master=self.root, width=16, height=16).write(str(mark), format="png")
                self.assertFalse(theme.apply_theme(self.root))
                icon = self.root._mentor_app_icon
                self.assertEqual((icon.width(), icon.height()), (16, 16))
                child = tk.Toplevel(self.root)
                child.withdraw()
                self.assertFalse(theme.apply_theme(child))
                self.assertIs(self.root._mentor_app_icon, icon)

    def test_forced_contrast_preserves_native_theme_and_widgets(self):
        from tkinter import ttk
        original = self.style.theme_use(), self.root.cget("background")
        with patch.object(theme, "system_contrast", return_value=True):
            self.assertFalse(theme.apply_theme(self.root))
        self.assertEqual((self.style.theme_use(), self.root.cget("background")), original)
        with patch.object(theme, "system_contrast", return_value=False):
            theme.apply_theme(self.root)
        with patch.object(theme, "system_contrast", return_value=True):
            self.assertFalse(theme.apply_theme(self.root))
        self.assertEqual((self.style.theme_use(), self.root.cget("background")), original)
        # Named roles retain the underlying native control layout even when unstyled.
        button = ttk.Button(self.root, style="Primary.TButton", text="保存")
        button.pack()
        self.root.update_idletasks()
        self.assertGreater(button.winfo_reqwidth(), 1)


if __name__ == "__main__":
    unittest.main()
