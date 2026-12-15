"""Contract tests for minimized structured human observations."""
from __future__ import annotations

import copy
import json
import unittest

from jsonschema import Draft202012Validator

from scripts.human_observation import SCHEMA_PATH, validate_observation


VALID = {
    "schema_version": "1.0",
    "observation_id": "human-observation:pilot-2026-12-15-001",
    "project_id": "project-openstrategist-demo",
    "objective_id": "objective-evidence-grounded-decision-support-pilot",
    "source_resource_ids": ["github:repository:1484734686"],
    "author": {"actor_id": "mojtaba-arvin", "role": "registered evidence owner"},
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
    "alternative_explanations": ["The delay may be caused by an upstream dependency rather than the handoff."],
    "falsification_test": {
        "test": "Compare the same handoff when the upstream dependency is already available.",
        "disconfirming_result": "No material delay remains after controlling for upstream availability."
    },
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
        del value["falsification_test"]["disconfirming_result"]
        errors = validate_observation(value)
        self.assertTrue(any("alternative_explanations" in error for error in errors))
        self.assertTrue(any("disconfirming_result" in error for error in errors))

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
        value["supporting_references"][0]["relationship"] = "context_only"
        errors = validate_observation(value)
        self.assertTrue(any("must fall within observation_window" in error for error in errors))
        self.assertTrue(any("relationship must be supports" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
