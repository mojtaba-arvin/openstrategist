"""Contract tests for minimized structured human observations."""
from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator

from scripts.human_observation import (
    SCHEMA_PATH,
    to_sbd_signal_payload,
    validate_observation,
    validate_observation_against_registry,
)


VALID = {
    "schema_version": "1.0",
    "observation_id": "human-observation:pilot-2026-12-15-001",
    "project_id": "project-openstrategist-demo",
    "objective_id": "objective-evidence-grounded-decision-support-pilot",
    "source_resource_ids": ["github:repository:1484734686"],
    "author": {"actor_id": "mojtaba-arvin", "role": "registered evidence owner"},
    "capture_method": "human_input",
    "captured_at": "2026-12-15T17:00:00Z",
    "observation_window": {
        "start": "2026-12-08T00:00:00Z",
        "end": "2026-12-15T17:00:00Z"
    },
    "symptom": {
        "statement": "A specific decision workflow is repeatedly delayed at a named handoff.",
        "observed_effect": "The owner reports a measurable delay in the declared objective window."
    },
    "supporting_references": [{
        "provider": "github",
        "resource_type": "repository",
        "resource_id": "github:repository:1484734686",
        "object_type": "pull_request",
        "object_id": "196",
        "observed_at": "2026-12-15T16:00:00Z",
        "relationship": "supports"
    }],
    "contradicting_references": [],
    "dimension": "operational",
    "proposed_constraint": "The named handoff depends on an upstream dependency being available.",
    "causal_mechanism": "The upstream dependency prevents the handoff from completing within the target window.",
    "alternative_explanations": [{
        "explanation": "The delay may be caused by an unrelated capacity constraint.",
        "distinguishing_evidence": "Compare the handoff under equivalent capacity with the dependency already available."
    }],
    "predicted_implication": "Removing the dependency delay should shorten handoff completion time.",
    "falsification_test": {
        "measure": "Handoff completion time",
        "cohort": "All declared workflow runs in the observation window",
        "baseline": "Measure current median completion time before intervention.",
        "evaluation_horizon": "One predeclared workflow cohort",
        "weakens_if": "The handoff remains delayed when the dependency is available.",
        "strengthens_if": "Completion time improves when dependency availability is controlled.",
        "owner": None
    },
    "severity": {"level": "moderate", "rationale": "The delay blocks timely completion of the declared workflow."},
    "leverage": {"level": "moderate", "rationale": "Resolving the dependency may remove the observed handoff delay."},
    "reversibility": {"level": "easy_to_reverse", "rationale": "A bounded workflow change can be reverted."},
    "uncertainty": {"level": "moderate", "rationale": "The report is single-owner and competing explanations remain."},
    "decision_implication": "Run a bounded falsification test before changing the workflow broadly.",
    "target_window": {
        "start": "2026-12-08T00:00:00Z",
        "end": "2026-12-15T17:00:00Z"
    },
    "assumptions_unknowns": ["The observed workflow runs represent the declared pilot cohort."],
    "limitations": ["Single-owner report; independent corroboration has not yet been collected."],
    "privacy_attestation": {
        "contains_secrets": False,
        "contains_personal_data": False,
        "contains_raw_source_text": False,
        "purpose": "Evaluate the declared project objective and distinguish competing explanations."
    }
}


