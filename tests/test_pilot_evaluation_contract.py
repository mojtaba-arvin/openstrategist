import copy
import json
import unittest
from datetime import datetime
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker


ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "schemas" / "pilot-evaluation-case-v1.schema.json"
EXAMPLE_PATH = ROOT / "examples" / "pilot-evaluation" / "pilot-evaluation-case-v1.json"
CRITERIA = {
    "objective_alignment", "evidence_use", "alternatives",
    "uncertainty_assumptions", "risk_reversibility", "testability_review",
}


class PilotEvaluationContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(cls.schema)
        cls.validator = Draft202012Validator(cls.schema, format_checker=FormatChecker())
        cls.example = json.loads(EXAMPLE_PATH.read_text(encoding="utf-8"))

    def errors(self, record):
        return list(self.validator.iter_errors(record))

    def test_schema_is_valid_draft_2020_12(self):
        Draft202012Validator.check_schema(self.schema)

    def test_representative_case_validates(self):
        self.assertEqual(self.errors(self.example), [])

    def test_baseline_and_counterfactual_precede_protocol_review(self):
        review = datetime.fromisoformat(self.example["protocol_review"]["started_at"].replace("Z", "+00:00"))
        baseline = datetime.fromisoformat(self.example["baseline"]["captured_at"].replace("Z", "+00:00"))
        counterfactual = datetime.fromisoformat(self.example["counterfactual"]["recorded_at"].replace("Z", "+00:00"))
        self.assertLess(baseline, review)
        self.assertLess(counterfactual, review)

    def test_quality_criteria_are_complete_unique_and_not_aggregated(self):
        quality = self.example["decision_quality"]
        self.assertEqual({item["criterion"] for item in quality["criteria"]}, CRITERIA)
        self.assertNotIn("total_score", quality)
        self.assertNotIn("outcome", quality)
        self.assertIn("status", self.example["outcome"])

    def test_material_change_cannot_use_no_change_classification(self):
        invalid = copy.deepcopy(self.example)
        invalid["decision"]["change_classification"] = "no_material_change"
        self.assertTrue(self.errors(invalid))

    def test_unknown_fields_are_rejected(self):
        invalid = copy.deepcopy(self.example)
        invalid["decision"]["execution_authorized"] = True
        self.assertTrue(self.errors(invalid))

    def test_unresolved_stratum_cannot_enter_evaluable_cohort(self):
        invalid = copy.deepcopy(self.example)
        invalid["project"]["lifecycle_stratum"] = "classification_unresolved"
        self.assertTrue(self.errors(invalid))


if __name__ == "__main__":
    unittest.main()
