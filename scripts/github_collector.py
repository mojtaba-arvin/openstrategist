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
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


API_ROOT = "https://api.github.com"
API_VERSION = "2022-11-28"
NORMALIZER_VERSION = "1"
DEFAULT_MAX_PAGES = 10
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
    def __init__(self, token: str, timeout: int = 30):
        self._token = token
        self._timeout = timeout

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
        try:
            with urllib.request.urlopen(request, timeout=self._timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
                headers = {key.lower(): value for key, value in response.headers.items()}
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
            raise GitHubAPIError(exc.code, message) from None
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, UnicodeDecodeError) as exc:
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
    if not isinstance(mapping, dict) or not isinstance(mapping.get("projects"), list):
        raise ValueError("mapping must be a JSON object with a 'projects' array")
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
        if not isinstance(project_id, str) or not project_id.strip():
            raise ValueError("each project requires a non-empty project_id")
        if project_id in seen_projects:
            raise ValueError(f"duplicate project_id: {project_id}")
        seen_projects.add(project_id)
        if not isinstance(repositories, list) or not repositories:
            raise ValueError(f"project {project_id!r} requires a non-empty repositories array")
        repo_names: list[str] = []
        for repo in repositories:
            if not isinstance(repo, str) or not REPOSITORY_RE.fullmatch(repo):
                raise ValueError(f"invalid repository full name in project {project_id!r}: {repo!r}")
            if repo in repo_names:
                raise ValueError(f"duplicate repository {repo!r} in project {project_id!r}")
            repo_names.append(repo)
        normalized.append({"project_id": project_id, "repositories": repo_names})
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
        payload = {
            "number": item.get("number"),
            "state": item.get("state"),
            "draft": item.get("draft"),
            "merged": bool(item.get("merged_at")) if "merged" not in item else item.get("merged"),
            "created_at": item.get("created_at"),
            "updated_at": item.get("updated_at"),
            "closed_at": item.get("closed_at"),
            "merged_at": item.get("merged_at"),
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


def collect_project(
    client: GitHubClient,
    project: dict[str, Any],
    *,
    max_pages: int = DEFAULT_MAX_PAGES,
    capture_method: str = "cli",
) -> dict[str, Any]:
    observed_at = utc_now()
    evidence: list[dict[str, Any]] = []
    coverage: list[dict[str, Any]] = []
    endpoints = [
        ("issues", "issues", None),
        ("pulls", "pull_requests", None),
        ("releases", "releases", None),
        ("commits", "commits", None),
        ("actions/runs", "workflow_runs", "workflow_runs"),
    ]

    for repository in project["repositories"]:
        base = f"{API_ROOT}/repos/{repository}"
        try:
            repo, _ = client.get_json(base)
            if not isinstance(repo, dict) or not repo.get("id"):
                raise RuntimeError("repository metadata response omitted immutable repository ID")
        except (GitHubAPIError, RuntimeError) as exc:
            reason = str(exc)
            for scope in ("repository", "issues", "pull_requests", "releases", "commits", "workflow_runs"):
                coverage.append({
                    "source_ref": source_ref(repository),
                    "scope": scope,
                    "status": "unavailable",
                    "reason": reason,
                    "observed_from": observed_at,
                    "observed_to": observed_at,
                    "cursor": None,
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
        })
        repository_evidence = make_evidence(
            repository_id, "repository", repo, project_id=project["project_id"],
            observed_at=observed_at, recorded_at=observed_at, capture_method=capture_method,
            coverage_status="complete_for_declared_scope", coverage_reason=None,
        )
        if repository_evidence:
            evidence.append(repository_evidence)

        for endpoint, kind, items_key in endpoints:
            scope = "workflow_runs" if endpoint == "actions/runs" else (
                "pull_requests" if endpoint == "pulls" else endpoint
            )
            url = f"{base}/{endpoint}?per_page=100"
            if endpoint in ("issues", "pulls"):
                url += "&state=all"
            if endpoint == "actions/runs":
                url += "&per_page=100"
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
                })
                continue
            coverage.append({
                "source_ref": source_ref(repository, repository_id),
                "scope": scope,
                "status": status,
                "reason": reason,
                "observed_from": observed_at,
                "observed_to": observed_at,
                "cursor": cursor,
            })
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

    recorded_at = utc_now()
    for record in evidence:
        record["recorded_at"] = recorded_at
    return {
        "schema_version": "1.0",
        "bundle_id": str(uuid.uuid4()),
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


def safe_filename(project_id: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9._-]+", "-", project_id).strip(".-") or "project"
    if len(slug) > 60:
        slug = slug[:60].rstrip(".-")
    suffix = sha256_text(project_id)[:8]
    return f"bundle-{slug}-{suffix}.json"


def write_bundles(
    bundles: list[dict[str, Any]], output_dir: Path
) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for bundle in bundles:
        path = output_dir / safe_filename(bundle["project_id"])
        serialized = json.dumps(bundle, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        temporary = path.with_suffix(path.suffix + ".tmp")
        temporary.write_text(serialized, encoding="utf-8")
        temporary.replace(path)
        written.append(path)
    return written


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mapping", required=True, type=Path, help="JSON project-to-repository mapping")
    parser.add_argument("--output-dir", required=True, type=Path, help="Local output directory")
    parser.add_argument("--max-pages-per-endpoint", type=int, default=DEFAULT_MAX_PAGES)
    args = parser.parse_args()
    if not 1 <= args.max_pages_per_endpoint <= 100:
        parser.error("--max-pages-per-endpoint must be between 1 and 100")
    try:
        mapping = json.loads(args.mapping.read_text(encoding="utf-8"))
        projects = validate_mapping(mapping)
        token = load_token()
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    capture_method = "github_actions" if os.environ.get("GITHUB_ACTIONS") == "true" else "cli"
    client = GitHubClient(token)
    bundles = [
        collect_project(
            client, project, max_pages=args.max_pages_per_endpoint, capture_method=capture_method
        )
        for project in projects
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


if __name__ == "__main__":
    raise SystemExit(main())
