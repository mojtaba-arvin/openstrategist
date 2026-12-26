"""Build auditable policy-gated execution plans; never perform side effects."""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

try:
    from scripts.autonomy_policy import build_audit_record, evaluate_action, load_policy
    from scripts.project_registry import ProjectRegistryError, validate_registry
    from scripts.evidence_ledger import build_analysis_ledger
    from scripts.evidence_ledger_storage import load_evidence_ledger
    from scripts.provenance_resolution import load_provenance_resolutions
except ModuleNotFoundError:
    from autonomy_policy import build_audit_record, evaluate_action, load_policy
    from project_registry import ProjectRegistryError, validate_registry
    from evidence_ledger import build_analysis_ledger
    from evidence_ledger_storage import load_evidence_ledger
    from provenance_resolution import load_provenance_resolutions

ROOT = Path(__file__).resolve().parents[1]
PLAN_SCHEMA = ROOT / "schemas" / "execution-plan-v1.schema.json"
EXECUTION_RECORD_SCHEMA = ROOT / "schemas" / "execution-record-v1.schema.json"
EXECUTION_RECORD_SCHEMA_PATHS = {
    "1.1": EXECUTION_RECORD_SCHEMA,
    "1.2": ROOT / "schemas" / "execution-record-v1.2.schema.json",
}
EXECUTION_LEDGER_SCHEMA = ROOT / "schemas" / "execution-ledger-v1.schema.json"
DEFAULT_EXECUTION_LEDGER = ROOT / "data" / "executions" / "ledger.json"
DEFAULT_PROJECT_REGISTRY = ROOT / "data" / "projects" / "registry.json"
DEFAULT_EVIDENCE_LEDGER = ROOT / "data" / "evidence-ledger" / "ledger.json"
EVIDENCE_LEDGER_SCHEMA = ROOT / "schemas" / "evidence-ledger-v1.schema.json"
DEFAULT_PROPOSAL_HISTORY = ROOT / "data" / "decision-proposals" / "history.json"
PROPOSAL_HISTORY_SCHEMA = ROOT / "schemas" / "decision-proposal-history-v1.schema.json"
PROPOSAL_SCHEMA = ROOT / "schemas" / "decision-proposal-v1.schema.json"
DEFAULT_DECISION_RECORDS_DIR = ROOT / "data" / "decision-records"
DECISION_RECORD_SCHEMA = ROOT / "schemas" / "decision-record.schema.json"
DECISION_RECORD_SCHEMA_PATHS = {
    "1.0": DECISION_RECORD_SCHEMA,
    "1.2": ROOT / "schemas" / "decision-record-v1.2.schema.json",
}


class ExecutionPlanError(ValueError):
    """Raised when an execution plan cannot be safely constructed."""


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ExecutionPlanError(f"{path}: invalid JSON ({type(exc).__name__})") from None
    if not isinstance(value, dict):
        raise ExecutionPlanError(f"{path}: expected a JSON object")
    return value


def _validate_versioned_record(record: dict[str, Any], schema_paths: dict[str, Path], label: str) -> dict[str, Any]:
    version = str(record.get("schema_version", ""))
    schema_path = schema_paths.get(version)
    if schema_path is None:
        raise ExecutionPlanError(f"{label}_schema_version_unsupported")
    schema = _load(schema_path)
    errors = list(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(record))
    if errors:
        raise ExecutionPlanError(f"{label}_invalid: {errors[0].message}")
    return record


def validate_execution_record(record: dict[str, Any]) -> dict[str, Any]:
    return _validate_versioned_record(record, EXECUTION_RECORD_SCHEMA_PATHS, "execution_record")


def validate_decision_record(record: dict[str, Any]) -> dict[str, Any]:
    return _validate_versioned_record(record, DECISION_RECORD_SCHEMA_PATHS, "decision_record")


def _sha(value: Any) -> str | None:
    return value if isinstance(value, str) and len(value) == 40 and all(c in "0123456789abcdef" for c in value) else None


