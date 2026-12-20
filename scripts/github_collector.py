#!/usr/bin/env python3
"""Collect bounded, read-only GitHub evidence into portable OpenStrategist bundles."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

try:
    from scripts.api_usage import ApiUsageCollector, record_api_request, write_usage_artifact
except ModuleNotFoundError:
    from api_usage import ApiUsageCollector, record_api_request, write_usage_artifact


API_ROOT = "https://api.github.com"
API_VERSION = "2022-11-28"
NORMALIZER_VERSION = "1"
DEFAULT_MAX_PAGES = 10
ROOT = Path(__file__).resolve().parents[1]
MAPPING_SCHEMA = ROOT / "schemas" / "collector-map-v1.schema.json"
REPOSITORY_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


class GitHubAPIError(RuntimeError):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def source_ref(repository: str, resource_id: str | None = None) -> str:
    return f"github:repository:{resource_id}" if resource_id else f"github:repository:{repository}"


def query_provenance(
    repository_ref: str,
    scope: str,
    request_url: str,
    *,
    max_pages: int,
    status: str,
    reason: str | None,
    cursor: str | None,
) -> dict[str, Any]:
    """Capture a verifiable query descriptor and its digest."""
    descriptor = {
        "provider": "github",
        "api_version": API_VERSION,
        "method": "GET",
        "repository_ref": repository_ref,
        "scope": scope,
        "request_url": request_url,
        "max_pages": max_pages,
        "coverage_status": status,
        "coverage_reason": reason,
        "cursor": cursor,
    }
    return {
        "query_hash": "sha256:" + sha256_text(canonical_json(descriptor)),
        "query_descriptor": descriptor,
    }


def load_token() -> str:
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        return token.strip()
    try:
        result = subprocess.run(
            ["gh", "auth", "token"], check=True, capture_output=True, text=True, timeout=10
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise RuntimeError(
            "No GH_TOKEN/GITHUB_TOKEN is set and GitHub CLI authentication is unavailable; "
            "run 'gh auth login' or provide a short-lived least-privilege token through the environment."
        ) from exc
    token = result.stdout.strip()
    if not token:
        raise RuntimeError("GitHub CLI returned an empty authentication token")
    return token


class GitHubClient:
    def __init__(self, token: str, timeout: int = 30, *, credential_kind: str = "unknown",
                 usage_collector: ApiUsageCollector | None = None):
        if credential_kind not in {"installation", "app_jwt", "user", "job_token", "anonymous", "unknown"}:
            raise ValueError("unsupported API usage credential classification")
        self._token = token
        self._timeout = timeout
        self._credential_kind = credential_kind
        self._usage_collector = usage_collector

    def get_json(self, url: str) -> tuple[Any, dict[str, str]]:
        request = urllib.request.Request(
            url,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {self._token}",
                "X-GitHub-Api-Version": API_VERSION,
                "User-Agent": "OpenStrategist-GitHub-Evidence-Collector",
            },
            method="GET",
        )
        started = time.monotonic()
        try:
            with urllib.request.urlopen(request, timeout=self._timeout) as response:
                raw = response.read()
                headers = {key.lower(): value for key, value in response.headers.items()}
                if self._usage_collector is not None:
                    record_api_request(self._usage_collector,
                        credential_kind=self._credential_kind, api_family="rest", method="GET",
                        endpoint=url, status_code=response.status,
                        elapsed_ms=int((time.monotonic() - started) * 1000), headers=response.headers,
                    )
                payload = json.loads(raw.decode("utf-8"))
                return payload, headers
        except urllib.error.HTTPError as exc:
            message = "GitHub API request failed"
            if exc.code == 404:
                message = "HTTP 404 (not found or not authorized)"
            elif exc.code == 403:
                remaining = exc.headers.get("X-RateLimit-Remaining")
                message = "HTTP 403 (forbidden or rate limit exhausted)"
                if remaining == "0":
                    message = "HTTP 403 (GitHub API rate limit exhausted)"
            elif exc.code == 401:
                message = "HTTP 401 (credential is invalid or expired)"
            elif exc.code == 429:
                message = "HTTP 429 (secondary rate limit)"
            record_api_request(self._usage_collector,
                credential_kind=self._credential_kind, api_family="rest", method="GET",
                endpoint=url, status_code=exc.code,
                elapsed_ms=int((time.monotonic() - started) * 1000), headers=exc.headers,
            )
            raise GitHubAPIError(exc.code, message) from None
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, UnicodeDecodeError) as exc:
            if isinstance(exc, (urllib.error.URLError, TimeoutError)):
                record_api_request(self._usage_collector,
                    credential_kind=self._credential_kind, api_family="rest", method="GET",
                    endpoint=url, status_code=None,
                    elapsed_ms=int((time.monotonic() - started) * 1000),
                )
            raise RuntimeError(f"GitHub API transport/response error: {type(exc).__name__}") from None

    @staticmethod
    def next_link(link_header: str | None) -> str | None:
        if not link_header:
            return None
        for part in link_header.split(","):
            match = re.match(r'\s*<([^>]+)>\s*;\s*rel="next"', part)
            if match:
                return match.group(1)
        return None

    def get_paginated(
        self, url: str, *, items_key: str | None = None, max_pages: int = DEFAULT_MAX_PAGES
    ) -> tuple[list[dict[str, Any]], str, str | None, str | None]:
        items: list[dict[str, Any]] = []
        next_url: str | None = url
        pages = 0
        cursor: str | None = None
        while next_url and pages < max_pages:
            parsed = urllib.parse.urlparse(next_url)
            if parsed.scheme != "https" or parsed.netloc != "api.github.com":
                raise RuntimeError("Refusing to follow a pagination link outside api.github.com")
            payload, headers = self.get_json(next_url)
            if items_key:
                page_items = payload.get(items_key, []) if isinstance(payload, dict) else []
            else:
                page_items = payload
            if not isinstance(page_items, list):
                raise RuntimeError("GitHub API returned an unexpected paginated response shape")
            items.extend(item for item in page_items if isinstance(item, dict))
            pages += 1
            cursor = urllib.parse.urlparse(next_url).query or f"page={pages}"
            next_url = self.next_link(headers.get("link"))
        status = "partial" if next_url else "complete_for_declared_scope"
        reason = f"max-pages-per-endpoint limit ({max_pages}) reached" if next_url else None
        return items, status, reason, cursor


def validate_mapping(mapping: Any) -> list[dict[str, Any]]:
    schema = json.loads(MAPPING_SCHEMA.read_text(encoding="utf-8"))
    errors = list(Draft202012Validator(schema).iter_errors(mapping))
    if errors:
        raise ValueError(f"mapping schema validation failed: {errors[0].message}")
    if not isinstance(mapping, dict) or not isinstance(mapping.get("projects"), list):
        raise ValueError("mapping must be a JSON object with a 'projects' array")
    if mapping.get("schema_version", "1.0") != "1.0":
        raise ValueError("unsupported project mapping schema_version")
    owner = mapping.get("owner")
    if not isinstance(owner, dict) or not isinstance(owner.get("github_user_id"), int) or owner["github_user_id"] <= 0:
        raise ValueError("mapping requires a verified owner.github_user_id")
    if not isinstance(owner.get("login"), str) or not owner["login"].strip():
        raise ValueError("mapping requires a verified owner.login")
    projects = mapping["projects"]
    if not projects:
        raise ValueError("mapping must contain at least one project")
    seen_projects: set[str] = set()
    normalized = []
    for project in projects:
        if not isinstance(project, dict):
            raise ValueError("each project mapping must be an object")
        project_id = project.get("project_id")
        repositories = project.get("repositories")
        repository_ids = project.get("repository_ids")
        if not isinstance(project_id, str) or not project_id.strip():
            raise ValueError("each project requires a non-empty project_id")
        if project_id in seen_projects:
            raise ValueError(f"duplicate project_id: {project_id}")
        seen_projects.add(project_id)
        if bool(repositories) == bool(repository_ids):
            raise ValueError(f"project {project_id!r} must declare exactly one of repositories or repository_ids")
        repo_names: list[str] = []
        repo_ids: list[str] = []
        if repositories is not None:
            if not isinstance(repositories, list) or not repositories:
                raise ValueError(f"project {project_id!r} requires a non-empty repositories array")
            for repo in repositories:
                if not isinstance(repo, str) or not REPOSITORY_RE.fullmatch(repo):
                    raise ValueError(f"invalid repository full name in project {project_id!r}: {repo!r}")
                if repo in repo_names:
                    raise ValueError(f"duplicate repository {repo!r} in project {project_id!r}")
                repo_names.append(repo)
        if repository_ids is not None:
            if not isinstance(repository_ids, list) or not repository_ids:
                raise ValueError(f"project {project_id!r} requires a non-empty repository_ids array")
            for repository_id in repository_ids:
                value = str(repository_id)
                if not re.fullmatch(r"[1-9][0-9]{0,19}", value):
                    raise ValueError(f"invalid immutable repository ID in project {project_id!r}: {repository_id!r}")
                if value in repo_ids:
                    raise ValueError(f"duplicate immutable repository ID {value!r} in project {project_id!r}")
                repo_ids.append(value)
        normalized.append({
            "project_id": project_id, "repositories": repo_names,
            "repository_ids": repo_ids, "owner": dict(owner),
        })
    return normalized


def sanitize_object(kind: str, item: dict[str, Any]) -> tuple[str, str, str | None, dict[str, Any]]:
    """Return object type, provider object ID, source time, and minimized payload."""
    if kind == "repository":
        object_id = str(item.get("id", ""))
        payload = {
            key: item.get(key)
            for key in (
                "name", "full_name", "visibility", "default_branch", "created_at",
                "updated_at", "pushed_at", "archived", "fork", "stargazers_count",
                "forks_count", "open_issues_count", "language",
            )
            if key in item
        }
        return "repository", object_id, item.get("updated_at") or item.get("pushed_at"), payload
    if kind == "issue":
        object_id = str(item.get("id", ""))
        labels = item.get("labels")
        payload = {
            "number": item.get("number"),
            "state": item.get("state"),
            "created_at": item.get("created_at"),
            "updated_at": item.get("updated_at"),
            "closed_at": item.get("closed_at"),
            "labels": sorted(
                label.get("name", "") for label in labels if isinstance(label, dict)
            ) if isinstance(labels, list) else [],
        }
        return "issue", object_id, item.get("updated_at") or item.get("created_at"), payload
    if kind == "pull_request":
        object_id = str(item.get("id", ""))
        head = item.get("head") if isinstance(item.get("head"), dict) else {}
        base = item.get("base") if isinstance(item.get("base"), dict) else {}
        head_repo = head.get("repo") if isinstance(head.get("repo"), dict) else {}
        base_repo = base.get("repo") if isinstance(base.get("repo"), dict) else {}
        payload = {
            "number": item.get("number"),
            "state": item.get("state"),
            "draft": item.get("draft"),
            "merged": bool(item.get("merged_at")) if "merged" not in item else item.get("merged"),
            "created_at": item.get("created_at"),
            "updated_at": item.get("updated_at"),
            "closed_at": item.get("closed_at"),
            "merged_at": item.get("merged_at"),
            "base_ref": base.get("ref"),
            "base_repository_id": base_repo.get("id"),
            "head_sha": head.get("sha"),
            "head_repository_id": head_repo.get("id"),
        }
        return "pull_request", object_id, item.get("merged_at") or item.get("updated_at") or item.get("created_at"), payload
    if kind == "release":
        object_id = str(item.get("id", ""))
        payload = {
            "tag_name": item.get("tag_name"),
            "draft": item.get("draft"),
            "prerelease": item.get("prerelease"),
            "created_at": item.get("created_at"),
            "published_at": item.get("published_at"),
        }
        return "release", object_id, item.get("published_at") or item.get("created_at"), payload
    if kind == "commit":
        object_id = str(item.get("sha", ""))
        commit = item.get("commit") if isinstance(item.get("commit"), dict) else {}
        author = commit.get("author") if isinstance(commit.get("author"), dict) else {}
        payload = {"sha": object_id, "author_date": author.get("date")}
        return "commit", object_id, author.get("date"), payload
    if kind == "workflow_run":
        object_id = str(item.get("id", ""))
        payload = {
            "id": item.get("id"),
            "name": item.get("name"),
            "event": item.get("event"),
            "status": item.get("status"),
            "conclusion": item.get("conclusion"),
            "created_at": item.get("created_at"),
            "updated_at": item.get("updated_at"),
            "run_started_at": item.get("run_started_at"),
            "head_sha": item.get("head_sha"),
        }
        return "workflow_run", object_id, item.get("run_started_at") or item.get("created_at"), payload
    if kind == "check_run":
        object_id = str(item.get("id", ""))
        check_suite = item.get("check_suite") if isinstance(item.get("check_suite"), dict) else {}
        app = item.get("app") if isinstance(item.get("app"), dict) else {}
        payload = {
            "id": item.get("id"),
            "name": item.get("name"),
            "status": item.get("status"),
            "conclusion": item.get("conclusion"),
            "started_at": item.get("started_at"),
            "completed_at": item.get("completed_at"),
            "head_sha": item.get("head_sha"),
            "check_suite_id": check_suite.get("id"),
            "app_slug": app.get("slug"),
        }
        return "check_run", object_id, item.get("completed_at") or item.get("started_at") or item.get("created_at"), payload
    if kind == "commit_status":
        object_id = str(item.get("id", ""))
        payload = {
            "id": item.get("id"),
            "context": item.get("context"),
            "state": item.get("state"),
            "created_at": item.get("created_at"),
            "updated_at": item.get("updated_at"),
            "sha": item.get("sha"),
        }
        return "commit_status", object_id, item.get("updated_at") or item.get("created_at"), payload
    raise ValueError(f"unsupported GitHub evidence kind: {kind}")


def make_evidence(
    repository_id: str,
    kind: str,
    item: dict[str, Any],
    *,
    project_id: str,
    observed_at: str,
    recorded_at: str,
    capture_method: str,
    coverage_status: str,
    coverage_reason: str | None,
) -> dict[str, Any] | None:
    object_type, object_id, occurred_at, payload = sanitize_object(kind, item)
    if not object_id:
        return None
    payload_digest = sha256_text(canonical_json(payload))
    evidence_id = "github:sha256:" + sha256_text(
        f"{repository_id}|{object_type}|{object_id}|{payload_digest}|{NORMALIZER_VERSION}"
    )
    return {
        "evidence_id": evidence_id,
        "source": {
            "provider": "github",
            "connection_id": None,
            "resource_type": "repository",
            "resource_id": repository_id,
            "object_type": object_type,
            "object_id": object_id,
        },
        "evidence_class": "source_observed",
        "observation_type": f"github.{object_type}.snapshot",
        "occurred_at": occurred_at,
        "observed_at": observed_at,
        "recorded_at": recorded_at,
        "provenance": {
            "capture_method": capture_method,
            "delivery_id": None,
            "signature_status": "not_applicable",
            "payload_digest": "sha256:" + payload_digest,
            "collector_version": "0.1.0",
            "normalizer_version": NORMALIZER_VERSION,
        },
        "coverage": {
            "scope": kind,
            "status": coverage_status,
            "reason": coverage_reason,
        },
        "payload": payload,
        "supersedes": None,
    }


def deduplicate_evidence(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Remove exact repeated snapshots while rejecting conflicting identity reuse."""
    unique: dict[str, dict[str, Any]] = {}
    for record in records:
        evidence_id = record.get("evidence_id")
        if not isinstance(evidence_id, str) or not evidence_id:
            raise ValueError("evidence record is missing a non-empty evidence_id")
        existing = unique.get(evidence_id)
        if existing is None:
            unique[evidence_id] = record
        elif canonical_json(existing) != canonical_json(record):
            raise ValueError(f"conflicting duplicate evidence_id: {evidence_id}")
    return list(unique.values())