class HumanObservationContractTests(unittest.TestCase):
    def test_schema_is_valid_and_minimal_observation_conforms(self):
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        self.assertEqual(validate_observation(VALID), [])

    def _registry(self):
        path = Path(__file__).resolve().parents[1] / "data" / "projects" / "registry.json"
        return json.loads(path.read_text(encoding="utf-8"))

    def test_registry_preflight_accepts_registered_owner_objective_and_source(self):
        self.assertEqual(validate_observation_against_registry(VALID, self._registry()), [])

    def test_registry_preflight_resolves_immutable_numeric_source_id(self):
        value = copy.deepcopy(VALID)
        value["supporting_references"][0]["resource_id"] = "1484734686"
        self.assertEqual(validate_observation(value), [])
        self.assertEqual(validate_observation_against_registry(value, self._registry()), [])

    def test_registry_preflight_rejects_unregistered_author(self):
        value = copy.deepcopy(VALID)
        value["author"]["actor_id"] = "unregistered-actor"
        errors = validate_observation_against_registry(value, self._registry())
        self.assertTrue(any("registered evidence_owner" in error for error in errors))

    def test_registry_preflight_rejects_unknown_objective(self):
        value = copy.deepcopy(VALID)
        value["objective_id"] = "objective-not-registered"
        errors = validate_observation_against_registry(value, self._registry())
        self.assertTrue(any("objective_id" in error for error in errors))

    def test_registry_preflight_rejects_unregistered_source(self):
        value = copy.deepcopy(VALID)
        value["source_resource_ids"] = ["github:repository:999999999"]
        value["supporting_references"][0]["resource_id"] = "github:repository:999999999"
        errors = validate_observation_against_registry(value, self._registry())
        self.assertTrue(any("unknown registered source" in error for error in errors))

    def test_registry_preflight_rejects_source_attributed_to_another_project(self):
        value = copy.deepcopy(VALID)
        value["project_id"] = "project-not-registered"
        errors = validate_observation_against_registry(value, self._registry())
        self.assertTrue(any("project_id" in error for error in errors))

    def test_registry_preflight_rejects_reference_provider_mismatch(self):
        value = copy.deepcopy(VALID)
        value["supporting_references"][0]["provider"] = "gitlab"
        errors = validate_observation_against_registry(value, self._registry())
        self.assertTrue(any("provider, resource type" in error for error in errors))

    def test_registry_preflight_rejects_ambiguous_registered_evidence_owners(self):
        registry = self._registry()
        project = next(item for item in registry["projects"] if item["project_id"] == VALID["project_id"])
        objective = next(item for item in project["objectives"] if item["objective_id"] == VALID["objective_id"])
        conflicting_contract = copy.deepcopy(objective["measurement_contracts"][0])
        conflicting_contract["indicator_id"] = "conflicting-evidence-owner"
        conflicting_contract["evidence_owner"] = "another-owner"
        objective["measurement_contracts"].append(conflicting_contract)
        errors = validate_observation_against_registry(VALID, registry)
        self.assertTrue(any("exactly one unambiguous" in error for error in errors))

    def test_maps_validated_report_to_existing_sbd_signal_contract(self):
        payload = to_sbd_signal_payload(VALID)
        self.assertEqual(payload["author"], "mojtaba-arvin")
        self.assertEqual(payload["capture_method"], "human_input")
        self.assertEqual(payload["symptom"], VALID["symptom"]["statement"])
        self.assertEqual(payload["target_window"], VALID["observation_window"])
        self.assertEqual(payload["alternative_explanations"][0]["explanation"], VALID["alternative_explanations"][0]["explanation"])
        self.assertEqual(payload["falsification_test"]["measure"], VALID["falsification_test"]["measure"])

    def test_rejects_unattributed_or_unreferenced_report(self):
        value = copy.deepcopy(VALID)
        value["source_resource_ids"] = []
        value["supporting_references"] = []
        errors = validate_observation(value)
        self.assertTrue(any("source_resource_ids" in error for error in errors))
        self.assertTrue(any("supporting_references" in error for error in errors))

    def test_rejects_missing_alternative_or_falsification(self):
        value = copy.deepcopy(VALID)
        value["alternative_explanations"] = []
        del value["falsification_test"]["weakens_if"]
        errors = validate_observation(value)
        self.assertTrue(any("alternative_explanations" in error for error in errors))
        self.assertTrue(any("weakens_if" in error for error in errors))

    def test_rejects_raw_content_and_sensitive_data_attestations(self):
        value = copy.deepcopy(VALID)
        value["privacy_attestation"]["contains_raw_source_text"] = True
        value["raw_issue_body"] = "must never be included"
        errors = validate_observation(value)
        self.assertTrue(any("contains_raw_source_text" in error for error in errors))
        self.assertTrue(any("raw_issue_body" in error for error in errors))

    def test_rejects_invalid_time_and_unbounded_free_text(self):
        value = copy.deepcopy(VALID)
        value["captured_at"] = "not-a-time"
        value["symptom"]["statement"] = "x" * 501
        errors = validate_observation(value)
        self.assertTrue(any("captured_at" in error for error in errors))
        self.assertTrue(any("statement" in error for error in errors))

    def test_rejects_inverted_window_and_capture_before_window_end(self):
        value = copy.deepcopy(VALID)
        value["observation_window"]["start"] = "2026-12-16T00:00:00Z"
        value["captured_at"] = "2026-12-14T00:00:00Z"
        errors = validate_observation(value)
        self.assertTrue(any("start must not be later than end" in error for error in errors))
        self.assertTrue(any("capture must not precede" in error for error in errors))

    def test_rejects_unregistered_and_conflicting_source_references(self):
        value = copy.deepcopy(VALID)
        value["supporting_references"][0]["resource_id"] = "github:repository:unregistered"
        value["contradicting_references"] = [copy.deepcopy(value["supporting_references"][0])]
        value["contradicting_references"][0]["relationship"] = "contradicts"
        errors = validate_observation(value)
        self.assertTrue(any("must be declared in source_resource_ids" in error for error in errors))
        self.assertTrue(any("cannot be both supporting and contradicting" in error for error in errors))

    def test_rejects_reference_outside_window_or_wrong_relationship(self):
        value = copy.deepcopy(VALID)
        value["supporting_references"][0]["observed_at"] = "2026-12-16T00:00:00Z"
        value["supporting_references"][0]["relationship"] = "contradicts"
        errors = validate_observation(value)
        self.assertTrue(any("must fall within observation_window" in error for error in errors))
        self.assertTrue(any("relationship must be supports" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
