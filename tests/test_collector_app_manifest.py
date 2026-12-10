import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class CollectorAppManifestTests(unittest.TestCase):
    def test_collector_app_is_public_and_requests_read_only_permissions(self):
        manifest = json.loads(
            (ROOT / "docs/integrations/openstrategist-collector-app-manifest.json").read_text(encoding="utf-8")
        )
        self.assertTrue(manifest["public"])
        self.assertFalse(manifest["request_oauth_on_install"])
        self.assertEqual(manifest["default_events"], [])
        self.assertEqual(
            manifest["default_permissions"],
            {
                "actions": "read",
                "contents": "read",
                "issues": "read",
                "metadata": "read",
                "pull_requests": "read",
            },
        )
        self.assertTrue(all(value == "read" for value in manifest["default_permissions"].values()))


if __name__ == "__main__":
    unittest.main()
