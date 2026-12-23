from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from scripts.pilot_protocol import validate_pilot_case, validate_pilot_protocol

ROOT = Path(__file__).resolve().parents[1]
CASE_SCHEMA = json.loads((ROOT / "schemas/strategic-pilot-case-v1.schema.json").read_text(encoding="utf-8"))
PROTOCOL_SCHEMA = json.loads((ROOT / "schemas/strategic-pilot-protocol-v1.schema.json").read_text(encoding="utf-8"))
CASE = json.loads((ROOT / "examples/strategic-pilot/case-template.json").read_text(encoding="utf-8"))
PROTOCOL = json.loads((ROOT / "examples/strategic-pilot/protocol-v1.json").read_text(encoding="utf-8"))


def observed_case():
    case = copy.deepcopy(CASE)
    case["outcome"].update({
        "status": "observed", "window_start": "2026-12-29T00:00:00Z",
        "window_end": "2027-01-05T00:00:00Z", "classification": "supported_contribution",
        "attribution": "medium", "incremental_effect_eligible": True,
        "measurement_method_id": "method:activation-v1",
        "indicators": [{
            "indicator_id": "activation-rate", "unit": "percent", "value": 35,
            "sample_size": 10, "cohort": "pilot cohort",
            "measurement_method_id": "method:activation-v1",
            "window_start": "2026-12-29T00:00:00Z", "window_end": "2027-01-05T00:00:00Z",
            "result": "partially_met", "evidence_refs": ["followup:activation-001"]
        }],
        "quality_scored_at": "2027-01-06T09:00:00Z", "quality_scorer_ref": "reviewer:sample",
        "quality_dimensions": [
            {"dimension":"target_attainment","rating":"partial","rationale":"The declared target was only partly reached.","evidence_refs":["followup:activation-001"]},
            {"dimension":"measurement_quality","rating":"adequate","rationale":"The same cohort and method were used.","evidence_refs":["followup:activation-001"]},
            {"dimension":"implementation_fidelity","rating":"adequate","rationale":"The bounded test was delivered as planned.","evidence_refs":["execution:pilot-test"]},
            {"dimension":"unintended_effects","rating":"adequate","rationale":"No material unintended effect was observed.","evidence_refs":["followup:activation-001"]},
            {"dimension":"durability","rating":"partial","rationale":"The observation window is short.","evidence_refs":["followup:activation-001"]}
        ],
        "implementation_fidelity":"high","unintended_effects":[],
        "attribution_checks":{"temporal_precedence":True,"comparable_measurement":True,"counterfactual_recorded":True,"confounders_assessed":True,"independent_corroboration":False},
        "evidence_refs":["followup:activation-001"],"rationale":"A bounded contribution is plausible; independent corroboration remains incomplete."
    })
    return case


class StrategicPilotProtocolTests(unittest.TestCase):
    def test_schemas_and_frozen_fixtures_validate(self):
        Draft202012Validator.check_schema(CASE_SCHEMA)
        Draft202012Validator.check_schema(PROTOCOL_SCHEMA)
        Draft202012Validator(CASE_SCHEMA,format_checker=FormatChecker()).validate(CASE)
        Draft202012Validator(PROTOCOL_SCHEMA,format_checker=FormatChecker()).validate(PROTOCOL)
        self.assertEqual(validate_pilot_case(CASE),[])
        self.assertEqual(validate_pilot_protocol(PROTOCOL),[])

    def test_protocol_freezes_three_strata_and_four_per_stratum(self):
        protocol=copy.deepcopy(PROTOCOL)
        protocol["sample_design"]["quota_per_stratum"]=3
        self.assertTrue(validate_pilot_protocol(protocol))

    def test_registration_precedes_screening_and_selection(self):
        case=copy.deepcopy(CASE)
        case["pre_registration"]["registered_at"]="2026-12-26T09:00:00Z"
        self.assertTrue(any("chronological" in e for e in validate_pilot_case(case)))

    def test_confidence_change_alone_is_not_material(self):
        case=copy.deepcopy(CASE)
        case["decision"]["before"]={**case["decision"]["after"],"confidence":0.45}
        case["decision"]["change_categories"]=[]
        case["decision"]["material_change"]=False
        self.assertEqual(validate_pilot_case(case),[])

    def test_material_change_categories_match_before_after_fields(self):
        case=copy.deepcopy(CASE)
        case["decision"]["change_categories"]=[]
        self.assertTrue(any("categories" in e for e in validate_pilot_case(case)))

    def test_material_change_requires_maintainer_confirmation(self):
        case=copy.deepcopy(CASE)
        case["decision"]["maintainer_confirmed"]=False
        self.assertTrue(validate_pilot_case(case))

    def test_missing_baseline_or_counterfactual_is_not_incrementally_eligible(self):
        case=copy.deepcopy(CASE)
        case["baseline"].update({"status":"missing","captured_at":None,"captured_before_review":False,"measurement_method_id":None,"indicators":[],"missingness_reason":"No valid pre-intervention measure exists."})
        case["counterfactual"].update({"status":"missing","recorded_at":None,"before_review":False,"maintainer_ref":None,"expected_action":None,"rationale":None,"expected_outcome":None,"evidence_refs":[],"missingness_reason":"No pre-review counterfactual exists."})
        case["outcome"].update({"status":"missing","classification":"not_attributable","attribution":"not_attributable","incremental_effect_eligible":False,"missingness_reason":"Baseline and counterfactual are unavailable."})
        self.assertEqual(validate_pilot_case(case),[])

    def test_non_repository_evidence_requires_consent(self):
        case=copy.deepcopy(CASE)
        case["consent"]["status"]="declined"
        self.assertTrue(any("consent" in e for e in validate_pilot_case(case)))

    def test_followup_uses_same_measurement_method_and_cohort(self):
        case=observed_case()
        case["outcome"]["measurement_method_id"]="method:changed"
        case["outcome"]["indicators"][0]["measurement_method_id"]="method:changed"
        self.assertTrue(any("measurement method" in e for e in validate_pilot_case(case)))
        case=observed_case()
        case["outcome"]["indicators"][0]["cohort"]="different cohort"
        self.assertTrue(any("cohort" in e for e in validate_pilot_case(case)))

    def test_outcome_quality_is_scored_after_horizon(self):
        case=observed_case()
        case["outcome"]["quality_scored_at"]="2027-01-02T09:00:00Z"
        self.assertTrue(any("after the declared outcome window" in e for e in validate_pilot_case(case)))

    def test_high_attribution_requires_all_checks(self):
        case=observed_case()
        case["outcome"]["attribution"]="high"
        self.assertTrue(any("high attribution" in e for e in validate_pilot_case(case)))

    def test_declined_candidate_cannot_have_completed_cycle(self):
        case=copy.deepcopy(CASE)
        case["sampling"]["decision"]="declined"
        case["consent"]["status"]="declined"
        case["protocol_cycle"].update({"status":"not_run","started_at":None,"completed_at":None})
        self.assertEqual(validate_pilot_case(case),[])


if __name__=="__main__":
    unittest.main()
