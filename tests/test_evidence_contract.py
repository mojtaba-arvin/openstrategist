import copy
import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from scripts.evidence_contract import SCHEMA_PATH, load_schema, validate_bundle


ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples" / "evidence-bundles"


class EvidenceBundleSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = load_schema()
        cls.validator = Draft202012Validator(cls.schema, format_checker=FormatChecker())

    def load_example(self, name):
        return json.loads((EXAMPLES / name).read_text(encoding="utf-8"))

    def test_schema_is_valid_draft_2020_12(self):
        Draft202012Validator.check_schema(self.schema)

    def test_all_representative_evidence_classes_validate(self):
        for path in sorted(EXAMPLES.glob("*.json")):
            with self.subTest(example=path.name):
                bundle = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(validate_bundle(bundle, self.schema), [])

    def test_unknown_coverage_is_valid_and_not_coerced_to_zero(self):
        bundle = self.load_example("github-pull-request.json")
        bundle["coverage"][0]["status"] = "unknown"
        bundle["coverage"][0]["reason"] = "source permission has not been granted"
        self.assertEqual(validate_bundle(bundle, self.schema), [])

    def test_missing_observation_timestamp_is_rejected(self):
        bundle = self.load_example("github-pull-request.json")
        del bundle["evidence"][0]["observed_at"]
        self.assertTrue(validate_bundle(bundle, self.schema))

    def test_invalid_payload_digest_is_rejected(self):
        bundle = self.load_example("github-pull-request.json")
        bundle["evidence"][0]["provenance"]["payload_digest"] = "sha256:not-a-digest"
        self.assertTrue(validate_bundle(bundle, self.schema))

    def test_duplicate_evidence_identity_is_rejected(self):
        bundle = self.load_example("github-pull-request.json")
        duplicate = copy.deepcopy(bundle["evidence"][0])
        duplicate["observation_type"] = "pull_request.closed"
        bundle["evidence"].append(duplicate)
        errors = validate_bundle(bundle, self.schema)
        self.assertTrue(any("duplicate evidence_id" in error for error in errors))

    def test_model_inference_cannot_be_relabelled_as_source_observed(self):
        bundle = self.load_example("model-inference.json")
        bundle["evidence"][0]["evidence_class"] = "source_observed"
        errors = validate_bundle(bundle, self.schema)
        self.assertTrue(errors)

    def test_human_reported_evidence_requires_author_and_capture_method(self):
        bundle = self.load_example("human-reported-context.json")
        del bundle["evidence"][0]["payload"]["author"]
        self.assertTrue(validate_bundle(bundle, self.schema))


if __name__ == "__main__":
    unittest.main()
