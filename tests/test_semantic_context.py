"""Privacy, provenance, freshness, and deterministic semantic-context extraction tests."""
from __future__ import annotations

import copy
import json
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from scripts.semantic_context import extract_semantic_context
from scripts.project_registry import validate_registry

ROOT = Path(__file__).resolve().parents[1]
OBSERVATION_PATH = ROOT / "data" / "human-observations" / "openstrategist-owner-observation-20261216.json"
PROJECT_REGISTRY = json.loads((ROOT / "data" / "projects" / "registry.json").read_text(encoding="utf-8"))


def observation_fixture():
    return json.loads(OBSERVATION_PATH.read_text(encoding="utf-8"))


def ledger_fixture(observation):
    project_id = observation["project_id"]
    object_to_evidence = {
        "6916813665": "github:sha256:4789e7f0107e17d9a2079a6c15edcf2841cc09a835d1da4f8c21f72478bf0444",
        "6916814312": "github:sha256:ba423511d8cb938b66bfef6c1be0d88d524566011f22a04561d8f38bfcb7e792",
        "6916820493": "github:sha256:24af547e4ea0089a881cf38e8f17a36d1a56a1cd99bce7b2fbffbf29d9e4c3d7",
        "7019666458": "github:sha256:815918ff91b789088c5253214af58727173907668c16acc93d907efb2fb809a3",
    }
    records = []
    for reference in observation["supporting_references"]:
        evidence_id = object_to_evidence[reference["object_id"]]
        records.append({
            "evidence_id": evidence_id,
            "evidence_class": "source_observed",
            "observation_type": "github.issue.snapshot",
            "occurred_at": reference["observed_at"],
            "observed_at": reference["observed_at"],
            "source": {
                "provider": reference["provider"],
                "resource_type": reference["resource_type"],
                "resource_id": reference["resource_id"],
                "object_type": reference["object_type"],
                "object_id": reference["object_id"],
            },
            "attribution": {
                "state": "project_specific",
                "project_ids": [project_id],
                "freshness_state": "not_assessed",
            },
            "payload": {"updated_at": reference["observed_at"]},
        })
    records.append({
        "evidence_id": "human:sha256:adaa2871a4a9bbc7c10a2b45b99dcfbf75d84ffee0a643eadbcbb563dabd52e1",
        "evidence_class": "human_reported",
        "observed_at": observation["captured_at"],
        "source": {
            "provider": "github",
            "resource_type": "repository",
            "resource_id": "1484734686",
            "object_type": "human_observation",
            "object_id": observation["observation_id"],
        },
        "attribution": {
            "state": "project_specific",
            "project_ids": [project_id],
            "freshness_state": "not_assessed",
        },
        "payload": {"observation_id": observation["observation_id"]},
    })
    return {"records": records}


