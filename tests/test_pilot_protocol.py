from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from scripts.pilot_protocol import validate_pilot_case

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "schemas/strategic-pilot-case-v1.schema.json").read_text(encoding="utf-8"))
PROTOCOL_SCHEMA = json.loads((ROOT / "schemas/strategic-pilot-protocol-v1.schema.json").read_text(encoding="utf-8"))
PROTOCOL = json.loads((ROOT / "examples/strategic-pilot/protocol-v1.json").read_text(encoding="utf-8"))
EXAMPLE = json.loads((ROOT / "examples/strategic-pilot/case-template.json").read_text(encoding="utf-8"))


class StrategicPilotProtocolTests(unittest.TestCase):
    def test_schema_is_valid_and_example_conforms(self):
        Draft202012Validator.check_schema(SCHEMA)
        Draft202012Validator.check_schema(PROTOCOL_SCHEMA)
        Draft202012Validator(SCHEMA, format_checker=FormatChecker()).validate(EXAMPLE)
        Draft202012Validator(PROTOCOL_SCHEMA, format_checker=FormatChecker()).validate(PROTOCOL)
        self.assertEqual(validate_pilot_case(EXAMPLE), [])

    def test_material_change_requires_maintainer_confirmation(self):
        case = copy.deepcopy(EXAMPLE)
        case["decision"]["maintainer_confirmed"] = False
        self.assertTrue(validate_pilot_case(case))

    def test_retrospective_baseline_is_rejected(self):
        case = copy.deepcopy(EXAMPLE)
        case["baseline"]["captured_at"] = "2026-12-06T09:00:00Z"
        self.assertTrue(any("baseline" in error for error in validate_pilot_case(case)))

    def test_retrospective_counterfactual_is_rejected(self):
        case = copy.deepcopy(EXAMPLE)
        case["counterfactual"]["recorded_at"] = "2026-12-06T09:00:00Z"
        self.assertTrue(any("counterfactual" in error for error in validate_pilot_case(case)))

    def test_supported_contribution_requires_baseline_and_counterfactual(self):
        case = copy.deepcopy(EXAMPLE)
        case["baseline"].update({"status":"missing","captured_at":None,"captured_before_review":False,
                                 "measurement_method_id":None,"indicators":[],"missingness_reason":"No valid pre-intervention measure."})
        case["outcome"].update({"classification":"supported_contribution","attribution":"high"})
        self.assertTrue(validate_pilot_case(case))

    def test_consent_scope_and_quality_ratings_require_evidence(self):
        case = copy.deepcopy(EXAMPLE)
        case["consent"]["scope_ref"] = ""
        self.assertTrue(validate_pilot_case(case) or any("consent" in str(error) for error in Draft202012Validator(SCHEMA, format_checker=FormatChecker()).iter_errors(case)))
        case = copy.deepcopy(EXAMPLE)
        del case["decision"]["quality"]["dimensions"][0]["evidence_refs"]
        self.assertTrue(validate_pilot_case(case))

    def test_unclassified_candidate_cannot_be_enrolled(self):
        case = copy.deepcopy(EXAMPLE)
        case["project"]["lifecycle_stratum"] = "classification_unresolved"
        case["project"]["classification"]["basis"] = "unclassified_pending_evidence"
        self.assertTrue(any("unclassified" in error for error in validate_pilot_case(case)))

    def test_unenrolled_case_is_not_a_completed_pilot(self):
        case = copy.deepcopy(EXAMPLE)
        case["sampling"]["decision"] = "declined"
        case["consent"]["status"] = "declined"
        self.assertEqual(validate_pilot_case(case), [])


if __name__ == "__main__":
    unittest.main()
