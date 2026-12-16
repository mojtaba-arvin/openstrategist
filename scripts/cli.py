#!/usr/bin/env python3
"""Local-first project setup, read-only collection, validation, and assessment."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from scripts.audit_evidence_bundle import audit_file
from scripts.evidence_contract import validate_file
from scripts.github_collector import (
    DEFAULT_MAX_PAGES,
    GitHubClient,
    collect_project,
    load_token,
    validate_mapping,
    write_bundles,
)
from scripts.process_ingestion import build_projection
from scripts.project_registry import ProjectRegistryError, validate_registry

ROOT = Path(__file__).resolve().parents[1]
PROJECT_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._:-]{2,127}$")
REPOSITORY_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"{path}: cannot read valid JSON ({type(exc).__name__})") from None


def write_json_atomic(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


def initialize_project(
    *,
    root: Path,
    project_id: str,
    name: str,
    objective: str,
    repositories: list[str],
    client: GitHubClient,
) -> tuple[Path, Path]:
    """Create an explicit project, owner-verified source mappings, and local config."""
    if not PROJECT_ID_RE.fullmatch(project_id):
        raise ValueError("project_id must match [a-z0-9][a-z0-9._:-]{2,127}")
    if not name.strip() or not objective.strip():
        raise ValueError("project name and objective must be non-empty")
    if not repositories or any(not REPOSITORY_RE.fullmatch(item) for item in repositories):
        raise ValueError("select at least one source repository in owner/name form")
    if len(set(repositories)) != len(repositories):
        raise ValueError("duplicate source repositories are not allowed")

    registry_path = root / "data" / "projects" / "registry.json"
    registry = read_json(registry_path)
    owner_id = registry["owner"]["github_user_id"]
    owner_login: str | None = None
    if any(item["project_id"] == project_id for item in registry["projects"]):
        raise ValueError(f"project_id already exists: {project_id}")

    now = utc_now()
    source_resources = {item["source_resource_id"]: item for item in registry["source_resources"]}
    associations = list(registry["associations"])
    repository_ids: list[str] = []
    for repository in repositories:
        metadata, _ = client.get_json(f"https://api.github.com/repos/{repository}")
        actual_owner = metadata.get("owner") if isinstance(metadata.get("owner"), dict) else {}
        if actual_owner.get("id") != owner_id:
            raise ValueError(
                f"{repository}: source owner ID differs from the project registry owner; "
                "cross-owner attribution is not supported by the current local registry contract"
            )
        actual_login = actual_owner.get("login")
        if not isinstance(actual_login, str) or not actual_login:
            raise ValueError(f"{repository}: GitHub metadata omitted the source owner's login")
        if owner_login is None:
            owner_login = actual_login
        elif owner_login.casefold() != actual_login.casefold():
            raise ValueError("selected repositories resolve to different owner logins for the same owner ID")
        immutable_id = str(metadata.get("id", ""))
        if not immutable_id.isdigit() or int(immutable_id) < 1:
            raise ValueError(f"{repository}: GitHub metadata omitted an immutable repository ID")
        source_id = f"github:repository:{immutable_id}"
        existing = source_resources.get(source_id)
        if existing and existing["owner"]["provider_id"] != owner_id:
            raise ValueError(f"{repository}: immutable source identity conflicts with the registry")
        if existing:
            existing["owner"]["login"] = actual_login
        if not existing:
            source_resources[source_id] = {
                "source_resource_id": source_id,
                "provider": "github",
                "resource_type": "repository",
                "immutable_id": immutable_id,
                "locator": metadata.get("full_name", repository),
                "owner": {"provider_id": owner_id, "login": actual_login},
                "visibility": metadata.get("visibility") or ("private" if metadata.get("private") else "public"),
                "default_branch": metadata.get("default_branch"),
                "lifecycle_state": "active" if not metadata.get("archived") and not metadata.get("disabled") else "archived",
                "discovered_at": now,
                "provenance": {
                    "method": "explicit_import",
                    "observation_id": "local-init:" + hashlib.sha256(
                        f"{source_id}:{now}".encode("utf-8")
                    ).hexdigest(),
                    "observed_at": now,
                },
            }
        active = [
            item for item in associations
            if item["source_resource_id"] == source_id and item["state"] == "active"
        ]
        if active and not any(item["project_id"] == project_id for item in active):
            raise ValueError(
                f"{repository}: source is already attributed to another project; "
                "declare a reviewed shared association instead of silently reassigning it"
            )
        if not any(item["project_id"] == project_id for item in active):
            associations.append({
                "association_id": f"association-{project_id}-{immutable_id}",
                "version": 1,
                "project_id": project_id,
                "source_resource_id": source_id,
                "attribution_scope": "project_specific",
                "state": "active",
                "effective_from": now,
                "effective_to": None,
                "rationale": "Explicitly selected by the local-first project initializer.",
                "provenance": {
                    "kind": "explicit_config",
                    "reference": f"config/local/{project_id}.collector-map.json",
                    "recorded_at": now,
                },
            })
        repository_ids.append(immutable_id)

    updated = copy.deepcopy(registry)
    if owner_login is None:
        raise ValueError("no source owner could be verified")
    updated["owner"]["login"] = owner_login
    updated["projects"].append({
        "project_id": project_id,
        "name": name.strip(),
        "status": "active",
        "objectives": [{
            "objective_id": f"{project_id}:primary-objective",
            "statement": objective.strip(),
            "status": "active",
        }],
        "context_snapshots": [],
    })
    updated["source_resources"] = list(source_resources.values())
    updated["associations"] = associations
    validate_registry(updated)

    mapping = {
        "schema_version": "1.0",
        "owner": {"github_user_id": owner_id, "login": owner_login},
        "projects": [{"project_id": project_id, "repositories": repositories}],
    }
    validate_mapping(mapping)

    config_dir = root / "config" / "local"
    config_path = config_dir / f"{project_id}.json"
    mapping_path = config_dir / f"{project_id}.collector-map.json"
    if config_path.exists() or mapping_path.exists():
        raise ValueError(f"local project configuration already exists for {project_id}")

    write_json_atomic(registry_path, updated)
    write_json_atomic(mapping_path, mapping)
    write_json_atomic(config_path, {
        "schema_version": "1.0",
        "project_id": project_id,
        "name": name.strip(),
        "objective": objective.strip(),
        "repositories": repositories,
        "owner": mapping["owner"],
        "collector_mapping": str(mapping_path.relative_to(root)),
    })
    return config_path, mapping_path


def collect_local(root: Path, project_id: str, max_pages: int) -> list[Path]:
    if not 1 <= max_pages <= 100:
        raise ValueError("max-pages-per-endpoint must be between 1 and 100")
    mapping_path = root / "config" / "local" / f"{project_id}.collector-map.json"
    mapping = read_json(mapping_path)
    projects = validate_mapping(mapping)
    project = next((item for item in projects if item["project_id"] == project_id), None)
    if project is None:
        raise ValueError(f"project {project_id!r} is not present in {mapping_path}")
    project["owner"] = mapping["owner"]
    client = GitHubClient(load_token())
    bundle = collect_project(
        client, project, max_pages=max_pages, capture_method="cli", require_public=False
    )
    return write_bundles([bundle], root / "data" / "ingestion" / "local")


def validate_local(root: Path, paths: list[Path]) -> int:
    selected = paths or sorted((root / "data" / "ingestion" / "local").glob("*.json"))
    if not selected:
        raise ValueError("no Evidence Bundles found; run 'openstrategist collect' first")
    failures: list[str] = []
    for path in selected:
        failures.extend(validate_file(path))
        failures.extend(audit_file(path))
    if failures:
        for failure in failures:
            print(f"ERROR: {failure}", file=sys.stderr)
        return 1
    print(json.dumps({"status": "valid", "bundle_count": len(selected)}, sort_keys=True))
    return 0


def run_local(root: Path, assessment_at: str | None) -> Path:
    evidence_dir = root / "data" / "ingestion" / "local"
    candidate_dir = root / "data" / "source-candidates" / "github"
    projection = build_projection(
        evidence_dir, candidate_dir, root=root, assessment_at=assessment_at
    )
    stamp = (assessment_at or utc_now()).replace(":", "").replace("-", "")
    output = root / "data" / "runs" / "local" / f"assessment-{stamp}.json"
    write_json_atomic(output, projection)
    summary = projection["summary"]
    result = {
        "status": "completed",
        "output": str(output),
        "summary": summary,
        "pra": [
            {
                "project_id": item.get("subject", {}).get("project_id"),
                "dimensions": [
                    {
                        "dimension": dimension.get("dimension"),
                        "support_label": dimension.get("support_label"),
                        "evidence_count": len(dimension.get("evidence_ids", [])),
                        "coverage_states": dimension.get("coverage_states", []),
                        "freshness_state": dimension.get("freshness_state"),
                        "uncertainty": dimension.get("confidence_rationale"),
                    }
                    for dimension in item.get("dimensions", [])
                ],
            }
            for item in projection["pra_run"].get("assessments", [])
        ],
        "sbd": [
            {
                "project_id": item.get("inputs", {}).get("project_id"),
                "candidate_count": len(item.get("candidates", [])),
                "hypothesis_ids": [candidate.get("hypothesis_id") for candidate in item.get("candidates", [])],
                "evidence_request_count": len(item.get("next_evidence_requests", [])),
            }
            for item in projection.get("sbd_runs", [])
        ],
        "nba": [
            {
                "project_id": item.get("project_id"),
                "proposal_id": item.get("proposal_id"),
                "recommended_option_id": item.get("recommended_option_id"),
                "evidence_request_count": len(item.get("evidence_requests", [])),
            }
            for item in projection.get("nba_proposals", [])
        ],
        "semantic_context": [
            {
                "snapshot_id": item.get("snapshot_id"),
                "project_id": item.get("project_id"),
                "objective_id": item.get("objective_id"),
                "status": item.get("status"),
                "completeness_state": item.get("evidence", {}).get("completeness_state"),
                "freshness_state": item.get("evidence", {}).get("freshness_state"),
                "attribution_state": item.get("evidence", {}).get("attribution_state"),
            }
            for item in projection.get("semantic_context", {}).get("snapshots", [])
        ],
        "semantic_context_evidence_requests": [
            {
                "request_id": item.get("request_id"),
                "objective_id": item.get("objective_id"),
                "question": item.get("question"),
                "source_requirement_count": len(item.get("source_requirements", [])),
            }
            for item in projection.get("semantic_context", {}).get("evidence_requests", [])
        ],
    }
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return output


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="openstrategist",
        description="Local-first OpenStrategist project, evidence, and assessment workflow.",
    )
    parser.add_argument("--root", type=Path, default=ROOT, help="OpenStrategist working tree")
    commands = parser.add_subparsers(dest="command", required=True)

    init = commands.add_parser("init", help="create a Strategic Project and select owned GitHub sources")
    init.add_argument("--project-id", required=True)
    init.add_argument("--name", required=True)
    init.add_argument("--objective", required=True)
    init.add_argument("--repository", action="append", required=True, help="owner/name; repeat for multiple sources")

    collect = commands.add_parser("collect", help="collect bounded read-only GitHub evidence")
    collect.add_argument("--project-id", required=True)
    collect.add_argument("--max-pages-per-endpoint", type=int, default=DEFAULT_MAX_PAGES)

    validate = commands.add_parser("validate", help="validate bundle schema, provenance, and privacy")
    validate.add_argument("paths", nargs="*", type=Path)

    run = commands.add_parser("run", help="run PRA, SBD, and NBA from accepted local evidence")
    run.add_argument("--assessment-at", help="pin an ISO-8601 timestamp for deterministic replay")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    root = args.root.resolve()
    try:
        if args.command == "init":
            client = GitHubClient(load_token())
            config, mapping = initialize_project(
                root=root,
                project_id=args.project_id,
                name=args.name,
                objective=args.objective,
                repositories=args.repository,
                client=client,
            )
            print(json.dumps({
                "status": "initialized",
                "project_id": args.project_id,
                "config": str(config),
                "collector_mapping": str(mapping),
            }, sort_keys=True))
            return 0
        if args.command == "collect":
            paths = collect_local(root, args.project_id, args.max_pages_per_endpoint)
            for path in paths:
                print(f"EXPORTED: {path}")
            return 0
        if args.command == "validate":
            return validate_local(root, args.paths)
        if args.command == "run":
            output = run_local(root, args.assessment_at)
            print(f"ASSESSMENT: {output}", file=sys.stderr)
            return 0
    except (OSError, UnicodeError, ValueError, RuntimeError, ProjectRegistryError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    parser.error("unknown command")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
