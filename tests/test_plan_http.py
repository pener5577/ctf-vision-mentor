"""Exercise both local entry points over HTTP without a model or filesystem import."""

import json
import threading
import unittest
from http.client import HTTPConnection
from unittest.mock import patch

from mentor import HOST, MAX_PLAN_BODY, ROOT, MentorHandler, ThreadingHTTPServer


class PlanRoutes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer((HOST, 0), MentorHandler)
        # Deliberately no profiles, model, instructions or sample library attached.
        thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        thread.start()
        cls.addClassCleanup(cls.server.server_close)
        cls.addClassCleanup(thread.join)
        cls.addClassCleanup(cls.server.shutdown)

    def post(self, data, **headers):
        conn = HTTPConnection(HOST, self.server.server_port, timeout=3)
        try:
            conn.request("POST", "/api/plan", body=json.dumps(data).encode(),
                         headers={"Content-Type": "application/json", **headers})
            resp = conn.getresponse()
            return resp.status, json.loads(resp.read())
        finally:
            conn.close()

    def test_shipped_examples_share_a_schema_and_keep_reference_and_observation_separate(self):
        examples = ROOT / "examples" / "guided-plans"
        image = (ROOT / "web" / "practice" / "files" / "mentor.png").read_bytes()
        self.assertEqual((32, 16), (int.from_bytes(image[16:20], "big"),
                                    int.from_bytes(image[20:24], "big")))
        for mode, filename, kind in [("challenge", "challenge.txt", "challenge"),
                                     ("wp_reproduction", "reference.md", "wp")]:
            source = (examples / filename).read_text(encoding="utf-8")
            with self.subTest(mode=mode), patch("mentor.coach", side_effect=AssertionError("model called")):
                status, plan = self.post({"mode": mode, "text": source})
                self.assertEqual(status, 200, plan)
                self.assertEqual((plan["version"], plan["mode"]), (1, mode))
                first = plan["steps"][0]
                self.assertEqual(first["source"]["kind"], kind)
                self.assertGreaterEqual(first["source"]["line"], 1)
                self.assertEqual(first["demo"], "png_dimensions")
                self.assertTrue(first["actions"])
                if kind == "wp":
                    self.assertEqual([s["demo"] for s in plan["steps"]],
                                     ["png_dimensions", "base64_text"])
                    self.assertIn("32 × 16", " ".join(first["expected"]))
                self.assertNotIn("observations", first)

    def test_no_paths_or_destination_overrides_and_no_cross_origin_plan_import(self):
        valid = {"mode": "challenge", "text": "读取 PNG 宽度"}
        for extra in [{"path": "README.md"}, {"url": "https://example.invalid"}, {"profile": "other"}]:
            self.assertEqual(400, self.post({**valid, **extra})[0])
        self.assertEqual(403, self.post(valid, Origin="https://example.invalid")[0])
        self.assertEqual(415, self.post(valid, **{"Content-Type": "text/plain"})[0])

    def test_wire_and_decoded_text_limits(self):
        self.assertEqual(413, self.post({}, **{"Content-Length": str(MAX_PLAN_BODY + 1)})[0])
        # Below the JSON wire budget, above the decoded UTF-8 limit.
        self.assertEqual(400, self.post({"mode": "challenge", "text": "字" * 66667})[0])
