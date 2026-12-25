"""Fail-closed evaluation of the unattended repository autonomy policy.

This module evaluates authority only. It does not call GitHub, dispatch Gateway
operations, or treat a decision proposal as permission to execute.
"""
from __future__ import annotations

import json
import re
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any

POLICY_VERSION = "1.3"
BRANCH_RE = re.compile(
    r"^(feat|fix|test|docs|refactor|perf|ci|build|chore|audit|quality|work)/"
    r"issue-[1-9][0-9]*-[a-z0-9]+(?:-[a-z0-9]+)*$"
)
HARD_DENY = {
    "repository.default_branch.write",
    "repository.delete",
    "git.force_push",
    "governance.bypass",
    "ci.weaken",
    "secret.read",
    "secret.write",
    "release.publish",
    "deployment.create",
    "billing.*",
    "external.write",
    "pull_request.admin_merge",
}


class PolicyError(ValueError):
    """Raised when an autonomy policy is malformed or incomplete."""


def load_policy(path: str | Path) -> dict[str, Any]:
    """Load a JSON policy document; invalid JSON fails closed."""
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise PolicyError(f"cannot load autonomy policy: {exc}") from exc
    validate_policy(value)
    return value


def validate_policy(policy: Any) -> None:
    """Validate security-critical policy invariants without external dependencies."""
    if not isinstance(policy, dict):
        raise PolicyError("policy must be an object")
    required = {
        "schema_version", "policy_id", "status", "owner", "scope",
        "operations", "limits", "merge", "stop_conditions", "audit",
    }
    if not required.issubset(policy):
        raise PolicyError("policy is missing required fields")
    if policy["schema_version"] != POLICY_VERSION:
        raise PolicyError("unsupported policy schema version")
    if policy["status"] not in {"enabled", "disabled"}:
        raise PolicyError("policy status must be enabled or disabled")
    owner = policy["owner"]
    scope = policy["scope"]
    operations = policy["operations"]
    limits = policy["limits"]
    merge = policy["merge"]
    audit = policy["audit"]
    if not isinstance(owner, dict) or not isinstance(owner.get("github_user_id"), int) or owner["github_user_id"] <= 0:
        raise PolicyError("owner.github_user_id must be a positive integer")
    if not isinstance(owner.get("login"), str) or not owner["login"].strip():
        raise PolicyError("owner.login is required")
    if not isinstance(scope, dict) or scope.get("require_verified_owner") is not True:
        raise PolicyError("verified repository ownership is mandatory")
    if scope.get("repository_selection") not in {"owner_owned", "allowlist"}:
        raise PolicyError("unsupported repository selection mode")
    if not isinstance(scope.get("allowlist"), list) or not isinstance(scope.get("denylist"), list):
        raise PolicyError("scope allowlist and denylist must be arrays")
    for field in ("allowed_paths", "denied_paths", "allowed_workflows"):
        if not isinstance(scope.get(field), list):
            raise PolicyError(f"scope.{field} must be an array")
    if not scope["allowed_paths"] or not scope["denied_paths"]:
        raise PolicyError("path allowlist and denylist must be non-empty")
    mandatory_denied_paths = {
        ".github/workflows/**", ".github/agent-*", "policies/**",
        "**/.env*", "**/*.pem", "**/*.key", "**/secrets/**",
    }
    if not mandatory_denied_paths.issubset(set(scope["denied_paths"])):
        raise PolicyError("the global workflow, policy, credential, and secret deny patterns cannot be removed")
    exceptions = scope.get("path_exceptions", [])
    if not isinstance(exceptions, list):
        raise PolicyError("scope.path_exceptions must be an array")
    seen_exception_keys = set()
    seen_exception_ids = set()
    for exception in exceptions:
        if not isinstance(exception, dict):
            raise PolicyError("path exceptions must be objects")
        path = exception.get("path")
        action_name = exception.get("action")
        if (
            not isinstance(path, str) or not path or path.startswith("/")
            or ".." in path.split("/") or any(char in path for char in "*?[]{}")
            or action_name not in {"branch.update", "pull_request.create", "pull_request.merge"}
        ):
            raise PolicyError("path exceptions require an exact repository-relative path and supported action")
        exception_key = (path, action_name)
        if exception_key in seen_exception_keys:
            raise PolicyError("path exceptions require unique exact path/action pairs")
        seen_exception_keys.add(exception_key)
        exception_id = exception.get("exception_id")
        rationale = exception.get("rationale")
        approved_specs = {
            (
                ".github/workflows/execution-controller.yml",
                "pull_request.create",
                "owner-approved-issue-227-execution-controller",
                "https://github.com/mojtaba-arvin/openstrategist/issues/227",
            ),
            (
                ".github/workflows/openstrategist-evidence-processing.yml",
                "pull_request.create",
                "owner-approved-issue-354-read-only-processing-workflow-pr",
                "https://github.com/mojtaba-arvin/openstrategist/issues/354",
            ),
            (
                ".github/workflows/openstrategist-evidence-processing.yml",
                "branch.update",
                "owner-approved-issue-354-read-only-processing-workflow-update",
                "https://github.com/mojtaba-arvin/openstrategist/issues/354",
            ),
            (
                ".github/agent-capability-status.md",
                "pull_request.create",
                "owner-approved-issue-354-gateway-capability-status-pr",
                "https://github.com/mojtaba-arvin/openstrategist/issues/354",
            ),
            (
                ".github/agent-capability-status.md",
                "branch.update",
                "owner-approved-issue-354-gateway-capability-status-update",
                "https://github.com/mojtaba-arvin/openstrategist/issues/354",
            ),

            (
                ".github/workflows/openstrategist-evidence-processing.yml",
                "pull_request.merge",
                "owner-approved-issue-354-read-only-processing-workflow-merge",
                "https://github.com/mojtaba-arvin/openstrategist/issues/354",
            ),
            (
                ".github/agent-capability-status.md",
                "pull_request.merge",
                "owner-approved-issue-354-gateway-capability-status-merge",
                "https://github.com/mojtaba-arvin/openstrategist/issues/354",
            ),
            (
                "policies/autonomy/v1/self-owned-pilot.json",
                "pull_request.merge",
                "owner-approved-issue-354-active-policy-merge",
                "https://github.com/mojtaba-arvin/openstrategist/issues/354",
            ),
            (
                "policies/autonomy/v1/self-owned-pilot.json",
                "pull_request.create",
                "owner-approved-issue-354-active-policy-pr",
                "https://github.com/mojtaba-arvin/openstrategist/issues/354",
            ),
            (
                "policies/autonomy/v1/self-owned-pilot.json",
                "branch.update",
                "owner-approved-issue-354-active-policy-update",
                "https://github.com/mojtaba-arvin/openstrategist/issues/354",
            ),
        }
        if (
            (path, action_name, exception_id, exception.get("issue")) not in approved_specs
            or exception_id in seen_exception_ids
            or exception.get("approved_by") != owner["github_user_id"]
            or not isinstance(exception.get("approved_at"), str)
            or not isinstance(rationale, str)
            or len(rationale.strip()) < 20
        ):
            raise PolicyError("path exception does not match an exact owner-approved migration or workflow scope")
        seen_exception_ids.add(exception_id)
        if path == ".github/workflows/execution-controller.yml" and path not in scope["allowed_workflows"]:
            raise PolicyError("the execution-controller exception must also be an explicitly allowlisted Gateway workflow")
    if not isinstance(operations, dict) or not isinstance(operations.get("allowed"), list) or not isinstance(operations.get("denied"), list):
        raise PolicyError("operations.allowed and operations.denied must be arrays")
    if not isinstance(operations.get("require_evidence"), list):
        raise PolicyError("operations.require_evidence must be an array")
    if set(operations["allowed"]) & set(operations["denied"]):
        raise PolicyError("an operation cannot be both allowed and denied")
    if set(operations["allowed"]) & HARD_DENY:
        raise PolicyError("policy attempts to enable an unconditionally denied operation")
    if "branch.delete" in operations["allowed"] and "branch.delete" not in operations["require_evidence"]:
        raise PolicyError("branch deletion must require immutable evidence")
    if not isinstance(limits, dict):
        raise PolicyError("limits must be an object")
    for key in (
        "max_actions_per_cycle", "max_changes_per_cycle",
        "max_pull_requests_per_cycle", "max_pull_requests_per_repository",
        "max_concurrent_repositories", "max_api_requests_per_hour",
        "max_model_cost_usd_per_cycle", "max_diff_files", "max_diff_lines",
        "max_retry_attempts",
    ):
        if key not in limits or not isinstance(limits[key], (int, float)) or isinstance(limits[key], bool) or limits[key] < 0:
            raise PolicyError(f"limits.{key} must be a non-negative number")
    if limits["max_actions_per_cycle"] < 1 or limits["max_concurrent_repositories"] < 1 or limits["max_api_requests_per_hour"] < 1:
        raise PolicyError("action, concurrency, and API limits must be positive")
    if limits["max_diff_files"] < 1 or limits["max_diff_lines"] < 1:
        raise PolicyError("diff file and line limits must be positive")
    if not isinstance(merge, dict):
        raise PolicyError("merge policy must be an object")
    if merge.get("allow_admin_merge") is not False:
        raise PolicyError("admin merge must remain disabled")
    for key in ("require_verified_protection", "require_all_checks_success", "require_resolved_review_threads"):
        if merge.get(key) is not True:
            raise PolicyError(f"merge.{key} must remain true")
    if merge.get("enabled") is True and "pull_request.merge" not in operations["allowed"]:
        raise PolicyError("merge is enabled but pull_request.merge is not explicitly allowed")
    if not isinstance(policy.get("stop_conditions"), list) or not policy["stop_conditions"]:
        raise PolicyError("at least one stop condition is required")
    if not isinstance(audit, dict) or audit.get("required") is not True:
        raise PolicyError("mandatory audit is required")
    for key in (
        "record_policy_version", "record_actor", "record_repository_id",
        "record_input_evidence_ids", "record_action", "record_timestamp",
        "record_result", "record_stop_or_rollback_status",
    ):
        if audit.get(key) is not True:
            raise PolicyError(f"audit.{key} must be true")


