"""Exercise the observe-only floating window crop with synthetic pixels, never a desktop."""
import unittest

from tools.look_region import LookRegion

try:
    from PIL import Image
except ImportError:
    Image = None


class LookRegionTests(unittest.TestCase):
    def setUp(self):
        self.target = {"hwnd": 17, "pid": 23, "title": "样本 A"}
        self.size = (12, 9)
        self.rect = (3, 2, 4, 3)

    def test_rejects_invalid_geometry_without_pillow(self):
        for rect in ((-1, 2, 4, 3), (3, -1, 4, 3), (3, 2, 0, 3),
                     (3, 2, 4, -1), (9, 2, 4, 3), (3, 7, 4, 3),
                     (3.25, 2, 4, 3)):
            with self.subTest(rect=rect), self.assertRaises(ValueError):
                LookRegion.bind(self.target, self.size, rect)

    @unittest.skipUnless(Image is not None, "requires optional Pillow")
    def test_reads_exact_region_from_each_new_frame_amid_title_changes(self):
        region = LookRegion.bind(self.target, self.size, self.rect)
        expected_frames = []
        for revision in (10, 80):
            with Image.new("RGB", self.size) as frame:
                for y in range(frame.height):
                    for x in range(frame.width):
                        frame.putpixel((x, y), (x * 10, y * 20, revision))
                target = dict(self.target, title="样本 " + str(revision))
                with region.crop(frame, target) as part:
                    self.assertEqual(part.size, (4, 3))
                    self.assertEqual([part.getpixel((x, y)) for y in range(3) for x in range(4)],
                                     [((x + 3) * 10, (y + 2) * 20, revision)
                                      for y in range(3) for x in range(4)])
                    expected_frames.append(part.tobytes())
                self.assertEqual(frame.size, self.size)
        self.assertNotEqual(*expected_frames)

    @unittest.skipUnless(Image is not None, "requires optional Pillow")
    def test_window_process_and_size_changes_fail_closed(self):
        region = LookRegion.bind(self.target, self.size, self.rect)
        for size, changes in ((self.size, {"hwnd": 18}), (self.size, {"pid": 24}),
                              ((13, 9), {}), ((12, 8), {}), ((1, 1), {})):
            with self.subTest(size=size, changes=changes), Image.new("RGB", size) as frame:
                with self.assertRaises(ValueError):
                    region.crop(frame, dict(self.target, **changes))
