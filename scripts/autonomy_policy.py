"""Fail-closed evaluation of the unattended repository autonomy policy.

This module evaluates authority only. It does not call GitHub, dispatch Gateway
operations, or treat a decision proposal as permission to execute.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

POLICY_VERSION = "1.0"
BRANCH_RE = re.compile(
    r"^(feat|fix|test|docs|refactor|perf|ci|build|chore|audit|quality)/"
    r"issue-[1-9][0-9]*-[a-z0-9]+(?:-[a-z0-9]+)*$"
)
HARD_DENY = {
    "repository.default_branch.write",
    "repository.delete",
    "branch.delete",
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
    if not isinstance(operations, dict) or not isinstance(operations.get("allowed"), list) or not isinstance(operations.get("denied"), list):
        raise PolicyError("operations.allowed and operations.denied must be arrays")
    if set(operations["allowed"]) & HARD_DENY:
        raise PolicyError("policy attempts to enable an unconditionally denied operation")
    if not isinstance(limits, dict):
        raise PolicyError("limits must be an object")
    for key in (
        "max_actions_per_cycle", "max_changes_per_cycle",
        "max_pull_requests_per_cycle", "max_pull_requests_per_repository",
        "max_concurrent_repositories", "max_api_requests_per_hour",
        "max_model_cost_usd_per_cycle",
    ):
        if key not in limits or not isinstance(limits[key], (int, float)) or isinstance(limits[key], bool) or limits[key] < 0:
            raise PolicyError(f"limits.{key} must be a non-negative number")
    if limits["max_actions_per_cycle"] < 1 or limits["max_concurrent_repositories"] < 1 or limits["max_api_requests_per_hour"] < 1:
        raise PolicyError("action, concurrency, and API limits must be positive")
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
        if context.get("concurrent_repositories", 0) > limits["max_concurrent_repositories"]:
            return deny("concurrency_limit_reached")

        default_branch = repository.get("default_branch")
        if action in {"branch.create", "branch.update"}:
            branch = context.get("branch")
            if not isinstance(branch, str) or not BRANCH_RE.fullmatch(branch):
                return deny("topic_branch_must_reference_a_valid_issue")
            if branch == default_branch or context.get("force_push") is not False:
                return deny("default_branch_or_force_push_is_forbidden")
            if context.get("changes_this_cycle", 0) >= limits["max_changes_per_cycle"]:
                return deny("cycle_change_limit_reached")
        elif action == "pull_request.create":
            head = context.get("head_branch")
            if not isinstance(head, str) or not BRANCH_RE.fullmatch(head):
                return deny("pull_request_head_must_be_a_valid_topic_branch")
            if context.get("base_branch") != default_branch or context.get("head_repo_id") != repo_id:
                return deny("pull_request_must_target_default_branch_from_same_repository")
            if context.get("pull_requests_this_cycle", 0) >= limits["max_pull_requests_per_cycle"]:
                return deny("cycle_pull_request_limit_reached")
            if context.get("pull_requests_for_repository", 0) >= limits["max_pull_requests_per_repository"]:
                return deny("repository_pull_request_limit_reached")
        elif action == "pull_request.merge":
            if policy["merge"].get("enabled") is not True:
                return deny("merge_not_enabled")
            if context.get("base_branch") != default_branch or context.get("head_repo_id") != repo_id:
                return deny("merge_scope_not_verified")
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
