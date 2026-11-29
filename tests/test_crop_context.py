"""Offline provider-message boundary: a crop is one image with a user annotation."""
import unittest

from mentor import InputError, messages_for


class CroppedTurnTests(unittest.TestCase):
    def test_only_the_supplied_image_is_in_the_turn(self):
        image = "data:image/png;base64,iVBORw0KGgo="
        base = {"image": image, "question": "读数是多少？"}
        original = messages_for(base, "mentor")
        self.assertEqual(original[0]["content"], "mentor")
        self.assertEqual(original[-1]["content"][0]["text"], base["question"])
        label = "布局A / 结果区"
        result = messages_for(dict(base, frame_context=label), "mentor")
        self.assertNotIn(label, result[0]["content"])
        self.assertIn(label, result[-1]["content"][0]["text"])
        self.assertIn(base["question"], result[-1]["content"][0]["text"])
        self.assertEqual(result[-1]["content"][1:], [{"type": "image_url", "image_url": {"url": image}}])
        with self.assertRaises(InputError):
            messages_for(dict(base, frame_context="x" * 401), "mentor")
