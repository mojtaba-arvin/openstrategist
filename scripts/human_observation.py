""""Validate minimized, structured human observations before evidence-ledger admission."""
from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

try:
    from scripts.project_registry import ProjectRegistryError, resolve_source_attribution, validate_registry
except ModuleNotFoundError:
    from project_registry import ProjectRegistryError, resolve_source_attribution, validate_registry

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "schemas" / "human-observation-v1.schema.json"


class HumanObservationError(ValueError):
    """Raised when a human observation is invalid or unsafe to admit."""


def load_schema() -> dict[str, Any]:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return schema


def _instant(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("timestamp must include a timezone")
    return parsed


def _canonical_source_resource_id(reference_resource_id: str, declared_source_ids: list[str]) -> str | None:
    if reference_resource_id in declared_source_ids:
        return reference_resource_id
    matches = [
        source_id for source_id in declared_source_ids
        if source_id.rsplit(":", 1)[-1] == reference_resource_id
    ]
    return matches[0] if len(matches) == 1 else None


def validate_observation(value: Any) -> list[str]:
    """Return stable, path-qualified structural and cross-field validation errors."""
    validator = Draft202012Validator(load_schema(), format_checker=FormatChecker())
    errors = sorted(
        validator.iter_errors(value),
        key=lambda error: (list(map(str, error.absolute_path)), error.message),
    )
    messages = [
        f"{'.'.join(map(str, error.absolute_path)) or '$'}: {error.message}"
        for error in errors
    ]
    if not isinstance(value, dict):
        return messages

    timestamp_values = []
    if isinstance(value.get("captured_at"), str):
        timestamp_values.append(("captured_at", value["captured_at"]))
    window = value.get("observation_window")
    if isinstance(window, dict):
        for field in ("start", "end"):
            if isinstance(window.get(field), str):
                timestamp_values.append((f"observation_window.{field}", window[field]))
    for collection in ("supporting_references", "contradicting_references"):
        references = value.get(collection)
        if isinstance(references, list):
            for index, reference in enumerate(references):
                if isinstance(reference, dict) and isinstance(reference.get("observed_at"), str):
                    timestamp_values.append((f"{collection}[{index}].observed_at", reference["observed_at"]))

    parsed_times = {}
    for path, timestamp in timestamp_values:
        try:
            parsed_times[path] = _instant(timestamp)
        except (TypeError, ValueError):
            messages.append(f"{path}: must be a valid timezone-aware date-time")

    if errors or any(path not in parsed_times for path, _ in timestamp_values):
        return sorted(messages)

    window = value["observation_window"]
    start = parsed_times["observation_window.start"]
    end = parsed_times["observation_window.end"]
    captured = parsed_times["captured_at"]
    if start > end:
        messages.append("observation_window: start must not be later than end")
    if captured < end:
        messages.append("captured_at: report capture must not precede the observation window end")

    source_ids = value["source_resource_ids"]
    supporting = value["supporting_references"]
    contradicting = value["contradicting_references"]
    references = supporting + contradicting
    for index, reference in enumerate(references):
        if _canonical_source_resource_id(reference["resource_id"], source_ids) is None:
            messages.append(
                f"source_references[{index}]: resource_id must be declared in source_resource_ids and resolve unambiguously"
            )
    support_keys = {
        (item["provider"], item["resource_type"], item["resource_id"], item["object_type"], item["object_id"])
        for item in supporting
    }
    contradiction_keys = {
        (item["provider"], item["resource_type"], item["resource_id"], item["object_type"], item["object_id"])
        for item in contradicting
    }
    if support_keys & contradiction_keys:
        messages.append("source_references: the same source object cannot be both supporting and contradicting")
    for index, reference in enumerate(supporting):
        if reference["relationship"] != "supports":
            messages.append(f"supporting_references[{index}]: relationship must be supports")
    for index, reference in enumerate(contradicting):
        if reference["relationship"] != "contradicts":
            messages.append(f"contradicting_references[{index}]: relationship must be contradicts")
    for collection, items in (("supporting_references", supporting), ("contradicting_references", contradicting)):
        for index, reference in enumerate(items):
            observed_at = parsed_times[f"{collection}[{index}].observed_at"]
            if observed_at < start or observed_at > end:
                messages.append(f"{collection}[{index}].observed_at: timestamp must fall within observation_window")
    return sorted(messages)




def validate_observation_against_registry(
    value: Any, registry: dict[str, Any]
) -> list[str]:
    """Check registered owner, objective, and project-specific source attribution.

    This is a local registry preflight only. It does not resolve provider locators,
    corroborate reported facts, or admit evidence to the append-only ledger.
    """
    errors = validate_observation(value)
    if errors:
        return errors
    try:
        validate_registry(registry)
    except ProjectRegistryError as exc:
        return [f"project_registry: {exc}"]

    projects = [item for item in registry["projects"] if item["project_id"] == value["project_id"]]
    if len(projects) != 1:
        return [f"project_id: must identify exactly one registered project ({value['project_id']})"]
    project = projects[0]
    objectives = [
        item for item in project["objectives"]
        if item["objective_id"] == value["objective_id"]
    ]
    if len(objectives) != 1:
        return [f"objective_id: must identify exactly one objective in project {value['project_id']}"]
    objective = objectives[0]
    # Evidence ownership is registered on measurement contracts, not assumed
    # to be an objective-level field. Accept an explicit objective owner only
    # when it agrees with every contract-level declaration.
    registered_owners = {
        contract["evidence_owner"]
        for contract in objective.get("measurement_contracts", [])
        if contract.get("evidence_owner")
    }
    if objective.get("evidence_owner"):
        registered_owners.add(objective["evidence_owner"])
    if len(registered_owners) != 1:
        return ["project_registry: objective must have exactly one unambiguous registered evidence_owner"]
    expected_owner = next(iter(registered_owners))
    if value["author"]["actor_id"] != expected_owner:
        return [f"author.actor_id: must match registered evidence_owner ({expected_owner})"]

    resources = {item["source_resource_id"]: item for item in registry["source_resources"]}
    associations = registry["associations"]
    messages = []
    for source_id in value["source_resource_ids"]:
        resource = resources.get(source_id)
        if resource is None:
            messages.append(f"source_resource_ids: unknown registered source ({source_id})")
            continue
        attribution = resolve_source_attribution(registry, source_id)
        if attribution["state"] != "project_specific" or attribution["project_ids"] != [value["project_id"]]:
            messages.append(
                f"source_resource_ids: source is not exclusively attributed to project "
                f"{value['project_id']} ({source_id}; state={attribution['state']})"
            )
        active_associations = [
            item for item in associations
            if item["source_resource_id"] == source_id
            and item["project_id"] == value["project_id"]
            and item["state"] == "active"
        ]
        if not active_associations:
            messages.append(f"source_resource_ids: no active project association ({source_id})")
    for collection in ("supporting_references", "contradicting_references"):
        for index, reference in enumerate(value[collection]):
            # Accept a canonical registry ID or a provider-immutable ID, but
            # resolve immutable IDs only when exactly one declared source matches.
            reference_resource_id = reference["resource_id"]
            resource_id = _canonical_source_resource_id(reference_resource_id, value["source_resource_ids"])
            resource = resources.get(resource_id) if resource_id else None
            if resource is None:
                messages.append(
                    f"{collection}[{index}]: source locator references an unknown registered source or ambiguous immutable ID ({reference_resource_id})"
                )
                continue
            if (
                resource["provider"] != reference["provider"]
                or resource["resource_type"] != reference["resource_type"]
                or resource["immutable_id"] != resource_id.rsplit(":", 1)[-1]
            ):
                messages.append(f"{collection}[{index}]: provider, resource type, or immutable resource ID mismatch")
    return sorted(messages)

def to_sbd_signal_payload(value: dict[str, Any]) -> dict[str, Any]:
    """Map a validated report to the existing SBD human-signal payload contract."""
    errors = validate_observation(value)
    if errors:
        raise HumanObservationError("; ".join(errors))
    return {
        "author": value["author"]["actor_id"],
        "capture_method": value["capture_method"],
        "objective_id": value["objective_id"],
        "dimension": value["dimension"],
        "symptom": value["symptom"]["statement"],
        "proposed_constraint": value["proposed_constraint"],
        "causal_mechanism": value["causal_mechanism"],
        "alternative_explanations": value["alternative_explanations"],
        "predicted_implication": value["predicted_implication"],
        "falsification_test": value["falsification_test"],
        "severity": value["severity"],
        "leverage": value["leverage"],
        "reversibility": value["reversibility"],
        "uncertainty": value["uncertainty"],
        "decision_implication": value["decision_implication"],
        "target_window": value["target_window"],
        "assumptions_unknowns": value["assumptions_unknowns"],
        "supporting_evidence_ids": value.get("supporting_evidence_ids", []),
        "contradicting_evidence_ids": value.get("contradicting_evidence_ids", []),
    }

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sbd-payload", action="store_true", help="emit the validated SBD signal payload without admitting it to the ledger")
    parser.add_argument("--registry", type=Path, help="optionally enforce registered project, objective, owner, and source attribution")
    parser.add_argument("paths", nargs="+", type=Path)
    args = parser.parse_args()
    failed = False
    for path in args.paths:
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
            errors = validate_observation(value)
            if not errors and args.registry:
                registry = json.loads(args.registry.read_text(encoding="utf-8"))
                errors = validate_observation_against_registry(value, registry)
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
            errors = [str(exc)]
        if errors:
            failed = True
            print(json.dumps({"path": str(path), "status": "invalid", "errors": errors}, sort_keys=True))
        elif args.sbd_payload:
            output = {"path": str(path), "status": "valid", "sbd_payload": to_sbd_signal_payload(value)}
            if args.registry:
                output["registry_preflight"] = "passed; provider source resolution and evidence admission remain separate"
            print(json.dumps(output, sort_keys=True))
        else:
            print(json.dumps({"path": str(path), "status": "valid"}, sort_keys=True))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
