from __future__ import annotations

import copy
import hashlib
import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from scripts.execution_controller import ExecutionPlanError, build_owner_delegated_execution_record
from scripts.pilot_protocol import validate_pilot_case, validate_pilot_cohort, validate_pilot_protocol

ROOT = Path(__file__).resolve().parents[1]
CASE_SCHEMA = json.loads((ROOT / "schemas/strategic-pilot-case-v1.schema.json").read_text(encoding="utf-8"))
PROTOCOL_SCHEMA = json.loads((ROOT / "schemas/strategic-pilot-protocol-v1.schema.json").read_text(encoding="utf-8"))
CASE = json.loads((ROOT / "examples/strategic-pilot/case-template.json").read_text(encoding="utf-8"))
PROTOCOL = json.loads((ROOT / "examples/strategic-pilot/protocol-v1.json").read_text(encoding="utf-8"))
CASE_SCHEMA_V12 = json.loads((ROOT / "schemas/strategic-pilot-case-v1.2.schema.json").read_text(encoding="utf-8"))
PROTOCOL_SCHEMA_V12 = json.loads((ROOT / "schemas/strategic-pilot-protocol-v1.2.schema.json").read_text(encoding="utf-8"))
DECISION_SCHEMA_V12 = json.loads((ROOT / "schemas/decision-record-v1.2.schema.json").read_text(encoding="utf-8"))
EXECUTION_SCHEMA_V12 = json.loads((ROOT / "schemas/execution-record-v1.2.schema.json").read_text(encoding="utf-8"))
CASE_V12 = json.loads((ROOT / "examples/strategic-pilot/case-template-v1.2.json").read_text(encoding="utf-8"))
PROTOCOL_V12 = json.loads((ROOT / "examples/strategic-pilot/protocol-v1.2.json").read_text(encoding="utf-8"))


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


