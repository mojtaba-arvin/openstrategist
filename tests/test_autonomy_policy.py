from __future__ import annotations

import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator

from scripts.autonomy_policy import (
    PolicyError,
    build_audit_record,
    evaluate_action,
    validate_policy,
)

ROOT = Path(__file__).resolve().parents[1]
POLICY = json.loads((ROOT / "policies/autonomy/v1/self-owned-pilot.example.json").read_text(encoding="utf-8"))
PRODUCTION_POLICY = json.loads((ROOT / "policies/autonomy/v1/self-owned-pilot.json").read_text(encoding="utf-8"))
SCHEMA = json.loads((ROOT / "schemas/autonomy-policy-v1.schema.json").read_text(encoding="utf-8"))
REPOSITORY = {
    "id": 101,
    "full_name": "mojtaba-arvin/example",
    "owner": {"id": 6056661, "login": "mojtaba-arvin"},
    "visibility": "public",
    "archived": False,
    "disabled": False,
    "default_branch": "main",
    "default_branch_sha": "a" * 40,
}


class AutonomyPolicySchemaTests(unittest.TestCase):
    def test_schema_is_valid_and_example_conforms(self):
        Draft202012Validator.check_schema(SCHEMA)
        Draft202012Validator(SCHEMA).validate(POLICY)

    def test_schema_requires_explicit_merge_allowance(self):
        invalid = json.loads(json.dumps(POLICY))
        invalid["merge"]["enabled"] = True
        with self.assertRaises(Exception):
            Draft202012Validator(SCHEMA).validate(invalid)

    def test_runtime_rejects_missing_or_unsupported_policy(self):
        with self.assertRaises(PolicyError):
            validate_policy({})
        invalid = json.loads(json.dumps(POLICY))
        invalid["schema_version"] = "2.0"
        with self.assertRaises(PolicyError):
            validate_policy(invalid)


