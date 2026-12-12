from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from scripts.execution_controller import PLAN_SCHEMA, append_execution_record, build_execution_plan, build_execution_record, load_execution_ledger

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
TIMESTAMP = "2026-12-11T15:00:00Z"
BASE_REGISTRY = json.loads((ROOT / "data/projects/registry.json").read_text(encoding="utf-8"))
CONTRACT = {
    "indicator_id": "policy-gate-success-rate",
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
    "evaluation_window": {"start": "2026-12-12T00:00:00Z", "end": "2026-12-19T00:00:00Z"},
    "minimum_sample_size": 1,
    "expected_direction": "maintain",
    "confounders_to_track": ["workflow definition changes", "runner image changes", "dependency updates"],
    "stop_conditions": ["Any required policy-gate failure", "Any unexpected privilege expansion"],
}


def project_registry_fixture():
    registry = copy.deepcopy(BASE_REGISTRY)
    registry["projects"][0]["objectives"] = [{
        "objective_id": "objective-openstrategist-pilot",
        "statement": "Maintain an auditable, policy-compliant repository improvement cycle.",
        "status": "active",
        "measurement_contracts": [copy.deepcopy(CONTRACT)],
    }]
    return registry


PROJECT_REGISTRY = project_registry_fixture()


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
        "workflow": ".github/workflows/collect-github-evidence.yml", "ref": "main",
        "gateway_registered": True, "gateway_instance_qualified": True,
        "gateway_operation": "workflow.dispatch", "gateway_request_id": "openstrategist-collector-001",
        "workflow_inputs": {"mapping_path": "data/projects/collector-map.json"},
        "upstream_run_ids": ["pra:sha256:" + "2" * 64],
        "measurement_contracts": [copy.deepcopy(CONTRACT)],
        "input_evidence_ids": ["evidence-baseline-policy-gate", "evidence-policy-gate-threshold"],
    }


class ExecutionControllerTests(unittest.TestCase):
    def test_gateway_plan_is_authorized_but_not_executed_and_contains_request(self):
        plan = build_execution_plan(
            POLICY, REPOSITORY, "workflow.dispatch", actor=ACTOR,
            context=workflow_context(), timestamp=TIMESTAMP, project_registry=PROJECT_REGISTRY,
        )
        Draft202012Validator(SCHEMA, format_checker=FormatChecker()).validate(plan)
        self.assertEqual(plan["disposition"], "authorized_pending_execution")
        self.assertEqual(plan["route"], "gateway")
        self.assertEqual(plan["gateway_request"]["operation"], "workflow.dispatch")
        self.assertEqual(plan["gateway_request"]["target"]["repository"], REPOSITORY["full_name"])
        self.assertEqual(plan["audit"]["gateway_request_id"], "openstrategist-collector-001")
        self.assertEqual(plan["audit"]["stop_or_rollback_status"], "not_started")

    def test_missing_measurement_contract_denies_authorized_action(self):
        context = workflow_context()
        context.pop("measurement_contracts")
        plan = build_execution_plan(
            POLICY, REPOSITORY, "workflow.dispatch", actor=ACTOR,
            context=context, timestamp=TIMESTAMP, project_registry=PROJECT_REGISTRY,
        )
        self.assertEqual(plan["disposition"], "denied")
        self.assertEqual(plan["decision"]["reason"], "measurement_contract_missing")
        self.assertIsNone(plan["gateway_request"])

    def test_unregistered_measurement_contract_denies_authorized_action(self):
        context = workflow_context()
        context["measurement_contracts"][0]["indicator_id"] = "unregistered-indicator"
        plan = build_execution_plan(
            POLICY, REPOSITORY, "workflow.dispatch", actor=ACTOR,
            context=context, timestamp=TIMESTAMP, project_registry=PROJECT_REGISTRY,
        )
        self.assertEqual(plan["disposition"], "denied")
        self.assertEqual(plan["decision"]["reason"], "measurement_contract_not_registered")
        self.assertIsNone(plan["gateway_request"])

    def test_measurement_contract_evidence_must_be_in_plan_inputs(self):
        context = workflow_context()
        context["input_evidence_ids"].remove("evidence-baseline-policy-gate")
        plan = build_execution_plan(
            POLICY, REPOSITORY, "workflow.dispatch", actor=ACTOR,
            context=context, timestamp=TIMESTAMP, project_registry=PROJECT_REGISTRY,
        )
        self.assertEqual(plan["disposition"], "denied")
        self.assertEqual(plan["decision"]["reason"], "measurement_contract_evidence_missing")
        self.assertIsNone(plan["gateway_request"])

    def test_shared_source_registry_cannot_authorize_measurement_contract(self):
        registry = project_registry_fixture()
        registry["associations"][0]["attribution_scope"] = "shared"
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
            context=with_measurement_contracts(context), timestamp=TIMESTAMP, project_registry=PROJECT_REGISTRY,
        )
        record = build_execution_record(
            plan, timestamp=TIMESTAMP, disposition="executed",
            result={"status": "success", "pull_request_number": 99},
            stop_or_rollback_status="none", head_sha="b" * 40,
            checks=[{"name": "tests", "conclusion": "success"}],
        )
        ledger = json.loads((ROOT / "data/executions/ledger.json").read_text(encoding="utf-8"))
        updated = append_execution_record(ledger, record)
        self.assertEqual(len(updated["records"]), 1)
        self.assertNotEqual(updated["ledger_digest"], ledger["ledger_digest"])
        self.assertEqual(append_execution_record(updated, record), updated)
        conflicting = {**record, "result": {"status": "different"}}
        with self.assertRaisesRegex(ValueError, "idempotency key already belongs"):
            append_execution_record(updated, conflicting)


    def test_persistent_execution_ledger_is_loaded_and_digest_checked(self):
        ledger = load_execution_ledger()
        self.assertEqual(ledger["records"], [])
        self.assertEqual(ledger["ledger_id"], "openstrategist-execution-ledger")

    def test_tampered_execution_ledger_is_rejected(self):
        ledger = json.loads((ROOT / "data/executions/ledger.json").read_text(encoding="utf-8"))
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
            context=with_measurement_contracts(context), timestamp=TIMESTAMP, project_registry=PROJECT_REGISTRY,
        )
        self.assertEqual(plan["disposition"], "authorized_pending_execution")
        self.assertEqual(plan["route"], "github_connector")
        self.assertEqual(plan["audit"]["source_sha"], "a" * 40)
        self.assertEqual(plan["audit"]["base_sha"], "a" * 40)


if __name__ == "__main__":
    unittest.main()