def complete_cohort_v12():
    cases = []
    decisions = {}
    executions = {}
    stages = ["exploration_validation", "active_development_growth", "maintenance_transition"]
    for i in range(12):
        case = copy.deepcopy(CASE_V12)
        project_id = f"strategic-project:gate1-{i+1:03d}"
        repository_id = 12345 + i
        repository_full_name = f"mojtaba-arvin/sample-project-{i+1}"
        project_slug = f"project-{i+1:03d}"
        proposal_id = f"decision-proposal:sha256:{'b' * 64}"
        selected_option_id = f"maintenance-option-{i+1:03d}"
        contract_ref = f"contract:{project_id}:delivery-throughput"
        contract = {"indicator_id":"delivery-throughput","metric":"Merged pull requests in the registered measurement window","unit":"count","source_resource_id":f"github:repository:{repository_id}"}
        contract_sha = hashlib.sha256(json.dumps(contract,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode("utf-8")).hexdigest()
        case["case_id"] = f"pilot-case:gate1-{i+1:03d}"
        case["project"]["project_id"] = project_id
        case["project"]["name"] = f"Synthetic Gate 1 Project {i+1}"
        case["project"]["lifecycle_stratum"] = stages[i // 4]
        case["project"]["repository_refs"][0].update({"repository_id":str(repository_id),"full_name":repository_full_name})
        case["project"]["repository_refs"][1].update({"repository_id":str(20000+i),"full_name":f"mojtaba-arvin/shared-docs-{i+1}"})
        case["project"]["mapping_evidence_refs"] = [f"ledger:map-{i+1}",f"user-side:map-{i+1}"]
        case["project"]["classification"]["evidence_refs"] = [f"ledger:stage-{i+1}",f"user-side:stage-{i+1}"]
        case["project"]["existing_user_side_evidence_refs"] = [f"user-side:objective-{i+1}"]
        case["sampling"]["sampling_order"] = i + 1
        case["authorization"]["installation_ref"] = f"gateway-installation:{i+1}"
        case["authorization"]["project_scope"].update({"project_id":project_id,"repository_id":repository_id,"full_name":repository_full_name})
        case["evidence_sources"]["repository_evidence_refs"] = [f"repo:evidence-{i+1}"]
        case["evidence_sources"]["evidence_ledger_refs"] = [f"ledger:bundle-{i+1}"]
        case["evidence_sources"]["existing_user_side_evidence_refs"] = [f"user-side:objective-{i+1}"]
        case["baseline"]["evidence_bundle_ref"] = f"bundle:baseline-{i+1}"
        case["baseline"]["metrics"][0]["source_refs"] = [f"repo:metric-{i+1}"]
        case["baseline"]["metrics"][1]["source_refs"] = [f"repo:workflow-{i+1}"]
        for stage_name in ("p1","p2","p3"):
            case[stage_name]["artifact_ref"] = f"{stage_name}:gate1-{i+1}"
        if i < 3:
            case["p2"].update({
                "hypothesis_status":"defensible",
                "falsification_test_ref":f"falsification:gate1-{i+1:03d}",
            })
        case["p3"].update({
            "recommendation_ref":f"proposal:{proposal_id}",
            "proposal_id":proposal_id,
            "selected_option_id":selected_option_id,
            "action_category":"maintenance" if i < 3 else "gather-objective-linked-evidence",
            "action_class":"maintenance" if i < 3 else None,
            "repository_id":repository_id,
            "repository_full_name":repository_full_name,
            "measurement_contract_ref":contract_ref,
            "measurement_contract_sha256":contract_sha,
        })
        case["counterfactual"]["evidence_refs"] = [f"bundle:baseline-{i+1}"]
        case["review"]["reviewer_ref"] = f"internal:reviewer-{i+1}"
        case["owner_delegated_execution"].update({
            "project_id":project_id,
            "repository_id":repository_id,
            "repository_full_name":repository_full_name,
        })
        if i < 3:
            decision_id = f"decision:gate1:{project_slug}"
            execution_id = f"execution:gate1:{project_slug}"
            decision_ref = f"data/decision-records/{project_slug}-decision.json"
            execution_ref = f"data/executions/ledger.json#{execution_id}"
            event_at = "2026-12-27T09:30:00Z"
            head_sha = "c" * 40
            merge_sha = "d" * 40
            pr_number = 101 + i
            pr_url = f"https://github.com/{repository_full_name}/pull/{pr_number}"
            case["p3"].update({
                "decision_record_ref":decision_ref,
                "execution_record_ref":execution_ref,
            })
            case["owner_delegated_execution"].update({
                "status":"executed",
                "decision_record_ref":decision_ref,
                "execution_record_ref":execution_ref,
                "allowed_action_class":"maintenance",
                "action":"pull_request.merge",
                "target_repo_write_performed":True,
                "event_type":"pull_request_merged",
                "event_at":event_at,
                "pull_request_number":pr_number,
                "pull_request_url":pr_url,
                "head_sha":head_sha,
                "merge_sha":merge_sha,
                "checks_passed":True,
                "evidence_refs":[f"pr:{pr_number}",f"merge:{merge_sha}"],
                "stop_or_rollback_status":"not_required",
                "limitation":None,
            })
            decision = {
                "schema_version":"1.2",
                "decision_id":decision_id,
                "proposal_id":proposal_id,
                "proposal_version":1,
                "project_id":project_id,
                "disposition":"accepted",
                "owner_status":"assigned",
                "decision_owner":{"actor_id":"6056661","role":"repository_owner"},
                "recorded_at":"2026-12-25T10:00:00Z",
                "decision_at":"2026-12-25T10:00:00Z",
                "rationale":"Owner-delegated, bounded maintenance action selected from the exact current proposal.",
                "selected_option_id":selected_option_id,
                "modification_summary":None,
                "rejected_alternatives":[],
                "dissent":[],
                "override_of":None,
                "review_trigger":{"kind":"event","description":"Reassess after the registered measurement window.","owner_ref":"mojtaba-arvin","target_at":None},
                "authorization_refs":["data/projects/gate1-cohort-v1.json#delegation","docs/strategy/pilot-evaluation-contract-v1.2-amendment.md"],
                "evidence_refs":[proposal_id,contract_ref],
                "not_reviewed_reason":None,
                "repository_scope":{"repository_id":repository_id,"full_name":repository_full_name,"default_branch":"main","visibility":"public","relationship":"primary","project_id":project_id},
                "allowed_action_class":"maintenance",
                "measurement_contract_ref":contract_ref,
                "measurement_contract_sha256":contract_sha,
                "delegation_ref":"data/projects/gate1-cohort-v1.json#delegation",
                "delegation_version":"1.2",
                "policy_id":"openstrategist-owner-portfolio-gate1",
                "policy_version":"1.2",
                "execution_bounds":{
                    "max_files_per_pr":20,"max_lines_per_pr":500,"max_changes_per_cycle":3,
                    "max_prs_per_cycle":2,"max_prs_per_project":1,"max_concurrent_projects":2,
                    "auto_merge_after_checks":True,"require_all_checks_success":True,
                    "require_review_threads_resolved":True,
                    "allowed_paths":["src/**","tests/**","docs/**"],
                    "prohibited_operations":["direct_main_write","force_push","admin_override","secret_access"],
                    "stop_conditions":["required_check_failed","review_thread_unresolved","scope_exceeded"],
                },
            }
            execution = {
                "schema_version":"1.2",
                "execution_id":execution_id,
                "decision_id":decision_id,
                "proposal_id":proposal_id,
                "policy_id":"openstrategist-owner-portfolio-gate1",
                "policy_version":"1.2",
                "actor":{"id":6081322,"login":"mojtaba-repository-automation[bot]"},
                "repository_id":repository_id,
                "repository_full_name":repository_full_name,
                "action":"pull_request.merge",
                "request_id":f"gate1-request-{i+1}",
                "gateway_request_id":f"gate1-request-{i+1}",
                "idempotency_key":f"gate1-request-{i+1}",
                "input_evidence_ids":[f"evidence:baseline:{i+1}"],
                "source_sha":head_sha,
                "base_sha":"b" * 40,
                "head_sha":head_sha,
                "merge_sha":merge_sha,
                "changed_paths":["src/maintenance.py","tests/test_maintenance.py"],
                "checks":[{"name":"ci","status":"completed","conclusion":"success","run_id":9000+i,"html_url":f"https://github.com/{repository_full_name}/actions/runs/{9000+i}","head_sha":head_sha}],
                "timestamp":event_at,
                "result":{"status":"success","pull_request_number":pr_number,"pull_request_url":pr_url,"merge_sha":merge_sha},
                "disposition":"executed",
                "stop_or_rollback_status":"not_required",
                "project_id":project_id,
                "measurement_contracts":[contract],
                "hypothesis_ids":[f"hypothesis:gate1:{project_slug}"],
                "decision_record_ref":decision_ref,
                "delegation_ref":"data/projects/gate1-cohort-v1.json#delegation",
                "action_class":"maintenance",
                "measurement_contract_ref":contract_ref,
                "measurement_contract_sha256":contract_sha,
                "target_repo_write_performed":True,
                "event_type":"pull_request_merged",
                "event_at":event_at,
                "pull_request_number":pr_number,
                "pull_request_url":pr_url,
                "checks_passed":True,
            }
            decisions[decision_ref] = decision
            executions[execution_id] = execution
        cases.append(case)
    return cases, decisions, executions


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

    def test_v1_2_schemas_and_frozen_fixtures_validate(self):
        for schema in (CASE_SCHEMA_V12, PROTOCOL_SCHEMA_V12, DECISION_SCHEMA_V12, EXECUTION_SCHEMA_V12):
            Draft202012Validator.check_schema(schema)
        Draft202012Validator(CASE_SCHEMA_V12,format_checker=FormatChecker()).validate(CASE_V12)
        Draft202012Validator(PROTOCOL_SCHEMA_V12,format_checker=FormatChecker()).validate(PROTOCOL_V12)
        self.assertEqual(validate_pilot_case(CASE_V12),[])
        self.assertEqual(validate_pilot_protocol(PROTOCOL_V12),[])
        self.assertTrue(PROTOCOL_V12["p1_p2_p3_contract"]["target_repository_write_allowed"])
        self.assertTrue(PROTOCOL_V12["material_decision_change"]["target_repo_write_by_openstrategist"])
        self.assertTrue(any("owner-delegated P3 repository actions through Gateway" in item for item in PROTOCOL_V12["inference_limits"]))
        self.assertFalse(any("does not execute decisions" in item for item in PROTOCOL_V12["inference_limits"]))

    def test_v1_2_requires_owner_delegation_not_manual_maintainer_approval(self):
        cases, decisions, executions = complete_cohort_v12()
        self.assertEqual(cases[0]["maintainer_approved_change"]["status"],"pending")
        self.assertTrue(cases[0]["owner_delegated_execution"]["target_repo_write_performed"])
        self.assertEqual(validate_pilot_cohort(cases,decisions,executions),[])
        bad=copy.deepcopy(cases[0])
        bad["authorization"]["target_repo_write_allowed"]=False
        self.assertTrue(validate_pilot_case(bad))
        bad=copy.deepcopy(cases[0])
        bad["owner_delegated_execution"]["allowed_action_class"]="release"
        self.assertTrue(validate_pilot_case(bad))

    def test_v1_2_cohort_requires_three_distinct_linked_owner_delegated_executions(self):
        cases, decisions, executions = complete_cohort_v12()
        self.assertEqual(validate_pilot_cohort(cases,decisions,executions),[])
        self.assertTrue(any("three distinct projects" in error for error in validate_pilot_cohort(cases[3:],decisions,executions)))
        self.assertTrue(any("Decision Records and Execution Ledger" in error for error in validate_pilot_cohort(cases, None, None)))

    def test_v1_2_cross_record_repository_proposal_and_merge_bindings_are_exact(self):
        cases, decisions, executions = complete_cohort_v12()
        decision_ref=cases[0]["owner_delegated_execution"]["decision_record_ref"]
        execution_id=cases[0]["owner_delegated_execution"]["execution_record_ref"].split("#",1)[1]
        bad_decisions=copy.deepcopy(decisions)
        bad_decisions[decision_ref]["repository_scope"]["repository_id"] += 1
        self.assertTrue(any("repository scope" in error for error in validate_pilot_cohort(cases,bad_decisions,executions)))
        bad_executions=copy.deepcopy(executions)
        bad_executions[execution_id]["merge_sha"]="e"*40
        self.assertTrue(any("merge_sha" in error for error in validate_pilot_cohort(cases,decisions,bad_executions)))
        bad_decisions=copy.deepcopy(decisions)
        bad_decisions[decision_ref]["selected_option_id"]="different-option"
        self.assertTrue(any("selected-option" in error for error in validate_pilot_cohort(cases,bad_decisions,executions)))

    def test_owner_delegated_execution_record_builder_enforces_contract_and_change_bounds(self):
        cases, decisions, _ = complete_cohort_v12()
        case = cases[0]
        decision_ref = case["owner_delegated_execution"]["decision_record_ref"]
        decision = copy.deepcopy(decisions[decision_ref])
        contract = {
            "indicator_id":"delivery-throughput",
            "metric":"Merged pull requests in the registered measurement window",
            "unit":"count",
            "source_resource_id":f"github:repository:{case['owner_delegated_execution']['repository_id']}",
        }
        contract_sha = hashlib.sha256(json.dumps(contract,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode("utf-8")).hexdigest()
        contract_ref = f"contract:{case['project']['project_id']}:delivery-throughput"
        decision["measurement_contract_ref"] = contract_ref
        decision["measurement_contract_sha256"] = contract_sha
        record = build_owner_delegated_execution_record(
            decision,
            decision_record_ref=decision_ref,
            repository={"id":case["owner_delegated_execution"]["repository_id"],"full_name":case["owner_delegated_execution"]["repository_full_name"],"default_branch":"main","visibility":"public"},
            actor={"id":6081322,"login":"mojtaba-repository-automation[bot]"},
            action="pull_request.merge",
            request_id="gate1-test-request-001",
            event_type="pull_request_merged",
            event_at="2026-12-27T09:30:00Z",
            source_sha="c"*40,
            base_sha="b"*40,
            head_sha="c"*40,
            merge_sha="d"*40,
            changed_paths=["src/maintenance.py","tests/test_maintenance.py"],
            changed_lines=120,
            checks=[{"name":"ci","status":"completed","conclusion":"success","run_id":9001,"html_url":"https://github.com/mojtaba-arvin/sample-project/actions/runs/9001","head_sha":"c"*40}],
            input_evidence_ids=["evidence:baseline:001"],
            hypothesis_ids=["hypothesis:gate1:project-001"],
            measurement_contracts=[contract],
            pull_request_number=101,
            pull_request_url="https://github.com/mojtaba-arvin/sample-project/pull/101",
            result={"status":"success","review_threads_resolved":True,"admin_override":False,"direct_main_write":False,"required_checks_verified":True,"auto_merge_enabled":True,"base_branch":"main"},
        )
        self.assertEqual(record["schema_version"],"1.2")
        self.assertTrue(record["target_repo_write_performed"])
        stable_execution_id = "execution:sha256:" + "f" * 64
        replay = build_owner_delegated_execution_record(
            decision,
            decision_record_ref=decision_ref,
            repository={"id":case["owner_delegated_execution"]["repository_id"],"full_name":case["owner_delegated_execution"]["repository_full_name"],"default_branch":"main","visibility":"public"},
            actor={"id":6081322,"login":"mojtaba-repository-automation[bot]"},
            action="pull_request.merge",
            request_id="stable-gate1-idempotency-key",
            event_type="pull_request_merged",
            event_at="2026-12-27T09:30:00Z",
            source_sha="c"*40,
            base_sha="b"*40,
            head_sha="c"*40,
            merge_sha="d"*40,
            changed_paths=["src/maintenance.py","tests/test_maintenance.py"],
            changed_lines=120,
            checks=[{"name":"ci","status":"completed","conclusion":"success","run_id":9001,"html_url":"https://github.com/mojtaba-arvin/sample-project/actions/runs/9001","head_sha":"c"*40}],
            input_evidence_ids=["evidence:baseline:001"],
            hypothesis_ids=["hypothesis:gate1:project-001"],
            measurement_contracts=[contract],
            pull_request_number=101,
            pull_request_url="https://github.com/mojtaba-arvin/sample-project/pull/101",
            result={"status":"success","review_threads_resolved":True,"admin_override":False,"direct_main_write":False,"required_checks_verified":True,"auto_merge_enabled":True,"base_branch":"main","cycle_id":"gate1-cycle-20261225-01"},
            execution_id=stable_execution_id,
            gateway_request_id="gateway-consumer-request-12345678",
        )
        self.assertEqual(replay["execution_id"], stable_execution_id)
        self.assertEqual(replay["request_id"], "stable-gate1-idempotency-key")
        self.assertEqual(replay["gateway_request_id"], "gateway-consumer-request-12345678")
        with self.assertRaises(ExecutionPlanError):
            build_owner_delegated_execution_record(
                decision,
                decision_record_ref=decision_ref,
                repository={"id":case["owner_delegated_execution"]["repository_id"],"full_name":case["owner_delegated_execution"]["repository_full_name"],"default_branch":"main","visibility":"public"},
                actor={"id":6081322,"login":"mojtaba-repository-automation[bot]"},
                action="pull_request.merge",
                request_id="gate1-test-request-002",
                event_type="pull_request_merged",
                event_at="2026-12-27T09:30:00Z",
                source_sha="c"*40,
                base_sha="b"*40,
                head_sha="c"*40,
                merge_sha="d"*40,
                changed_paths=["src/maintenance.py"],
                changed_lines=501,
                checks=[{"name":"ci","status":"completed","conclusion":"success","run_id":9002,"html_url":"https://github.com/mojtaba-arvin/sample-project/actions/runs/9002","head_sha":"c"*40}],
                input_evidence_ids=["evidence:baseline:001"],
                hypothesis_ids=["hypothesis:gate1:project-001"],
                measurement_contracts=[contract],
                pull_request_number=101,
                pull_request_url="https://github.com/mojtaba-arvin/sample-project/pull/101",
                result={"review_threads_resolved":True,"admin_override":False,"direct_main_write":False,"required_checks_verified":True,"auto_merge_enabled":True,"base_branch":"main"},
            )

    def test_gate1_never_claims_causality_or_business_outcomes(self):
        case=copy.deepcopy(CASE)
        case["outcome"]["causal_claim"]=True
        self.assertTrue(validate_pilot_case(case))
        case=copy.deepcopy(CASE)
        case["outcome"]["business_outcome_claim"]=True
        self.assertTrue(validate_pilot_case(case))


if __name__=="__main__":
    unittest.main()
