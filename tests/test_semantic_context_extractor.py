"""Adversarial tests for bounded local semantic-context extraction."""
from __future__ import annotations

import copy
import hashlib
import json
import unittest
from pathlib import Path

from scripts.semantic_context import METHOD_ID, METHOD_VERSION, SemanticContextError, canonical_json, extract_semantic_context

ROOT = Path(__file__).resolve().parents[1]


class SemanticContextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = json.loads((ROOT / "data/projects/registry.json").read_text(encoding="utf-8"))

    def setUp(self):
        self.input = {
            "schema_version": 1,
            "project_id": "project-openstrategist-demo",
            "objective_id": "objective-evidence-grounded-decision-support-pilot",
            "source": {
                "provider": "github",
                "source_resource_id": "github:repository:1484734686",
                "object_type": "issue",
                "object_id": "7019666458",
                "source_number": 170,
                "source_url": "https://github.com/mojtaba-arvin/openstrategist/issues/170",
                "source_field": "issue.body",
                "observed_at": "2026-12-16T02:18:13Z",
            },
            "input_evidence_id": "github:sha256:" + "a" * 64,
            "text": "The release is blocked by an upstream dependency.",
        }
        self.ledger = {
            "records": [{
                "evidence_id": self.input["input_evidence_id"],
                "evidence_class": "source_observed",
                "source": {
                    "provider": "github",
                    "resource_type": "repository",
                    "resource_id": "1484734686",
                    "object_type": "issue",
                    "object_id": "7019666458",
                },
                "bundle_project_ids": ["project-openstrategist-demo"],
            }]
        }

    def run_extract(self, text):
        value = copy.deepcopy(self.input)
        value["text"] = text
        return extract_semantic_context(value, self.registry, self.ledger)

    def test_extracts_one_category_without_echoing_text(self):
        raw = "The release is blocked by an upstream dependency."
        result = self.run_extract(raw)
        self.assertEqual(result["disposition"], "matched")
        self.assertEqual(result["category"], "dependency_blocked")
        self.assertEqual(result["method_id"], METHOD_ID)
        self.assertEqual(result["method_version"], METHOD_VERSION)
        self.assertTrue(result["requires_human_review"])
        self.assertFalse(result["eligible_for_projection"])
        self.assertNotIn("text", result)
        self.assertNotIn(raw, json.dumps(result))
        self.assertEqual(result["source_span"]["coordinate_system"], "normalized_unicode_code_points")

    def test_no_match_is_not_a_negative_signal(self):
        result = self.run_extract("The team met to review the next milestone.")
        self.assertEqual(result["disposition"], "no_match")
        self.assertIsNone(result["category"])
        self.assertIsNone(result["source_span"])

    def test_multiple_categories_abstain_as_ambiguous(self):
        result = self.run_extract("The release is blocked and the workflow failed again.")
        self.assertEqual(result["disposition"], "ambiguous")
        self.assertIsNone(result["category"])
        self.assertIsNone(result["source_span"])

    def test_rejects_email_without_echoing_or_extracting(self):
        raw = "Waiting for review from person@example.com."
        result = self.run_extract(raw)
        self.assertEqual(result["disposition"], "rejected")
        self.assertEqual(result["rejection_code"], "sensitive_input_detected")
        self.assertNotIn("person@example.com", json.dumps(result))
        self.assertIsNone(result["category"])

    def test_rejects_credentials_without_echoing(self):
        raw = "The workflow failed again. token=github_pat_abcdefghijklmnopqrstuvwxyz123456"
        result = self.run_extract(raw)
        self.assertEqual(result["disposition"], "rejected")
        self.assertNotIn("github_pat_", json.dumps(result))

    def test_rejects_oversized_input(self):
        value = copy.deepcopy(self.input)
        value["text"] = "x" * 8193
        with self.assertRaises(SemanticContextError) as caught:
            extract_semantic_context(value, self.registry, self.ledger)
        self.assertEqual(caught.exception.code, "input_too_large")

    def test_requires_allowlisted_source_field(self):
        value = copy.deepcopy(self.input)
        value["source"]["source_field"] = "issue.comments"
        with self.assertRaises(SemanticContextError) as caught:
            extract_semantic_context(value, self.registry, self.ledger)
        self.assertEqual(caught.exception.code, "source_field_not_allowlisted")

    def test_requires_registered_project(self):
        value = copy.deepcopy(self.input)
        value["project_id"] = "unknown-project"
        with self.assertRaises(SemanticContextError) as caught:
            extract_semantic_context(value, self.registry, self.ledger)
        self.assertEqual(caught.exception.code, "project_not_registered")

    def test_requires_matching_source_evidence(self):
        ledger = copy.deepcopy(self.ledger)
        ledger["records"][0]["source"]["object_id"] = "999999"
        with self.assertRaises(SemanticContextError) as caught:
            extract_semantic_context(copy.deepcopy(self.input), self.registry, ledger)
        self.assertEqual(caught.exception.code, "source_evidence_locator_mismatch")

    def test_rejects_invalid_project_registry(self):
        registry = copy.deepcopy(self.registry)
        registry["associations"] = [
            item for item in registry["associations"]
            if item["source_resource_id"] != "github:repository:1484734686"
        ]
        with self.assertRaises(SemanticContextError) as caught:
            extract_semantic_context(copy.deepcopy(self.input), registry, self.ledger)
        self.assertEqual(caught.exception.code, "invalid_project_registry")

    def test_output_digest_is_deterministic(self):
        first = self.run_extract("The release is blocked by an upstream dependency.")
        second = self.run_extract("The release is blocked by an upstream dependency.")
        self.assertEqual(first, second)
        expected = hashlib.sha256(canonical_json({
            key: value for key, value in first.items() if key != "output_digest"
        }).encode("utf-8")).hexdigest()
        self.assertEqual(first["output_digest"], "sha256:" + expected)

    def test_consumes_transient_text_from_input_mapping(self):
        value = copy.deepcopy(self.input)
        result = extract_semantic_context(value, self.registry, self.ledger)
        self.assertNotIn("text", value)
        self.assertNotIn("text", result)

    def test_rejects_source_url_with_query(self):
        value = copy.deepcopy(self.input)
        value["source"]["source_url"] += "?raw=1"
        with self.assertRaises(SemanticContextError) as caught:
            extract_semantic_context(value, self.registry, self.ledger)
        self.assertEqual(caught.exception.code, "invalid_source_url")


if __name__ == "__main__":
    unittest.main()
