from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from scripts.pilot_protocol import validate_pilot_case, validate_pilot_cohort, validate_pilot_protocol

ROOT = Path(__file__).resolve().parents[1]
CASE_SCHEMA = json.loads((ROOT / "schemas/strategic-pilot-case-v1.schema.json").read_text(encoding="utf-8"))
PROTOCOL_SCHEMA = json.loads((ROOT / "schemas/strategic-pilot-protocol-v1.schema.json").read_text(encoding="utf-8"))
CASE = json.loads((ROOT / "examples/strategic-pilot/case-template.json").read_text(encoding="utf-8"))
PROTOCOL = json.loads((ROOT / "examples/strategic-pilot/protocol-v1.json").read_text(encoding="utf-8"))


def approved_case(case, index):
    case = copy.deepcopy(case)
    repo_id = case["project"]["repository_refs"][0]["repository_id"]
    approval = case["maintainer_approved_change"]
    approval.update({
        "status":"observed","event_type":"pull_request_merged","event_at":"2026-12-27T09:00:00Z",
        "repository_ref":repo_id,"object_ref":f"pull-request:{index}","actor_ref_pseudonymous":f"actor:maintainer-{index}",
        "github_actor_role":"maintainer","actor_role_evidence_ref":f"permission:maintainer-{index}",
        "proposal_link_ref":case["p3"]["recommendation_ref"],"action_change_category":"action",
        "evidence_refs":[f"event:merge-{index}",case["p3"]["recommendation_ref"]]
    })
    return case


