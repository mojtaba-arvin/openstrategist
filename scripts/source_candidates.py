"""Stable provisional project candidates derived from installed public GitHub sources."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def build_github_repository_candidate(
    repository: dict[str, Any], *, observed_at: str | None = None, installation_id: int | None = None
) -> dict[str, Any]:
    repository_id = repository.get("id")
    full_name = repository.get("full_name")
    if type(repository_id) is not int or repository_id <= 0:
        raise ValueError("repository candidate requires an immutable positive GitHub repository ID")
    if not isinstance(full_name, str) or "/" not in full_name:
        raise ValueError("repository candidate requires a GitHub owner/name locator")
    if repository.get("private") is not False or repository.get("visibility") != "public":
        raise ValueError("only explicitly public repositories may become source candidates")
    observed = observed_at or utc_now()
    source_id = f"github:repository:{repository_id}"
    return {
        "schema_version": "1.0",
        "candidate_id": source_id,
        "project_id": f"github-repository-{repository_id}",
        "status": "provisional",
        "display_name": full_name,
        "created_at": observed,
        "updated_at": observed,
        "source_resources": [{
            "provider": "github",
            "resource_type": "repository",
            "resource_id": str(repository_id),
            "locator": full_name,
            "visibility": "public",
            "default_branch": repository.get("default_branch"),
        }],
        "associations": [{
            "source_resource_id": source_id,
            "status": "unknown",
            "attribution_scope": "unattributed",
            "rationale": "Automatic discovery establishes source identity, not strategic-project ownership or relevance.",
        }],
        "classification": {
            "stage": "uncertain",
            "confidence": None,
            "rationale": "A repository alone does not establish project purpose, lifecycle stage, or strategic intent.",
        },
        "provenance": {
            "discovery_method": "github_app_installation",
            "observed_at": observed,
            "source_identity": "immutable_github_repository_id",
            **({"installation_id": str(installation_id)} if type(installation_id) is int and installation_id > 0 else {}),
        },
        "lifecycle": {
            "state": "active",
            "first_seen_at": observed,
            "last_seen_at": observed,
        },
    }
