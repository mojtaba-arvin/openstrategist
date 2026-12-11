"""Build auditable policy-gated execution plans; never perform side effects."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

try:
    from scripts.autonomy_policy import build_audit_record, evaluate_action, load_policy
except ModuleNotFoundError:
    from autonomy_policy import build_audit_record, evaluate_action, load_policy

ROOT = Path(__file__).resolve().parents[1]
PLAN_SCHEMA = ROOT / "schemas" / "execution-plan-v1.schema.json"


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


def _sha(value: Any) -> str | None:
    return value if isinstance(value, str) and len(value) == 40 and all(c in "0123456789abcdef" for c in value) else None


def build_execution_plan(
    policy: dict[str, Any],
    repository: dict[str, Any],
    action: str,
    *,
    actor: dict[str, Any],
    context: dict[str, Any],
    timestamp: str,
    existing_execution_records: list[dict[str, Any]] | None = None,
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
    allowed = decision["allowed"]
    disposition = "authorized_pending_execution" if allowed else "denied"
    route = "none" if not allowed else ("gateway" if action == "workflow.dispatch" else "github_connector")
    gateway_request = None
    if allowed and action == "workflow.dispatch":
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

    input_ids = sorted(set(context.get("input_evidence_ids", [])))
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
        "idempotency_key": idempotency_key,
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
        "schema_version": "1.0", "execution_id": execution_id,
        "proposal_id": context.get("proposal_id", ""), "policy_id": policy.get("policy_id", ""),
        "policy_version": policy.get("schema_version", ""),
        "actor": {"id": actor.get("id"), "login": actor.get("login", "")},
        "repository": repo_record, "action": action, "idempotency_key": idempotency_key,
        "input_evidence_ids": input_ids,
        "source_sha": _sha(context.get("source_sha")), "base_sha": _sha(context.get("base_sha")),
        "head_sha": _sha(context.get("head_sha")), "merge_sha": _sha(context.get("merge_sha")),
        "changed_paths": changed_paths, "checks": checks, "decision": decision,
        "route": route, "gateway_request": gateway_request, "disposition": disposition,
        "audit": audit,
    }
    schema = _load(PLAN_SCHEMA)
    errors = list(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(plan))
    if errors:
        raise ExecutionPlanError(f"execution plan schema validation failed: {errors[0].message}")
    return plan


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--policy", type=Path, default=ROOT / "policies/autonomy/v1/self-owned-pilot.json")
    parser.add_argument("--repository", type=Path, required=True)
    parser.add_argument("--actor", type=Path, required=True)
    parser.add_argument("--context", type=Path, required=True)
    parser.add_argument("--action", required=True)
    parser.add_argument("--timestamp", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        plan = build_execution_plan(
            _load(args.policy), _load(args.repository), args.action,
            actor=_load(args.actor), context=_load(args.context), timestamp=args.timestamp,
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