def _repository_identity(repository: dict[str, Any]) -> tuple[int, int, str, str]:
    repo_id = repository.get("id")
    owner = repository.get("owner") or {}
    owner_id = owner.get("id", repository.get("owner_id"))
    owner_login = owner.get("login", repository.get("owner_login", ""))
    login = repository.get("full_name", "").split("/", 1)[0] or owner_login
    if not isinstance(repo_id, int) or repo_id <= 0 or not isinstance(owner_id, int) or owner_id <= 0:
        raise PolicyError("repository and owner IDs must be verified positive integers")
    if not isinstance(owner_login, str) or not owner_login or not isinstance(login, str) or not login:
        raise PolicyError("repository owner identity is incomplete")
    visibility = repository.get("visibility")
    if visibility is None:
        visibility = "private" if repository.get("private") is True else "public"
    if visibility not in {"public", "private", "internal"}:
        raise PolicyError("repository visibility is unknown")
    return repo_id, owner_id, owner_login, visibility


def evaluate_action(
    policy: dict[str, Any],
    repository: dict[str, Any],
    action: str,
    *,
    actor_id: int,
    context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Return a deterministic allow/deny result; all missing proof denies."""
    context = context or {}
    repo_id = repository.get("id") if isinstance(repository, dict) else None

    def deny(reason: str) -> dict[str, Any]:
        return {
            "allowed": False, "reason": reason, "policy_version": POLICY_VERSION,
            "policy_id": policy.get("policy_id") if isinstance(policy, dict) else None,
            "repository_id": repo_id, "action": action,
        }

    try:
        validate_policy(policy)
        if policy["status"] != "enabled":
            return deny("policy_disabled")
        if actor_id != policy["owner"]["github_user_id"]:
            return deny("authenticated_actor_is_not_policy_owner")
        repo_id, owner_id, owner_login, visibility = _repository_identity(repository)
        if owner_id != policy["owner"]["github_user_id"] or owner_login.casefold() != policy["owner"]["login"].casefold():
            return deny("repository_owner_not_verified")
        scope = policy["scope"]
        if repo_id in scope["denylist"]:
            return deny("repository_explicitly_denied")
        if scope["repository_selection"] == "allowlist" and repo_id not in scope["allowlist"]:
            return deny("repository_not_allowlisted")
        if visibility != "public" and scope.get("include_private") is not True:
            return deny("repository_visibility_not_authorized")
        if repository.get("archived") is True and scope.get("include_archived") is not True:
            return deny("repository_archived")
        if repository.get("disabled") is True:
            return deny("repository_disabled")
        if action in HARD_DENY or action in policy["operations"]["denied"]:
            return deny("operation_explicitly_denied")
        if action not in policy["operations"]["allowed"]:
            return deny("operation_not_allowlisted")
        stop_flags = set(context.get("stop_flags", []))
        if stop_flags.intersection(policy["stop_conditions"]):
            return deny("stop_condition_active")
        limits = policy["limits"]
        if context.get("actions_this_cycle", 0) >= limits["max_actions_per_cycle"]:
            return deny("cycle_action_limit_reached")
        if context.get("api_requests_this_hour", 0) >= limits["max_api_requests_per_hour"]:
            return deny("api_rate_limit_reached")
        if context.get("model_cost_usd_this_cycle", 0) > limits["max_model_cost_usd_per_cycle"]:
            return deny("model_budget_exceeded")
        if context.get("concurrent_repositories", 0) >= limits["max_concurrent_repositories"]:
            return deny("concurrency_limit_reached")

        if action in policy["operations"]["require_evidence"]:
            evidence_ids = context.get("input_evidence_ids", [])
            upstream_ids = context.get("upstream_run_ids", [])
            if not isinstance(evidence_ids, list) or not isinstance(upstream_ids, list) or not (evidence_ids or upstream_ids):
                return deny("required_evidence_missing")
        mutating_actions = {"branch.create", "branch.update", "branch.delete", "pull_request.create", "pull_request.merge", "workflow.dispatch"}
        if action in mutating_actions:
            if not isinstance(context.get("project_id"), str) or not context["project_id"]:
                return deny("project_id_missing")
            if not isinstance(context.get("proposal_id"), str) or not context["proposal_id"]:
                return deny("decision_proposal_missing")
            if not isinstance(context.get("idempotency_key"), str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{7,127}", context["idempotency_key"]):
                return deny("idempotency_key_missing_or_invalid")
            if context.get("retry_attempt", 0) > limits["max_retry_attempts"]:
                return deny("retry_budget_exceeded")
        if action in {"branch.update", "pull_request.create"}:
            paths = context.get("changed_paths")
            if not isinstance(paths, list) or not paths:
                return deny("changed_paths_missing")
            diff_lines = context.get("diff_lines")
            if not isinstance(diff_lines, int) or isinstance(diff_lines, bool) or diff_lines < 0:
                return deny("diff_statistics_missing")
            if len(paths) > limits["max_diff_files"] or diff_lines > limits["max_diff_lines"]:
                return deny("diff_limit_exceeded")
            for changed_path in paths:
                exception = next((
                    item for item in scope.get("path_exceptions", [])
                    if item["path"] == changed_path
                    and item["action"] == action
                    and context.get("governance_exception_id") == item["exception_id"]
                ), None)
                if not isinstance(changed_path, str):
                    return deny("path_explicitly_denied")
                if any(fnmatchcase(changed_path, pattern) for pattern in scope["denied_paths"]) and not exception:
                    return deny("path_explicitly_denied")
                if exception and exception["issue"].endswith("/344"):
                    if context.get("issue_number") != 344 or context.get("governance_issue_state") != "open":
                        return deny("policy_migration_exception_not_active")
                if not exception and not any(fnmatchcase(changed_path, pattern) for pattern in scope["allowed_paths"]):
                    return deny("path_not_allowlisted")
        if action == "workflow.dispatch":
            if (
                not re.fullmatch(r"[0-9a-f]{40}", str(context.get("source_sha", "")))
                or context.get("head_sha") != context.get("source_sha")
                or not re.fullmatch(r"[0-9a-f]{40}", str(context.get("base_sha", "")))
            ):
                return deny("workflow_dispatch_requires_exact_source_head_and_base_shas")
            if repository.get("default_branch_sha") and context["base_sha"] != repository["default_branch_sha"]:
                return deny("base_sha_changed")
            if context.get("protection_verified") is not True:
                return deny("repository_protection_not_verified")
            if context.get("required_checks_state") != "success":
                return deny("required_checks_not_successful")
            if context.get("review_threads_resolved") is not True:
                return deny("review_threads_not_resolved")
            if context.get("mergeable") is not True or context.get("admin_override") is not False:
                return deny("mergeability_or_normal_merge_path_not_verified")
            workflow = context.get("workflow")
            if context.get("ref") != repository.get("default_branch"):
                return deny("workflow_dispatch_must_target_default_branch")
            if (
                workflow not in scope["allowed_workflows"]
                or workflow == ".github/workflows/execution-controller.yml"
                or context.get("gateway_registered") is not True
                or context.get("gateway_instance_qualified") is not True
                or context.get("gateway_operation") != "workflow.dispatch"
            ):
                return deny("workflow_not_allowlisted_or_gateway_not_verified")
            if not isinstance(context.get("gateway_request_id"), str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{7,127}", context["gateway_request_id"]):
                return deny("gateway_request_id_missing_or_invalid")
            inputs = context.get("workflow_inputs", {})
            if not isinstance(inputs, dict) or any(not isinstance(key, str) or not isinstance(value, str) for key, value in inputs.items()):
                return deny("workflow_inputs_must_be_string_values")
            if any(re.search(r"secret|token|password|private[_-]?key", key, re.IGNORECASE) for key in inputs):
                return deny("workflow_secret_inputs_are_forbidden")

        default_branch = repository.get("default_branch")
        if action in {"branch.create", "branch.update"}:
            branch = context.get("branch")
            if not isinstance(branch, str) or not BRANCH_RE.fullmatch(branch):
                return deny("topic_branch_must_reference_a_valid_issue")
            if branch == default_branch or context.get("force_push") is not False:
                return deny("default_branch_or_force_push_is_forbidden")
            if not re.fullmatch(r"[0-9a-f]{40}", str(context.get("source_sha", ""))) or not re.fullmatch(r"[0-9a-f]{40}", str(context.get("base_sha", ""))):
                return deny("branch_change_requires_exact_source_and_base_shas")
            if repository.get("default_branch_sha") and context["base_sha"] != repository["default_branch_sha"]:
                return deny("base_sha_changed")
            if action == "branch.create":
                if context["source_sha"] != context["base_sha"]:
                    return deny("new_branch_source_must_equal_verified_base_sha")
                issue_number = context.get("issue_number")
                match = re.match(r"^(?:feat|fix|test|docs|refactor|perf|ci|build|chore|audit|quality|work)/issue-([1-9][0-9]*)-", branch)
                if not isinstance(issue_number, int) or not match or int(match.group(1)) != issue_number:
                    return deny("branch_creation_requires_matching_issue_number")
            if context.get("changes_this_cycle", 0) >= limits["max_changes_per_cycle"]:
                return deny("cycle_change_limit_reached")
        elif action == "pull_request.create":
            head = context.get("head_branch")
            if not isinstance(head, str) or not BRANCH_RE.fullmatch(head):
                return deny("pull_request_head_must_be_a_valid_topic_branch")
            if context.get("base_branch") != default_branch or context.get("head_repo_id") != repo_id:
                return deny("pull_request_must_target_default_branch_from_same_repository")
            if repository.get("default_branch_sha") and context.get("base_sha") != repository["default_branch_sha"]:
                return deny("base_sha_changed")
            issue_number = context.get("issue_number")
            match = re.match(r"^(?:feat|fix|test|docs|refactor|perf|ci|build|chore|audit|quality|work)/issue-([1-9][0-9]*)-", head)
            if not isinstance(issue_number, int) or not match or int(match.group(1)) != issue_number:
                return deny("pull_request_issue_number_mismatch")
            if not re.fullmatch(r"[0-9a-f]{40}", str(context.get("source_sha", ""))) or not re.fullmatch(r"[0-9a-f]{40}", str(context.get("base_sha", ""))):
                return deny("pull_request_requires_exact_source_and_base_shas")
            if context.get("head_sha") != context.get("source_sha"):
                return deny("pull_request_source_sha_mismatch")
            if context.get("pull_requests_this_cycle", 0) >= limits["max_pull_requests_per_cycle"]:
                return deny("cycle_pull_request_limit_reached")
            if context.get("pull_requests_for_repository", 0) >= limits["max_pull_requests_per_repository"]:
                return deny("repository_pull_request_limit_reached")
        elif action == "branch.delete":
            branch = context.get("branch")
            expected_sha = context.get("expected_sha")
            expected_default_sha = context.get("expected_default_branch_sha")
            if not isinstance(branch, str) or not BRANCH_RE.fullmatch(branch) or branch == default_branch:
                return deny("branch_delete_requires_non_default_issue_branch")
            if context.get("ref") != f"heads/{branch}":
                return deny("branch_delete_ref_mismatch")
            if not re.fullmatch(r"[0-9a-f]{40}", str(expected_sha or "")) or context.get("branch_ref_sha") != expected_sha:
                return deny("branch_delete_requires_exact_ref_sha")
            if not re.fullmatch(r"[0-9a-f]{40}", str(expected_default_sha or "")):
                return deny("branch_delete_requires_exact_default_branch_sha")
            if repository.get("default_branch_sha") and expected_default_sha != repository["default_branch_sha"]:
                return deny("base_sha_changed")
            if (
                context.get("gateway_operation") != "rest.refs.delete"
                or context.get("gateway_capability_verified") is not True
                or context.get("gateway_instance_qualified") is not True
                or context.get("gateway_actor_authorized") is not True
                or context.get("gateway_preflight_verified") is not True
            ):
                return deny("branch_delete_requires_verified_gateway_preflight")
            request_id = context.get("gateway_request_id")
            if not isinstance(request_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{7,127}", request_id):
                return deny("gateway_request_id_missing_or_invalid")
            if context.get("confirm_no_linked_issue_work") is not True:
                return deny("branch_delete_linked_issue_work_not_cleared")
            open_pr_refs = context.get("open_pull_request_references")
            active_workflow_refs = context.get("active_workflow_references")
            if not isinstance(open_pr_refs, int) or isinstance(open_pr_refs, bool) or open_pr_refs != 0:
                return deny("branch_delete_open_pull_request_reference")
            if not isinstance(active_workflow_refs, int) or isinstance(active_workflow_refs, bool) or active_workflow_refs != 0:
                return deny("branch_delete_active_workflow_reference")
            lifecycle_evidence = context.get("lifecycle_evidence")
            if not isinstance(lifecycle_evidence, str) or not lifecycle_evidence.strip():
                return deny("branch_delete_lifecycle_evidence_missing")
            disposition = context.get("lifecycle_disposition")
            if disposition == "DELETE":
                if (
                    context.get("unique_content_preserved") is not True
                    or not isinstance(context.get("content_preservation_evidence_id"), str)
                    or not context["content_preservation_evidence_id"].strip()
                ):
                    return deny("branch_delete_unique_content_not_preserved")
            elif disposition == "DISCARD":
                if context.get("confirm_unique_content_discard") is not True:
                    return deny("branch_delete_discard_not_explicitly_confirmed")
            else:
                return deny("branch_delete_requires_explicit_lifecycle_disposition")
            if context.get("post_delete_absence_verification_required") is not True:
                return deny("branch_delete_postcondition_verification_missing")
        elif action == "pull_request.merge":
            if not re.fullmatch(r"[0-9a-f]{40}", str(context.get("head_sha", ""))) or not re.fullmatch(r"[0-9a-f]{40}", str(context.get("base_sha", ""))):
                return deny("merge_requires_exact_head_and_base_shas")
            if policy["merge"].get("enabled") is not True:
                return deny("merge_not_enabled")
            if context.get("base_branch") != default_branch or context.get("head_repo_id") != repo_id:
                return deny("merge_scope_not_verified")
            if repository.get("default_branch_sha") and context.get("base_sha") != repository["default_branch_sha"]:
                return deny("base_sha_changed")
            if context.get("head_branch") == default_branch or not isinstance(context.get("head_branch"), str):
                return deny("default_branch_cannot_be_a_pull_request_head")
            if context.get("required_checks_state") != "success":
                return deny("required_checks_not_successful")
            if context.get("protection_verified") is not True:
                return deny("repository_protection_not_verified")
            if context.get("review_threads_resolved") is not True:
                return deny("review_threads_not_resolved")
            if context.get("mergeable") is not True or context.get("admin_override") is not False:
                return deny("mergeability_or_normal_merge_path_not_verified")
        return {
            "allowed": True, "reason": "policy_allows_action",
            "policy_version": POLICY_VERSION, "policy_id": policy["policy_id"],
            "repository_id": repo_id, "action": action,
        }
    except (PolicyError, TypeError, KeyError) as exc:
        return deny(f"policy_or_evidence_invalid:{exc}")


def build_audit_record(
    policy: dict[str, Any],
    *,
    actor: dict[str, Any],
    repository_id: int,
    action: str,
    input_evidence_ids: list[str],
    timestamp: str,
    result: dict[str, Any],
    stop_or_rollback_status: str,
) -> dict[str, Any]:
    """Build the minimum immutable audit envelope for every decision/action."""
    validate_policy(policy)
    if not actor.get("id") or not actor.get("login") or repository_id <= 0 or not action or not timestamp:
        raise PolicyError("audit actor, repository, action, and timestamp are required")
    if not isinstance(input_evidence_ids, list) or any(not isinstance(item, str) or not item for item in input_evidence_ids):
        raise PolicyError("audit evidence IDs must be non-empty strings")
    return {
        "policy_id": policy["policy_id"],
        "policy_version": policy["schema_version"],
        "actor": {"id": actor["id"], "login": actor["login"]},
        "repository_id": repository_id,
        "input_evidence_ids": list(dict.fromkeys(input_evidence_ids)),
        "action": action,
        "timestamp": timestamp,
        "result": result,
        "stop_or_rollback_status": stop_or_rollback_status,
    }
