"""Profile configuration tests: no model request or external network is made."""

import json
import os
import unittest
from http.client import HTTPConnection
from mentor import (HOST, MentorHandler, ThreadingHTTPServer, endpoint_url,
                    parse_profiles, profile_config, profile_metadata, select_profile)


class ProfileConfigTests(unittest.TestCase):
    def test_legacy_environment_remains_one_compatible_profile(self):
        profiles = parse_profiles(environ={"MENTOR_BASE_URL": "https://api.example.test/v1",
                                           "MENTOR_MODEL": "vision-mini"})
        self.assertEqual(list(profiles), ["default"])
        self.assertEqual(profiles["default"]["transport"], "compatible")
        self.assertEqual(profiles["default"]["secret"], {"api_key_env": "MENTOR_API_KEY"})
        self.assertEqual(endpoint_url(profiles["default"]["base_url"]),
                         "https://api.example.test/v1/chat/completions")

    def test_pi_profiles_derive_fixed_destination_and_never_accept_a_literal_key(self):
        raw = [{"id": "anthropic", "label": "Claude", "provider": "anthropic",
                "model": "claude-sonnet-4-5", "transport": "pi",
                "secret": {"api_key_env": "ANTHROPIC_API_KEY"}}]
        profiles = parse_profiles(raw, environ={"ANTHROPIC_API_KEY": "secret-not-returned"})
        self.assertEqual(profiles["anthropic"]["base_url"], "https://api.anthropic.com")
        self.assertNotIn("api_key", profiles["anthropic"])
        public = profile_metadata(profiles)[0]
        self.assertEqual(public["destination"], "api.anthropic.com:443")
        self.assertNotIn("secret-not-returned", json.dumps(public))

    def test_invalid_compatible_url_and_unknown_profile_fail_closed(self):
        with self.assertRaises(ValueError):
            parse_profiles([{"id": "bad", "label": "Bad", "provider": "x",
                             "model": "m", "transport": "compatible",
                             "base_url": "http://example.test/v1",
                             "secret": {"api_key_env": "KEY"}}], environ={})
        profiles = parse_profiles([{"id": "one", "label": "One", "provider": "x",
                                    "model": "m", "transport": "compatible",
                                    "base_url": "https://example.test/v1",
                                    "secret": {"api_key_env": "KEY"}}], environ={})
        with self.assertRaises(Exception):
            select_profile(profiles, "not-allow-listed")


class StatusEndpointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old = os.environ.get("KEY_FOR_TEST")
        os.environ["KEY_FOR_TEST"] = "secret-not-returned"
        profiles = parse_profiles([{"id": "one", "label": "One", "provider": "x",
                                    "model": "vision", "transport": "compatible",
                                    "base_url": "https://example.test/v1",
                                    "secret": {"api_key_env": "KEY_FOR_TEST"}}])
        cls.server = ThreadingHTTPServer((HOST, 0), MentorHandler)
        cls.server.profiles = profiles
        cls.server.default_profile = "one"
        cls.server.model_config = ("", "", "")
        cls.server.practices = []
        cls.server.practice_assets = {}
        cls.server.instructions = "test"
        import threading
        cls.worker = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.worker.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.worker.join(timeout=3)
        if cls.old is None:
            os.environ.pop("KEY_FOR_TEST", None)
        else:
            os.environ["KEY_FOR_TEST"] = cls.old

    def test_status_only_exposes_safe_profile_metadata(self):
        connection = HTTPConnection(HOST, self.server.server_port, timeout=5)
        connection.request("GET", "/api/status")
        response = connection.getresponse()
        self.assertEqual(response.status, 200)
        body = response.read().decode()
        self.assertNotIn("secret-not-returned", body)
        data = json.loads(body)
        self.assertEqual(data["default_profile"], "one")
        self.assertEqual(data["profiles"][0]["destination"], "example.test:443")
        self.assertTrue(data["profiles"][0]["configured"])
        connection.close()
