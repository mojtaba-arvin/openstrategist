from __future__ import annotations

import ast
import copy
import hashlib
import json
import unittest
import textwrap
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from scripts.execution_controller import PLAN_SCHEMA, ExecutionPlanError, append_execution_record, build_execution_plan, build_execution_record, load_analysis_evidence_ledger, load_execution_evidence_ledger, load_execution_ledger
from scripts.evidence_ledger_storage import load_evidence_ledger

ROOT = Path(__file__).resolve().parents[1]
POLICY = json.loads((ROOT / "policies/autonomy/v1/self-owned-pilot.json").read_text(encoding="utf-8"))
SCHEMA = json.loads(PLAN_SCHEMA.read_text(encoding="utf-8"))
REPOSITORY = {
    "id": 1484734686, "full_name": "mojtaba-arvin/openstrategist",
    "owner": {"id": 6056661, "login": "mojtaba-arvin"}, "visibility": "public",
    "archived": False, "disabled": False, "default_branch": "main",
    "default_branch_sha": "a" * 40,
}
ACTOR = {"id": 6056661, "login": "mojtaba-arvin"}
TIMESTAMP = "2026-12-12T07:00:00Z"
BASE_REGISTRY = json.loads((ROOT / "data/projects/registry.json").read_text(encoding="utf-8"))
CONTRACT = {
    "indicator_id": "policy-gate-success-rate",
            "decision_owner": "mojtaba-arvin",
            "evidence_owner": "mojtaba-arvin",
    "indicator_type": "leading",
    "metric": "Required policy-gate success rate",
    "unit": "ratio",
    "source_resource_id": "github:repository:1484734686",
    "cohort": "OpenStrategist policy-gate runs on main",
    "baseline": {
        "value": 1.0, "window": "latest verified main run",
        "evidence_ids": ["evidence-baseline-policy-gate"], "sample_size": 1,
    },
    "target": {
        "operator": "gte", "value": 1.0,
        "threshold_source": "pilot policy: required policy-gate must remain green",
        "evidence_ids": ["evidence-policy-gate-threshold"],
    },
    "evaluation_window": {"start": "2026-12-12T07:00:00Z", "end": "2026-12-19T00:00:00Z"},
    "minimum_sample_size": 1,
    "expected_direction": "maintain",
    "confounders_to_track": ["workflow definition changes", "runner image changes", "dependency updates"],
    "stop_conditions": ["Any required policy-gate failure", "Any unexpected privilege expansion"],
}


def project_registry_fixture():
    registry = copy.deepcopy(BASE_REGISTRY)
    next(item for item in registry["projects"] if item["project_id"] == "project-openstrategist-demo")["objectives"] = [{
        "objective_id": "objective-openstrategist-pilot",
        "statement": "Maintain an auditable, policy-compliant repository improvement cycle.",
        "status": "active",
        "measurement_contracts": [copy.deepcopy(CONTRACT)],
    }]
    return registry


PROJECT_REGISTRY = project_registry_fixture()
PILOT_PROJECT = next(item for item in PROJECT_REGISTRY["projects"] if item["project_id"] == "project-openstrategist-demo")


def evidence_ledger_fixture(*, missing_ids=(), shared=False, model_inferred=False, mismatched_baseline_source=False, future_evidence=False):
    bundle_id = "bundle-openstrategist-measurement-baseline"
    evidence_ids = ["evidence-baseline-policy-gate", "evidence-policy-gate-threshold"]
    records = []
    observed_at = "2026-12-12T07:05:00Z" if future_evidence else "2026-12-12T06:50:00Z"
    for evidence_id in evidence_ids:
        if evidence_id in missing_ids:
            continue
        source_id = "999999999" if mismatched_baseline_source and evidence_id == "evidence-baseline-policy-gate" else "1484734686"
        records.append({
            "evidence_id": evidence_id,
            "source": {
                "provider": "github", "resource_type": "repository", "resource_id": source_id,
                "object_type": "check_run", "object_id": "48944122244",
            },
            "evidence_class": "model_inferred" if model_inferred else "source_observed",
            "observation_type": "github.check_run",
            "occurred_at": observed_at,
            "observed_at": observed_at,
            "recorded_at": observed_at,
            "provenance": {"method": "github_app", "reference": "workflow-run:48944122244"},
            "coverage": {"status": "complete_for_declared_scope", "scope": "policy-gate check-run"},
            "payload": {"conclusion": "success"},
            "supersedes": None,
            "bundle_ids": [bundle_id],
            "bundle_project_ids": [PILOT_PROJECT["project_id"]],
            "attribution": {
                "state": "shared" if shared else "project_specific",
                "project_ids": [PILOT_PROJECT["project_id"]],
                "freshness_state": "not_assessed",
            },
            "record_digest": "b" * 64,
        })
    owner_record = {
        "evidence_id": "evidence-owner-observation",
        "source": {
            "provider": "github", "resource_type": "repository", "resource_id": "1484734686",
            "object_type": "human_observation", "object_id": "owner-observation-test",
        },
        "evidence_class": "human_reported",
        "observation_type": "human_reported",
        "occurred_at": "2026-12-12T06:00:00Z",
        "observed_at": "2026-12-12T06:00:00Z",
        "recorded_at": "2026-12-12T06:00:01Z",
        "provenance": {"method": "human_input", "reference": "owner-observation:owner-observation-test"},
        "coverage": {"status": "complete_for_declared_scope", "scope": "owner observation"},
        "payload": {"observation_id": "owner-observation-test"},
        "supersedes": None,
        "bundle_ids": [bundle_id],
        "bundle_project_ids": [PILOT_PROJECT["project_id"]],
        "attribution": {
            "state": "project_specific",
            "project_ids": [PILOT_PROJECT["project_id"]],
            "freshness_state": "not_assessed",
        },
        "record_digest": "c" * 64,
    }
    records.append(owner_record)
    body = {
        "schema_version": "1.0", "ledger_id": "openstrategist-evidence-ledger",
        "normalizer_version": "1",
        "bundles": [{
            "bundle_id": bundle_id,
            "project_id": PILOT_PROJECT["project_id"],
            "created_at": observed_at,
            "bundle_digest": "a" * 64,
            "evidence_ids": [item["evidence_id"] for item in records],
            "coverage": [],
        }],
        "records": records, "metrics": [],
        "summary": {
            "bundle_count": 1, "record_count": len(records), "coverage_by_status": {},
            "evidence_by_class": {"model_inferred" if model_inferred else "source_observed": len(records) - 1, "human_reported": 1},
            "attribution_by_state": {"shared" if shared else "project_specific": len(records)},
        },
    }
    digest = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()
    return {**body, "ledger_digest": digest}