def _parse_iso_datetime(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, TypeError, ValueError):
        raise ExecutionPlanError("measurement timestamps must be valid ISO 8601 date-times") from None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _validate_evidence_ledger(ledger: dict[str, Any]) -> dict[str, dict[str, Any]]:
    schema = _load(EVIDENCE_LEDGER_SCHEMA)
    errors = list(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(ledger))
    if errors:
        raise ExecutionPlanError(f"evidence ledger schema validation failed: {errors[0].message}")
    body = {key: value for key, value in ledger.items() if key != "ledger_digest"}
    actual = hashlib.sha256(
        json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    if ledger.get("ledger_digest") != actual:
        raise ExecutionPlanError("evidence ledger digest mismatch")
    return {item["evidence_id"]: item for item in ledger["records"]}


def load_execution_ledger(path: str | Path = DEFAULT_EXECUTION_LEDGER) -> dict[str, Any]:
    """Load and fully validate the append-only execution ledger."""
    ledger = _load(Path(path))
    schema = _load(EXECUTION_LEDGER_SCHEMA)
    errors = list(Draft202012Validator(schema).iter_errors(ledger))
    if errors:
        raise ExecutionPlanError(f"execution ledger schema validation failed: {errors[0].message}")
    body = {key: value for key, value in ledger.items() if key != "ledger_digest"}
    actual = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()
    if ledger.get("ledger_digest") != actual:
        raise ExecutionPlanError("execution ledger digest mismatch")
    for record in ledger["records"]:
        try:
            validate_execution_record(record)
        except ExecutionPlanError as exc:
            raise ExecutionPlanError(f"execution ledger contains invalid record: {exc}") from None
    return ledger



def _canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _validate_proposal_history(history: dict[str, Any]) -> dict[str, Any]:
    history_schema = _load(PROPOSAL_HISTORY_SCHEMA)
    proposal_schema = _load(PROPOSAL_SCHEMA)
    errors = list(Draft202012Validator(history_schema, format_checker=FormatChecker()).iter_errors(history))
    if errors:
        raise ExecutionPlanError("decision_proposal_history_invalid")
    body = {key: value for key, value in history.items() if key != "history_digest"}
    actual = hashlib.sha256(_canonical_json(body).encode("utf-8")).hexdigest()
    if history.get("history_digest") != actual:
        raise ExecutionPlanError("decision_proposal_history_digest_mismatch")
    identifiers = set()
    for proposal in history["proposals"]:
        errors = list(Draft202012Validator(proposal_schema, format_checker=FormatChecker()).iter_errors(proposal))
        if errors or proposal["proposal_id"] in identifiers:
            raise ExecutionPlanError("decision_proposal_history_invalid")
        identifiers.add(proposal["proposal_id"])
    return history


def load_proposal_history(path: str | Path = DEFAULT_PROPOSAL_HISTORY) -> dict[str, Any]:
    return _validate_proposal_history(_load(Path(path)))


def load_analysis_evidence_ledger(
    path: str | Path = DEFAULT_EVIDENCE_LEDGER,
    *,
    project_registry: dict[str, Any],
    root: str | Path = ROOT,
) -> dict[str, Any]:
    """Load the canonical ledger and derive the exact quarantine-filtered analysis view.

    Decision Proposals are generated against this analysis ledger, not the full
    append-only audit ledger. Execution preflight must validate the same view so
    quarantined evidence cannot authorize an action and valid proposal digests match.
    """
    full_ledger = load_evidence_ledger(Path(path), validate_schema=True)
    resolutions = load_provenance_resolutions(Path(root), full_ledger)
    return build_analysis_ledger(
        full_ledger,
        resolutions["quarantined_bundle_ids"],
        project_registry=project_registry,
    )


def load_execution_evidence_ledger(
    action: str,
    path: str | Path = DEFAULT_EVIDENCE_LEDGER,
    *,
    project_registry: dict[str, Any],
    root: str | Path = ROOT,
) -> dict[str, Any]:
    """Use the same evidence view as the artifact being authorized."""
    if action == "workflow.dispatch":
        return load_analysis_evidence_ledger(
            path, project_registry=project_registry, root=root
        )
    return load_evidence_ledger(Path(path))


def _validate_decision_records(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    identifiers = set()
    for record in records:
        try:
            validate_decision_record(record)
        except ExecutionPlanError:
            raise ExecutionPlanError("decision_record_invalid") from None
        if record["decision_id"] in identifiers:
            raise ExecutionPlanError("decision_record_invalid")
        identifiers.add(record["decision_id"])
    return records


def load_decision_records(directory: str | Path = DEFAULT_DECISION_RECORDS_DIR) -> list[dict[str, Any]]:
    root = Path(directory)
    paths = sorted(root.glob("*.json")) if root.exists() else []
    if len(paths) > 100:
        raise ExecutionPlanError("decision_record_count_exceeds_limit")
    records = [_load(path) for path in paths]
    return _validate_decision_records(records)


def _validate_human_decision(
    proposal_id: str,
    project_id: str,
    workflow: str,
    timestamp: str,
    policy: dict[str, Any],
    proposal_history: dict[str, Any],
    decision_records: list[dict[str, Any]],
    measurement_contracts: list[dict[str, Any]],
    workflow_inputs: dict[str, str],
    input_evidence_ids: list[str],
    hypothesis_ids: list[str],
    evidence_ledger_digest: str | None,
) -> str:
    history = _validate_proposal_history(proposal_history)
    records = _validate_decision_records(decision_records)
    proposals = [item for item in history["proposals"] if item.get("project_id") == project_id]
    if not proposals:
        raise ExecutionPlanError("decision_proposal_missing")
    latest = max(proposals, key=lambda item: (item.get("created_at", ""), item.get("version", 0), item.get("proposal_id", "")))
    if latest.get("proposal_id") != proposal_id:
        raise ExecutionPlanError("decision_proposal_not_current")
    if latest.get("proposal_status") not in {"proposed", "ready_for_human_review"}:
        raise ExecutionPlanError("decision_proposal_not_executable")
    if latest.get("project_id") != project_id:
        raise ExecutionPlanError("decision_proposal_project_mismatch")
    proposal_contracts = sorted(
        latest.get("measurement_contracts", []), key=lambda item: str(item.get("indicator_id", ""))
    )
    if proposal_contracts != measurement_contracts:
        raise ExecutionPlanError("measurement_contracts_do_not_match_current_proposal")
    upstream = latest.get("upstream") or {}
    expected_input_ids = set(upstream.get("evidence_ids", []))
    for contract in proposal_contracts:
        expected_input_ids.update(contract["baseline"]["evidence_ids"])
        expected_input_ids.update(contract["target"]["evidence_ids"])
    if expected_input_ids != set(input_evidence_ids):
        raise ExecutionPlanError("decision_proposal_evidence_inputs_mismatch")
    if sorted(upstream.get("hypothesis_ids", [])) != sorted(hypothesis_ids):
        raise ExecutionPlanError("decision_proposal_hypotheses_mismatch")
    if upstream.get("ledger_digest") != evidence_ledger_digest:
        raise ExecutionPlanError("decision_proposal_ledger_digest_mismatch")
    allowed_option_types = {
        ".github/workflows/collect-github-evidence.yml": {"gather_evidence"},
        ".github/workflows/openstrategist-evidence-processing.yml": {"falsification_test"},
        ".github/workflows/execution-controller.yml": {"intervention"},
    }
    if workflow == ".github/workflows/openstrategist-evidence-processing.yml":
        nonce = workflow_inputs.get("verification_nonce", "")
        if (
            set(workflow_inputs) != {
                "process_repository_corpus", "persist_ledger",
                "persist_decision_proposals", "verification_nonce",
            }
            or workflow_inputs.get("process_repository_corpus") != "true"
            or workflow_inputs.get("persist_ledger") != "false"
            or workflow_inputs.get("persist_decision_proposals") != "false"
            or not re.fullmatch(r"[A-Za-z0-9._-]{1,64}", nonce)
        ):
            raise ExecutionPlanError("workflow_inputs_not_read_only")
    elif workflow == ".github/workflows/collect-github-evidence.yml":
        try:
            page_limit = int(workflow_inputs.get("max_pages_per_endpoint", ""))
        except (TypeError, ValueError):
            page_limit = 0
        if (
            set(workflow_inputs) != {"mapping_path", "max_pages_per_endpoint"}
            or workflow_inputs.get("mapping_path") != "data/projects/collector-map.json"
            or not 1 <= page_limit <= 10
        ):
            raise ExecutionPlanError("workflow_inputs_outside_read_only_collection_scope")
    matches = [item for item in records if item.get("proposal_id") == proposal_id]
    if len(matches) != 1:
        raise ExecutionPlanError("human_decision_record_missing_or_ambiguous")
    record = matches[0]
    owner = policy.get("owner") or {}
    decision_owner = record.get("decision_owner") or {}
    selected_option_id = record.get("selected_option_id")
    selected_option = next(
        (item for item in latest.get("options", []) if item.get("option_id") == selected_option_id),
        None,
    )
    recommended_option_id = latest.get("recommended_option_id")
    selection_matches_recommendation = selected_option_id == recommended_option_id
    owner_modified_selection = (
        record.get("disposition") == "modified"
        and isinstance(record.get("modification_summary"), str)
        and bool(record["modification_summary"].strip())
    )
    owner_accepted_unrecommended_selection = (
        record.get("disposition") == "accepted" and recommended_option_id is None
    )
    if (
        record.get("project_id") != project_id
        or record.get("proposal_version") != latest.get("version")
        or record.get("disposition") not in {"accepted", "modified"}
        or record.get("owner_status") != "assigned"
        or str(decision_owner.get("actor_id", "")) not in {str(owner.get("login", "")), str(owner.get("id", ""))}
        or selected_option is None
        or (
            not selection_matches_recommendation
            and not owner_modified_selection
            and not owner_accepted_unrecommended_selection
        )
        or selected_option.get("option_type") not in allowed_option_types.get(workflow, set())
        or not record.get("decision_at")
        or not record.get("recorded_at")
        or _parse_iso_datetime(record["decision_at"]) > _parse_iso_datetime(timestamp)
        or _parse_iso_datetime(record["recorded_at"]) > _parse_iso_datetime(timestamp)
    ):
        raise ExecutionPlanError("human_decision_record_does_not_match_current_proposal")
    return record["decision_id"]



def _validate_owner_delegated_action(
    owner_action: dict[str, Any],
    decision_id: str,
    decision_records: list[dict[str, Any]],
    project_registry: dict[str, Any],
    existing_execution_records: list[dict[str, Any]],
    context: dict[str, Any],
    measurement_contracts: list[dict[str, Any]],
) -> dict[str, Any]:
    """Validate a bounded Gate 1 target-repository action against the frozen owner delegation."""
    if not isinstance(owner_action, dict):
        raise ExecutionPlanError("owner_delegated_action_invalid")
    root = Path(__file__).resolve().parents[1]
    cohort_path = root / "data" / "projects" / "gate1-cohort-v1.json"
    try:
        cohort = json.loads(cohort_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        raise ExecutionPlanError("gate1_cohort_unavailable") from None
    delegation = cohort.get("delegation") or {}
    if (
        cohort.get("contract_version") != "1.2"
        or cohort.get("status") not in {"pre_registered", "frozen"}
        or delegation.get("contract_version") != "1.2"
        or delegation.get("owner_id") != 6056661
        or delegation.get("direct_main_write_allowed") is not False
    ):
        raise ExecutionPlanError("gate1_delegation_invalid")

    project_id = context.get("project_id")
    project = next(
        (item for item in (project_registry.get("projects") or []) if item.get("project_id") == project_id),
        None,
    )
    cohort_project = next(
        (item for item in (cohort.get("projects") or []) if item.get("project_id") == project_id),
        None,
    )
    if not project or not cohort_project or project.get("status") != "active":
        raise ExecutionPlanError("gate1_project_not_registered")
    source_resource_id = cohort_project.get("source_resource_id")
    source_repository = cohort_project.get("source_repository")
    if not isinstance(source_resource_id, str) or not source_resource_id.startswith("github:repository:"):
        raise ExecutionPlanError("gate1_project_repository_mapping_invalid")
    try:
        expected_repository_id = int(source_resource_id.rsplit(":", 1)[1])
    except (ValueError, IndexError):
        raise ExecutionPlanError("gate1_project_repository_id_invalid") from None

    action = owner_action.get("action")
    action_class = owner_action.get("action_class")
    if action_class not in set(delegation.get("allowed_action_classes") or []):
        raise ExecutionPlanError("gate1_action_class_not_delegated")
    if action not in OWNER_DELEGATED_ACTIONS_BY_CLASS.get(action_class, set()):
        raise ExecutionPlanError("gate1_action_not_allowed_for_class")
    if action not in {"pull_request.merge", "issue.update"}:
        raise ExecutionPlanError("gate1_action_not_supported_by_consumer")

    target = owner_action.get("target_repository") or {}
    if (
        target.get("repository_id") != expected_repository_id
        or target.get("full_name") != source_repository
        or target.get("owner_id") != delegation.get("owner_id")
        or target.get("default_branch") != "main"
        or target.get("visibility") != "public"
        or not re.fullmatch(r"[0-9a-f]{40}", str(target.get("base_sha", "")))
    ):
        raise ExecutionPlanError("gate1_target_repository_scope_mismatch")

    record = next(
        (item for item in decision_records if item.get("decision_id") == decision_id),
        None,
    )
    if not record or record.get("schema_version") != "1.2":
        raise ExecutionPlanError("gate1_decision_record_v1_2_required")
    if (
        record.get("policy_id") != delegation.get("policy_id")
        or str(record.get("policy_version")) != str(delegation.get("policy_version"))
        or record.get("delegation_ref") != "data/projects/gate1-cohort-v1.json#delegation"
        or str(record.get("delegation_version")) != "1.2"
        or record.get("allowed_action_class") != action_class
        or record.get("owner_status") != "assigned"
        or (record.get("decision_owner") or {}).get("actor_id") not in {"6056661", 6056661}
        or (record.get("decision_owner") or {}).get("login") != "mojtaba-arvin"
        or record.get("disposition") not in {"accepted", "modified"}
        or record.get("project_id") != project_id
    ):
        raise ExecutionPlanError("gate1_decision_authorization_mismatch")

    expected_scope = {
        "repository_id": expected_repository_id,
        "full_name": source_repository,
        "default_branch": "main",
        "visibility": "public",
        "relationship": "primary",
        "project_id": project_id,
    }
    if record.get("repository_scope") != expected_scope:
        raise ExecutionPlanError("gate1_decision_repository_scope_mismatch")
    bounds = record.get("execution_bounds") or {}
    for key in ("max_changes_per_cycle", "max_prs_per_cycle", "max_prs_per_project", "max_concurrent_projects"):
        if bounds.get(key) != delegation.get(key):
            raise ExecutionPlanError(f"gate1_execution_bound_mismatch:{key}")
    if (
        not isinstance(bounds.get("max_files_per_pr"), int)
        or bounds["max_files_per_pr"] < 1
        or bounds["max_files_per_pr"] > delegation.get("max_files_per_pr", 20)
        or not isinstance(bounds.get("max_lines_per_pr"), int)
        or bounds["max_lines_per_pr"] < 1
        or bounds["max_lines_per_pr"] > delegation.get("max_lines_per_pr", 500)
        or bounds.get("auto_merge_after_checks") is not delegation.get("auto_merge_after_checks")
        or bounds.get("require_all_checks_success") is not delegation.get("require_all_checks_success")
        or bounds.get("require_review_threads_resolved") is not delegation.get("require_review_threads_resolved")
        or not bounds.get("allowed_paths")
        or not bounds.get("stop_conditions")
    ):
        raise ExecutionPlanError("gate1_execution_bounds_invalid")
    if not set(delegation.get("prohibited") or []).issubset(set(bounds.get("prohibited_operations") or [])):
        raise ExecutionPlanError("gate1_prohibited_operations_incomplete")

    cycle_id = owner_action.get("cycle_id")
    if not re.fullmatch(r"gate1-cycle-[0-9]{8}-[0-9]{2}", str(cycle_id or "")):
        raise ExecutionPlanError("gate1_cycle_id_invalid")
    expected_workflow_inputs = {
        "owner_delegated_action_type": action,
        "target_repository": source_repository,
        "cycle_id": cycle_id,
    }
    if (
        context.get("workflow") != ".github/workflows/execution-controller.yml"
        or context.get("workflow_inputs") != expected_workflow_inputs
    ):
        raise ExecutionPlanError("gate1_workflow_binding_mismatch")
    authorization_refs = set(record.get("authorization_refs") or [])
    if (
        delegation.get("authorization_ref") not in authorization_refs
        or f"gate1-cycle:{cycle_id}" not in authorization_refs
    ):
        raise ExecutionPlanError("gate1_cycle_or_delegation_not_bound_to_decision")
    case_ref = owner_action.get("case_ref")
    if not re.fullmatch(r"data/strategic-pilot/cases/[a-z0-9._-]+\.json", str(case_ref or "")):
        raise ExecutionPlanError("gate1_case_reference_invalid")

    contract_ref = record.get("measurement_contract_ref")
    contract_sha = record.get("measurement_contract_sha256")
    matching_contracts = [
        contract for contract in measurement_contracts
        if contract_ref in {contract.get("contract_ref"), contract.get("ref"), contract.get("indicator_id")}
        or (contract.get("indicator_id") and isinstance(contract_ref, str) and contract_ref.endswith(":" + str(contract["indicator_id"])))
    ]
    if len(matching_contracts) != 1:
        raise ExecutionPlanError("gate1_measurement_contract_missing_or_ambiguous")
    canonical_contract = json.dumps(matching_contracts[0], sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    if hashlib.sha256(canonical_contract).hexdigest() != contract_sha:
        raise ExecutionPlanError("gate1_measurement_contract_digest_mismatch")
    if record.get("proposal_id") not in set(record.get("evidence_refs") or []) or contract_ref not in set(record.get("evidence_refs") or []):
        raise ExecutionPlanError("gate1_decision_evidence_refs_incomplete")

    changed_paths = owner_action.get("changed_paths")
    changed_lines = owner_action.get("changed_lines")
    if (
        not isinstance(changed_paths, list)
        or not changed_paths
        or changed_paths != sorted(set(changed_paths))
        or not isinstance(changed_lines, int)
        or changed_lines < 1
        or context.get("changed_paths") != changed_paths
        or context.get("changed_lines") != changed_lines
    ):
        raise ExecutionPlanError("gate1_change_manifest_invalid")

    allowed_paths = bounds.get("allowed_paths") or []
    def path_allowed(path: str) -> bool:
        normalized = path.replace(chr(92), "/")
        parts = normalized.split("/")
        if normalized.startswith("/") or any(part in {"", ".", "..", ".git"} for part in parts):
            return False
        lower = normalized.lower()
        if (
            lower.startswith((".github/workflows/", "policies/", "secrets/"))
            or lower in {"codeowners", ".env", ".env.local"}
            or lower.endswith((".pem", ".key", ".p12", ".pfx", ".jks", ".keystore", ".token", ".secret"))
        ):
            return False
        return any(fnmatch.fnmatchcase(normalized, pattern) for pattern in allowed_paths)

    if action == "pull_request.merge":
        pr = owner_action.get("pull_request") or {}
        issue_number = pr.get("issue_number")
        changes = pr.get("changes") or []
        if (
            not isinstance(issue_number, int)
            or issue_number < 1
            or not re.fullmatch(rf"(feat|fix|docs|refactor|test|chore)/issue-{issue_number}-[a-z0-9-]+", str(pr.get("branch_name", "")))
            or not re.fullmatch(r"(feat|fix|docs|refactor|test|chore)(\([a-z0-9._/-]+\))?: .{1,180}", str(pr.get("commit_message", "")))
            or not isinstance(pr.get("title"), str)
            or not pr["title"].strip()
            or not isinstance(pr.get("body"), str)
            or not pr["body"].strip()
            or not re.search(rf"(Closes|Fixes|Refs)\s+#{issue_number}\b", pr["body"], re.IGNORECASE)
            or f"Decision: {decision_id}" not in pr["body"]
            or f"Measurement Contract: {contract_ref}" not in pr["body"]
            or not isinstance(changes, list)
            or not 1 <= len(changes) <= bounds["max_files_per_pr"]
            or len(changes) > 20
        ):
            raise ExecutionPlanError("gate1_pull_request_payload_invalid")
        paths = []
        for change in changes:
            if (
                not isinstance(change, dict)
                or change.get("operation") not in {"create", "update"}
                or not isinstance(change.get("path"), str)
                or not isinstance(change.get("content"), str)
                or not path_allowed(change["path"])
            ):
                raise ExecutionPlanError("gate1_pull_request_change_invalid")
            paths.append(change["path"])
        if sorted(set(paths)) != changed_paths or len(paths) != len(set(paths)):
            raise ExecutionPlanError("gate1_pull_request_paths_mismatch")
        if changed_lines > bounds["max_lines_per_pr"] or changed_lines > 500:
            raise ExecutionPlanError("gate1_pull_request_line_limit_exceeded")
    else:
        issue = owner_action.get("issue") or {}
        issue_number = issue.get("issue_number")
        if (
            not isinstance(issue_number, int)
            or issue_number < 1
            or issue.get("state") != "closed"
            or issue.get("state_reason") not in {"completed", "not_planned"}
            or not isinstance(issue.get("comment"), str)
            or not issue["comment"].strip()
            or len(issue["comment"]) > 4000
            or f"Decision: {decision_id}" not in issue["comment"]
            or f"Measurement Contract: {contract_ref}" not in issue["comment"]
            or changed_paths != [f"issues/{issue_number}"]
            or changed_lines != 1
            or not any(fnmatch.fnmatchcase(f"issues/{issue_number}", pattern) for pattern in allowed_paths)
        ):
            raise ExecutionPlanError("gate1_issue_update_payload_invalid")

    cycle_records = [
        item for item in existing_execution_records
        if (item.get("result") or {}).get("cycle_id") == cycle_id
        and item.get("disposition") == "executed"
    ]
    if len(cycle_records) >= bounds["max_changes_per_cycle"]:
        raise ExecutionPlanError("gate1_cycle_change_limit_reached")
    if action == "pull_request.merge":
        cycle_prs = [item for item in cycle_records if item.get("action") == "pull_request.merge"]
        project_prs = [item for item in cycle_prs if item.get("project_id") == project_id]
        if len(cycle_prs) >= bounds["max_prs_per_cycle"]:
            raise ExecutionPlanError("gate1_cycle_pr_limit_reached")
        if len(project_prs) >= bounds["max_prs_per_project"]:
            raise ExecutionPlanError("gate1_project_pr_limit_reached")
    return json.loads(_canonical_json(owner_action))


def build_execution_plan(
    policy: dict[str, Any],
    repository: dict[str, Any],
    action: str,
    *,
    actor: dict[str, Any],
    context: dict[str, Any],
    timestamp: str,
    existing_execution_records: list[dict[str, Any]] | None = None,
    project_registry: dict[str, Any] | None = None,
    evidence_ledger: dict[str, Any] | None = None,
    proposal_history: dict[str, Any] | None = None,
    decision_records: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Evaluate one proposed action and emit an auditable plan, never execute it."""
    existing_execution_records = existing_execution_records or []
    decision = evaluate_action(policy, repository, action, actor_id=actor.get("id"), context=context)
    idempotency_key = context.get("idempotency_key", "")
    if idempotency_key and any(item.get("idempotency_key") == idempotency_key for item in existing_execution_records):
        decision = {
            "allowed": False, "reason": "duplicate_request",
            "policy_version": policy.get("schema_version"), "policy_id": policy.get("policy_id"),
            "repository_id": repository.get("id"), "action": action,
        }

    input_ids = sorted(set(context.get("input_evidence_ids", [])))
    measurement_contracts = context.get("measurement_contracts", [])
    if not isinstance(measurement_contracts, list) or any(not isinstance(item, dict) for item in measurement_contracts):
        raise ExecutionPlanError("measurement_contracts must be an array of contract objects")
    measurement_contracts = sorted(measurement_contracts, key=lambda item: str(item.get("indicator_id", "")))
    evidence_ledger_digest = None
    if decision["allowed"]:
        if not measurement_contracts:
            decision = {**decision, "allowed": False, "reason": "measurement_contract_missing"}
        else:
            if project_registry is None:
                project_registry = _load(DEFAULT_PROJECT_REGISTRY)
            try:
                validate_registry(project_registry)
            except ProjectRegistryError as exc:
                raise ExecutionPlanError(f"project registry validation failed: {exc}") from None
            project = next((item for item in project_registry["projects"] if item["project_id"] == context.get("project_id")), None)
            registered_contracts = [
                contract
                for objective in (project or {}).get("objectives", [])
                if objective.get("status") == "active"
                for contract in objective.get("measurement_contracts", [])
            ]
            if not project or any(contract not in registered_contracts for contract in measurement_contracts):
                decision = {**decision, "allowed": False, "reason": "measurement_contract_not_registered"}
            else:
                required_evidence_ids = {
                    evidence_id
                    for contract in measurement_contracts
                    for evidence_id in (
                        contract["baseline"]["evidence_ids"] + contract["target"]["evidence_ids"]
                    )
                }
                if not required_evidence_ids.issubset(set(input_ids)):
                    decision = {**decision, "allowed": False, "reason": "measurement_contract_evidence_missing"}
                else:
                    if evidence_ledger is None:
                        evidence_ledger = _load(DEFAULT_EVIDENCE_LEDGER)
                    evidence_by_id = _validate_evidence_ledger(evidence_ledger)
                    evidence_ledger_digest = evidence_ledger["ledger_digest"]
                    baseline_source_by_id = {
                        evidence_id: contract["source_resource_id"]
                        for contract in measurement_contracts
                        for evidence_id in contract["baseline"]["evidence_ids"]
                    }
                    missing_ids = required_evidence_ids - set(evidence_by_id)
                    if missing_ids:
                        decision = {**decision, "allowed": False, "reason": "measurement_contract_evidence_missing"}
                    else:
                        evidence_error = None
                        action_at = _parse_iso_datetime(timestamp)
                        for contract in measurement_contracts:
                            window = contract["evaluation_window"]
                            if not window.get("start") or not window.get("end"):
                                evidence_error = "measurement_contract_window_invalid"
                                break
                            window_start = _parse_iso_datetime(window["start"])
                            window_end = _parse_iso_datetime(window["end"])
                            if action_at < window_start or action_at >= window_end or window_end <= window_start:
                                evidence_error = "measurement_contract_window_invalid"
                                break
                        for evidence_id in sorted(required_evidence_ids):
                            if evidence_error:
                                break
                            evidence = evidence_by_id[evidence_id]
                            if (
                                _parse_iso_datetime(evidence["observed_at"]) > action_at
                                or _parse_iso_datetime(evidence["recorded_at"]) > action_at
                            ):
                                evidence_error = "measurement_contract_evidence_not_pre_action"
                                break
                            attribution = evidence["attribution"]
                            if (
                                attribution["state"] != "project_specific"
                                or attribution["project_ids"] != [context.get("project_id")]
                                or evidence["bundle_project_ids"] != [context.get("project_id")]
                            ):
                                evidence_error = "measurement_contract_evidence_not_project_specific"
                                break
                            if evidence["evidence_class"] == "model_inferred":
                                evidence_error = "measurement_contract_evidence_not_source_observed"
                                break
                            expected_source = baseline_source_by_id.get(evidence_id)
                            source = evidence["source"]
                            actual_source = f"{source['provider']}:{source['resource_type']}:{source['resource_id']}"
                            if expected_source and actual_source != expected_source:
                                evidence_error = "measurement_contract_source_mismatch"
                                break
                        if evidence_error:
                            decision = {**decision, "allowed": False, "reason": evidence_error}

    decision_id = None
    owner_delegated_action = None
    owner_delegated_action_sha256 = None
    if decision["allowed"] and action == "workflow.dispatch":
        try:
            if proposal_history is None:
                proposal_history = load_proposal_history()
            if decision_records is None:
                decision_records = load_decision_records()
            decision_id = _validate_human_decision(
                context.get("proposal_id", ""), context.get("project_id", ""),
                context.get("workflow", ""), timestamp, policy, proposal_history, decision_records,
                measurement_contracts, context.get("workflow_inputs", {}),
                input_ids, sorted(set(context.get("hypothesis_ids", []))), evidence_ledger_digest,
            )
            if context.get("owner_delegated_action") is not None:
                if context.get("workflow") != ".github/workflows/execution-controller.yml":
                    raise ExecutionPlanError("owner_delegated_action_requires_execution_controller")
                owner_delegated_action = _validate_owner_delegated_action(
                    context["owner_delegated_action"], decision_id, decision_records,
                    project_registry, existing_execution_records, context, measurement_contracts,
                )
                owner_delegated_action_sha256 = hashlib.sha256(
                    _canonical_json(owner_delegated_action).encode("utf-8")
                ).hexdigest()
        except (ExecutionPlanError, OSError, json.JSONDecodeError) as exc:
            decision = {**decision, "allowed": False, "reason": str(exc)}

    allowed = decision["allowed"]
    disposition = "authorized_pending_execution" if allowed else "denied"
    route = "none" if not allowed else ("gateway" if action == "workflow.dispatch" else "github_connector")
    gateway_request = None
    if allowed and action == "workflow.dispatch" and owner_delegated_action is None:
        gateway_request = {
            "schema_version": 1,
            "request_id": context["gateway_request_id"],
            "operation": "workflow.dispatch",
            "target": {"repository": repository["full_name"]},
            "params": {
                "workflow": context["workflow"],
                "ref": context["ref"],
                "inputs": context.get("workflow_inputs", {}),
                "request_id_input": "gateway_request_id",
            },
        }

    changed_paths = sorted(set(context.get("changed_paths", [])))
    checks = context.get("checks", [])
    repo_owner = repository.get("owner") or {}
    repo_record = {
        "id": repository.get("id"), "full_name": repository.get("full_name"),
        "owner_id": repo_owner.get("id", repository.get("owner_id")),
        "visibility": repository.get("visibility") or ("private" if repository.get("private") else "public"),
    }
    execution_material = {
        "policy_id": policy.get("policy_id"), "repository_id": repository.get("id"),
        "action": action, "proposal_id": context.get("proposal_id"),
        "decision_id": decision_id, "idempotency_key": idempotency_key,
        "owner_delegated_action_sha256": owner_delegated_action_sha256,
    }
    execution_id = "execution:sha256:" + hashlib.sha256(
        json.dumps(execution_material, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    audit_result = {"disposition": disposition, "decision": decision}
    audit = build_audit_record(
        policy, actor=actor, repository_id=repository.get("id"), action=action,
        input_evidence_ids=input_ids, timestamp=timestamp, result=audit_result,
        stop_or_rollback_status="not_started" if allowed else "policy_denied",
    )
    audit.update({
        "execution_id": execution_id,
        "proposal_id": context.get("proposal_id", ""),
        "request_id": context.get("request_id") or context.get("gateway_request_id"),
        "idempotency_key": idempotency_key,
        "source_sha": _sha(context.get("source_sha")),
        "base_sha": _sha(context.get("base_sha")),
        "head_sha": _sha(context.get("head_sha")),
        "merge_sha": _sha(context.get("merge_sha")),
        "changed_paths": changed_paths,
        "checks": checks,
        "gateway_request_id": context.get("gateway_request_id"),
    })
    plan = {
        "schema_version": "1.2" if owner_delegated_action is not None else "1.1",
        "execution_id": execution_id,
        "proposal_id": context.get("proposal_id", ""), "decision_id": decision_id,
        "project_id": context.get("project_id", ""),
        "measurement_contracts": measurement_contracts,
        "hypothesis_ids": sorted(set(context.get("hypothesis_ids", []))),
        "policy_id": policy.get("policy_id", ""),
        "policy_version": policy.get("schema_version", ""),
        "actor": {"id": actor.get("id"), "login": actor.get("login", "")},
        "repository": repo_record, "action": action, "idempotency_key": idempotency_key,
        "input_evidence_ids": input_ids,
        "source_sha": _sha(context.get("source_sha")), "base_sha": _sha(context.get("base_sha")),
        "head_sha": _sha(context.get("head_sha")), "merge_sha": _sha(context.get("merge_sha")),
        "changed_paths": changed_paths, "checks": checks, "decision": decision,
        "route": route, "gateway_request": gateway_request, "disposition": disposition,
        **({
            "owner_delegated_action": owner_delegated_action,
            "owner_delegated_action_sha256": owner_delegated_action_sha256,
        } if owner_delegated_action is not None else {}),
        "audit": {
            **audit,
            **({"owner_delegated_action_sha256": owner_delegated_action_sha256} if owner_delegated_action is not None else {}),
        },
    }
    schema = _load(PLAN_SCHEMA)
    errors = list(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(plan))
    if errors:
        raise ExecutionPlanError(f"execution plan schema validation failed: {errors[0].message}")
    return plan



def build_execution_record(
    plan: dict[str, Any],
    *,
    timestamp: str,
    disposition: str,
    result: dict[str, Any],
    stop_or_rollback_status: str,
    head_sha: str | None = None,
    merge_sha: str | None = None,
    checks: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Append-ready immutable record of an observed execution result."""
    if disposition not in {"executed", "failed", "stopped", "rolled_back", "not_executed"}:
        raise ExecutionPlanError("unsupported execution disposition")
    if plan.get("disposition") == "denied" and disposition != "not_executed":
        raise ExecutionPlanError("a denied plan cannot be recorded as executed")
    record = {
        "schema_version": "1.1", "execution_id": plan["execution_id"],
        "proposal_id": plan["proposal_id"], "decision_id": plan["decision_id"],
        "project_id": plan["project_id"], "measurement_contracts": plan["measurement_contracts"],
        "hypothesis_ids": plan["hypothesis_ids"], "policy_id": plan["policy_id"],
        "policy_version": plan["policy_version"], "actor": plan["actor"],
        "repository_id": plan["repository"]["id"], "action": plan["action"],
        "request_id": plan["audit"].get("request_id"),
        "gateway_request_id": plan["audit"].get("gateway_request_id"),
        "idempotency_key": plan["idempotency_key"],
        "input_evidence_ids": plan["input_evidence_ids"],
        "source_sha": plan["source_sha"], "base_sha": plan["base_sha"],
        "head_sha": head_sha or plan["head_sha"],
        "merge_sha": (merge_sha or plan["merge_sha"]) if disposition == "executed" else None,
        "changed_paths": plan["changed_paths"], "checks": checks if checks is not None else plan["checks"],
        "timestamp": timestamp, "result": result, "disposition": disposition,
        "stop_or_rollback_status": stop_or_rollback_status,
    }
    schema = _load(EXECUTION_RECORD_SCHEMA)
    errors = list(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(record))
    if errors:
        raise ExecutionPlanError(f"execution record schema validation failed: {errors[0].message}")
    return record


OWNER_DELEGATED_ACTIONS_BY_CLASS = {
    "prioritize": {"issue.create", "issue.update", "pull_request.create", "pull_request.merge"},
    "scope": {"issue.create", "issue.update", "pull_request.create", "pull_request.merge"},
    "maintenance": {"branch.create", "branch.update", "pull_request.create", "pull_request.merge"},
    "release": {"release.publish", "pull_request.create", "pull_request.merge"},
    "stop_continue": {"issue.update", "pull_request.create", "pull_request.merge"},
}


def build_owner_delegated_execution_record(
    decision_record: dict[str, Any],
    *,
    decision_record_ref: str,
    repository: dict[str, Any],
    actor: dict[str, Any],
    action: str,
    request_id: str,
    event_type: str,
    event_at: str,
    source_sha: str | None,
    base_sha: str | None,
    head_sha: str | None,
    merge_sha: str | None,
    changed_paths: list[str],
    changed_lines: int,
    checks: list[dict[str, Any]],
    input_evidence_ids: list[str],
    hypothesis_ids: list[str],
    measurement_contracts: list[dict[str, Any]],
    pull_request_number: int | None = None,
    pull_request_url: str | None = None,
    result: dict[str, Any] | None = None,
    stop_or_rollback_status: str = "not_required",
    execution_id: str | None = None,
    gateway_request_id: str | None = None,
) -> dict[str, Any]:
    """Build a v1.2 execution record for an owner-delegated GitHub lifecycle event."""
    if decision_record.get("schema_version") != "1.2":
        raise ExecutionPlanError("owner_delegated_decision_record_v1_2_required")
    scope = decision_record.get("repository_scope", {})
    if (
        decision_record.get("delegation_ref") != "data/projects/gate1-cohort-v1.json#delegation"
        or decision_record.get("policy_id") != "openstrategist-owner-portfolio-gate1"
        or decision_record.get("policy_version") != "1.2"
        or decision_record.get("owner_status") != "assigned"
        or decision_record.get("disposition") not in {"accepted", "modified"}
        or decision_record.get("decision_owner", {}).get("actor_id") != "6056661"
        or scope.get("repository_id") != repository.get("id")
        or scope.get("full_name") != repository.get("full_name")
        or scope.get("project_id") != decision_record.get("project_id")
        or repository.get("default_branch") != "main"
        or repository.get("visibility") != "public"
    ):
        raise ExecutionPlanError("owner_delegated_decision_scope_invalid")
    action_class = decision_record.get("allowed_action_class")
    if action not in OWNER_DELEGATED_ACTIONS_BY_CLASS.get(action_class, set()):
        raise ExecutionPlanError("owner_delegated_action_outside_decision_class")
    event_for_action = {
        "pull_request.merge": "pull_request_merged",
        "issue.create": "issue_state_change",
        "issue.update": "issue_state_change",
        "release.publish": "release_published",
    }
    if event_for_action.get(action) != event_type:
        raise ExecutionPlanError("owner_delegated_event_type_does_not_match_action")
    if not request_id or not changed_paths or not input_evidence_ids or not hypothesis_ids or not measurement_contracts:
        raise ExecutionPlanError("owner_delegated_execution_evidence_incomplete")
    bounds = decision_record.get("execution_bounds", {})
    if len(set(changed_paths)) > bounds.get("max_files_per_pr", 0) or changed_lines > bounds.get("max_lines_per_pr", 0):
        raise ExecutionPlanError("owner_delegated_change_bounds_exceeded")
    allowed_paths = bounds.get("allowed_paths", [])
    if not allowed_paths or any(not any(fnmatch.fnmatch(path, pattern) for pattern in allowed_paths) for path in changed_paths):
        raise ExecutionPlanError("owner_delegated_changed_path_outside_scope")
    contract_ref = decision_record.get("measurement_contract_ref")
    contract_sha = decision_record.get("measurement_contract_sha256")
    matching_contracts = [
        contract for contract in measurement_contracts
        if contract_ref in {contract.get("contract_ref"), contract.get("ref"), contract.get("indicator_id")}
        or (contract.get("indicator_id") and contract_ref.endswith(":" + str(contract["indicator_id"])))
    ]
    if len(matching_contracts) != 1:
        raise ExecutionPlanError("owner_delegated_measurement_contract_missing_or_ambiguous")
    canonical_contract = json.dumps(matching_contracts[0], sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    if hashlib.sha256(canonical_contract).hexdigest() != contract_sha:
        raise ExecutionPlanError("owner_delegated_measurement_contract_digest_mismatch")
    result_data = result or {}
    if (
        result_data.get("review_threads_resolved") is not True
        or result_data.get("admin_override") is not False
        or result_data.get("direct_main_write") is not False
        or result_data.get("required_checks_verified") is not True
    ):
        raise ExecutionPlanError("owner_delegated_protection_preflight_incomplete")
    if action == "pull_request.merge" and (
        result_data.get("auto_merge_enabled") is not True
        or result_data.get("base_branch") != "main"
    ):
        raise ExecutionPlanError("owner_delegated_merge_not_on_protected_main_or_not_auto")
    checks_passed = bool(checks) and all(
        item.get("status") == "completed" and item.get("conclusion") == "success"
        for item in checks
    )
    if not checks_passed:
        raise ExecutionPlanError("owner_delegated_execution_checks_not_successful")
    if _parse_iso_datetime(event_at) < _parse_iso_datetime(decision_record["decision_at"]):
        raise ExecutionPlanError("owner_delegated_execution_precedes_decision")
    if event_type == "pull_request_merged" and (
        not pull_request_number or not pull_request_url or not _sha(head_sha) or not _sha(merge_sha)
    ):
        raise ExecutionPlanError("owner_delegated_merged_pr_evidence_incomplete")
    if not _sha(source_sha) or not _sha(base_sha):
        raise ExecutionPlanError("owner_delegated_source_or_base_sha_invalid")
    execution_identity = {
        "decision_id": decision_record["decision_id"],
        "repository_id": scope["repository_id"],
        "action": action,
        "event_at": event_at,
        "merge_sha": merge_sha,
        "request_id": request_id,
    }
    computed_execution_id = "execution:sha256:" + hashlib.sha256(
        json.dumps(execution_identity, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    execution_id = execution_id or computed_execution_id
    if not re.fullmatch(r"execution:sha256:[0-9a-f]{64}", execution_id):
        raise ExecutionPlanError("owner_delegated_execution_id_invalid")
    record = {
        "schema_version": "1.2",
        "execution_id": execution_id,
        "decision_id": decision_record["decision_id"],
        "proposal_id": decision_record["proposal_id"],
        "project_id": decision_record["project_id"],
        "repository_id": scope["repository_id"],
        "repository_full_name": scope["full_name"],
        "policy_id": decision_record["policy_id"],
        "policy_version": decision_record["policy_version"],
        "actor": actor,
        "action": action,
        "action_class": action_class,
        "request_id": request_id,
        "gateway_request_id": gateway_request_id or request_id,
        "idempotency_key": request_id,
        "input_evidence_ids": input_evidence_ids,
        "hypothesis_ids": hypothesis_ids,
        "measurement_contracts": measurement_contracts,
        "measurement_contract_ref": contract_ref,
        "measurement_contract_sha256": contract_sha,
        "delegation_ref": decision_record["delegation_ref"],
        "decision_record_ref": decision_record_ref,
        "source_sha": source_sha,
        "base_sha": base_sha,
        "head_sha": head_sha,
        "merge_sha": merge_sha if event_type == "pull_request_merged" else None,
        "changed_paths": changed_paths,
        "checks": checks,
        "timestamp": event_at,
        "result": result_data,
        "disposition": "executed",
        "stop_or_rollback_status": stop_or_rollback_status,
        "target_repo_write_performed": True,
        "event_type": event_type,
        "event_at": event_at,
        "pull_request_number": pull_request_number,
        "pull_request_url": pull_request_url,
        "checks_passed": checks_passed,
    }
    validate_execution_record(record)
    return record


def append_execution_record(ledger: dict[str, Any], record: dict[str, Any]) -> dict[str, Any]:
    """Append an immutable execution result; identical retries are idempotent."""
    schema = _load(EXECUTION_LEDGER_SCHEMA)
    body = {key: value for key, value in ledger.items() if key != "ledger_digest"}
    actual = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()
    if ledger.get("ledger_digest") != actual:
        raise ExecutionPlanError("execution ledger digest mismatch")
    errors = list(Draft202012Validator(schema).iter_errors(ledger))
    if errors:
        raise ExecutionPlanError(f"execution ledger schema validation failed: {errors[0].message}")
    validate_execution_record(record)
    for existing_record in ledger["records"]:
        try:
            validate_execution_record(existing_record)
        except ExecutionPlanError as exc:
            raise ExecutionPlanError(f"existing execution record is invalid: {exc}") from None
    existing = next((item for item in ledger["records"] if item["idempotency_key"] == record["idempotency_key"]), None)
    if existing is not None:
        if existing == record:
            return ledger
        raise ExecutionPlanError("idempotency key already belongs to a different execution record")
    updated = {**body, "records": sorted(body["records"] + [record], key=lambda item: (item["timestamp"], item["execution_id"]))}
    updated["ledger_digest"] = hashlib.sha256(json.dumps(updated, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()
    return updated


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--policy", type=Path, default=ROOT / "policies/autonomy/v1/self-owned-pilot.json")
    parser.add_argument("--repository", type=Path, required=True)
    parser.add_argument("--actor", type=Path, required=True)
    parser.add_argument("--context", type=Path, required=True)
    parser.add_argument("--execution-ledger", type=Path, default=DEFAULT_EXECUTION_LEDGER)
    parser.add_argument("--project-registry", type=Path, default=DEFAULT_PROJECT_REGISTRY)
    parser.add_argument("--evidence-ledger", type=Path, default=DEFAULT_EVIDENCE_LEDGER)
    parser.add_argument("--action", required=True)
    parser.add_argument("--timestamp", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        execution_ledger = load_execution_ledger(args.execution_ledger)
        project_registry = _load(args.project_registry)
        evidence_ledger = load_execution_evidence_ledger(
            args.action, args.evidence_ledger, project_registry=project_registry
        )
        plan = build_execution_plan(
            _load(args.policy), _load(args.repository), args.action,
            actor=_load(args.actor), context=_load(args.context), timestamp=args.timestamp,
            existing_execution_records=execution_ledger["records"],
            project_registry=project_registry,
            evidence_ledger=evidence_ledger,
            proposal_history=load_proposal_history() if args.action == "workflow.dispatch" else None,
            decision_records=load_decision_records() if args.action == "workflow.dispatch" else None,
        )
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(plan, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    except (OSError, ExecutionPlanError, ValueError) as exc:
        print(json.dumps({"status": "error", "reason": str(exc)}, sort_keys=True))
        return 2
    print(json.dumps({"execution_id": plan["execution_id"], "disposition": plan["disposition"], "route": plan["route"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
