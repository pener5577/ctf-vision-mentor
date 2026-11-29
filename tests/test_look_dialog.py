"""Use a synthetic image and Tk widget callbacks (no desktop capture/input)."""
import unittest

try:
    import tkinter as tk
    from tkinter import ttk
    from PIL import Image, ImageTk
    from tools.look_region_ui import select_look_region
except ImportError:
    tk = None


@unittest.skipIf(tk is None, "requires Tk and Pillow")
class LookDialogTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError:
            self.skipTest("Tk display unavailable")
        self.root.withdraw()
        self.addCleanup(self.root.destroy)

    def choose(self, action):
        errors = []

        def visit(node):
            for child in node.winfo_children():
                yield child
                yield from visit(child)

        def interact():
            dialog = next(w for w in self.root.winfo_children() if isinstance(w, tk.Toplevel))
            try:
                widgets = list(visit(dialog))
                fields = [w for w in widgets if isinstance(w, ttk.Entry)]
                buttons = {w.cget("text"): w for w in widgets if isinstance(w, ttk.Button)}
                action(dialog, fields, buttons)
            except Exception as exc:
                errors.append(exc)
                dialog.destroy()

        self.root.after(150, interact)
        # Avoid blocking the test runner on a broken modal or missing confirm handler.
        timeout = self.root.after(3000, lambda: [d.destroy() for d in self.root.winfo_children()])
        try:
            with Image.new("RGB", (1920, 1080), "blue") as image:
                result = select_look_region(self.root, image)
        finally:
            self.root.after_cancel(timeout)
        if errors:
            raise errors[0]
        return result

    def test_confirmation_uses_source_pixels_and_cancel_has_no_region(self):
        def select(dialog, fields, buttons):
            self.assertEqual(len(fields), 4)
            self.assertTrue(buttons["确认选区"].instate(["disabled"]))
            for field, value in zip(fields, (400, 300, 640, 360)):
                field.insert(0, str(value))
            dialog.update_idletasks()
            self.assertFalse(buttons["确认选区"].instate(["disabled"]))
            buttons["确认选区"].invoke()

        self.assertEqual(self.choose(select), (400, 300, 640, 360))
        self.assertIsNone(self.choose(lambda dialog, fields, buttons: buttons["取消"].invoke()))