class AutonomyPolicyEvaluationTests(unittest.TestCase):
    def evaluate(self, action, context=None, repository=None, policy=None, actor_id=6056661):
        return evaluate_action(
            policy or POLICY,
            repository or REPOSITORY,
            action,
            actor_id=actor_id,
            context=context or {},
        )

    def test_owner_owned_repository_can_be_assessed_without_per_run_approval(self):
        for action in ("repository.read", "evidence.collect", "assessment.run", "decision.artifact.create"):
            with self.subTest(action=action):
                self.assertTrue(self.evaluate(action)["allowed"])

    def test_wrong_actor_or_unverified_owner_fails_closed(self):
        self.assertEqual(self.evaluate("repository.read", actor_id=7)["reason"],
                         "authenticated_actor_is_not_policy_owner")
        other = json.loads(json.dumps(REPOSITORY))
        other["owner"]["id"] = 7
        self.assertEqual(self.evaluate("repository.read", repository=other)["reason"],
                         "repository_owner_not_verified")

    def test_private_archived_disabled_and_denylisted_repositories_are_excluded(self):
        private = {**REPOSITORY, "visibility": "private"}
        self.assertEqual(self.evaluate("repository.read", repository=private)["reason"],
                         "repository_visibility_not_authorized")
        archived = {**REPOSITORY, "archived": True}
        self.assertEqual(self.evaluate("repository.read", repository=archived)["reason"],
                         "repository_archived")
        disabled = {**REPOSITORY, "disabled": True}
        self.assertEqual(self.evaluate("repository.read", repository=disabled)["reason"],
                         "repository_disabled")
        blocked_policy = json.loads(json.dumps(POLICY))
        blocked_policy["scope"]["denylist"] = [101]
        self.assertEqual(self.evaluate("repository.read", policy=blocked_policy)["reason"],
                         "repository_explicitly_denied")

    def test_allowlist_mode_requires_exact_immutable_repository_id(self):
        allowlisted = json.loads(json.dumps(POLICY))
        allowlisted["scope"]["repository_selection"] = "allowlist"
        allowlisted["scope"]["allowlist"] = [101]
        self.assertTrue(self.evaluate("repository.read", policy=allowlisted)["allowed"])
        allowlisted["scope"]["allowlist"] = [102]
        self.assertEqual(self.evaluate("repository.read", policy=allowlisted)["reason"],
                         "repository_not_allowlisted")

    def test_unlisted_and_unconditionally_denied_operations_are_rejected(self):
        self.assertEqual(self.evaluate("pull_request.merge")["reason"], "operation_explicitly_denied")
        self.assertEqual(self.evaluate("branch.delete")["reason"], "operation_explicitly_denied")
        self.assertEqual(self.evaluate("git.force_push")["reason"], "operation_explicitly_denied")
        self.assertEqual(self.evaluate("repository.default_branch.write")["reason"],
                         "operation_explicitly_denied")
        self.assertEqual(self.evaluate("unknown.operation")["reason"], "operation_not_allowlisted")

    def test_stop_conditions_and_limits_deny_actions(self):
        self.assertEqual(self.evaluate("assessment.run", {"stop_flags": ["ownership_unverified"]})["reason"],
                         "stop_condition_active")
        self.assertEqual(self.evaluate("assessment.run", {"actions_this_cycle": 30})["reason"],
                         "cycle_action_limit_reached")
        self.assertEqual(self.evaluate("assessment.run", {"api_requests_this_hour": 120})["reason"],
                         "api_rate_limit_reached")
        self.assertEqual(self.evaluate("assessment.run", {"model_cost_usd_this_cycle": 0.01})["reason"],
                         "model_budget_exceeded")

    def test_branch_changes_require_issue_linked_topic_branch_and_no_force_push(self):
        good = {
            "branch": "feat/issue-62-add-policy-check", "force_push": False,
            "issue_number": 62, "project_id": "project-openstrategist-demo",
            "proposal_id": "decision-proposal:sha256:" + "1" * 64,
            "idempotency_key": "issue-62-branch-create", "input_evidence_ids": ["ev-1"],
            "source_sha": "a" * 40, "base_sha": "a" * 40,
        }
        self.assertTrue(self.evaluate("branch.create", good)["allowed"])
        update_context = {
            **good, "changed_paths": ["scripts/example.py"], "diff_lines": 12,
            "idempotency_key": "issue-62-branch-update",
        }
        self.assertEqual(self.evaluate("branch.update", {
            **update_context, "branch": "main",
        })["reason"], "topic_branch_must_reference_a_valid_issue")
        self.assertEqual(self.evaluate("branch.update", {
            **update_context, "force_push": True,
        })["reason"], "default_branch_or_force_push_is_forbidden")
        self.assertEqual(self.evaluate("branch.create", {
            **good, "changes_this_cycle": 3,
        })["reason"], "cycle_change_limit_reached")

    def test_pull_request_must_be_same_repository_and_target_default_branch(self):
        good = {
            "head_branch": "feat/issue-62-add-policy-check",
            "base_branch": "main", "head_repo_id": 101, "issue_number": 62,
            "project_id": "project-openstrategist-demo",
            "proposal_id": "decision-proposal:sha256:" + "1" * 64,
            "idempotency_key": "issue-62-pr-create", "input_evidence_ids": ["ev-1"],
            "source_sha": "b" * 40, "head_sha": "b" * 40, "base_sha": "a" * 40,
            "changed_paths": ["docs/plan.md"], "diff_lines": 20,
        }
        self.assertTrue(self.evaluate("pull_request.create", good)["allowed"])
        wrong_base = {**good, "base_branch": "release"}
        self.assertEqual(self.evaluate("pull_request.create", wrong_base)["reason"],
                         "pull_request_must_target_default_branch_from_same_repository")
        fork_head = {**good, "head_repo_id": 202}
        self.assertEqual(self.evaluate("pull_request.create", fork_head)["reason"],
                         "pull_request_must_target_default_branch_from_same_repository")
        self.assertEqual(self.evaluate("pull_request.create", {
            **good, "pull_requests_this_cycle": 2,
        })["reason"], "cycle_pull_request_limit_reached")
        self.assertEqual(self.evaluate("pull_request.create", {
            **good, "pull_requests_for_repository": 1,
        })["reason"], "repository_pull_request_limit_reached")

    def test_merge_requires_explicit_opt_in_and_all_normal_governance_evidence(self):
        merge_policy = json.loads(json.dumps(POLICY))
        merge_policy["operations"]["allowed"].append("pull_request.merge")
        merge_policy["operations"]["denied"].remove("pull_request.merge")
        merge_policy["merge"]["enabled"] = True
        base = {
            "base_branch": "main",
            "head_branch": "feat/issue-62-add-policy-check",
            "head_repo_id": 101, "head_sha": "b" * 40, "base_sha": "a" * 40,
            "project_id": "project-openstrategist-demo",
            "proposal_id": "decision-proposal:sha256:" + "1" * 64,
            "idempotency_key": "issue-62-pr-merge", "input_evidence_ids": ["ev-1"],
            "required_checks_state": "success",
            "protection_verified": True,
            "review_threads_resolved": True,
            "mergeable": True,
            "admin_override": False,
        }
        self.assertTrue(self.evaluate("pull_request.merge", base, policy=merge_policy)["allowed"])
        for patch, reason in (
            ({"required_checks_state": "failure"}, "required_checks_not_successful"),
            ({"protection_verified": False}, "repository_protection_not_verified"),
            ({"review_threads_resolved": False}, "review_threads_not_resolved"),
            ({"admin_override": True}, "mergeability_or_normal_merge_path_not_verified"),
        ):
            with self.subTest(patch=patch):
                self.assertEqual(self.evaluate("pull_request.merge", {**base, **patch},
                                               policy=merge_policy)["reason"], reason)


    def test_owner_approved_workflow_exception_is_exact_and_pr_creation_only(self):
        exception = PRODUCTION_POLICY["scope"]["path_exceptions"][0]
        base = {
            "head_branch": "feat/issue-227-gateway-execution-controller",
            "base_branch": "main", "head_repo_id": 101, "issue_number": 227,
            "project_id": "project-openstrategist-demo",
            "proposal_id": "decision-proposal:sha256:" + "1" * 64,
            "idempotency_key": "issue-227-workflow-exception",
            "input_evidence_ids": ["ev-1"],
            "source_sha": "b" * 40, "head_sha": "b" * 40, "base_sha": "a" * 40,
            "changed_paths": [exception["path"]], "diff_lines": 120,
            "governance_exception_id": exception["exception_id"],
        }
        self.assertTrue(evaluate_action(
            PRODUCTION_POLICY, REPOSITORY, "pull_request.create",
            actor_id=6056661, context=base,
        )["allowed"])
        without_id = {**base, "governance_exception_id": "wrong-exception"}
        self.assertEqual(evaluate_action(
            PRODUCTION_POLICY, REPOSITORY, "pull_request.create",
            actor_id=6056661, context=without_id,
        )["reason"], "path_explicitly_denied")
        sibling = {**base, "changed_paths": [".github/workflows/other.yml"]}
        self.assertEqual(evaluate_action(
            PRODUCTION_POLICY, REPOSITORY, "pull_request.create",
            actor_id=6056661, context=sibling,
        )["reason"], "path_explicitly_denied")
        wrong_action = evaluate_action(
            PRODUCTION_POLICY, REPOSITORY, "branch.update", actor_id=6056661,
            context={**base, "branch": "feat/issue-227-gateway-execution-controller", "force_push": False},
        )
        self.assertEqual(wrong_action["reason"], "path_explicitly_denied")
        invalid_policy = json.loads(json.dumps(PRODUCTION_POLICY))
        invalid_policy["scope"]["path_exceptions"][0]["issue"] = "https://github.com/mojtaba-arvin/openstrategist/issues/228"
        with self.assertRaises(PolicyError):
            validate_policy(invalid_policy)
        weakened = json.loads(json.dumps(PRODUCTION_POLICY))
        weakened["scope"]["denied_paths"].remove(".github/workflows/**")
        with self.assertRaises(PolicyError):
            validate_policy(weakened)


    def test_owner_approved_merge_exceptions_are_exact_and_keep_normal_protections(self):
        exceptions = {
            item["exception_id"]: item
            for item in PRODUCTION_POLICY["scope"]["path_exceptions"]
            if item["action"] == "pull_request.merge"
        }
        expected = {
            "owner-approved-issue-354-read-only-processing-workflow-merge",
            "owner-approved-issue-354-gateway-capability-status-merge",
            "owner-approved-issue-354-active-policy-merge",
        }
        self.assertEqual(set(exceptions), expected)
        for exception_id, exception in exceptions.items():
            context = {
                "head_branch": "feat/issue-354-gate1-v1-2-owner-delegation",
                "base_branch": "main", "head_repo_id": 101, "head_sha": "b" * 40,
                "base_sha": "a" * 40, "project_id": "project-openstrategist-demo",
                "proposal_id": "decision-proposal:sha256:" + "1" * 64,
                "idempotency_key": "issue-354-merge-" + exception_id,
                "input_evidence_ids": ["ev-1"], "required_checks_state": "success",
                "protection_verified": True, "review_threads_resolved": True,
                "mergeable": True, "admin_override": False,
                "changed_paths": [exception["path"]],
                "governance_exception_id": exception_id,
            }
            result = evaluate_action(
                PRODUCTION_POLICY, REPOSITORY, "pull_request.merge",
                actor_id=6056661, context=context,
            )
            self.assertTrue(result["allowed"], result["reason"])

    def test_production_policy_explicitly_allows_normal_governed_merge_and_gateway_workflows(self):
        Draft202012Validator(SCHEMA).validate(PRODUCTION_POLICY)
        self.assertTrue(PRODUCTION_POLICY["merge"]["enabled"])
        self.assertIn("pull_request.merge", PRODUCTION_POLICY["operations"]["allowed"])
        self.assertIn(".github/workflows/collect-github-evidence.yml", PRODUCTION_POLICY["scope"]["allowed_workflows"])
        self.assertFalse(PRODUCTION_POLICY["merge"]["allow_admin_merge"])
        self.assertEqual(len(PRODUCTION_POLICY["scope"]["path_exceptions"]), 10)
        self.assertEqual(PRODUCTION_POLICY["scope"]["path_exceptions"][0]["approved_by"], 6056661)
        issue_354 = {
            (item["path"], item["action"], item["exception_id"])
            for item in PRODUCTION_POLICY["scope"]["path_exceptions"]
            if item["issue"].endswith("/354")
        }
        self.assertEqual(issue_354, {
            (".github/workflows/openstrategist-evidence-processing.yml", "pull_request.create",
             "owner-approved-issue-354-read-only-processing-workflow-pr"),
            (".github/workflows/openstrategist-evidence-processing.yml", "branch.update",
             "owner-approved-issue-354-read-only-processing-workflow-update"),
            (".github/agent-capability-status.md", "pull_request.create",
             "owner-approved-issue-354-gateway-capability-status-pr"),
            (".github/agent-capability-status.md", "branch.update",
             "owner-approved-issue-354-gateway-capability-status-update"),
            ("policies/autonomy/v1/self-owned-pilot.json", "pull_request.create",
             "owner-approved-issue-354-active-policy-pr"),
            ("policies/autonomy/v1/self-owned-pilot.json", "branch.update",
             "owner-approved-issue-354-active-policy-update"),

            (".github/workflows/openstrategist-evidence-processing.yml", "pull_request.merge",
             "owner-approved-issue-354-read-only-processing-workflow-merge"),
            (".github/agent-capability-status.md", "pull_request.merge",
             "owner-approved-issue-354-gateway-capability-status-merge"),
            ("policies/autonomy/v1/self-owned-pilot.json", "pull_request.merge",
             "owner-approved-issue-354-active-policy-merge"),
        })
        self.assertIn("branch.delete", PRODUCTION_POLICY["operations"]["allowed"])
        self.assertNotIn("branch.delete", PRODUCTION_POLICY["operations"]["denied"])

    def test_changed_paths_diff_limits_and_required_evidence_fail_closed(self):
        context = {
            "branch": "feat/issue-62-add-policy-check", "force_push": False,
            "project_id": "project-openstrategist-demo",
            "proposal_id": "decision-proposal:sha256:" + "1" * 64,
            "idempotency_key": "issue-62-branch-update", "input_evidence_ids": ["ev-1"],
            "source_sha": "b" * 40, "base_sha": "a" * 40,
            "changed_paths": ["scripts/example.py"], "diff_lines": 12,
        }
        self.assertTrue(self.evaluate("branch.update", context)["allowed"])
        denied_path = {**context, "changed_paths": [".github/workflows/unsafe.yml"]}
        self.assertEqual(self.evaluate("branch.update", denied_path)["reason"], "path_explicitly_denied")
        unknown_path = {**context, "changed_paths": ["src/private.py"]}
        self.assertEqual(self.evaluate("branch.update", unknown_path)["reason"], "path_not_allowlisted")
        too_large = {**context, "diff_lines": 501}
        self.assertEqual(self.evaluate("branch.update", too_large)["reason"], "diff_limit_exceeded")
        no_evidence = {**context, "input_evidence_ids": []}
        self.assertEqual(self.evaluate("branch.update", no_evidence)["reason"], "required_evidence_missing")
        no_key = {**context, "idempotency_key": ""}
        self.assertEqual(self.evaluate("branch.update", no_key)["reason"], "idempotency_key_missing_or_invalid")

    def test_workflow_dispatch_requires_gateway_qualification_and_allowlisted_workflow(self):
        repository = {
            "id": 1484734686, "full_name": "mojtaba-arvin/openstrategist",
            "owner": {"id": 6056661, "login": "mojtaba-arvin"}, "visibility": "public",
            "archived": False, "disabled": False, "default_branch": "main",
            "default_branch_sha": "a" * 40,
        }
        context = {
            "project_id": "project-openstrategist-demo",
            "proposal_id": "decision-proposal:sha256:" + "1" * 64,
            "idempotency_key": "openstrategist-collector-dispatch",
            "workflow": ".github/workflows/collect-github-evidence.yml", "ref": "main",
            "gateway_registered": True, "gateway_instance_qualified": True,
            "gateway_operation": "workflow.dispatch", "gateway_request_id": "openstrategist-collector-001",
            "workflow_inputs": {"mapping_path": "data/projects/collector-map.json"},
            "source_sha": "b" * 40, "head_sha": "b" * 40, "base_sha": "a" * 40,
            "protection_verified": True, "required_checks_state": "success",
            "review_threads_resolved": True, "mergeable": True, "admin_override": False,
        }
        self.assertTrue(evaluate_action(PRODUCTION_POLICY, repository, "workflow.dispatch", actor_id=6056661, context=context)["allowed"])
        wrong_workflow = {**context, "workflow": ".github/workflows/deploy.yml"}
        self.assertEqual(evaluate_action(PRODUCTION_POLICY, repository, "workflow.dispatch", actor_id=6056661, context=wrong_workflow)["reason"], "workflow_not_allowlisted_or_gateway_not_verified")
        secret_input = {**context, "workflow_inputs": {"token": "not-allowed"}}
        self.assertEqual(evaluate_action(PRODUCTION_POLICY, repository, "workflow.dispatch", actor_id=6056661, context=secret_input)["reason"], "workflow_secret_inputs_are_forbidden")
        unqualified = {**context, "gateway_instance_qualified": False}
        self.assertEqual(evaluate_action(PRODUCTION_POLICY, repository, "workflow.dispatch", actor_id=6056661, context=unqualified)["reason"], "workflow_not_allowlisted_or_gateway_not_verified")
        self.assertEqual(evaluate_action(PRODUCTION_POLICY, repository, "workflow.dispatch", actor_id=6056661, context={**context, "review_threads_resolved": False})["reason"], "review_threads_not_resolved")
        self.assertEqual(evaluate_action(PRODUCTION_POLICY, repository, "workflow.dispatch", actor_id=6056661, context={**context, "admin_override": True})["reason"], "mergeability_or_normal_merge_path_not_verified")
        self.assertEqual(evaluate_action(PRODUCTION_POLICY, repository, "workflow.dispatch", actor_id=6056661, context={**context, "required_checks_state": "failure"})["reason"], "required_checks_not_successful")
        self.assertEqual(evaluate_action(PRODUCTION_POLICY, repository, "workflow.dispatch", actor_id=6056661, context={**context, "base_sha": "c" * 40})["reason"], "base_sha_changed")


    def test_production_policy_pre_authorizes_merge_only_with_normal_governance(self):
        context = {
            "project_id": "project-openstrategist-demo",
            "proposal_id": "decision-proposal:sha256:" + "1" * 64,
            "idempotency_key": "issue-62-governed-merge",
            "input_evidence_ids": ["ev-1"],
            "base_branch": "main", "head_branch": "feat/issue-62-add-policy-check",
            "head_repo_id": 101, "head_sha": "b" * 40, "base_sha": "a" * 40,
            "required_checks_state": "success", "protection_verified": True,
            "review_threads_resolved": True, "mergeable": True, "admin_override": False,
        }
        self.assertTrue(self.evaluate("pull_request.merge", context, policy=PRODUCTION_POLICY)["allowed"])
        failed = {**context, "required_checks_state": "failure"}
        self.assertEqual(self.evaluate("pull_request.merge", failed, policy=PRODUCTION_POLICY)["reason"], "required_checks_not_successful")

    def test_production_policy_authorizes_branch_delete_only_through_exact_gateway_guardrails(self):
        context = {
            "project_id": "project-openstrategist-demo",
            "proposal_id": "decision-proposal:sha256:" + "1" * 64,
            "idempotency_key": "issue-344-branch-delete",
            "input_evidence_ids": ["branch-inventory:sha256:" + "2" * 64],
            "branch": "work/issue-344-execution",
            "ref": "heads/work/issue-344-execution",
            "expected_sha": "b" * 40,
            "branch_ref_sha": "b" * 40,
            "expected_default_branch_sha": "a" * 40,
            "gateway_operation": "rest.refs.delete",
            "gateway_capability_verified": True,
            "gateway_instance_qualified": True,
            "gateway_actor_authorized": True,
            "gateway_preflight_verified": True,
            "gateway_request_id": "openstrategist-gh005-issue344",
            "confirm_no_linked_issue_work": True,
            "open_pull_request_references": 0,
            "active_workflow_references": 0,
            "lifecycle_disposition": "DELETE",
            "lifecycle_evidence": "Reviewed exact ref SHA; no linked work or active references.",
            "unique_content_preserved": True,
            "content_preservation_evidence_id": "merged-tree:sha256:" + "3" * 64,
            "post_delete_absence_verification_required": True,
        }
        self.assertTrue(self.evaluate("branch.delete", context, policy=PRODUCTION_POLICY)["allowed"])
        for patch, reason in (
            ({"gateway_operation": "rest.contents.delete"}, "branch_delete_requires_verified_gateway_preflight"),
            ({"expected_sha": "c" * 40}, "branch_delete_requires_exact_ref_sha"),
            ({"confirm_no_linked_issue_work": False}, "branch_delete_linked_issue_work_not_cleared"),
            ({"open_pull_request_references": 1}, "branch_delete_open_pull_request_reference"),
            ({"active_workflow_references": 1}, "branch_delete_active_workflow_reference"),
            ({"unique_content_preserved": False}, "branch_delete_unique_content_not_preserved"),
            ({"post_delete_absence_verification_required": False}, "branch_delete_postcondition_verification_missing"),
        ):
            with self.subTest(patch=patch):
                self.assertEqual(self.evaluate("branch.delete", {**context, **patch},
                                               policy=PRODUCTION_POLICY)["reason"], reason)
        discard = {**context, "lifecycle_disposition": "DISCARD", "unique_content_preserved": False}
        self.assertEqual(self.evaluate("branch.delete", discard, policy=PRODUCTION_POLICY)["reason"],
                         "branch_delete_discard_not_explicitly_confirmed")
        self.assertTrue(self.evaluate("branch.delete", {**discard, "confirm_unique_content_discard": True},
                                      policy=PRODUCTION_POLICY)["allowed"])
        self.assertEqual(self.evaluate("branch.delete", {**context, "branch": "main", "ref": "heads/main"},
                                       policy=PRODUCTION_POLICY)["reason"],
                         "branch_delete_requires_non_default_issue_branch")
        no_evidence = {**context, "lifecycle_evidence": ""}
        self.assertEqual(self.evaluate("branch.delete", no_evidence, policy=PRODUCTION_POLICY)["reason"],
                         "branch_delete_lifecycle_evidence_missing")

    def test_closed_issue_344_policy_migration_exception_is_retired(self):
        path = "policies/autonomy/v1/self-owned-pilot.json"
        self.assertFalse(any(
            item["issue"].endswith("/344")
            for item in PRODUCTION_POLICY["scope"]["path_exceptions"]
        ))
        context = {
            "branch": "work/issue-344-execution", "force_push": False,
            "project_id": "project-openstrategist-demo",
            "proposal_id": "decision-proposal:sha256:" + "1" * 64,
            "idempotency_key": "issue-344-policy-update",
            "input_evidence_ids": ["owner-approval:issue-344"],
            "source_sha": "b" * 40, "base_sha": "a" * 40,
            "changed_paths": [path], "diff_lines": 80,
        }
        self.assertEqual(
            self.evaluate("branch.update", context, policy=PRODUCTION_POLICY)["reason"],
            "path_explicitly_denied",
        )
        pr_context = {
            "head_branch": "work/issue-344-execution", "base_branch": "main",
            "head_repo_id": 101, "issue_number": 344,
            "project_id": "project-openstrategist-demo",
            "proposal_id": "decision-proposal:sha256:" + "1" * 64,
            "idempotency_key": "issue-344-policy-pr",
            "input_evidence_ids": ["owner-approval:issue-344"],
            "source_sha": "b" * 40, "head_sha": "b" * 40, "base_sha": "a" * 40,
            "changed_paths": [path], "diff_lines": 250,
        }
        self.assertEqual(
            self.evaluate("pull_request.create", pr_context, policy=PRODUCTION_POLICY)["reason"],
            "path_explicitly_denied",
        )

    def test_audit_record_preserves_policy_actor_repository_evidence_and_result(self):
        record = build_audit_record(
            POLICY,
            actor={"id": 6056661, "login": "mojtaba-arvin"},
            repository_id=101,
            action="assessment.run",
            input_evidence_ids=["ev-2", "ev-1", "ev-2"],
            timestamp="2026-12-10T12:00:00Z",
            result={"status": "completed"},
            stop_or_rollback_status="none",
        )
        self.assertEqual(record["policy_version"], "1.3")
        self.assertEqual(record["input_evidence_ids"], ["ev-2", "ev-1"])
        self.assertEqual(record["repository_id"], 101)
        with self.assertRaises(PolicyError):
            build_audit_record(
                POLICY, actor={}, repository_id=101, action="assessment.run",
                input_evidence_ids=[], timestamp="", result={}, stop_or_rollback_status="none",
            )


if __name__ == "__main__":
    unittest.main()
