"""Deterministic reconciliation of a verified, public-only owner repository inventory.

The input snapshot is expected to come from the Gateway installation-inventory
capability. This module never calls GitHub and never persists private metadata.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from scripts.autonomy_policy import PolicyError, validate_policy

FULL_NAME_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


class PortfolioError(ValueError):
    """Raised when an inventory snapshot cannot be trusted or reconciled."""


def _timestamp(value: Any) -> str:
    if not isinstance(value, str) or not value:
        raise PortfolioError("snapshot observed_at must be an ISO-8601 timestamp")
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise PortfolioError("snapshot observed_at must be an ISO-8601 timestamp") from exc
    if not (value.endswith("Z") or value.endswith("+00:00")):
        raise PortfolioError("snapshot observed_at must be UTC")
    return value


def _positive_id(value: Any, label: str) -> int:
    if type(value) is not int or value <= 0:
        raise PortfolioError(f"{label} must be a positive integer")
    return value


def _existing_index(manifest: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    if manifest is None:
        return {}
    if manifest.get("schema_version") != "1.0" or not isinstance(manifest.get("repositories"), list):
        raise PortfolioError("existing portfolio manifest is invalid")
    result: dict[str, dict[str, Any]] = {}
    for item in manifest["repositories"]:
        if not isinstance(item, dict):
            raise PortfolioError("existing manifest contains an invalid repository record")
        repository_id = item.get("repository_id")
        if not isinstance(repository_id, str) or not repository_id.isdigit() or int(repository_id) <= 0:
            raise PortfolioError("existing manifest contains an invalid repository ID")
        if repository_id in result:
            raise PortfolioError("existing manifest contains duplicate repository IDs")
        result[repository_id] = item
    return result


def _record_transition(
    old: dict[str, Any] | None,
    *,
    repository_id: int,
    full_name: str,
    owner_id: int,
    owner_login: str,
    default_branch: str | None,
    archived: bool,
    disabled: bool,
    observed_at: str,
    eligible: bool,
) -> dict[str, Any]:
    rid = str(repository_id)
    if old is None:
        state = "disabled" if disabled else "archived" if archived else "active"
        return {
            "repository_id": rid,
            "full_name": full_name,
            "owner": {"github_user_id": owner_id, "login": owner_login},
            "visibility": "public",
            "default_branch": default_branch,
            "archived": archived,
            "disabled": disabled,
            "access_scope": "owner",
            "first_seen_at": observed_at,
            "last_changed_at": observed_at,
            "lifecycle_state": state,
            "last_transition": "discovered",
            "previous_names": [],
            "eligible_for_collection": eligible,
        }

    record = json.loads(json.dumps(old))
    changed = False
    if record["full_name"] != full_name:
        previous = record.setdefault("previous_names", [])
        if record["full_name"] not in previous:
            previous.append(record["full_name"])
        record["full_name"] = full_name
        changed = True
        transition = "renamed"
    else:
        transition = "unchanged"

    updates = {
        "owner": {"github_user_id": owner_id, "login": owner_login},
        "visibility": "public",
        "default_branch": default_branch,
        "archived": archived,
        "disabled": disabled,
        "access_scope": "owner",
        "eligible_for_collection": eligible,
    }
    for key, value in updates.items():
        if record.get(key) != value:
            record[key] = value
            changed = True
            if transition == "unchanged":
                transition = "updated"

    state = "disabled" if disabled else "archived" if archived else "active"
    if record.get("lifecycle_state") != state:
        changed = True
        if state in {"archived", "disabled"}:
            transition = state
        elif record.get("lifecycle_state") != "active":
            transition = "reactivated"
    if record.get("lifecycle_state") != state:
        record["lifecycle_state"] = state
    if changed:
        record["last_changed_at"] = observed_at
        record["last_transition"] = transition
    return record


def reconcile_portfolio(
    existing_manifest: dict[str, Any] | None,
    snapshot: dict[str, Any],
    policy: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Reconcile a provider snapshot into a stable manifest and safe run summary.

    Private/internal repositories are never persisted by this public-destination
    engine, even if a future policy changes its private-source flag. Unknown
    visibility and owner identity never enter the collection queue.
    """
    validate_policy(policy)
    if not isinstance(snapshot, dict):
        raise PortfolioError("inventory snapshot must be an object")

    owner = snapshot.get("owner") or {}
    owner_id = _positive_id(owner.get("github_user_id"), "snapshot owner ID")
    owner_login = owner.get("login")
    if (
        owner_id != policy["owner"]["github_user_id"]
        or not isinstance(owner_login, str)
        or owner_login.casefold() != policy["owner"]["login"].casefold()
    ):
        raise PortfolioError("snapshot owner does not match the enabled autonomy policy")

    observed_at = _timestamp(snapshot.get("observed_at"))
    source = snapshot.get("source") or {}
    installation_id = source.get("installation_id")
    if source.get("provider") != "github" or source.get("discovery_method") != "gateway_app_installation":
        raise PortfolioError("snapshot must originate from the verified Gateway App installation")
    if not isinstance(installation_id, str) or not installation_id.isdigit() or int(installation_id) <= 0:
        raise PortfolioError("snapshot installation identity is invalid")
    connection_id = f"github-app-installation:{installation_id}"

    repositories = snapshot.get("repositories")
    if not isinstance(repositories, list):
        raise PortfolioError("snapshot repositories must be an array")
    complete = snapshot.get("complete") is True and snapshot.get("pagination_exhausted") is True
    pages = snapshot.get("pages")
    if type(pages) is not int or pages < 1:
        raise PortfolioError("snapshot page count must be a positive integer")

    if existing_manifest is not None:
        previous_owner = existing_manifest.get("owner") or {}
        if (
            previous_owner.get("github_user_id") != owner_id
            or not isinstance(previous_owner.get("login"), str)
            or previous_owner["login"].casefold() != owner_login.casefold()
        ):
            raise PortfolioError("existing manifest owner does not match the enabled autonomy policy")
    old = _existing_index(existing_manifest)
    seen_ids: set[str] = set()
    observed_public_owner_ids: set[str] = set()
    observed: dict[str, dict[str, Any]] = {}
    for repo in repositories:
        if not isinstance(repo, dict):
            raise PortfolioError("snapshot contains a non-object repository")
        repository_id = _positive_id(repo.get("id"), "repository ID")
        rid = str(repository_id)
        if rid in seen_ids:
            raise PortfolioError("snapshot contains duplicate repository IDs")
        seen_ids.add(rid)
        repo_owner = repo.get("owner") or {}
        repo_owner_id = repo_owner.get("id")
        repo_owner_login = repo_owner.get("login")
        if type(repo_owner_id) is not int or repo_owner_id <= 0 or not isinstance(repo_owner_login, str) or not repo_owner_login:
            if rid in old:
                observed[rid] = {"kind": "not_observed"}
            continue

        # A transfer is identifiable by immutable repository ID plus changed owner.
        if repo_owner_id != owner_id or repo_owner_login.casefold() != owner_login.casefold():
            if rid in old:
                observed[rid] = {"kind": "transferred"}
            continue

        visibility = repo.get("visibility")
        if visibility != "public" or repo.get("private") is True:
            # Never persist new private/internal identifiers or metadata.
            if rid in old:
                observed[rid] = {"kind": "not_observed"}
            continue

        observed_public_owner_ids.add(rid)
        full_name = repo.get("full_name")
        if not isinstance(full_name, str) or not FULL_NAME_RE.fullmatch(full_name):
            raise PortfolioError("public owner repository has an invalid canonical locator")
        if full_name.split("/", 1)[0].casefold() != owner_login.casefold():
            raise PortfolioError("public repository locator does not match its verified owner")
        default_branch = repo.get("default_branch")
        if default_branch is not None and (not isinstance(default_branch, str) or not default_branch):
            raise PortfolioError("default_branch must be a non-empty string or null")
        archived = repo.get("archived")
        disabled = repo.get("disabled")
        if type(archived) is not bool or type(disabled) is not bool:
            raise PortfolioError("repository archived/disabled state must be explicit booleans")

        if repository_id in policy["scope"]["denylist"]:
            observed[rid] = {"kind": "excluded_by_policy"} if rid in old else {"kind": "skip"}
            continue
        if policy["scope"]["repository_selection"] == "allowlist" and repository_id not in policy["scope"]["allowlist"]:
            observed[rid] = {"kind": "excluded_by_policy"} if rid in old else {"kind": "skip"}
            continue

        eligible = not disabled and (not archived or policy["scope"].get("include_archived") is True)
        observed[rid] = {
            "kind": "repository",
            "record": _record_transition(
                old.get(rid),
                repository_id=repository_id,
                full_name=full_name,
                owner_id=owner_id,
                owner_login=owner_login,
                default_branch=default_branch,
                archived=archived,
                disabled=disabled,
                observed_at=observed_at,
                eligible=eligible,
            ),
        }

    result = dict(old)
    for rid, item in observed.items():
        kind = item["kind"]
        if kind == "repository":
            result[rid] = item["record"]
        elif kind == "transferred":
            record = json.loads(json.dumps(result[rid]))
            if record.get("lifecycle_state") != "transferred":
                record["lifecycle_state"] = "transferred"
                record["last_transition"] = "transferred"
                record["last_changed_at"] = observed_at
                record["eligible_for_collection"] = False
            result[rid] = record
        elif kind == "not_observed":
            record = json.loads(json.dumps(result[rid]))
            if record.get("lifecycle_state") != "not_observed":
                record["lifecycle_state"] = "not_observed"
                record["last_transition"] = "not_observed"
                record["last_changed_at"] = observed_at
                record["eligible_for_collection"] = False
            result[rid] = record
        elif kind == "excluded_by_policy":
            record = json.loads(json.dumps(result[rid]))
            if record.get("lifecycle_state") != "excluded_by_policy":
                record["lifecycle_state"] = "excluded_by_policy"
                record["last_transition"] = "excluded_by_policy"
                record["last_changed_at"] = observed_at
                record["eligible_for_collection"] = False
            result[rid] = record

    if complete:
        for rid, record in list(result.items()):
            if rid not in seen_ids and record.get("lifecycle_state") not in {"not_observed", "transferred", "excluded_by_policy"}:
                updated = json.loads(json.dumps(record))
                updated["lifecycle_state"] = "not_observed"
                updated["last_transition"] = "not_observed"
                updated["last_changed_at"] = observed_at
                updated["eligible_for_collection"] = False
                result[rid] = updated

    manifest = {
        "schema_version": "1.0",
        "owner": {"github_user_id": owner_id, "login": owner_login},
        "source": {
            "provider": "github",
            "discovery_method": "gateway_app_installation",
            "installation_id": installation_id,
            "connection_id": connection_id,
        },
        "inventory_state": "complete" if complete else "partial",
        "repositories": sorted(result.values(), key=lambda item: int(item["repository_id"])),
    }
    manifest_changed = manifest != existing_manifest
    summary = {
        "observed_at": observed_at,
        "complete": complete,
        "pages": pages,
        "eligible_count": sum(1 for item in manifest["repositories"] if item["eligible_for_collection"]),
        "observed_public_owner_repository_ids": sorted(observed_public_owner_ids, key=int),
        "manifest_changed": manifest_changed,
        "manifest_sha256": hashlib.sha256(
            json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest(),
    }
    return manifest, summary



def build_observation_record(
    snapshot: dict[str, Any],
    summary: dict[str, Any],
    manifest: dict[str, Any],
) -> dict[str, Any]:
    """Build a per-run provenance record without changing the stable manifest."""
    observation_id = snapshot.get("observation_id")
    if not isinstance(observation_id, str) or not re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", observation_id):
        raise PortfolioError("observation_id must be a non-empty safe identifier")
    owner = manifest.get("owner") or {}
    source = manifest.get("source") or {}
    ids = summary.get("observed_public_owner_repository_ids")
    if not isinstance(ids, list) or any(not isinstance(item, str) or not item.isdigit() for item in ids):
        raise PortfolioError("observation public repository IDs are invalid")
    if len(ids) != len(set(ids)):
        raise PortfolioError("observation contains duplicate public repository IDs")
    return {
        "schema_version": "1.0",
        "observation_id": observation_id,
        "observed_at": summary["observed_at"],
        "owner": {"github_user_id": owner["github_user_id"], "login": owner["login"]},
        "source": {
            "provider": source["provider"],
            "discovery_method": source["discovery_method"],
            "installation_id": source["installation_id"],
            "connection_id": source["connection_id"],
        },
        "pagination": {
            "complete": summary["complete"],
            "pages": summary["pages"],
        },
        "inventory": {
            "observed_public_owner_repository_ids": ids,
            "eligible_repository_count": summary["eligible_count"],
            "manifest_changed": summary["manifest_changed"],
            "manifest_sha256": summary["manifest_sha256"],
        },
    }



def main() -> int:
    parser = argparse.ArgumentParser(description="Reconcile a Gateway-provided owner repository inventory")
    parser.add_argument("--snapshot", required=True)
    parser.add_argument("--policy", required=True)
    parser.add_argument("--existing-manifest")
    parser.add_argument("--output", required=True)
    parser.add_argument("--observation-output")
    args = parser.parse_args()
    try:
        snapshot = json.loads(Path(args.snapshot).read_text(encoding="utf-8"))
        policy = json.loads(Path(args.policy).read_text(encoding="utf-8"))
        existing = (
            json.loads(Path(args.existing_manifest).read_text(encoding="utf-8"))
            if args.existing_manifest else None
        )
        manifest, summary = reconcile_portfolio(existing, snapshot, policy)
        Path(args.output).write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        if args.observation_output:
            observation = build_observation_record(snapshot, summary, manifest)
            Path(args.observation_output).write_text(json.dumps(observation, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps(summary, sort_keys=True))
    except (OSError, UnicodeError, json.JSONDecodeError, PolicyError, PortfolioError) as exc:
        print(json.dumps({"status": "error", "reason": str(exc)}, sort_keys=True))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
