"""Smoke-test the shipped practice library over loopback, without a model key."""

import json
import threading
import unittest
from http.client import HTTPConnection
from urllib.parse import quote

from mentor import HOST, WEB, MentorHandler, ThreadingHTTPServer, load_practices


class OfflineLibraryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        records, assets = load_practices(WEB / "practice")
        cls.server = ThreadingHTTPServer((HOST, 0), MentorHandler)
        cls.server.practices, cls.server.practice_assets = records, assets
        cls.server.model_config = ("", "", "")
        worker = threading.Thread(target=cls.server.serve_forever, daemon=True)
        worker.start()
        cls.addClassCleanup(cls.server.server_close)
        cls.addClassCleanup(worker.join)
        cls.addClassCleanup(cls.server.shutdown)

    def get(self, path):
        connection = HTTPConnection(HOST, self.server.server_port, timeout=5)
        try:
            connection.request("GET", path)
            response = connection.getresponse()
            self.assertEqual(response.status, 200, path)
            return response.read()
        finally:
            connection.close()

    def test_offline_landing_page_and_material_download(self):
        self.assertIn('id="practice-library"', self.get("/").decode())
        self.assertFalse(json.loads(self.get("/api/status"))["configured"])
        records = json.loads(self.get("/practice/verified.json"))
        self.assertTrue(records, "The distributed catalog must not be empty")
        sample = records[0]
        for field in ("fixture", "evidence"):
            relative = sample[field]
            self.assertEqual(self.get("/practice/" + quote(relative)),
                             (WEB / "practice" / relative).read_bytes())
