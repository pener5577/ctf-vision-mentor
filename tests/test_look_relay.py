"""Offline handoff boundary: exactly one frame on disk, only its path in the message."""
import json
import os
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch
import uuid
import zlib

from tools.visual_requests import ControllerRelay, STATES, process


def png(width, height):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">2I5B", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(height * (1 + 3 * width)))) + chunk(b"IEND", b""))


class LookRelayTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.relay = ControllerRelay(tmp.name, str(uuid.uuid4()), codex="mock-codex")
        env = patch.dict(os.environ, {"CODEX_THREAD_ID": self.relay.thread})
        env.start()
        self.addCleanup(env.stop)
        queue = patch("tools.visual_requests.subprocess.run", return_value=subprocess.CompletedProcess([], 0, "", ""))
        self.mock_queue = queue.start()
        self.addCleanup(queue.stop)
        self.target = {"hwnd": 1, "pid": 2, "title": "Synthetic"}
        self.geometry = {"source": [9, 6], "rect": [2, 1, 4, 3]}
        self.region = Mock()
        self.region.describe.return_value = self.geometry
        self.region.check_target.return_value = None

    def message(self):
        cmd = self.mock_queue.call_args.args[0]
        return cmd[cmd.index("--message") + 1]

    def test_only_cropped_png_is_handed_off_and_pending_claim_knows_it_is_partial(self):
        frame = png(4, 3)
        self.assertEqual(self.relay.submit("look", frame, self.target, look_region=self.region), STATES["queued"])
        self.region.check_target.assert_called_once_with(self.target)
        request, = self.relay.base.glob("*/request.json")
        image = request.with_name("window.png")
        self.assertEqual(list(self.relay.base.rglob("*.png")), [image])
        self.assertEqual(image.read_bytes(), frame)
        self.assertEqual(json.loads(request.read_text(encoding="utf-8"))["look_region"], self.geometry)
        msg = self.message()
        self.assertIn("局部截图", msg)
        self.assertIn("不要自行再截整窗", msg)
        self.assertIn("4×3", msg)
        self.assertEqual(msg.count(str(image)), 1)
        self.assertNotIn("data:image/", msg)
        ok, detail = process("claim", request)
        self.assertTrue(ok)
        self.assertIn("局部", detail)
        self.assertFalse(process("guard", request)[0])  # A cropped look never grants an action.
        self.assertEqual(process("finish", request), (True, "look"))

    def test_reject_entire_window_wrong_ihdr_wrong_target_or_act_before_writing(self):
        frame = png(4, 3)
        for mode, invalid in [("look", png(9, 6)), ("look", frame[:24]),
                              ("look", frame.replace(b"IHDR", b"junk", 1)), ("act", frame)]:
            with self.subTest(mode=mode, size=len(invalid)), self.assertRaises(ValueError):
                self.relay.submit(mode, invalid, self.target, look_region=self.region)
        self.region.check_target.side_effect = ValueError("wrong target")
        with self.assertRaises(ValueError):
            self.relay.submit("look", frame, self.target, look_region=self.region)
        self.assertEqual(list(self.relay.base.iterdir()), [])
        self.mock_queue.assert_not_called()

    def test_full_frame_legacy_modes_remain_unchanged(self):
        for mode in ("look", "act"):
            with self.subTest(mode=mode):
                self.relay.submit(mode, png(9, 6), self.target)
                msg = self.message()
                self.assertIn("本轮真实窗口截图", msg)
                self.assertNotIn("局部", msg)
                ident = json.loads((self.relay.base / "current.json").read_text(encoding="utf-8"))["id"]
                request = self.relay.base / ident / "request.json"
                self.assertNotIn("look_region", json.loads(request.read_text(encoding="utf-8")))
                self.assertEqual(process("claim", request), (True, mode))
                if mode == "act":
                    self.assertIn("执行前用 guard", msg)
                    with patch("tools.visual_requests.target_is_foreground", return_value=True):
                        self.assertEqual(process("guard", request), (True, mode))
                        self.assertFalse(process("guard", request)[0])
                self.assertEqual(process("finish", request), (True, mode))
