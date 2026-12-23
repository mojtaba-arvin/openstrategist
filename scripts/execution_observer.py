"""Collect post-execution GitHub observations and link them to immutable executions.

This observer is read-only. It never dispatches workflows or mutates repositories.
It queries GitHub only for executions with a bound human decision and measurement
contracts whose evaluation windows cover both execution and observation time.
Without an eligible execution it does not load a GitHub token or make API calls.
Outcome classification remains governed by outcome_evaluation.py.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

try:
    from scripts.execution_controller import load_execution_ledger
    from scripts.github_collector import API_ROOT, GitHubAPIError, GitHubClient, collect_project, load_token, safe_filename, utc_now
    from scripts.project_registry import validate_registry
except ModuleNotFoundError:
    from execution_controller import load_execution_ledger
    from github_collector import API_ROOT, GitHubAPIError, GitHubClient, collect_project, load_token, safe_filename, utc_now
    from project_registry import validate_registry

ROOT = Path(__file__).resolve().parents[1]
OBSERVATION_SCHEMA = ROOT / "schemas" / "execution-observation-v1.schema.json"
DEFAULT_REGISTRY = ROOT / "data/projects/registry.json"
DEFAULT_EXECUTION_LEDGER = ROOT / "data/executions/ledger.json"


class ObservationError(ValueError):
    """Raised when an execution observation cannot be safely constructed."""


def _digest(value: Any) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _time(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, TypeError, ValueError):
        raise ObservationError("execution and observation timestamps must be ISO 8601") from None
    if parsed.tzinfo is None:
        raise ObservationError("execution and observation timestamps must include a timezone")
    return parsed.astimezone(timezone.utc)


def _observation_authorization(record: dict[str, Any], generated_at: str) -> tuple[bool, str | None]:
    decision_id = record.get("decision_id")
    if not isinstance(decision_id, str) or not decision_id.strip():
        return False, "the execution record has no bound human decision"
    contracts = record.get("measurement_contracts")
    if not isinstance(contracts, list) or not contracts:
        return False, "the execution record has no bound measurement contract"
    executed_at = _time(record["timestamp"])
    observed_at = _time(generated_at)
    if observed_at < executed_at:
        return False, "the observation timestamp precedes the execution"
    for contract in contracts:
        window = contract.get("evaluation_window") if isinstance(contract, dict) else None
        if not isinstance(window, dict) or not window.get("start") or not window.get("end"):
            return False, "a bound measurement contract has no bounded evaluation window"
        start = _time(window["start"])
        end = _time(window["end"])
        if end < start:
            return False, "a bound measurement contract has an invalid evaluation window"
        if not (start <= executed_at <= end and start <= observed_at <= end):
            return False, "a bound measurement contract is not active at observation time"
    return True, None


def _validate(value: dict[str, Any]) -> None:
    schema = json.loads(OBSERVATION_SCHEMA.read_text(encoding="utf-8"))
    errors = list(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(value))
    if errors:
        raise ObservationError(f"execution observation schema validation failed: {errors[0].message}")


def _post_action_match(record: dict[str, Any], evidence: dict[str, Any], verified_pull_number: int | None = None) -> bool:
    occurred_at = evidence.get("occurred_at")
    if not occurred_at or _time(occurred_at) <= _time(record["timestamp"]):
        return False
    source = evidence.get("source", {})
    object_type = source.get("object_type")
    object_id = str(source.get("object_id", ""))
    payload = evidence.get("payload", {})
    shas = {value for value in (record.get("head_sha"), record.get("merge_sha")) if value}
    if object_type == "commit":
        return object_id in shas
    if object_type == "workflow_run":
        return payload.get("head_sha") in shas
    result = record.get("result", {})
    pull_number = result.get("pull_request_number") or result.get("pr_number")
    if object_type == "pull_request" and pull_number is not None and verified_pull_number == pull_number:
        return payload.get("number") == verified_pull_number
    return False


def observe_executions(
    execution_ledger: dict[str, Any],
    registry: dict[str, Any],
    *,
    current_repository_id: int,
    client: GitHubClient | None,
    generated_at: str,
    max_pages: int = 5,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Collect repository snapshots for executed records in this workflow's repository.

    Cross-repository records are explicitly marked unavailable because GITHUB_TOKEN
    is repository-scoped. The observer never attempts to widen that credential scope.
    """
    validate_registry(registry)
    projects = {item["project_id"] for item in registry["projects"]}
    resources = {item["source_resource_id"]: item for item in registry["source_resources"]}
    associations = registry["associations"]
    records = execution_ledger.get("records")
    if not isinstance(records, list):
        raise ObservationError("execution ledger records must be an array")
    if len(records) > 10:
        raise ObservationError("more than 10 execution records; split observation into bounded batches")

    observations: list[dict[str, Any]] = []
    bundles: list[dict[str, Any]] = []
    skipped_limitations: list[str] = []
    for record in sorted(records, key=lambda item: (item["timestamp"], item["execution_id"])):
        if record["disposition"] != "executed":
            continue
        authorized, reason = _observation_authorization(record, generated_at)
        if not authorized:
            skipped_limitations.append(
                f"Execution {record.get('execution_id', 'unknown')} was not observed: {reason}."
            )
            continue
        project_id = record["project_id"]
        repository_id = str(record["repository_id"])
        source_id = f"github:repository:{repository_id}"
        resource = resources.get(source_id)
        active_association = any(
            item["project_id"] == project_id
            and item["source_resource_id"] == source_id
            and item["state"] == "active"
            and item["attribution_scope"] == "project_specific"
            for item in associations
        )
        base = {
            "execution_id": record["execution_id"],
            "proposal_id": record["proposal_id"],
            "project_id": project_id,
            "repository_id": record["repository_id"],
            "execution_timestamp": record["timestamp"],
            "source_sha": record.get("source_sha"),
            "head_sha": record.get("head_sha"),
            "merge_sha": record.get("merge_sha"),
            "evidence_bundle_id": None,
            "evidence_ids": [],
            "post_action_evidence_ids": [],
            "coverage": [],
            "status": "unavailable",
            "limitations": [],
        }
        if project_id not in projects or not resource or not active_association:
            base["limitations"].append("Project or active project-specific repository attribution is missing.")
            observations.append(base)
            continue
        if repository_id != str(current_repository_id):
            base["limitations"].append(
                "The workflow token is scoped to the current repository; cross-repository observation was not attempted."
            )
            observations.append(base)
            continue
        if resource.get("lifecycle_state") != "active" or resource.get("visibility") != "public":
            base["limitations"].append("Repository is not an active public source in the project registry.")
            observations.append(base)
            continue
        mapping = {
            "project_id": project_id,
            "repository_ids": [repository_id],
            "owner": {
                "github_user_id": registry["owner"]["github_user_id"],
                "login": registry["owner"]["login"],
            },
        }
        if client is None:
            raise ObservationError("an authorized execution requires a GitHub client")
        bundle = collect_project(
            client, mapping, max_pages=max_pages, capture_method="github_actions",
            expected_repository_id=repository_id, require_public=True,
        )
        verified_pull_number = None
        result = record.get("result", {})
        pull_number = result.get("pull_request_number") or result.get("pr_number")
        if pull_number is not None and record.get("head_sha"):
            try:
                pull_snapshot, _ = client.get_json(f"{API_ROOT}/repos/{resource['locator']}/pulls/{pull_number}")
                pull_head = pull_snapshot.get("head") if isinstance(pull_snapshot, dict) else None
                if (
                    isinstance(pull_head, dict)
                    and pull_head.get("sha") == record["head_sha"]
                    and pull_snapshot.get("number") == pull_number
                    and pull_snapshot.get("updated_at")
                    and _time(pull_snapshot["updated_at"]) > _time(record["timestamp"])
                ):
                    verified_pull_number = pull_number
            except (GitHubAPIError, RuntimeError):
                verified_pull_number = None
        relevant = [
            item for item in bundle["evidence"]
            if _post_action_match(record, item, verified_pull_number)
        ]
        scopes = {item["scope"]: item["status"] for item in bundle["coverage"]}
        required_scopes = ("commits", "pull_requests", "workflow_runs")
        incomplete = [scope for scope in required_scopes if scopes.get(scope) != "complete_for_declared_scope"]
        bundles.append(bundle)
        base.update({
            "evidence_bundle_id": bundle["bundle_id"],
            "evidence_ids": sorted(item["evidence_id"] for item in bundle["evidence"]),
            "post_action_evidence_ids": sorted(item["evidence_id"] for item in relevant),
            "coverage": bundle["coverage"],
            "status": (
                "partial" if incomplete
                else "observed" if relevant
                else "no_matching_post_action_evidence"
            ),
        })
        if incomplete:
            base["limitations"].append("Incomplete post-action API coverage: " + ", ".join(incomplete))
        if pull_number is not None and verified_pull_number is None:
            base["limitations"].append(
                "Pull request number was not confirmed at the exact recorded head SHA; PR evidence was not linked."
            )
        if not relevant:
            base["limitations"].append(
                "No post-action commit or workflow-run snapshot matched the execution SHAs, and no exact-head PR was verified."
            )
        observations.append(base)

    limitations = [
        "GitHub repository events and CI runs are engineering observations, not proof of customer or project success.",
        "Only records for this repository are queried; the workflow token is not used to access other repositories.",
        "Only executions with a bound human decision and measurement contracts active at both execution and observation time are eligible.",
        "Missing or expired measurement contracts are skipped before token loading or GitHub API access.",
        "Outcome attribution still requires a predeclared, evidence-backed measurement contract and evaluation window.",
        *skipped_limitations,
    ]
    material = {
        "current_repository_id": current_repository_id,
        "observations": observations,
        "limitations": limitations,
    }
    manifest = {
        "schema_version": "1.0",
        "manifest_id": "execution-observations:sha256:" + _digest(material),
        "generated_at": generated_at,
        "current_repository_id": current_repository_id,
        "execution_records_seen": len(records),
        "observations": observations,
        "limitations": limitations,
    }
    _validate(manifest)
    return manifest, bundles


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execution-ledger", type=Path, default=DEFAULT_EXECUTION_LEDGER)
    parser.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    parser.add_argument("--current-repository-id", required=True, type=int)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--max-pages-per-endpoint", type=int, default=5)
    parser.add_argument("--generated-at", default=utc_now())
    args = parser.parse_args()
    if args.current_repository_id <= 0 or not 1 <= args.max_pages_per_endpoint <= 10:
        parser.error("repository ID must be positive and max pages must be between 1 and 10")
    try:
        ledger = load_execution_ledger(args.execution_ledger)
        registry = json.loads(args.registry.read_text(encoding="utf-8"))
        records = ledger.get("records")
        if not isinstance(records, list):
            raise ObservationError("execution ledger records must be an array")
        has_authorized_records = any(
            record.get("disposition") == "executed"
            and _observation_authorization(record, args.generated_at)[0]
            for record in records
        )
        client = GitHubClient(load_token()) if has_authorized_records else None
        manifest, bundles = observe_executions(
            ledger, registry, current_repository_id=args.current_repository_id,
            client=client, generated_at=args.generated_at,
            max_pages=args.max_pages_per_endpoint,
        )
        args.output_dir.mkdir(parents=True, exist_ok=True)
        bundle_dir = args.output_dir / "bundles"
        bundle_dir.mkdir(parents=True, exist_ok=True)
        for bundle in bundles:
            path = bundle_dir / safe_filename(bundle["project_id"], bundle["bundle_id"])
            path.write_text(json.dumps(bundle, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        manifest_path = args.output_dir / "execution-observation-manifest.json"
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    except (OSError, UnicodeError, json.JSONDecodeError, ObservationError, ValueError, RuntimeError) as exc:
        print(json.dumps({"status": "error", "reason": str(exc)}, sort_keys=True))
        return 2
    print(json.dumps({
        "manifest_id": manifest["manifest_id"],
        "execution_records_seen": manifest["execution_records_seen"],
        "observations": len(manifest["observations"]),
        "bundles": len(bundles),
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