def _parse_utc(value: str | None) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)
    except ValueError:
        return None


def _eligible_pr_head(
    item: dict[str, Any], *, repository_id: str, default_branch: str,
    observed_at: str, max_age_days: int,
) -> bool:
    head = item.get("head") if isinstance(item.get("head"), dict) else {}
    base = item.get("base") if isinstance(item.get("base"), dict) else {}
    head_repo = head.get("repo") if isinstance(head.get("repo"), dict) else {}
    base_repo = base.get("repo") if isinstance(base.get("repo"), dict) else {}
    head_sha = head.get("sha")
    if str(head_repo.get("id", "")) != repository_id:
        return False
    if str(base_repo.get("id", "")) != repository_id or base.get("ref") != default_branch:
        return False
    if not isinstance(head_sha, str) or not re.fullmatch(r"[a-f0-9]{40}", head_sha):
        return False
    updated_at = _parse_utc(item.get("updated_at") or item.get("created_at"))
    observed = _parse_utc(observed_at)
    if updated_at is None or observed is None:
        return False
    return updated_at >= observed - timedelta(days=max_age_days)


def collect_project(
    client: GitHubClient,
    project: dict[str, Any],
    *,
    max_pages: int = DEFAULT_MAX_PAGES,
    capture_method: str = "cli",
    expected_repository_id: str | None = None,
    require_public: bool = False,
    max_pr_checks: int = 5,
) -> dict[str, Any]:
    if not 1 <= max_pr_checks <= 25:
        raise ValueError("max_pr_checks must be between 1 and 25")
    observed_at = utc_now()
    evidence: list[dict[str, Any]] = []
    coverage: list[dict[str, Any]] = []
    endpoints = [
        ("issues", "issue", None),
        ("pulls", "pull_request", None),
        ("releases", "release", None),
        ("commits", "commit", None),
        ("actions/runs", "workflow_run", "workflow_runs"),
    ]

    targets = [
        {"locator": name, "repository_id": None}
        for name in project.get("repositories", [])
    ] + [
        {"locator": f"repository_id:{repository_id}", "repository_id": repository_id}
        for repository_id in project.get("repository_ids", [])
    ]
    for target in targets:
        repository = target["locator"]
        mapped_repository_id = target["repository_id"]
        metadata_url = (
            f"{API_ROOT}/repositories/{mapped_repository_id}"
            if mapped_repository_id else f"{API_ROOT}/repos/{repository}"
        )
        try:
            repo, _ = client.get_json(metadata_url)
            if not isinstance(repo, dict) or not repo.get("id"):
                raise RuntimeError("repository metadata response omitted immutable repository ID")
            if mapped_repository_id is not None and str(repo["id"]) != mapped_repository_id:
                raise ValueError("immutable repository ID lookup returned a different repository")
            if expected_repository_id is not None and str(repo["id"]) != str(expected_repository_id):
                raise ValueError("repository identity changed after installation discovery")
            expected_owner = project.get("owner")
            actual_owner = repo.get("owner") if isinstance(repo.get("owner"), dict) else {}
            if expected_owner and actual_owner.get("id") != expected_owner["github_user_id"]:
                raise ValueError("repository owner does not match the explicitly configured project owner")
            if require_public and (repo.get("private") is not False or repo.get("visibility") != "public"):
                raise ValueError("repository is no longer public; collection is denied")
            repository = repo.get("full_name")
            if not isinstance(repository, str) or not REPOSITORY_RE.fullmatch(repository):
                raise RuntimeError("repository metadata response omitted canonical owner/name locator")
            base = f"{API_ROOT}/repos/{repository}"
        except (GitHubAPIError, RuntimeError) as exc:
            reason = str(exc)
            for scope in ("repository", "issues", "pull_requests", "releases", "commits", "workflow_runs"):
                coverage.append({
                    "source_ref": source_ref(repository, mapped_repository_id),
                    "scope": scope,
                    "status": "unavailable",
                    "reason": reason,
                    "observed_from": observed_at,
                    "observed_to": observed_at,
                    "cursor": None,
                    **({
                        **query_provenance(
                            str(mapped_repository_id or repository), "repository", metadata_url,
                            max_pages=1, status="unavailable", reason=reason, cursor=None,
                        )
                    } if scope == "repository" else {}),
                })
            continue

        repository_id = str(repo["id"])
        coverage.append({
            "source_ref": source_ref(repository, repository_id),
            "scope": "repository",
            "status": "complete_for_declared_scope",
            "reason": None,
            "observed_from": observed_at,
            "observed_to": observed_at,
            "cursor": None,
            **query_provenance(
                repository_id, "repository", metadata_url,
                max_pages=1, status="complete_for_declared_scope", reason=None, cursor=None,
            ),
        })
        repository_evidence = make_evidence(
            repository_id, "repository", repo, project_id=project["project_id"],
            observed_at=observed_at, recorded_at=observed_at, capture_method=capture_method,
            coverage_status="complete_for_declared_scope", coverage_reason=None,
        )
        if repository_evidence:
            evidence.append(repository_evidence)

        eligible_pull_requests: list[dict[str, Any]] = []
        pull_request_list_state: tuple[str, str | None, str | None, str] | None = None
        for endpoint, kind, items_key in endpoints:
            scope = "workflow_runs" if endpoint == "actions/runs" else (
                "pull_requests" if endpoint == "pulls" else endpoint
            )
            url = f"{base}/{endpoint}?per_page=100"
            if endpoint in ("issues", "pulls"):
                url += "&state=all"
            try:
                items, status, reason, cursor = client.get_paginated(
                    url, items_key=items_key, max_pages=max_pages
                )
            except (GitHubAPIError, RuntimeError) as exc:
                coverage.append({
                    "source_ref": source_ref(repository, repository_id),
                    "scope": scope,
                    "status": "unavailable",
                    "reason": str(exc),
                    "observed_from": observed_at,
                    "observed_to": observed_at,
                    "cursor": None,
                    **query_provenance(
                        repository_id, scope, url, max_pages=max_pages,
                        status="unavailable", reason=str(exc), cursor=None,
                    ),
                })
                if endpoint == "pulls":
                    pull_request_list_state = ("unavailable", str(exc), None, url)
                continue
            coverage.append({
                "source_ref": source_ref(repository, repository_id),
                "scope": scope,
                "status": status,
                "reason": reason,
                "observed_from": observed_at,
                "observed_to": observed_at,
                "cursor": cursor,
                **query_provenance(
                    repository_id, scope, url, max_pages=max_pages,
                    status=status, reason=reason, cursor=cursor,
                ),
            })
            if endpoint == "pulls":
                pull_request_list_state = (status, reason, cursor, url)
                eligible_pull_requests = [
                    item for item in items
                    if _eligible_pr_head(
                        item, repository_id=repository_id,
                        default_branch=str(repo.get("default_branch") or ""),
                        observed_at=observed_at, max_age_days=30,
                    )
                ]
            for item in items:
                if endpoint == "issues" and "pull_request" in item:
                    continue
                record = make_evidence(
                    repository_id, kind, item, project_id=project["project_id"],
                    observed_at=observed_at, recorded_at=observed_at, capture_method=capture_method,
                    coverage_status=status, coverage_reason=reason,
                )
                if record:
                    evidence.append(record)

        selected_pull_requests = sorted(
            eligible_pull_requests,
            key=lambda item: item.get("updated_at") or item.get("created_at") or "",
            reverse=True,
        )[:max_pr_checks]
        pull_state, pull_reason, pull_cursor, pull_url = pull_request_list_state or (
            "unavailable", "pull request endpoint was not observed", None, f"{base}/pulls?per_page=100&state=all"
        )
        check_coverage_status = (
            "unavailable" if pull_state == "unavailable"
            else "partial" if pull_state != "complete_for_declared_scope" or len(eligible_pull_requests) > max_pr_checks
            else "complete_for_declared_scope"
        )
        check_coverage_reason = pull_reason
        if not eligible_pull_requests and check_coverage_status == "complete_for_declared_scope":
            check_coverage_reason = "no recent same-repository pull requests target the default branch"
        if len(eligible_pull_requests) > max_pr_checks:
            cap_reason = f"max-pr-checks limit ({max_pr_checks}) reached"
            check_coverage_reason = f"{check_coverage_reason}; {cap_reason}" if check_coverage_reason else cap_reason
        coverage_scope = f"pull_request_check_coverage:max_pr_checks={max_pr_checks}"
        coverage.append({
            "source_ref": source_ref(repository, repository_id),
            "scope": coverage_scope,
            "status": check_coverage_status,
            "reason": check_coverage_reason,
            "observed_from": observed_at,
            "observed_to": observed_at,
            "cursor": pull_cursor,
            **query_provenance(
                repository_id, coverage_scope, pull_url, max_pages=max_pages,
                status=check_coverage_status, reason=check_coverage_reason, cursor=pull_cursor,
            ),
        })

        for pull_request in selected_pull_requests:
            number = pull_request.get("number")
            head = pull_request.get("head") if isinstance(pull_request.get("head"), dict) else {}
            head_sha = head.get("sha")
            for endpoint, kind, items_key, scope_name in (
                ("check-runs", "check_run", "check_runs", "check_runs"),
                ("statuses", "commit_status", None, "commit_statuses"),
            ):
                request_url = f"{base}/commits/{head_sha}/{endpoint}?per_page=100"
                scope = f"{scope_name}:pull/{number}:head/{head_sha}"
                try:
                    items, status, reason, cursor = client.get_paginated(
                        request_url, items_key=items_key, max_pages=1
                    )
                except (GitHubAPIError, RuntimeError) as exc:
                    status, reason, cursor, items = "unavailable", str(exc), None, []
                matching_items = []
                mismatched_head = False
                for item in items:
                    item_sha = item.get("head_sha") if kind == "check_run" else item.get("sha")
                    if item_sha and item_sha != head_sha:
                        mismatched_head = True
                        continue
                    matching_items.append(item)
                if mismatched_head:
                    status = "partial"
                    mismatch_reason = "one or more returned records did not match the requested pull-request head SHA"
                    reason = f"{reason}; {mismatch_reason}" if reason else mismatch_reason
                coverage.append({
                    "source_ref": source_ref(repository, repository_id),
                    "scope": scope,
                    "status": status,
                    "reason": reason,
                    "observed_from": observed_at,
                    "observed_to": observed_at,
                    "cursor": cursor,
                    **query_provenance(
                        repository_id, scope, request_url, max_pages=1,
                        status=status, reason=reason, cursor=cursor,
                    ),
                })
                for item in matching_items:
                    record = make_evidence(
                        repository_id, kind, item, project_id=project["project_id"],
                        observed_at=observed_at, recorded_at=observed_at, capture_method=capture_method,
                        coverage_status=status, coverage_reason=reason,
                    )
                    if record:
                        evidence.append(record)

    evidence = deduplicate_evidence(evidence)
    recorded_at = utc_now()
    for record in evidence:
        record["recorded_at"] = recorded_at
    bundle = {
        "schema_version": "1.0",
        "project_id": project["project_id"],
        "created_at": recorded_at,
        "collector": {
            "name": "openstrategist-github-collector",
            "version": "0.1.0",
            "capture_method": capture_method,
        },
        "coverage": coverage,
        "evidence": evidence,
    }
    # The bundle ID commits to the complete immutable bundle body. A fingerprint
    # over only evidence IDs and coverage allowed metadata/content variants to reuse
    # one ID, which then correctly failed the ledger's bundle-digest immutability gate.
    bundle_id = "github-bundle:sha256:" + sha256_text(canonical_json(bundle))
    return {"bundle_id": bundle_id, **bundle}


