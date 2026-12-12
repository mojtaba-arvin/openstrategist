"""Validate and deterministically project explicit project/source attribution.

This module never infers projects from repository names, README text, or activity.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "schemas" / "project-registry-v1.schema.json"


class ProjectRegistryError(ValueError):
    """Raised when a project registry is structurally or semantically unsafe."""


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _time(value: str, field: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError):
        raise ProjectRegistryError(f"{field} must be an ISO-8601 timestamp") from None
    if parsed.tzinfo is None:
        raise ProjectRegistryError(f"{field} must include a timezone")
    return parsed


def validate_registry(registry: dict[str, Any]) -> None:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    errors = sorted(
        Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(registry),
        key=lambda error: list(error.absolute_path),
    )
    if errors:
        first = errors[0]
        location = ".".join(str(part) for part in first.absolute_path) or "$"
        raise ProjectRegistryError(f"schema validation failed at {location}: {first.message}")

    projects = {item["project_id"] for item in registry["projects"]}
    if len(projects) != len(registry["projects"]):
        raise ProjectRegistryError("duplicate project_id")
    resources = {}
    immutable_ids = set()
    for item in registry["source_resources"]:
        key = item["source_resource_id"]
        if key in resources:
            raise ProjectRegistryError(f"duplicate source_resource_id: {key}")
        if item["immutable_id"] in immutable_ids:
            raise ProjectRegistryError(f"duplicate provider immutable_id: {item['immutable_id']}")
        if (
            item["owner"]["provider_id"] != registry["owner"]["github_user_id"]
            and item["lifecycle_state"] != "transferred"
        ):
            raise ProjectRegistryError(f"source owner mismatch: {key}")
        resources[key] = item
        immutable_ids.add(item["immutable_id"])

    for project in registry["projects"]:
        objective_ids = set()
        for objective in project["objectives"]:
            if objective["objective_id"] in objective_ids:
                raise ProjectRegistryError(f"duplicate objective_id in project {project['project_id']}")
            objective_ids.add(objective["objective_id"])
            contract_ids = set()
            for contract in objective.get("measurement_contracts", []):
                if contract["indicator_id"] in contract_ids:
                    raise ProjectRegistryError(f"duplicate measurement indicator in project {project['project_id']}")
                contract_ids.add(contract["indicator_id"])
                source_id = contract["source_resource_id"]
                if source_id not in resources:
                    raise ProjectRegistryError(f"measurement contract references unknown source: {source_id}")
                matching = [
                    item for item in registry["associations"]
                    if item["project_id"] == project["project_id"]
                    and item["source_resource_id"] == source_id
                    and item["state"] == "active"
                    and item["attribution_scope"] == "project_specific"
                ]
                if not matching:
                    raise ProjectRegistryError(
                        f"measurement contract source is not explicitly project-specific: {source_id}"
                    )
                if not contract["baseline"]["evidence_ids"]:
                    raise ProjectRegistryError("measurement contract requires baseline evidence IDs")
    versions = set()
    active_by_source: dict[str, list[dict[str, Any]]] = defaultdict(list)
    active_pairs = set()
    for association in registry["associations"]:
        identity = (association["association_id"], association["version"])
        if identity in versions:
            raise ProjectRegistryError("duplicate association_id/version")
        versions.add(identity)
        if association["project_id"] not in projects:
            raise ProjectRegistryError(f"association references unknown project: {association['project_id']}")
        source_id = association["source_resource_id"]
        if source_id not in resources:
            raise ProjectRegistryError(f"association references unknown source: {source_id}")
        start = _time(association["effective_from"], "effective_from")
        end_value = association["effective_to"]
        if end_value is not None and _time(end_value, "effective_to") <= start:
            raise ProjectRegistryError("effective_to must be later than effective_from")
        if association["state"] == "active":
            if resources[source_id]["lifecycle_state"] == "transferred":
                raise ProjectRegistryError(
                    f"transferred source cannot have an active project association: {source_id}"
                )
            pair = (association["project_id"], source_id)
            if pair in active_pairs:
                raise ProjectRegistryError("duplicate active project/source association")
            active_pairs.add(pair)
            active_by_source[source_id].append(association)

    for source_id, associations in active_by_source.items():
        if len(associations) > 1 and any(item["attribution_scope"] != "shared" for item in associations):
            raise ProjectRegistryError(
                f"source {source_id} has multiple project associations without explicit shared scope"
            )


def resolve_source_attribution(registry: dict[str, Any], source_resource_id: str) -> dict[str, Any]:
    """Return a conservative attribution decision; shared sources never become project-specific."""
    if not any(item["source_resource_id"] == source_resource_id for item in registry["source_resources"]):
        raise ProjectRegistryError(f"unknown source resource: {source_resource_id}")
    active = [
        item for item in registry["associations"]
        if item["source_resource_id"] == source_resource_id and item["state"] == "active"
    ]
    if not active:
        return {"state": "unattributed", "project_ids": [], "association_ids": []}
    if any(item["attribution_scope"] == "disputed" for item in active):
        state = "disputed"
    elif len(active) > 1 or any(item["attribution_scope"] == "shared" for item in active):
        state = "shared"
    else:
        state = "project_specific"
    return {
        "state": state,
        "project_ids": sorted({item["project_id"] for item in active}),
        "association_ids": sorted(item["association_id"] for item in active),
    }


def build_projection(registry: dict[str, Any]) -> dict[str, Any]:
    """Build a stable projection without inventing project membership or objectives."""
    validate_registry(registry)
    active = [item for item in registry["associations"] if item["state"] == "active"]
    by_project: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in active:
        by_project[item["project_id"]].append(item)

    project_rows = []
    for project in sorted(registry["projects"], key=lambda item: item["project_id"]):
        links = sorted(by_project[project["project_id"]], key=lambda item: (item["source_resource_id"], item["association_id"]))
        project_rows.append({
            "project_id": project["project_id"],
            "name": project["name"],
            "status": project["status"],
            "objectives": project["objectives"],
            "context_snapshots": project["context_snapshots"],
            "project_specific_sources": sorted(
                item["source_resource_id"] for item in links if item["attribution_scope"] == "project_specific"
            ),
            "shared_sources": sorted(
                item["source_resource_id"] for item in links if item["attribution_scope"] == "shared"
            ),
            "disputed_sources": sorted(
                item["source_resource_id"] for item in links if item["attribution_scope"] == "disputed"
            ),
        })

    attribution = [
        {"source_resource_id": item["source_resource_id"], **resolve_source_attribution(registry, item["source_resource_id"])}
        for item in sorted(registry["source_resources"], key=lambda item: item["source_resource_id"])
    ]
    content = {
        "schema_version": "1.0",
        "registry_id": registry["registry_id"],
        "owner": registry["owner"],
        "projects": project_rows,
        "source_attribution": attribution,
    }
    digest = hashlib.sha256(canonical_json(content).encode("utf-8")).hexdigest()
    return {
        **content,
        "projection_version": "1",
        "projection_id": f"project-registry:sha256:{digest}",
        "input_digest": f"sha256:{digest}",
        "summary": {
            "project_count": len(project_rows),
            "source_resource_count": len(registry["source_resources"]),
            "association_count": len(active),
            "unattributed_source_count": sum(1 for item in attribution if item["state"] == "unattributed"),
            "shared_source_count": sum(1 for item in attribution if item["state"] == "shared"),
            "disputed_source_count": sum(1 for item in attribution if item["state"] == "disputed"),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        registry = json.loads(args.registry.read_text(encoding="utf-8"))
        projection = build_projection(registry)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(projection, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    except (OSError, UnicodeError, json.JSONDecodeError, ProjectRegistryError) as exc:
        print(json.dumps({"status": "error", "reason": str(exc)}, sort_keys=True))
        return 2
    print(json.dumps(projection["summary"], sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