def complete_cohort():
    cases=[]
    stages=["exploration_validation","active_development_growth","maintenance_transition"]
    for i in range(12):
        case=copy.deepcopy(CASE)
        stage=stages[i//4]
        case["case_id"]=f"pilot-case:sample-project-{i+1:03d}"
        case["project"]["project_id"]=f"strategic-project:sample-{i+1:03d}"
        case["project"]["name"]=f"Synthetic Strategic Project {i+1}"
        case["project"]["lifecycle_stratum"]=stage
        case["project"]["repository_refs"][0]["repository_id"]=f"repo:{12345+i}"
        case["project"]["repository_refs"][0]["full_name"]=f"example/project-{i+1}"
        case["project"]["repository_refs"][1]["repository_id"]=f"repo:{20000+i}"
        case["project"]["repository_refs"][1]["full_name"]=f"example/shared-docs-{i+1}"
        case["project"]["mapping_evidence_refs"]=[f"ledger:map-{i+1}",f"user-side:map-{i+1}"]
        case["project"]["classification"]["evidence_refs"]=[f"ledger:stage-{i+1}",f"user-side:stage-{i+1}"]
        case["project"]["existing_user_side_evidence_refs"]=[f"user-side:objective-{i+1}"]
        case["sampling"]["sampling_order"]=i+1
        case["authorization"]["installation_ref"]=f"gateway-installation:{i+1}"
        case["evidence_sources"]["repository_evidence_refs"]=[f"repo:evidence-{i+1}"]
        case["evidence_sources"]["evidence_ledger_refs"]=[f"ledger:bundle-{i+1}"]
        case["evidence_sources"]["existing_user_side_evidence_refs"]=[f"user-side:objective-{i+1}"]
        case["baseline"]["evidence_bundle_ref"]=f"bundle:baseline-{i+1}"
        case["baseline"]["metrics"][0]["source_refs"]=[f"repo:metric-{i+1}"]
        case["baseline"]["metrics"][1]["source_refs"]=[f"repo:workflow-{i+1}"]
        for stage_name in ("p1","p2","p3"):
            case[stage_name]["artifact_ref"]=f"{stage_name}:case-{i+1}"
        case["p3"]["recommendation_ref"]=f"proposal:case-{i+1}"
        case["counterfactual"]["evidence_refs"]=[f"bundle:baseline-{i+1}"]
        case["review"]["reviewer_ref"]=f"internal:reviewer-{i+1}"
        if i<3:
            case=approved_case(case,i+1)
        cases.append(case)
    return cases


class StrategicPilotProtocolTests(unittest.TestCase):
    def test_schemas_and_frozen_fixtures_validate(self):
        Draft202012Validator.check_schema(CASE_SCHEMA)
        Draft202012Validator.check_schema(PROTOCOL_SCHEMA)
        Draft202012Validator(CASE_SCHEMA,format_checker=FormatChecker()).validate(CASE)
        Draft202012Validator(PROTOCOL_SCHEMA,format_checker=FormatChecker()).validate(PROTOCOL)
        self.assertEqual(validate_pilot_case(CASE),[])
        self.assertEqual(validate_pilot_protocol(PROTOCOL),[])

    def test_protocol_freezes_12_projects_three_strata_and_four_per_stratum(self):
        protocol=copy.deepcopy(PROTOCOL)
        protocol["sample_design"]["minimum_projects"]=10
        self.assertTrue(validate_pilot_protocol(protocol))
        protocol=copy.deepcopy(PROTOCOL)
        protocol["lifecycle_strata"].pop()
        self.assertTrue(validate_pilot_protocol(protocol))

    def test_only_read_only_app_installation_and_no_manual_owner_input(self):
        self.assertFalse(PROTOCOL["owner_interaction_contract"]["manual_data_entry_required"])
        self.assertEqual(PROTOCOL["owner_interaction_contract"]["only_owner_action"],"install_read_only_github_app")
        case=copy.deepcopy(CASE)
        case["authorization"]["permission_mode"]="write"
        self.assertTrue(validate_pilot_case(case))
        case=copy.deepcopy(CASE)
        case["evidence_sources"]["new_manual_owner_input_used"]=True
        self.assertTrue(validate_pilot_case(case))

    def test_openstrategist_project_id_is_excluded(self):
        case=copy.deepcopy(CASE)
        case["project"]["project_id"]="project-openstrategist-demo"
        self.assertTrue(any("excluded from the Gate 1 cohort" in e for e in validate_pilot_case(case)))

    def test_openstrategist_repository_mapping_is_excluded(self):
        case=copy.deepcopy(CASE)
        case["project"]["repository_refs"][0]["full_name"]="mojtaba-arvin/openstrategist"
        self.assertTrue(any("excluded from the Gate 1 cohort" in e for e in validate_pilot_case(case)))

    def test_project_is_not_a_repository_and_mapping_is_explicit(self):
        case=copy.deepcopy(CASE)
        case["project"]["project_id"]=case["project"]["repository_refs"][0]["repository_id"]
        self.assertTrue(any("must not be equated" in e for e in validate_pilot_case(case)))
        case=copy.deepcopy(CASE)
        case["project"]["mapping_status"]="unresolved"
        self.assertTrue(any("mapping" in e for e in validate_pilot_case(case)))

    def test_private_or_inactive_repositories_are_excluded(self):
        case=copy.deepcopy(CASE)
        case["project"]["repository_refs"][0]["visibility"]="private"
        self.assertTrue(validate_pilot_case(case))
        case=copy.deepcopy(CASE)
        case["sampling"]["activity_age_days"]=15
        self.assertTrue(validate_pilot_case(case))

    def test_registration_and_baseline_precede_p1(self):
        case=copy.deepcopy(CASE)
        case["pre_registration"]["registered_at"]="2026-12-27T09:00:00Z"
        self.assertTrue(any("chronological" in e for e in validate_pilot_case(case)))
        case=copy.deepcopy(CASE)
        case["baseline"]["captured_at"]="2026-12-26T10:00:00Z"
        self.assertTrue(any("before P1" in e for e in validate_pilot_case(case)))

    def test_p2_without_defensible_hypothesis_requires_evidence_gathering_nba(self):
        case=copy.deepcopy(CASE)
        case["p2"]["hypothesis_status"]="no_defensible_hypothesis"
        case["p3"]["action_category"]="prioritize"
        self.assertTrue(any("must gather objective-linked evidence" in e for e in validate_pilot_case(case)))

    def test_counterfactual_is_recorded_before_review_without_owner_input(self):
        case=copy.deepcopy(CASE)
        case["counterfactual"]["owner_input_used"]=True
        self.assertTrue(validate_pilot_case(case))
        case=copy.deepcopy(CASE)
        case["counterfactual"]["recorded_at"]="2026-12-27T12:00:00Z"
        self.assertTrue(any("before review" in e for e in validate_pilot_case(case)))

    def test_maintainer_approval_requires_traceable_github_event_and_p3_link(self):
        case=copy.deepcopy(CASE)
        case["maintainer_approved_change"]["status"]="observed"
        self.assertTrue(validate_pilot_case(case))
        case=approved_case(CASE,1)
        case["maintainer_approved_change"]["manual_confirmation_used"]=True
        self.assertTrue(validate_pilot_case(case))

    def test_decision_quality_and_outcome_quality_are_separate(self):
        self.assertEqual({x["dimension"] for x in CASE["review"]["decision_quality_dimensions"]},{
            "objective_alignment","evidence_grounding","serious_alternatives","uncertainty_calibration","reversibility_and_risk"
        })
        self.assertEqual(CASE["outcome"]["quality_dimensions"],[])

    def test_missing_baseline_or_counterfactual_cannot_complete_cycle(self):
        case=copy.deepcopy(CASE)
        case["baseline"].update({"status":"missing","captured_at":None,"evidence_bundle_ref":None,"measurement_method_id":None,"metrics":[],"missingness_reason":"No pre-P1 baseline is available."})
        case["counterfactual"].update({"status":"missing","recorded_at":None,"scenario":None,"expected_action_without_openstrategist":None,"evidence_refs":[],"missingness_reason":"No defensible counterfactual can be recorded from existing evidence."})
        errors=validate_pilot_case(case)
        self.assertTrue(any("baseline" in e for e in errors))
        self.assertTrue(any("counterfactual" in e or "review" in e for e in errors))

    def test_cohort_requires_12_projects_three_strata_and_three_maintainer_changes(self):
        cases=complete_cohort()
        self.assertEqual(validate_pilot_cohort(cases),[])
        self.assertTrue(any("12 distinct" in e for e in validate_pilot_cohort(cases[:11])))
        fewer=complete_cohort()
        for case in fewer[2:]:
            case["maintainer_approved_change"].update({"status":"not_observed","event_type":"none","event_at":None,"repository_ref":None,"object_ref":None,"actor_ref_pseudonymous":None,"github_actor_role":"unknown","actor_role_evidence_ref":None,"proposal_link_ref":None,"evidence_refs":[]})
        self.assertTrue(any("three distinct projects" in e for e in validate_pilot_cohort(fewer)))

    def test_gate1_never_claims_causality_or_business_outcomes(self):
        case=copy.deepcopy(CASE)
        case["outcome"]["causal_claim"]=True
        self.assertTrue(validate_pilot_case(case))
        case=copy.deepcopy(CASE)
        case["outcome"]["business_outcome_claim"]=True
        self.assertTrue(validate_pilot_case(case))


if __name__=="__main__":
    unittest.main()