class SemanticContextExtractionTests(unittest.TestCase):
    def _extract(self, observation=None, ledger=None):
        value = observation or observation_fixture()
        evidence_ledger = ledger or ledger_fixture(value)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "data" / "human-observations"
            target.mkdir(parents=True)
            (target / "owner-observation.json").write_text(
                json.dumps(value, ensure_ascii=False), encoding="utf-8"
            )
            return extract_semantic_context(root, PROJECT_REGISTRY, evidence_ledger, value["captured_at"])

    def test_real_owner_observation_resolves_all_declared_sources_and_is_accepted(self):
        observation = observation_fixture()
        result = self._extract(observation)
        self.assertEqual(result["summary"]["partial_snapshot_count"], 0)
        self.assertEqual(result["summary"]["evidence_request_count"], 0)
        snapshot = result["snapshots"][0]
        self.assertEqual(snapshot["status"], "accepted")
        self.assertEqual(snapshot["evidence"]["completeness_state"], "complete")
        self.assertEqual(snapshot["evidence"]["freshness_state"], "current")
        self.assertEqual(snapshot["evidence"]["freshness_policy_version"], "2")
        self.assertEqual(snapshot["evidence"]["assessment_at"], observation["captured_at"])
        self.assertEqual(snapshot["evidence"]["observation_report_freshness_state"], "current")
        self.assertTrue(all(item["freshness_state"] == "current" for item in snapshot["evidence"]["references"]))
        self.assertTrue(all(item["ledger_freshness_state"] == "not_assessed" for item in snapshot["evidence"]["references"]))
        self.assertEqual(snapshot["evidence"]["attribution_state"], "project_specific")
        self.assertEqual(snapshot["evidence"]["contradiction_state"], "none_reported")
        self.assertEqual(snapshot["evidence"]["declared_supporting_evidence_ids"], observation["supporting_evidence_ids"])
        self.assertEqual(len(snapshot["evidence"]["resolved_supporting_evidence_ids"]), 4)
        self.assertTrue(all(item["status"] == "resolved" for item in snapshot["evidence"]["references"]))
        self.assertFalse(snapshot["privacy_audit"]["raw_source_text_persisted"])
        self.assertEqual(len(result["registry_additions"]), 1)
        self.assertEqual(result["evidence_requests"], [])

    def test_replay_is_deterministic(self):
        observation = observation_fixture()
        ledger = ledger_fixture(observation)
        self.assertEqual(self._extract(observation, ledger), self._extract(observation, ledger))

    def test_complete_fresh_observation_can_be_added_to_projection_registry(self):
        observation = observation_fixture()
        observation["supporting_references"] = observation["supporting_references"][:3]
        evidence_ids = {
            "6916813665": "github:sha256:4789e7f0107e17d9a2079a6c15edcf2841cc09a835d1da4f8c21f72478bf0444",
            "6916814312": "github:sha256:ba423511d8cb938b66bfef6c1be0d88d524566011f22a04561d8f38bfcb7e792",
            "6916820493": "github:sha256:24af547e4ea0089a881cf38e8f17a36d1a56a1cd99bce7b2fbffbf29d9e4c3d7",
        }
        observation["supporting_evidence_ids"] = [
            evidence_ids[reference["object_id"]] for reference in observation["supporting_references"]
        ]
        ledger = ledger_fixture(observation)
        result = self._extract(observation, ledger)
        self.assertEqual(result["snapshots"][0]["status"], "accepted")
        self.assertEqual(result["snapshots"][0]["evidence"]["completeness_state"], "complete")
        self.assertEqual(result["snapshots"][0]["evidence"]["freshness_state"], "current")
        self.assertEqual(len(result["registry_additions"]), 1)
        registry = copy.deepcopy(PROJECT_REGISTRY)
        project = next(item for item in registry["projects"] if item["project_id"] == observation["project_id"])
        project["context_snapshots"].append(result["registry_additions"][0]["snapshot"])
        validate_registry(registry)

    def test_personal_data_is_redacted_without_redacting_iso_dates(self):
        observation = observation_fixture()
        observation["symptom"]["statement"] = (
            "Contact analyst@example.com at +1 415 555 0199; "
            "the observation window ends on 2026-12-16."
        )
        result = self._extract(observation)
        snapshot = result["snapshots"][0]
        statement = snapshot["problem_statement"]
        self.assertNotIn("analyst@example.com", statement)
        self.assertNotIn("+1 415 555 0199", statement)
        self.assertIn("[REDACTED_EMAIL]", statement)
        self.assertIn("[REDACTED_PHONE]", statement)
        self.assertIn("2026-12-16", statement)
        self.assertEqual(snapshot["privacy_audit"]["personal_data_redacted_count"], 2)
        self.assertEqual(snapshot["status"], "partial")

    def test_secret_in_any_observation_field_rejects_without_copying_secret(self):
        observation = observation_fixture()
        secret = "ghp_" + "a" * 32
        observation["symptom"]["statement"] += " " + secret
        result = self._extract(observation)
        self.assertEqual(result["summary"]["rejected_observation_count"], 1)
        self.assertEqual(result["snapshots"], [])
        self.assertNotIn(secret, json.dumps(result))

    def test_stale_evidence_is_preserved_as_stale_and_requests_refresh(self):
        observation = observation_fixture()
        ledger = ledger_fixture(observation)
        ledger["records"][0]["occurred_at"] = "2020-01-01T00:00:00Z"
        result = self._extract(observation, ledger)
        snapshot = result["snapshots"][0]
        self.assertEqual(snapshot["evidence"]["freshness_state"], "stale")
        self.assertEqual(snapshot["status"], "partial")
        self.assertTrue(any("freshness_stale" in item["reason_codes"] for item in result["evidence_requests"][0]["source_requirements"]))

    def test_missing_source_locator_stays_unresolved(self):
        observation = observation_fixture()
        ledger = ledger_fixture(observation)
        ledger["records"] = [
            record for record in ledger["records"]
            if record["source"].get("object_id") != "7019666458"
        ]
        result = self._extract(observation, ledger)
        snapshot = result["snapshots"][0]
        fourth = next(item for item in snapshot["evidence"]["references"] if item["object_id"] == "7019666458")
        self.assertEqual(fourth["status"], "unresolved")
        self.assertNotIn("github:sha256:815918ff91b789088c5253214af58727173907668c16acc93d907efb2fb809a3", snapshot["evidence"]["resolved_supporting_evidence_ids"])

    def test_ambiguous_source_locator_is_not_auto_selected(self):
        observation = observation_fixture()
        ledger = ledger_fixture(observation)
        fourth = next(record for record in ledger["records"] if record["source"].get("object_id") == "7019666458")
        duplicate = copy.deepcopy(fourth)
        duplicate["evidence_id"] = "github:sha256:duplicate-fourth-locator"
        observation["supporting_evidence_ids"] = [
            item for item in observation["supporting_evidence_ids"]
            if item != "github:sha256:815918ff91b789088c5253214af58727173907668c16acc93d907efb2fb809a3"
        ]
        ledger["records"].append(duplicate)
        result = self._extract(observation, ledger)
        snapshot = result["snapshots"][0]
        fourth_reference = next(item for item in snapshot["evidence"]["references"] if item["object_id"] == "7019666458")
        self.assertEqual(fourth_reference["status"], "ambiguous")
        self.assertIsNone(fourth_reference["resolved_evidence_id"])

    def test_unattributed_evidence_is_not_projected_as_support(self):
        observation = observation_fixture()
        ledger = ledger_fixture(observation)
        ledger["records"][0]["attribution"] = {"state": "unattributed", "project_ids": [], "freshness_state": "fresh"}
        result = self._extract(observation, ledger)
        snapshot = result["snapshots"][0]
        self.assertEqual(snapshot["status"], "partial")
        self.assertEqual(snapshot["evidence"]["attribution_state"], "partial")
        self.assertNotIn(ledger["records"][0]["evidence_id"], snapshot["evidence"]["resolved_supporting_evidence_ids"])

    def test_contradictory_evidence_is_preserved_and_requests_review(self):
        observation = observation_fixture()
        observation["contradicting_references"] = [{
            "provider": "github",
            "resource_type": "repository",
            "resource_id": "1484734686",
            "object_type": "issue",
            "object_id": "9999999999",
            "observed_at": observation["captured_at"],
            "relationship": "contradicts",
        }]
        observation["contradicting_evidence_ids"] = ["github:sha256:" + "c" * 64]
        ledger = ledger_fixture(observation)
        ledger["records"].append({
            "evidence_id": "github:sha256:" + "c" * 64,
            "evidence_class": "source_observed",
            "observation_type": "github.issue.snapshot",
            "occurred_at": observation["captured_at"],
            "observed_at": observation["captured_at"],
            "source": {
                "provider": "github", "resource_type": "repository", "resource_id": "1484734686",
                "object_type": "issue", "object_id": "9999999999",
            },
            "attribution": {"state": "project_specific", "project_ids": [observation["project_id"]], "freshness_state": "fresh"},
            "payload": {"updated_at": observation["captured_at"]},
        })
        result = self._extract(observation, ledger)
        snapshot = result["snapshots"][0]
        self.assertEqual(snapshot["evidence"]["contradiction_state"], "present")
        self.assertEqual(snapshot["evidence"]["resolved_contradicting_evidence_ids"], ["github:sha256:" + "c" * 64])
        self.assertIn("contradictory_evidence_requires_review", result["evidence_requests"][0]["source_requirements"][0]["reason_codes"])


    def test_snapshot_schema_accepts_historical_and_current_freshness_policy_versions(self):
        from jsonschema import Draft202012Validator

        observation = observation_fixture()
        ledger = ledger_fixture(observation)
        snapshot = self._extract(observation, ledger)["snapshots"][0]
        schema = json.loads((ROOT / "schemas/semantic-context-snapshot-v1.schema.json").read_text(encoding="utf-8"))
        validator = Draft202012Validator(schema)
        for version in ("1", "2"):
            candidate = copy.deepcopy(snapshot)
            candidate["evidence"]["freshness_policy_version"] = version
            for reference in candidate["evidence"]["references"]:
                reference["freshness_assessment"]["policy_version"] = version
            validator.validate(candidate)

    def test_schema_references_resolve_locally_without_network(self):
        with patch("urllib.request.urlopen", side_effect=AssertionError("remote schema retrieval is forbidden")):
            report = self._extract(observation_fixture())
        self.assertEqual(report["summary"]["partial_snapshot_count"], 0)

    def test_privacy_audit_enumerates_all_included_and_excluded_fields(self):
        result = self._extract(observation_fixture())
        audit = result["snapshots"][0]["privacy_audit"]
        included = set(audit["included_fields"])
        excluded = set(audit["excluded_fields"])
        expected_included = {
            "author.role", "privacy_attestation.purpose", "source_resource_ids",
            "dimension", "severity", "leverage", "reversibility", "uncertainty",
            "assumptions_unknowns", "limitations", "falsification_test.measure",
            "falsification_test.baseline", "falsification_test.cohort",
            "falsification_test.evaluation_horizon", "falsification_test.strengthens_if",
            "falsification_test.weakens_if",
        }
        expected_excluded = {
            "schema_version", "privacy_attestation.contains_secrets",
            "privacy_attestation.contains_personal_data", "privacy_attestation.contains_raw_source_text",
            "author.actor_id", "falsification_test.owner", "raw_issue_body",
            "raw_pull_request_body", "review_text", "workflow_artifacts",
            "check_annotations", "raw_source_text",
        }
        self.assertTrue(expected_included.issubset(included))
        self.assertTrue(expected_excluded.issubset(excluded))
        self.assertTrue(included.isdisjoint(excluded))


if __name__ == "__main__":
    unittest.main()
