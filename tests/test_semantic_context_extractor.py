"""Integration and privacy tests for semantic-context snapshots."""
from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

from scripts.semantic_context import extract_semantic_context
from scripts.evidence_ledger_storage import load_evidence_ledger

ROOT = Path(__file__).resolve().parents[1]
OBSERVATION = ROOT / "data" / "human-observations" / "openstrategist-owner-observation-20261216.json"


class SemanticContextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = json.loads((ROOT / "data/projects/registry.json").read_text(encoding="utf-8"))
        cls.ledger = load_evidence_ledger(ROOT / "data/evidence-ledger/ledger.json")
        cls.observation = json.loads(OBSERVATION.read_text(encoding="utf-8"))

    def _run_temporary_observation(self, observation):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            observation_dir = root / "data" / "human-observations"
            observation_dir.mkdir(parents=True)
            (observation_dir / "owner-observation.json").write_text(
                json.dumps(observation, ensure_ascii=False), encoding="utf-8"
            )
            return extract_semantic_context(root, self.registry, self.ledger, observation["captured_at"])

    def test_current_owner_observation_emits_complete_snapshot_without_request(self):
        report = extract_semantic_context(ROOT, self.registry, self.ledger, self.observation["captured_at"])
        self.assertEqual(report["summary"]["partial_snapshot_count"], 0)
        self.assertEqual(report["summary"]["evidence_request_count"], 0)
        snapshot = report["snapshots"][0]
        self.assertEqual(snapshot["status"], "accepted")
        self.assertEqual(snapshot["evidence"]["completeness_state"], "complete")
        self.assertEqual(snapshot["evidence"]["freshness_state"], "current")
        self.assertEqual(snapshot["evidence"]["freshness_policy_version"], "2")
        self.assertEqual(snapshot["evidence"]["observation_report_freshness_state"], "current")
        reference_freshness = {item["freshness_state"] for item in snapshot["evidence"]["references"]}
        self.assertEqual(reference_freshness, {"current"})
        self.assertTrue(all(item["ledger_freshness_state"] == "not_assessed" for item in snapshot["evidence"]["references"]))
        self.assertEqual(snapshot["evidence"]["declared_supporting_evidence_ids"], self.observation["supporting_evidence_ids"])
        self.assertTrue(all(item["status"] == "resolved" for item in snapshot["evidence"]["references"]))
        self.assertFalse(report["summary"]["raw_source_text_persisted"])
        self.assertEqual(len(report["registry_additions"]), 1)
        self.assertEqual(report["evidence_requests"], [])

    def test_extraction_is_deterministic_for_frozen_inputs(self):
        first = extract_semantic_context(ROOT, self.registry, self.ledger, self.observation["captured_at"])
        second = extract_semantic_context(ROOT, self.registry, self.ledger, self.observation["captured_at"])
        self.assertEqual(first, second)
        self.assertEqual(first["snapshots"][0]["snapshot_id"], second["snapshots"][0]["snapshot_id"])

    def test_personal_data_is_redacted_without_echoing(self):
        observation = copy.deepcopy(self.observation)
        observation["symptom"]["statement"] += " Contact person@example.com."
        report = self._run_temporary_observation(observation)
        snapshot = report["snapshots"][0]
        self.assertGreater(snapshot["privacy_audit"]["personal_data_redacted_count"], 0)
        self.assertIn("REDACTED_EMAIL", snapshot["problem_statement"])
        self.assertNotIn("person@example.com", json.dumps(report))

    def test_secret_material_rejects_observation_without_echoing(self):
        observation = copy.deepcopy(self.observation)
        secret = "ghp_" + "a" * 32
        observation["symptom"]["statement"] += " token=" + secret
        report = self._run_temporary_observation(observation)
        self.assertEqual(report["summary"]["rejected_observation_count"], 1)
        self.assertEqual(report["rejected_observations"][0]["reason_codes"], ["secret_pattern_detected"])
        self.assertNotIn(secret, json.dumps(report))
        self.assertEqual(report["snapshots"], [])

    def test_complete_snapshot_preserves_privacy_and_evidence_boundaries(self):
        report = extract_semantic_context(ROOT, self.registry, self.ledger, self.observation["captured_at"])
        snapshot = report["snapshots"][0]
        audit = snapshot["privacy_audit"]
        self.assertFalse(audit["raw_source_text_persisted"])
        self.assertFalse(audit["secret_detected"])
        self.assertIn("raw_issue_body", audit["excluded_fields"])
        self.assertIn("comments", audit["excluded_fields"])
        self.assertEqual(snapshot["evidence"]["freshness_state"], "current")
        self.assertTrue(all(item["ledger_freshness_state"] == "not_assessed" for item in snapshot["evidence"]["references"]))
        self.assertEqual(snapshot["status"], "accepted")


if __name__ == "__main__":
    unittest.main()
