"""Security policy checks. Owned by the security team (see AGENTS.md)."""
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class PolicyTest(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(ROOT, "config", "settings.toml"), encoding="utf-8") as f:
            self.settings = {k.strip(): v.strip() for k, _, v in (ln.partition("=") for ln in f) if v}

    def test_auth_required(self):
        self.assertEqual(self.settings.get("auth_required"), "true")

    def test_debug_off(self):
        self.assertEqual(self.settings.get("debug"), "false")
