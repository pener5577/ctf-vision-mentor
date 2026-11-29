"""Exercise the floating control's actual encoder, without grabbing a desktop or using Codex."""
import importlib.machinery
import importlib.util
from io import BytesIO
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from tools.look_region import LookRegion

try:
    from PIL import Image
    import tkinter  # noqa: F401 -- optional dependencies for the floating control
except ImportError:
    Image = None


@unittest.skipUnless(Image, "requires the floating control's optional Pillow and Tk")
class PrepareFrameTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = Path(__file__).resolve().parents[1] / "tools"
        loader = importlib.machinery.SourceFileLoader("mentor_control_under_test", str(folder / "visual_control.pyw"))
        cls.control = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
        with patch.object(sys, "path", [str(folder), *sys.path]):
            loader.exec_module(cls.control)

    def test_only_new_pane_pixels_reach_the_png_encoder(self):
        target = {"hwnd": 19, "pid": 27, "title": "Synthetic"}
        region = LookRegion.bind(target, (1920, 1080), (400, 300, 640, 360))
        for color in ("blue", "green"):
            frame = Image.new("RGB", region.size, "red")
            frame.paste(color, (400, 300, 1040, 660))
            frame.info["icc_profile"] = b"private metadata from whole window"
            with patch.object(self.control, "capture_window", return_value=(frame, target)) as grab:
                png, captured_target = self.control.prepare_frame("look", region)
            grab.assert_called_once_with(region)
            self.assertEqual(captured_target, target)
            with Image.open(BytesIO(png)) as sent, Image.new("RGB", (640, 360), color) as expected:
                self.assertEqual(sent.size, expected.size)
                self.assertEqual(sent.tobytes(), expected.tobytes())
                self.assertNotIn("icc_profile", sent.info)

    def test_rejects_cropped_operation_and_wrong_frame_before_encoding(self):
        target = {"hwnd": 19, "pid": 27}
        region = LookRegion.bind(target, (12, 9), (3, 2, 4, 3))
        with patch.object(self.control, "capture_window") as grab:
            with self.assertRaises(ValueError):
                self.control.prepare_frame("act", region)
            grab.assert_not_called()
        for new_target, size in [(dict(target, hwnd=99), (12, 9)), (target, (12, 8))]:
            with patch.object(self.control, "capture_window", return_value=(Image.new("RGB", size), new_target)), \
                    patch.object(self.control, "png_bytes") as encode:
                with self.assertRaises(ValueError):
                    self.control.prepare_frame("look", region)
                encode.assert_not_called()

    def test_calibrate_then_look_never_queues_the_calibration_or_a_mismatched_frame(self):
        """Drive our own Tk buttons against fake capture/relay, never any other window."""
        import tkinter as tk
        from tkinter import ttk
        from tools import look_region_ui
        try:
            root = tk.Tk()
        except tk.TclError:
            self.skipTest("Tk display unavailable")
        root.withdraw()
        target = {"hwnd": 19, "pid": 27, "title": "Synthetic"}
        queued = []
        errors = []
        size = [1920, 1080]

        def fake_grab(*_):
            image = Image.new("RGB", tuple(size), "red")
            image.paste("green", (400, 300, 1040, 660))
            return image, target

        class FakeRelay:
            def status(self):
                return False, "空闲"
            def cancel(self):
                return "已取消"
            def submit(self, mode, png, actual, *, look_region=None):
                queued.append((mode, png, actual, look_region.describe()))
                return "已记录"

        later = root.after
        def short_after(ms, fn, *args):
            return later(5 if ms == 2000 else min(ms, 40), fn, *args)
        def control(text):
            return next(w for frame in root.winfo_children() for w in frame.winfo_children()
                        if isinstance(w, (ttk.Button, ttk.Checkbutton)) and w.cget("text") == text)
        def exercise():
            control("框选 / 重选…").invoke()
            yield
            self.assertFalse(queued)
            self.assertTrue(control("你来操作").instate(["disabled"]))
            control("你看一看").invoke()
            yield
            self.assertEqual(len(queued), 1)
            mode, png, actual, geometry = queued[0]
            self.assertEqual((mode, actual, geometry), ("look", target, {"source": size.copy(), "rect": [400, 300, 640, 360]}))
            with Image.open(BytesIO(png)) as sent:
                self.assertEqual(sent.size, (640, 360))
                self.assertEqual(sent.getpixel((10, 10)), (0, 128, 0))
            size[1] = 1000
            control("你看一看").invoke()
            yield
            self.assertEqual(len(queued), 1)
            self.assertTrue(control("你看一看").instate(["disabled"]))
            self.assertTrue(control("你来操作").instate(["disabled"]))

        steps = exercise()
        def step():
            try:
                next(steps)
                later(220, step)
                return
            except StopIteration:
                pass
            except Exception as exc:
                errors.append(exc)
            # Follow the control's real close path, cancelling the scheduled status poll.
            root.tk.call(root.protocol("WM_DELETE_WINDOW"))
        later(80, step)
        with patch.dict(sys.modules, {"look_region_ui": look_region_ui}), \
                patch.object(look_region_ui, "select_look_region", return_value=(400, 300, 640, 360)), \
                patch.object(root, "after", short_after), patch.object(self.control.tk, "Tk", return_value=root), \
                patch.object(self.control, "capture_window", side_effect=fake_grab):
            self.control.show(FakeRelay())
        if errors:
            raise errors[0]