EVIDENCE_LEDGER = evidence_ledger_fixture()


def empty_execution_ledger():
    body = {
        "schema_version": "1.0",
        "ledger_id": "openstrategist-execution-ledger",
        "records": [],
    }
    digest = hashlib.sha256(
        json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    return {**body, "ledger_digest": digest}


BASE_PROPOSAL_HISTORY = json.loads((ROOT / "data/decision-proposals/history.json").read_text(encoding="utf-8"))
BASE_APPROVED_DECISION = json.loads((ROOT / "data/decision-records/2026-12-16-openstrategist-falsification-test-approved.json").read_text(encoding="utf-8"))


def proposal_authority_fixture():
    candidates = [
        item for item in BASE_PROPOSAL_HISTORY["proposals"]
        if item.get("project_id") == "project-openstrategist-demo"
        and item.get("recommended_option_id")
    ]
    proposal = copy.deepcopy(max(candidates, key=lambda item: item.get("created_at", "")))
    proposal["proposal_id"] = "decision-proposal:sha256:" + "1" * 64
    proposal["created_at"] = "2026-12-12T06:00:00Z"
    proposal["measurement_contracts"] = [copy.deepcopy(CONTRACT)]
    proposal["upstream"]["ledger_digest"] = EVIDENCE_LEDGER["ledger_digest"]
    proposal["upstream"]["evidence_ids"] = ["evidence-owner-observation"]
    body = {"schema_version": "1.0", "proposals": [proposal]}
    history = {
        **body,
        "history_digest": hashlib.sha256(
            json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        ).hexdigest(),
    }
    decision = copy.deepcopy(BASE_APPROVED_DECISION)
    decision["decision_id"] = "decision:issue-227-test-fixture"
    decision["proposal_id"] = proposal["proposal_id"]
    decision["proposal_version"] = proposal["version"]
    decision["project_id"] = proposal["project_id"]
    decision["recorded_at"] = "2026-12-12T06:30:00Z"
    decision["decision_at"] = "2026-12-12T06:30:00Z"
    decision["selected_option_id"] = proposal["recommended_option_id"]
    decision["evidence_refs"] = [proposal["proposal_id"]]
    return history, [decision]


PROPOSAL_HISTORY_FIXTURE, DECISION_RECORDS_FIXTURE = proposal_authority_fixture()


def modified_gather_evidence_authority_fixture():
    candidates = [
        item for item in BASE_PROPOSAL_HISTORY["proposals"]
        if item.get("project_id") == "project-openstrategist-demo"
        and any(option.get("option_id") == "gather-distinguishing-evidence" for option in item.get("options", []))
    ]
    proposal = copy.deepcopy(max(candidates, key=lambda item: item.get("created_at", "")))
    proposal["proposal_id"] = "decision-proposal:sha256:" + "2" * 64
    proposal["created_at"] = "2026-12-12T06:00:00Z"
    proposal["measurement_contracts"] = [copy.deepcopy(CONTRACT)]
    proposal["upstream"]["ledger_digest"] = EVIDENCE_LEDGER["ledger_digest"]
    proposal["upstream"]["evidence_ids"] = ["evidence-owner-observation"]
    body = {"schema_version": "1.0", "proposals": [proposal]}
    history = {
        **body,
        "history_digest": hashlib.sha256(
            json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        ).hexdigest(),
    }
    decision = copy.deepcopy(BASE_APPROVED_DECISION)
    decision["decision_id"] = "decision:issue-227-modified-gather-evidence-fixture"
    decision["proposal_id"] = proposal["proposal_id"]
    decision["proposal_version"] = proposal["version"]
    decision["project_id"] = proposal["project_id"]
    decision["disposition"] = "modified"
    decision["modification_summary"] = (
        "Select the explicit gather-distinguishing-evidence option because the proposal cannot rank its competing hypotheses."
    )
    decision["selected_option_id"] = "gather-distinguishing-evidence"
    decision["recorded_at"] = "2026-12-12T06:30:00Z"
    decision["decision_at"] = "2026-12-12T06:30:00Z"
    decision["evidence_refs"] = [proposal["proposal_id"]]
    return history, [decision]


MODIFIED_PROPOSAL_HISTORY_FIXTURE, MODIFIED_DECISION_RECORDS_FIXTURE = modified_gather_evidence_authority_fixture()

def with_measurement_contracts(context):
    context["measurement_contracts"] = [copy.deepcopy(CONTRACT)]
    context["input_evidence_ids"] = sorted(set(context.get("input_evidence_ids", []) + [
        "evidence-baseline-policy-gate", "evidence-policy-gate-threshold",
    ]))
    return context


def workflow_context():
    return {
        "project_id": "project-openstrategist-demo",
        "proposal_id": "decision-proposal:sha256:" + "1" * 64,
        "idempotency_key": "openstrategist-collector-dispatch",
        "workflow": ".github/workflows/openstrategist-evidence-processing.yml", "ref": "main",
        "gateway_registered": True, "gateway_instance_qualified": True,
        "gateway_operation": "workflow.dispatch", "gateway_request_id": "openstrategist-collector-001",
        "workflow_inputs": {
            "process_repository_corpus": "true",
            "persist_ledger": "false",
            "persist_decision_proposals": "false",
            "verification_nonce": "issue-227-falsification-20261212-01",
        },
        "source_sha": "b" * 40, "head_sha": "b" * 40, "base_sha": "a" * 40,
        "merge_sha": "c" * 40,
        "protection_verified": True, "required_checks_state": "success",
        "review_threads_resolved": True, "mergeable": True, "admin_override": False,
        "checks": [{"name": "policy-gate", "status": "completed", "conclusion": "success"}],
        "upstream_run_ids": ["pra:sha256:" + "2" * 64],
        "measurement_contracts": [copy.deepcopy(CONTRACT)],
        "input_evidence_ids": sorted(set(
            ["evidence-baseline-policy-gate", "evidence-policy-gate-threshold"]
            + PROPOSAL_HISTORY_FIXTURE["proposals"][0]["upstream"]["evidence_ids"]
        )),
        "hypothesis_ids": PROPOSAL_HISTORY_FIXTURE["proposals"][0]["upstream"]["hypothesis_ids"],
    }


class ExecutionControllerTests(unittest.TestCase):
    def test_analysis_ledger_digest_matches_current_proposal_provenance(self):
        full_ledger = load_evidence_ledger(
            ROOT / "data/evidence-ledger/ledger.json", validate_schema=True
        )
        analysis_ledger = load_execution_evidence_ledger(
            "workflow.dispatch",
            ROOT / "data/evidence-ledger/ledger.json",
            project_registry=BASE_REGISTRY,
            root=ROOT,
        )
        non_dispatch_ledger = load_execution_evidence_ledger(
            "pull_request.merge",
            ROOT / "data/evidence-ledger/ledger.json",
            project_registry=BASE_REGISTRY,
            root=ROOT,
        )
        current_selfpilot_proposal = max(
            (
                item for item in BASE_PROPOSAL_HISTORY["proposals"]
                if item.get("project_id") == "project-openstrategist-demo"
            ),
            key=lambda item: (item.get("created_at", ""), item.get("version", 0), item.get("proposal_id", "")),
        )
        self.assertEqual(
            current_selfpilot_proposal["upstream"]["ledger_digest"],
            analysis_ledger["ledger_digest"],
        )
        self.assertNotEqual(
            full_ledger["ledger_digest"],
            current_selfpilot_proposal["upstream"]["ledger_digest"],
            "the current fixture must exercise the quarantined analysis-ledger view",
        )
        self.assertEqual(non_dispatch_ledger["ledger_digest"], full_ledger["ledger_digest"])

    def test_owner_modified_gather_evidence_option_is_authorized_for_collector(self):
        context = workflow_context()
        proposal = MODIFIED_PROPOSAL_HISTORY_FIXTURE["proposals"][0]
        context["proposal_id"] = proposal["proposal_id"]
        context["workflow"] = ".github/workflows/collect-github-evidence.yml"
        context["workflow_inputs"] = {
            "mapping_path": "data/projects/collector-map.json",
            "max_pages_per_endpoint": "1",
        }
        context["input_evidence_ids"] = sorted(set(
            ["evidence-baseline-policy-gate", "evidence-policy-gate-threshold"]
            + proposal["upstream"]["evidence_ids"]
        ))
        context["hypothesis_ids"] = proposal["upstream"]["hypothesis_ids"]
        plan = build_execution_plan(
            POLICY, REPOSITORY, "workflow.dispatch", actor=ACTOR,
            context=context, timestamp=TIMESTAMP, project_registry=PROJECT_REGISTRY,
            evidence_ledger=EVIDENCE_LEDGER,
            proposal_history=MODIFIED_PROPOSAL_HISTORY_FIXTURE,
            decision_records=MODIFIED_DECISION_RECORDS_FIXTURE,
        )
        self.assertEqual(plan["disposition"], "authorized_pending_execution")
        self.assertEqual(plan["decision_id"], "decision:issue-227-modified-gather-evidence-fixture")
        self.assertEqual(plan["gateway_request"]["params"]["workflow"], ".github/workflows/collect-github-evidence.yml")
        self.assertEqual(plan["gateway_request"]["params"]["inputs"]["max_pages_per_endpoint"], "1")

    def test_owner_modified_selection_requires_a_nonempty_modification_summary(self):
        context = workflow_context()
        proposal = MODIFIED_PROPOSAL_HISTORY_FIXTURE["proposals"][0]
        context["proposal_id"] = proposal["proposal_id"]
        context["workflow"] = ".github/workflows/collect-github-evidence.yml"
        context["workflow_inputs"] = {
            "mapping_path": "data/projects/collector-map.json",
            "max_pages_per_endpoint": "1",
        }
        context["input_evidence_ids"] = sorted(set(
            ["evidence-baseline-policy-gate", "evidence-policy-gate-threshold"]
            + proposal["upstream"]["evidence_ids"]
        ))
        context["hypothesis_ids"] = proposal["upstream"]["hypothesis_ids"]
        records = copy.deepcopy(MODIFIED_DECISION_RECORDS_FIXTURE)
        records[0]["modification_summary"] = None
        plan = build_execution_plan(
            POLICY, REPOSITORY, "workflow.dispatch", actor=ACTOR,
            context=context, timestamp=TIMESTAMP, project_registry=PROJECT_REGISTRY,
            evidence_ledger=EVIDENCE_LEDGER,
            proposal_history=MODIFIED_PROPOSAL_HISTORY_FIXTURE,
            decision_records=records,
        )
        self.assertFalse(plan["decision"]["allowed"])
        self.assertEqual(plan["decision"]["reason"], "decision_record_invalid")

    def test_gateway_plan_is_authorized_but_not_executed_and_contains_request(self):
        plan = build_execution_plan(
            POLICY, REPOSITORY, "workflow.dispatch", actor=ACTOR,
            context=workflow_context(), timestamp=TIMESTAMP, project_registry=PROJECT_REGISTRY,
            evidence_ledger=EVIDENCE_LEDGER, proposal_history=PROPOSAL_HISTORY_FIXTURE,
            decision_records=DECISION_RECORDS_FIXTURE,
        )
        Draft202012Validator(SCHEMA, format_checker=FormatChecker()).validate(plan)
        self.assertEqual(plan["disposition"], "authorized_pending_execution")
        self.assertEqual(plan["route"], "gateway")
        self.assertEqual(plan["gateway_request"]["operation"], "workflow.dispatch")
        self.assertEqual(plan["gateway_request"]["target"]["repository"], REPOSITORY["full_name"])
        self.assertEqual(plan["audit"]["gateway_request_id"], "openstrategist-collector-001")
        self.assertEqual(plan["decision_id"], "decision:issue-227-test-fixture")
        self.assertEqual(plan["audit"]["stop_or_rollback_status"], "not_started")



    def test_gateway_dispatch_denies_any_evidence_processing_persistence_input(self):
        context = workflow_context()
        context["workflow_inputs"]["persist_decision_proposals"] = "true"
        plan = build_execution_plan(
            POLICY, REPOSITORY, "workflow.dispatch", actor=ACTOR,
            context=context, timestamp=TIMESTAMP,
            project_registry=PROJECT_REGISTRY, evidence_ledger=EVIDENCE_LEDGER,
            proposal_history=PROPOSAL_HISTORY_FIXTURE, decision_records=DECISION_RECORDS_FIXTURE,
        )
        self.assertEqual(plan["disposition"], "denied")
        self.assertEqual(plan["decision"]["reason"], "workflow_inputs_not_read_only")
        self.assertIsNone(plan["gateway_request"])


    def test_gateway_dispatch_denies_decision_record_persisted_after_action_time(self):
        records = copy.deepcopy(DECISION_RECORDS_FIXTURE)
        records[0]["recorded_at"] = "2026-12-12T07:30:00Z"
        plan = build_execution_plan(
            POLICY, REPOSITORY, "workflow.dispatch", actor=ACTOR,
            context=workflow_context(), timestamp=TIMESTAMP,
            project_registry=PROJECT_REGISTRY, evidence_ledger=EVIDENCE_LEDGER,
            proposal_history=PROPOSAL_HISTORY_FIXTURE, decision_records=records,
        )
        self.assertEqual(plan["disposition"], "denied")
        self.assertEqual(plan["decision"]["reason"], "human_decision_record_does_not_match_current_proposal")
        self.assertIsNone(plan["gateway_request"])


    def test_gateway_dispatch_denies_when_proposal_evidence_inputs_differ(self):
        context = workflow_context()
        context["input_evidence_ids"].remove(PROPOSAL_HISTORY_FIXTURE["proposals"][0]["upstream"]["evidence_ids"][0])
        plan = build_execution_plan(
            POLICY, REPOSITORY, "workflow.dispatch", actor=ACTOR,
            context=context, timestamp=TIMESTAMP,
            project_registry=PROJECT_REGISTRY, evidence_ledger=EVIDENCE_LEDGER,
            proposal_history=PROPOSAL_HISTORY_FIXTURE, decision_records=DECISION_RECORDS_FIXTURE,
        )
        self.assertEqual(plan["disposition"], "denied")
        self.assertEqual(plan["decision"]["reason"], "decision_proposal_evidence_inputs_mismatch")

    def test_gateway_dispatch_denies_when_hypothesis_ids_differ_from_proposal(self):
        context = workflow_context()
        context["hypothesis_ids"] = []
        plan = build_execution_plan(
            POLICY, REPOSITORY, "workflow.dispatch", actor=ACTOR,
            context=context, timestamp=TIMESTAMP,
            project_registry=PROJECT_REGISTRY, evidence_ledger=EVIDENCE_LEDGER,
            proposal_history=PROPOSAL_HISTORY_FIXTURE, decision_records=DECISION_RECORDS_FIXTURE,
        )
        self.assertEqual(plan["disposition"], "denied")
        self.assertEqual(plan["decision"]["reason"], "decision_proposal_hypotheses_mismatch")

    def test_gateway_dispatch_denies_when_proposal_ledger_digest_is_stale(self):
        history = copy.deepcopy(PROPOSAL_HISTORY_FIXTURE)
        history["proposals"][0]["upstream"]["ledger_digest"] = "f" * 64
        body = {key: value for key, value in history.items() if key != "history_digest"}
        history["history_digest"] = hashlib.sha256(
            json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        ).hexdigest()
        plan = build_execution_plan(
            POLICY, REPOSITORY, "workflow.dispatch", actor=ACTOR,
            context=workflow_context(), timestamp=TIMESTAMP,
            project_registry=PROJECT_REGISTRY, evidence_ledger=EVIDENCE_LEDGER,
            proposal_history=history, decision_records=DECISION_RECORDS_FIXTURE,
        )
        self.assertEqual(plan["disposition"], "denied")
        self.assertEqual(plan["decision"]["reason"], "decision_proposal_ledger_digest_mismatch")

    def test_gateway_dispatch_denies_when_current_proposal_has_no_accepted_decision(self):
        plan = build_execution_plan(
            POLICY, REPOSITORY, "workflow.dispatch", actor=ACTOR,
            context=workflow_context(), timestamp=TIMESTAMP,
            project_registry=PROJECT_REGISTRY, evidence_ledger=EVIDENCE_LEDGER,
            proposal_history=PROPOSAL_HISTORY_FIXTURE, decision_records=[],
        )
        self.assertEqual(plan["disposition"], "denied")
        self.assertEqual(plan["decision"]["reason"], "human_decision_record_missing_or_ambiguous")
        self.assertIsNone(plan["decision_id"])
        self.assertIsNone(plan["gateway_request"])


    def test_gateway_dispatch_denies_when_measurement_contract_differs_from_accepted_proposal(self):
        history = copy.deepcopy(PROPOSAL_HISTORY_FIXTURE)
        history["proposals"][0]["measurement_contracts"][0]["minimum_sample_size"] = 2
        body = {key: value for key, value in history.items() if key != "history_digest"}
        history["history_digest"] = hashlib.sha256(
            json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        ).hexdigest()
        plan = build_execution_plan(
            POLICY, REPOSITORY, "workflow.dispatch", actor=ACTOR,
            context=workflow_context(), timestamp=TIMESTAMP,
            project_registry=PROJECT_REGISTRY, evidence_ledger=EVIDENCE_LEDGER,
            proposal_history=history, decision_records=DECISION_RECORDS_FIXTURE,
        )
        self.assertEqual(plan["disposition"], "denied")
        self.assertEqual(plan["decision"]["reason"], "measurement_contracts_do_not_match_current_proposal")
        self.assertIsNone(plan["gateway_request"])

    def test_gateway_dispatch_denies_stale_proposal_even_if_it_has_an_accepted_decision(self):
        history = copy.deepcopy(PROPOSAL_HISTORY_FIXTURE)
        newer = copy.deepcopy(history["proposals"][0])
        newer["proposal_id"] = "decision-proposal:sha256:" + "2" * 64
        newer["created_at"] = "2026-12-12T06:45:00Z"
        history["proposals"].append(newer)
        body = {key: value for key, value in history.items() if key != "history_digest"}
        history["history_digest"] = hashlib.sha256(
            json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        ).hexdigest()
        plan = build_execution_plan(
            POLICY, REPOSITORY, "workflow.dispatch", actor=ACTOR,
            context=workflow_context(), timestamp=TIMESTAMP,
            project_registry=PROJECT_REGISTRY, evidence_ledger=EVIDENCE_LEDGER,
            proposal_history=history, decision_records=DECISION_RECORDS_FIXTURE,
        )
        self.assertEqual(plan["disposition"], "denied")
        self.assertEqual(plan["decision"]["reason"], "decision_proposal_not_current")
        self.assertIsNone(plan["gateway_request"])

    def test_missing_measurement_contract_denies_authorized_action(self):
        context = workflow_context()
        context.pop("measurement_contracts")
        plan = build_execution_plan(
            POLICY, REPOSITORY, "workflow.dispatch", actor=ACTOR,
            context=context, timestamp=TIMESTAMP, project_registry=PROJECT_REGISTRY, evidence_ledger=EVIDENCE_LEDGER,
        )
        self.assertEqual(plan["disposition"], "denied")
        self.assertEqual(plan["decision"]["reason"], "measurement_contract_missing")
        self.assertIsNone(plan["gateway_request"])

    def test_unregistered_measurement_contract_denies_authorized_action(self):
        context = workflow_context()
        context["measurement_contracts"][0]["indicator_id"] = "unregistered-indicator"
        plan = build_execution_plan(
            POLICY, REPOSITORY, "workflow.dispatch", actor=ACTOR,
            context=context, timestamp=TIMESTAMP, project_registry=PROJECT_REGISTRY, evidence_ledger=EVIDENCE_LEDGER,
        )
        self.assertEqual(plan["disposition"], "denied")
        self.assertEqual(plan["decision"]["reason"], "measurement_contract_not_registered")
        self.assertIsNone(plan["gateway_request"])

    def test_measurement_contract_evidence_must_be_in_plan_inputs(self):
        context = workflow_context()
        context["input_evidence_ids"].remove("evidence-baseline-policy-gate")
        plan = build_execution_plan(
            POLICY, REPOSITORY, "workflow.dispatch", actor=ACTOR,
            context=context, timestamp=TIMESTAMP, project_registry=PROJECT_REGISTRY, evidence_ledger=EVIDENCE_LEDGER,
        )
        self.assertEqual(plan["disposition"], "denied")
        self.assertEqual(plan["decision"]["reason"], "measurement_contract_evidence_missing")
        self.assertIsNone(plan["gateway_request"])

    def test_shared_source_registry_cannot_authorize_measurement_contract(self):
        registry = project_registry_fixture()
        next(item for item in registry["associations"] if item["source_resource_id"] == "github:repository:1484734686")["attribution_scope"] = "shared"
        with self.assertRaisesRegex(ValueError, "project registry validation failed"):
            build_execution_plan(
                POLICY, REPOSITORY, "workflow.dispatch", actor=ACTOR,
                context=workflow_context(), timestamp=TIMESTAMP, project_registry=registry,
            )

    def test_default_project_registry_without_objectives_fails_closed(self):
        plan = build_execution_plan(
            POLICY, REPOSITORY, "workflow.dispatch", actor=ACTOR,
            context=workflow_context(), timestamp=TIMESTAMP,
        )
        self.assertEqual(plan["disposition"], "denied")
        self.assertEqual(plan["decision"]["reason"], "measurement_contract_not_registered")
        self.assertIsNone(plan["gateway_request"])

    def test_contract_evidence_must_exist_in_the_validated_ledger(self):
        plan = build_execution_plan(
            POLICY, REPOSITORY, "workflow.dispatch", actor=ACTOR,
            context=workflow_context(), timestamp=TIMESTAMP, project_registry=PROJECT_REGISTRY,
            evidence_ledger=evidence_ledger_fixture(missing_ids={"evidence-policy-gate-threshold"}),
        )
        self.assertEqual(plan["disposition"], "denied")
        self.assertEqual(plan["decision"]["reason"], "measurement_contract_evidence_missing")

    def test_shared_evidence_cannot_authorize_measurement_contract(self):
        plan = build_execution_plan(
            POLICY, REPOSITORY, "workflow.dispatch", actor=ACTOR,
            context=workflow_context(), timestamp=TIMESTAMP, project_registry=PROJECT_REGISTRY,
            evidence_ledger=evidence_ledger_fixture(shared=True),
        )
        self.assertEqual(plan["disposition"], "denied")
        self.assertEqual(plan["decision"]["reason"], "measurement_contract_evidence_not_project_specific")

    def test_model_inferred_evidence_cannot_be_a_measurement_baseline(self):
        plan = build_execution_plan(
            POLICY, REPOSITORY, "workflow.dispatch", actor=ACTOR,
            context=workflow_context(), timestamp=TIMESTAMP, project_registry=PROJECT_REGISTRY,
            evidence_ledger=evidence_ledger_fixture(model_inferred=True),
        )
        self.assertEqual(plan["disposition"], "denied")
        self.assertEqual(plan["decision"]["reason"], "measurement_contract_evidence_not_source_observed")

    def test_baseline_evidence_source_must_match_contract(self):
        plan = build_execution_plan(
            POLICY, REPOSITORY, "workflow.dispatch", actor=ACTOR,
            context=workflow_context(), timestamp=TIMESTAMP, project_registry=PROJECT_REGISTRY,
            evidence_ledger=evidence_ledger_fixture(mismatched_baseline_source=True),
        )
        self.assertEqual(plan["disposition"], "denied")
        self.assertEqual(plan["decision"]["reason"], "measurement_contract_source_mismatch")

    def test_active_measurement_window_and_owner_accepted_unrecommended_option_are_authorized(self):
        history, decisions = modified_gather_evidence_authority_fixture()
        proposal = history["proposals"][0]
        decision = decisions[0]
        decision["disposition"] = "accepted"
        decision["modification_summary"] = None

        registry = copy.deepcopy(PROJECT_REGISTRY)
        start = "2026-12-12T06:59:00Z"
        registry_contract = next(item for item in registry["projects"] if item["project_id"] == "project-openstrategist-demo")["objectives"][0]["measurement_contracts"][0]
        registry_contract["evaluation_window"]["start"] = start
        proposal["measurement_contracts"][0]["evaluation_window"]["start"] = start

        body = {"schema_version": history["schema_version"], "proposals": history["proposals"]}
        history["history_digest"] = hashlib.sha256(
            json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        ).hexdigest()

        context = workflow_context()
        context["proposal_id"] = proposal["proposal_id"]
        context["workflow"] = ".github/workflows/collect-github-evidence.yml"
        context["workflow_inputs"] = {
            "mapping_path": "data/projects/collector-map.json",
            "max_pages_per_endpoint": "1",
        }
        context["measurement_contracts"][0]["evaluation_window"]["start"] = start
        context["input_evidence_ids"] = sorted(set(
            ["evidence-baseline-policy-gate", "evidence-policy-gate-threshold"]
            + proposal["upstream"]["evidence_ids"]
        ))
        context["hypothesis_ids"] = proposal["upstream"]["hypothesis_ids"]

        plan = build_execution_plan(
            POLICY, REPOSITORY, "workflow.dispatch", actor=ACTOR,
            context=context, timestamp=TIMESTAMP, project_registry=registry,
            evidence_ledger=EVIDENCE_LEDGER, proposal_history=history,
            decision_records=decisions,
        )
        self.assertEqual(plan["disposition"], "authorized_pending_execution")
        self.assertEqual(plan["decision_id"], decision["decision_id"])
        self.assertEqual(plan["route"], "gateway")

    def test_expired_measurement_window_is_denied(self):
        registry = project_registry_fixture()
        registry_contract = next(item for item in registry["projects"] if item["project_id"] == "project-openstrategist-demo")["objectives"][0]["measurement_contracts"][0]
        registry_contract["evaluation_window"]["end"] = "2026-12-12T06:59:00Z"
        context = workflow_context()
        context["measurement_contracts"][0]["evaluation_window"]["end"] = "2026-12-12T06:59:00Z"
        plan = build_execution_plan(
            POLICY, REPOSITORY, "workflow.dispatch", actor=ACTOR,
            context=context, timestamp=TIMESTAMP, project_registry=registry, evidence_ledger=EVIDENCE_LEDGER,
        )
        self.assertEqual(plan["disposition"], "denied")
        self.assertEqual(plan["decision"]["reason"], "measurement_contract_window_invalid")

    def test_contract_evidence_must_be_observed_and_recorded_before_action(self):
        plan = build_execution_plan(
            POLICY, REPOSITORY, "workflow.dispatch", actor=ACTOR,
            context=workflow_context(), timestamp=TIMESTAMP, project_registry=PROJECT_REGISTRY,
            evidence_ledger=evidence_ledger_fixture(future_evidence=True),
        )
        self.assertEqual(plan["disposition"], "denied")
        self.assertEqual(plan["decision"]["reason"], "measurement_contract_evidence_not_pre_action")

    def test_invalid_evidence_ledger_digest_fails_closed(self):
        ledger = evidence_ledger_fixture()
        ledger["ledger_digest"] = "0" * 64
        with self.assertRaisesRegex(ExecutionPlanError, "evidence ledger digest mismatch"):
            build_execution_plan(
                POLICY, REPOSITORY, "workflow.dispatch", actor=ACTOR,
                context=workflow_context(), timestamp=TIMESTAMP, project_registry=PROJECT_REGISTRY,
                evidence_ledger=ledger,
            )

    def test_duplicate_idempotency_key_is_denied_without_gateway_request(self):
        context = workflow_context()
        existing = [{"idempotency_key": context["idempotency_key"]}]
        plan = build_execution_plan(
            POLICY, REPOSITORY, "workflow.dispatch", actor=ACTOR,
            context=context, timestamp=TIMESTAMP, existing_execution_records=existing,
        )
        self.assertEqual(plan["disposition"], "denied")
        self.assertEqual(plan["decision"]["reason"], "duplicate_request")
        self.assertIsNone(plan["gateway_request"])
        self.assertEqual(plan["route"], "none")

    def test_path_denial_prevents_branch_update_plan(self):
        context = {
            "project_id": "project-openstrategist-demo",
        "proposal_id": "decision-proposal:sha256:" + "1" * 64,
            "idempotency_key": "openstrategist-branch-update",
            "input_evidence_ids": ["evidence-1"],
            "branch": "feat/issue-69-policy-driven-execution",
            "force_push": False, "source_sha": "b" * 40, "base_sha": "a" * 40,
            "changed_paths": [".github/workflows/deploy.yml"], "diff_lines": 12,
        }
        plan = build_execution_plan(
            POLICY, REPOSITORY, "branch.update", actor=ACTOR,
            context=context, timestamp=TIMESTAMP,
        )
        self.assertEqual(plan["disposition"], "denied")
        self.assertEqual(plan["decision"]["reason"], "path_explicitly_denied")
        self.assertEqual(plan["route"], "none")


    def test_execution_record_is_append_only_and_idempotent(self):
        context = {
            "project_id": "project-openstrategist-demo",
        "proposal_id": "decision-proposal:sha256:" + "1" * 64,
            "idempotency_key": "openstrategist-branch-create",
            "input_evidence_ids": ["evidence-1"],
            "branch": "feat/issue-69-policy-driven-execution",
            "issue_number": 69, "force_push": False,
            "source_sha": "a" * 40, "base_sha": "a" * 40,
        }
        plan = build_execution_plan(
            POLICY, REPOSITORY, "branch.create", actor=ACTOR,
            context=with_measurement_contracts(context), timestamp=TIMESTAMP, project_registry=PROJECT_REGISTRY, evidence_ledger=EVIDENCE_LEDGER,
        )
        record = build_execution_record(
            plan, timestamp=TIMESTAMP, disposition="executed",
            result={"status": "success", "pull_request_number": 99},
            stop_or_rollback_status="none", head_sha="b" * 40,
            checks=[{"name": "tests", "conclusion": "success"}],
        )
        ledger = empty_execution_ledger()
        updated = append_execution_record(ledger, record)
        self.assertEqual(len(updated["records"]), 1)
        self.assertNotEqual(updated["ledger_digest"], ledger["ledger_digest"])
        self.assertEqual(append_execution_record(updated, record), updated)
        conflicting = {**record, "result": {"status": "different"}}
        with self.assertRaisesRegex(ValueError, "idempotency key already belongs"):
            append_execution_record(updated, conflicting)


    def test_persistent_execution_ledger_is_loaded_and_digest_checked(self):
        ledger = load_execution_ledger()
        self.assertEqual(ledger["ledger_id"], "openstrategist-execution-ledger")
        body = {key: value for key, value in ledger.items() if key != "ledger_digest"}
        expected = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()
        self.assertEqual(ledger["ledger_digest"], expected)
        self.assertIsInstance(ledger["records"], list)

    def test_tampered_execution_ledger_is_rejected(self):
        ledger = empty_execution_ledger()
        ledger["records"].append({"unexpected": "record"})
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            append_execution_record(ledger, {"unexpected": "record"})

    def test_authorized_branch_creation_uses_connector_route_and_exact_shas(self):
        context = {
            "project_id": "project-openstrategist-demo",
        "proposal_id": "decision-proposal:sha256:" + "1" * 64,
            "idempotency_key": "openstrategist-branch-create",
            "input_evidence_ids": ["evidence-1"],
            "branch": "feat/issue-69-policy-driven-execution",
            "issue_number": 69, "force_push": False,
            "source_sha": "a" * 40, "base_sha": "a" * 40,
        }
        plan = build_execution_plan(
            POLICY, REPOSITORY, "branch.create", actor=ACTOR,
            context=with_measurement_contracts(context), timestamp=TIMESTAMP, project_registry=PROJECT_REGISTRY, evidence_ledger=EVIDENCE_LEDGER,
        )
        self.assertEqual(plan["disposition"], "authorized_pending_execution")
        self.assertEqual(plan["route"], "github_connector")
        self.assertEqual(plan["audit"]["source_sha"], "a" * 40)
        self.assertEqual(plan["audit"]["base_sha"], "a" * 40)



    def test_gateway_failure_with_ambiguous_side_effect_is_recorded_as_failed(self):
        plan = build_execution_plan(
            POLICY, REPOSITORY, "workflow.dispatch", actor=ACTOR,
            context=workflow_context(), timestamp=TIMESTAMP,
            project_registry=PROJECT_REGISTRY, evidence_ledger=EVIDENCE_LEDGER,
            proposal_history=PROPOSAL_HISTORY_FIXTURE, decision_records=DECISION_RECORDS_FIXTURE,
        )
        self.assertEqual(plan["disposition"], "authorized_pending_execution")
        self.assertEqual(plan["route"], "gateway")
        record = build_execution_record(
            plan, timestamp=TIMESTAMP, disposition="failed",
            result={
                "status": "error",
                "stage": "workflow_dispatch",
                "reason": "simulated_timeout_after_request_submission",
                "side_effect_state": "unknown",
            },
            stop_or_rollback_status="gateway_result_unknown",
        )

        self.assertEqual(record["disposition"], "failed")
        self.assertEqual(record["gateway_request_id"], "openstrategist-collector-001")
        self.assertEqual(record["head_sha"], "b" * 40)
        self.assertIsNone(record["merge_sha"])
        self.assertEqual(record["result"]["side_effect_state"], "unknown")

        ledger = empty_execution_ledger()
        updated = append_execution_record(ledger, record)
        self.assertEqual(updated["records"][-1]["disposition"], "failed")
        self.assertEqual(append_execution_record(updated, record), updated)
        with self.assertRaisesRegex(ValueError, "idempotency key already belongs"):
            append_execution_record(updated, {**record, "result": {"status": "success"}})

    def test_policy_denied_gateway_plan_cannot_be_recorded_as_executed(self):
        context = workflow_context()
        context.pop("measurement_contracts")
        plan = build_execution_plan(
            POLICY, REPOSITORY, "workflow.dispatch", actor=ACTOR,
            context=context, timestamp=TIMESTAMP,
            project_registry=PROJECT_REGISTRY, evidence_ledger=EVIDENCE_LEDGER,
        )
        self.assertEqual(plan["disposition"], "denied")
        self.assertIsNone(plan["gateway_request"])
        with self.assertRaisesRegex(ExecutionPlanError, "denied plan cannot be recorded as executed"):
            build_execution_record(
                plan, timestamp=TIMESTAMP, disposition="executed",
                result={"status": "success"}, stop_or_rollback_status="none",
            )

if __name__ == "__main__":
    unittest.main()



class ExecutionControllerWorkflowAuthenticationTests(unittest.TestCase):
    def test_every_preflight_github_rest_read_uses_the_gateway_app_token(self):
        workflow = (ROOT / ".github/workflows/execution-controller.yml").read_text(encoding="utf-8")
        script = workflow.split("python3 - <<'PY'\n", 1)[1].split("\n          PY", 1)[0]
        tree = ast.parse(textwrap.dedent(script))
        calls = [
            node for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "get_json"
        ]
        self.assertGreater(len(calls), 0)
        for call in calls:
            self.assertGreaterEqual(len(call.args), 2, f"unauthenticated get_json call at line {call.lineno}")
            self.assertIsInstance(call.args[1], ast.Name)
            self.assertEqual(call.args[1].id, "token")