def safe_filename(project_id: str, bundle_id: str | None = None) -> str:
    slug = re.sub(r"[^A-Za-z0-9._-]+", "-", project_id).strip(".-") or "project"
    if len(slug) > 60:
        slug = slug[:60].rstrip(".-")
    suffix = sha256_text(project_id)[:8]
    bundle_suffix = re.sub(r"[^A-Za-z0-9-]+", "", bundle_id or "")[:36]
    identity = f"-{bundle_suffix}" if bundle_suffix else ""
    return f"bundle-{slug}-{suffix}{identity}.json"


def write_bundles(
    bundles: list[dict[str, Any]], output_dir: Path
) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for bundle in bundles:
        path = output_dir / safe_filename(bundle["project_id"], bundle.get("bundle_id"))
        serialized = json.dumps(bundle, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        temporary = path.with_suffix(path.suffix + ".tmp")
        temporary.write_text(serialized, encoding="utf-8")
        temporary.replace(path)
        written.append(path)
    return written


def _main(usage: ApiUsageCollector | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--mapping", type=Path, help="JSON project-to-repository mapping")
    source.add_argument("--repository", help="Single installed repository in owner/name form")
    parser.add_argument("--repository-id", help="Immutable GitHub repository ID required with --repository")
    parser.add_argument("--installation-id", help="GitHub App installation ID for source connection provenance")
    parser.add_argument("--project-id", help="Stable provisional candidate ID required with --repository")
    parser.add_argument("--candidate-output", type=Path, help="Write the provisional source-candidate manifest")
    parser.add_argument("--output-dir", required=True, type=Path, help="Local output directory")
    parser.add_argument("--max-pages-per-endpoint", type=int, default=DEFAULT_MAX_PAGES)
    parser.add_argument("--max-pr-checks", type=int, default=5)
    args = parser.parse_args()
    if not 1 <= args.max_pages_per_endpoint <= 100:
        parser.error("--max-pages-per-endpoint must be between 1 and 100")
    if not 1 <= args.max_pr_checks <= 25:
        parser.error("--max-pr-checks must be between 1 and 25")
    try:
        if args.repository:
            if not args.repository_id or not args.repository_id.isdigit() or not args.project_id:
                parser.error("--repository requires numeric --repository-id and --project-id")
            if not REPOSITORY_RE.fullmatch(args.repository):
                parser.error("--repository must use owner/name form")
        elif args.repository_id or args.project_id or args.candidate_output:
            parser.error("--repository-id, --project-id, and --candidate-output require --repository")
        mapping_projects = None
        if args.mapping is not None:
            mapping = json.loads(args.mapping.read_text(encoding="utf-8"))
            mapping_projects = validate_mapping(mapping)
        token = load_token()
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    capture_method = "github_actions" if os.environ.get("GITHUB_ACTIONS") == "true" else "cli"
    credential_kind = os.environ.get("GATEWAY_API_USAGE_CREDENTIAL_KIND", "unknown")
    client = GitHubClient(token, credential_kind=credential_kind, usage_collector=usage)
    if args.repository:
        project = {"project_id": args.project_id, "repositories": [args.repository]}
        try:
            metadata, _ = client.get_json(f"{API_ROOT}/repos/{args.repository}")
            if not isinstance(metadata, dict) or str(metadata.get("id")) != args.repository_id:
                raise ValueError("repository identity changed after installation discovery")
            if metadata.get("private") is not False or metadata.get("visibility") != "public":
                raise ValueError("repository is no longer public; collection is denied")
            if args.candidate_output:
                try:
                    from scripts.source_candidates import build_github_repository_candidate
                except ModuleNotFoundError:
                    from source_candidates import build_github_repository_candidate
                candidate = build_github_repository_candidate(
                    metadata,
                    installation_id=int(args.installation_id) if args.installation_id else None,
                )
                args.candidate_output.parent.mkdir(parents=True, exist_ok=True)
                args.candidate_output.write_text(
                    json.dumps(candidate, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8",
                )
            bundles = [collect_project(
                client, project, max_pages=args.max_pages_per_endpoint, capture_method=capture_method,
                expected_repository_id=args.repository_id, require_public=True,
                max_pr_checks=args.max_pr_checks,
            )]
        except (OSError, ValueError, RuntimeError) as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2
    else:
        bundles = [
            collect_project(
                client, project, max_pages=args.max_pages_per_endpoint, capture_method=capture_method,
                require_public=True, max_pr_checks=args.max_pr_checks,
            )
            for project in mapping_projects or []
        ]
    paths = write_bundles(bundles, args.output_dir)
    for path, bundle in zip(paths, bundles):
        unavailable = sum(item["status"] == "unavailable" for item in bundle["coverage"])
        partial = sum(item["status"] == "partial" for item in bundle["coverage"])
        print(
            f"Exported project={bundle['project_id']} evidence={len(bundle['evidence'])} "
            f"coverage_unavailable={unavailable} coverage_partial={partial} path={path}"
        )
    return 0


def main() -> int:
    usage = ApiUsageCollector("openstrategist.github_collector", "OPENSTRATEGIST-SOURCE")
    try:
        return _main(usage if os.environ.get("GATEWAY_API_USAGE_FILE") else None)
    finally:
        if os.environ.get("GATEWAY_API_USAGE_FILE"):
            write_usage_artifact(usage)


if __name__ == "__main__":
    raise SystemExit(main())
