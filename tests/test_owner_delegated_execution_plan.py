from __future__ import annotations

import copy
import hashlib
import json
import unittest
from pathlib import Path

from scripts.execution_controller import ExecutionPlanError, _validate_owner_delegated_action

ROOT = Path(__file__).resolve().parents[1]
COHORT = json.loads((ROOT / "data/projects/gate1-cohort-v1.json").read_text(encoding="utf-8"))
DELEGATION = COHORT["delegation"]
PROJECT = next(item for item in COHORT["projects"] if item["project_id"] == "project-fastfeed")
PROJECT_ID = PROJECT["project_id"]
REPOSITORY_ID = int(PROJECT["source_resource_id"].rsplit(":", 1)[1])
REPOSITORY = PROJECT["source_repository"]
CYCLE_ID = "gate1-cycle-20261225-01"
DECISION_ID = "decision-fastfeed-gate1-20261225"
PROPOSAL_ID = "proposal-fastfeed-gate1-20261225"
CONTRACT_REF = "contract:project-fastfeed:delivery-throughput"
CONTRACT = {
    "indicator_id": "delivery-throughput",
    "metric": "Merged pull requests in the registered measurement window",
    "unit": "count",
    "source_resource_id": PROJECT["source_resource_id"],
    "contract_ref": CONTRACT_REF,
}
CONTRACT_SHA = hashlib.sha256(
    json.dumps(CONTRACT, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
).hexdigest()


def decision_record(action_class="maintenance", allowed_paths=None):
    return {
        "schema_version": "1.2",
        "decision_id": DECISION_ID,
        "proposal_id": PROPOSAL_ID,
        "project_id": PROJECT_ID,
        "policy_id": DELEGATION["policy_id"],
        "policy_version": DELEGATION["policy_version"],
        "delegation_ref": "data/projects/gate1-cohort-v1.json#delegation",
        "delegation_version": "1.2",
        "allowed_action_class": action_class,
        "owner_status": "assigned",
        "decision_owner": {"actor_id": "6056661", "login": "mojtaba-arvin"},
        "disposition": "accepted",
        "repository_scope": {
            "repository_id": REPOSITORY_ID,
            "full_name": REPOSITORY,
            "default_branch": "main",
            "visibility": "public",
            "relationship": "primary",
            "project_id": PROJECT_ID,
        },
        "execution_bounds": {
            "max_files_per_pr": DELEGATION["max_files_per_pr"],
            "max_lines_per_pr": DELEGATION["max_lines_per_pr"],
            "max_changes_per_cycle": DELEGATION["max_changes_per_cycle"],
            "max_prs_per_cycle": DELEGATION["max_prs_per_cycle"],
            "max_prs_per_project": DELEGATION["max_prs_per_project"],
            "max_concurrent_projects": DELEGATION["max_concurrent_projects"],
            "auto_merge_after_checks": DELEGATION["auto_merge_after_checks"],
            "require_all_checks_success": DELEGATION["require_all_checks_success"],
            "require_review_threads_resolved": DELEGATION["require_review_threads_resolved"],
            "allowed_paths": allowed_paths or ["docs/**", "tests/**"],
            "prohibited_operations": list(DELEGATION["prohibited"]),
            "stop_conditions": ["required checks fail", "branch protection cannot be verified"],
        },
        "authorization_refs": [DELEGATION["authorization_ref"], f"gate1-cycle:{CYCLE_ID}"],
        "measurement_contract_ref": CONTRACT_REF,
        "measurement_contract_sha256": CONTRACT_SHA,
        "evidence_refs": [CONTRACT_REF, PROPOSAL_ID],
    }


def repository_scope():
    return {
        "repository_id": REPOSITORY_ID,
        "full_name": REPOSITORY,
        "owner_id": DELEGATION["owner_id"],
        "default_branch": "main",
        "visibility": "public",
        "base_sha": "a" * 40,
    }


def pr_action():
    return {
        "action": "pull_request.merge",
        "action_class": "maintenance",
        "cycle_id": CYCLE_ID,
        "case_ref": "data/strategic-pilot/cases/gate1-fastfeed-20261225.json",
        "target_repository": repository_scope(),
        "changed_paths": ["docs/performance.md"],
        "changed_lines": 10,
        "pull_request": {
            "issue_number": 52,
            "branch_name": "feat/issue-52-brotli-sidecars",
            "commit_message": "feat(performance): add Brotli sidecar artifacts",
            "title": "feat(performance): add Brotli sidecar artifacts",
            "body": (
                "Refs #52\nDecision: " + DECISION_ID
                + "\nMeasurement Contract: " + CONTRACT_REF
            ),
            "changes": [{
                "path": "docs/performance.md",
                "operation": "update",
                "content": "# Compression\n\nBrotli sidecars are generated at build time.\n",
            }],
        },
    }


def context(action):
    return {
        "project_id": PROJECT_ID,
        "workflow": ".github/workflows/execution-controller.yml",
        "workflow_inputs": {
            "owner_delegated_action_type": action["action"],
            "target_repository": REPOSITORY,
            "cycle_id": CYCLE_ID,
        },
        "changed_paths": action["changed_paths"],
        "changed_lines": action["changed_lines"],
    }


class OwnerDelegatedExecutionPreflightTests(unittest.TestCase):
    def validate(self, action, record=None, existing=None):
        return _validate_owner_delegated_action(
            action,
            DECISION_ID,
            [record or decision_record()],
            {"projects": [{"project_id": PROJECT_ID, "status": "active"}]},
            existing or [],
            context(action),
            [CONTRACT],
        )

    def test_valid_bounded_pr_action_is_accepted(self):
        validated = self.validate(pr_action())
        self.assertEqual(validated["action"], "pull_request.merge")
        self.assertEqual(validated["target_repository"]["full_name"], REPOSITORY)

    def test_target_repository_id_mismatch_is_rejected(self):
        action = pr_action()
        action["target_repository"]["repository_id"] += 1
        with self.assertRaisesRegex(ExecutionPlanError, "target_repository_scope_mismatch"):
            self.validate(action)

    def test_denied_workflow_path_is_rejected_even_when_decision_allows_it(self):
        action = pr_action()
        action["changed_paths"] = [".github/workflows/ci.yml"]
        action["pull_request"]["changes"][0]["path"] = ".github/workflows/ci.yml"
        ctx = context(action)
        with self.assertRaisesRegex(ExecutionPlanError, "pull_request_change_invalid"):
            _validate_owner_delegated_action(
                action, DECISION_ID, [decision_record(allowed_paths=[".github/workflows/**"])],
                {"projects": [{"project_id": PROJECT_ID, "status": "active"}]}, [], ctx, [CONTRACT]
            )

    def test_cycle_change_limit_is_enforced_before_target_write(self):
        action = pr_action()
        prior = [{
            "disposition": "executed",
            "action": "issue.update",
            "project_id": "project-other",
            "result": {"cycle_id": CYCLE_ID},
        } for _ in range(DELEGATION["max_changes_per_cycle"])]
        with self.assertRaisesRegex(ExecutionPlanError, "cycle_change_limit_reached"):
            self.validate(action, existing=prior)

    def test_issue_state_change_requires_exact_issue_scope_and_audit_comment(self):
        action = {
            "action": "issue.update",
            "action_class": "stop_continue",
            "cycle_id": CYCLE_ID,
            "case_ref": "data/strategic-pilot/cases/gate1-fastfeed-20261225.json",
            "target_repository": repository_scope(),
            "changed_paths": ["issues/52"],
            "changed_lines": 1,
            "issue": {
                "issue_number": 52,
                "state": "closed",
                "state_reason": "not_planned",
                "comment": f"Decision: {DECISION_ID}\nMeasurement Contract: {CONTRACT_REF}\nRationale: superseded by validated implementation.",
            },
        }
        record = decision_record(action_class="stop_continue", allowed_paths=["issues/*"])
        self.assertEqual(self.validate(action, record=record)["action"], "issue.update")

    def test_cycle_and_decision_binding_must_match(self):
        action = pr_action()
        action["cycle_id"] = "gate1-cycle-20261225-02"
        with self.assertRaisesRegex(ExecutionPlanError, "workflow_binding_mismatch|cycle_or_delegation"):
            self.validate(action)


if __name__ == "__main__":
    unittest.main()
