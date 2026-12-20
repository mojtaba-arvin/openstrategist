"""Privacy and accounting tests for collector API usage telemetry."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

from scripts.api_usage import ApiUsageCollector, normalize_route_family, record_api_request, write_usage_artifact
from scripts.github_collector import GitHubAPIError, GitHubClient


class _Response:
    status = 200
    headers = {
        "X-RateLimit-Resource": "core",
        "X-RateLimit-Limit": "5000",
        "X-RateLimit-Remaining": "4998",
        "X-Private-Header": "must-not-be-recorded",
    }

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return b'{"ok":true}'


class CollectorApiUsageTests(unittest.TestCase):
    def test_route_normalization_drops_repository_and_object_identifiers(self):
        self.assertEqual(
            normalize_route_family("https://api.github.com/repos/private-owner/private-repo/issues/123?state=open"),
            "repository.issues",
        )

    def test_success_and_http_error_attempts_are_counted_once(self):
        usage = ApiUsageCollector("openstrategist.github_collector", "OPENSTRATEGIST-SOURCE")
        client = GitHubClient("not-recorded", credential_kind="installation", usage_collector=usage)
        with patch("scripts.github_collector.urllib.request.urlopen", return_value=_Response()):
            payload, _ = client.get_json("https://api.github.com/repos/private-owner/private-repo/issues/123")
        self.assertEqual(payload, {"ok": True})
        error = urllib.error.HTTPError(
            "https://api.github.com/repos/private-owner/private-repo/issues/124",
            403, "forbidden", {"X-RateLimit-Resource": "core", "X-RateLimit-Remaining": "0"}, None,
        )
        with patch("scripts.github_collector.urllib.request.urlopen", side_effect=error):
            with self.assertRaises(GitHubAPIError):
                client.get_json("https://api.github.com/repos/private-owner/private-repo/issues/124")
        snapshot = usage.snapshot()
        self.assertEqual(snapshot["request_count"], 2)
        self.assertEqual(sum(group["count"] for group in snapshot["groups"]), 2)
        self.assertEqual({group["status_class"] for group in snapshot["groups"]}, {"2xx", "4xx"})
        rendered = json.dumps(snapshot)
        for forbidden in ("private-owner", "private-repo", "not-recorded", "/issues/123", "/issues/124", "must-not-be-recorded"):
            self.assertNotIn(forbidden, rendered)
        self.assertTrue(any(item.get("remaining") == "0" for item in snapshot["rate_limits"]))

    def test_transport_error_is_counted_without_response_details(self):
        usage = ApiUsageCollector("openstrategist.github_collector", "OPENSTRATEGIST-SOURCE")
        client = GitHubClient("token", credential_kind="installation", usage_collector=usage)
        with patch("scripts.github_collector.urllib.request.urlopen", side_effect=urllib.error.URLError("private detail")):
            with self.assertRaises(RuntimeError):
                client.get_json("https://api.github.com/repos/private-owner/private-repo")
        snapshot = usage.snapshot()
        self.assertEqual(snapshot["request_count"], 1)
        self.assertEqual(snapshot["groups"][0]["status_class"], "transport_error")
        self.assertNotIn("private detail", json.dumps(snapshot))

    def test_telemetry_failure_does_not_mask_http_or_transport_errors(self):
        class BrokenCollector:
            def record(self, **_values):
                raise RuntimeError("telemetry failure")

        client = GitHubClient("token", credential_kind="installation", usage_collector=BrokenCollector())
        http_error = urllib.error.HTTPError(
            "https://api.github.com/repos/owner/repo", 403, "forbidden",
            {"X-RateLimit-Remaining": "0"}, None,
        )
        with patch("scripts.github_collector.urllib.request.urlopen", side_effect=http_error):
            with self.assertRaisesRegex(GitHubAPIError, "rate limit exhausted"):
                client.get_json("https://api.github.com/repos/owner/repo")
        with patch("scripts.github_collector.urllib.request.urlopen", side_effect=urllib.error.URLError("offline")):
            with self.assertRaisesRegex(RuntimeError, "transport/response error"):
                client.get_json("https://api.github.com/repos/owner/repo")

    def test_execution_observer_supports_direct_script_imports(self):
        repository_root = Path(__file__).resolve().parents[1]
        result = subprocess.run(
            [sys.executable, "scripts/execution_observer.py", "--help"],
            cwd=repository_root, capture_output=True, text=True, timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Collect post-execution GitHub observations", result.stdout)

    def test_unsupported_credential_classification_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "unsupported API usage credential"):
            GitHubClient("token", credential_kind="guess")

    def test_malformed_rate_limit_headers_are_excluded(self):
        usage = ApiUsageCollector("openstrategist.github_collector", "OPENSTRATEGIST-SOURCE")
        usage.record(credential_kind="installation", api_family="rest", method="GET",
                     endpoint="https://api.github.com/repos/o/r", status_code=403, elapsed_ms=1,
                     headers={"X-RateLimit-Remaining": "0;private", "X-RateLimit-Resource": "core/private",
                              "Retry-After": "untrusted header value"})
        self.assertEqual(usage.snapshot()["rate_limits"], [])

    def test_telemetry_recording_failure_is_best_effort(self):
        class BrokenCollector:
            def record(self, **_values):
                raise RuntimeError("telemetry failure")
        record_api_request(BrokenCollector(), credential_kind="installation")

    def test_artifact_uses_schema_v1_and_is_best_effort(self):
        usage = ApiUsageCollector("openstrategist.github_collector", "OPENSTRATEGIST-SOURCE")
        usage.record(credential_kind="installation", api_family="rest", method="GET",
                     endpoint="https://api.github.com/repos/o/r", status_code=200, elapsed_ms=3)
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "usage.json"
            self.assertTrue(write_usage_artifact(usage, target))
            self.assertEqual(json.loads(target.read_text())["schema_version"], 1)
        self.assertFalse(write_usage_artifact(usage, Path("/nonexistent-parent/usage.json")))


if __name__ == "__main__":
    unittest.main()
