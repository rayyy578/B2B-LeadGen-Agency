"""Tests for the configuration module."""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "scripts"))


class TestConfig(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.env_file = os.path.join(self.temp_dir, ".env")

    def _write_env(self, content):
        with open(self.env_file, "w") as f:
            f.write(content)

    def test_loads_env_file(self):
        self._write_env("APOLLO_API_KEY=test_key_123\nCLAY_API_KEY=clay_test\n")
        from config import Config
        cfg = Config(self.env_file)
        self.assertEqual(cfg.APOLLO_API_KEY, "test_key_123")
        self.assertEqual(cfg.CLAY_API_KEY, "clay_test")

    def test_default_values(self):
        self._write_env("SENDER_NAME=Test User\n")
        from config import Config
        cfg = Config(self.env_file)
        self.assertEqual(cfg.SENDER_NAME, "Test User")
        self.assertEqual(cfg.DEFAULT_TIER, "growth")

    def test_lead_limits(self):
        self._write_env("")
        from config import LEAD_LIMITS
        self.assertEqual(LEAD_LIMITS["starter"], 50)
        self.assertEqual(LEAD_LIMITS["growth"], 150)
        self.assertEqual(LEAD_LIMITS["scale"], 300)

    def test_client_path(self):
        from config import client_path
        path = client_path("My Client", "leads")
        self.assertIn("my_client_leads.csv", path)

    def test_segment_thresholds(self):
        from config import SEGMENT_THRESHOLDS
        self.assertEqual(SEGMENT_THRESHOLDS["hot"], 70)
        self.assertEqual(SEGMENT_THRESHOLDS["warm"], 40)


if __name__ == "__main__":
    unittest.main()
