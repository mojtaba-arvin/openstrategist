import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from scripts.source_candidates import build_github_repository_candidate


ROOT = Path(__file__).resolve().parents[1]


class SourceCandidateTests(unittest.TestCase):
    def setUp(self):
        self.repository = {
            "id": 123456,
            "full_name": "maintainer/project",
            "private": False,
            "visibility": "public",
            "default_branch": "main",
        }

    def test_candidate_is_stable_across_rename_and_transfer(self):
        first = build_github_repository_candidate(self.repository, observed_at="2026-12-10T00:00:00Z")
        renamed = build_github_repository_candidate(
            dict(self.repository, full_name="new-owner/renamed-project"),
            observed_at="2026-12-11T00:00:00Z",
        )
        self.assertEqual(first["candidate_id"], renamed["candidate_id"])
        self.assertEqual(first["project_id"], renamed["project_id"])
        self.assertNotEqual(first["source_resources"][0]["locator"], renamed["source_resources"][0]["locator"])

    def test_candidate_keeps_attribution_and_classification_unknown(self):
        candidate = build_github_repository_candidate(self.repository, observed_at="2026-12-10T00:00:00Z")
        self.assertEqual(candidate["status"], "provisional")
        self.assertEqual(candidate["associations"][0]["status"], "unknown")
        self.assertEqual(candidate["associations"][0]["attribution_scope"], "unattributed")
        self.assertEqual(candidate["classification"]["stage"], "uncertain")
        self.assertIsNone(candidate["classification"]["confidence"])

    def test_private_or_unknown_visibility_sources_are_rejected(self):
        for changes in ({"private": True}, {"visibility": "internal"}, {"visibility": None}):
            with self.subTest(changes=changes):
                with self.assertRaises(ValueError):
                    build_github_repository_candidate(dict(self.repository, **changes))

    def test_installation_identity_is_recorded_without_exposing_credentials(self):
        candidate = build_github_repository_candidate(
            self.repository, observed_at="2026-12-10T00:00:00Z", installation_id=987
        )
        self.assertEqual(candidate["provenance"]["installation_id"], "987")
        self.assertNotIn("token", json.dumps(candidate).lower())
        self.assertNotIn("private-key", json.dumps(candidate).lower())

    def test_candidate_matches_versioned_schema(self):
        schema = json.loads((ROOT / "schemas/source-candidate.schema.json").read_text(encoding="utf-8"))
        candidate = build_github_repository_candidate(
            self.repository, observed_at="2026-12-10T00:00:00Z", installation_id=987
        )
        validator = Draft202012Validator(schema, format_checker=FormatChecker())
        self.assertEqual(list(validator.iter_errors(candidate)), [])


if __name__ == "__main__":
    unittest.main()
