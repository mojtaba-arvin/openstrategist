"""Sanitized schema-v1 GitHub API usage telemetry for the OpenStrategist collector."""
from __future__ import annotations

import json
import os
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit


_SAFE_HEADERS = {
    "x-ratelimit-limit", "x-ratelimit-remaining", "x-ratelimit-used",
    "x-ratelimit-reset", "x-ratelimit-resource", "retry-after",
}
_ROUTE_SEGMENTS = {
    "actions", "branches", "check-runs", "check-suites", "commits", "compare",
    "contents", "deployments", "environments", "issues", "labels", "milestones",
    "pulls", "releases", "rulesets", "tags", "topics",
}
_GIT_SEGMENTS = {"blobs", "commits", "ref", "refs", "trees"}
_NUMERIC_HEADERS = {"x-ratelimit-limit", "x-ratelimit-remaining", "x-ratelimit-used", "x-ratelimit-reset"}


def safe_rate_limit_headers(headers: Any) -> dict[str, str]:
    normalized = {str(key).lower(): str(value).strip() for key, value in (headers or {}).items()}
    result: dict[str, str] = {}
    for key in _SAFE_HEADERS:
        value = normalized.get(key)
        if not value or len(value) > 80 or any(ord(char) < 32 for char in value):
            continue
        if key in _NUMERIC_HEADERS and not value.isdigit():
            continue
        if key == "x-ratelimit-resource" and not value.replace("_", "").isalnum():
            continue
        if key == "retry-after" and not (value.isdigit() or value.replace(".", "", 1).isdigit()):
            try:
                parsedate_to_datetime(value)
            except (TypeError, ValueError, OverflowError):
                continue
        result[key] = value
    return result


def normalize_route_family(endpoint: str, api_family: str = "rest") -> str:
    if api_family == "graphql":
        return "graphql"
    if api_family == "upload":
        return "upload"
    parts = urlsplit(str(endpoint)).path.strip("/").split("/")
    if len(parts) >= 3 and parts[0] == "repos":
        tail = parts[3:]
        if not tail:
            return "repository"
        first = tail[0]
        if first == "git":
            second = tail[1] if len(tail) > 1 and tail[1] in _GIT_SEGMENTS else "other"
            return "repository.git." + second
        return "repository." + first if first in _ROUTE_SEGMENTS else "repository.other"
    if parts[:2] == ["installation", "repositories"]:
        return "installation.repositories"
    if parts[:2] == ["app", "installations"]:
        return "app.installations"
    return "other"


def _status_class(status_code: int | None) -> str:
    return "transport_error" if status_code is None else f"{status_code // 100}xx"


class ApiUsageCollector:
    """Aggregate HTTP attempts without retaining request identifiers or payloads."""

    def __init__(self, operation: str, capability_id: str) -> None:
        self.operation = operation
        self.capability_id = capability_id
        self.request_count = 0
        self.elapsed_ms = 0
        self.groups: dict[tuple[str, str, str, str, str, str], dict[str, Any]] = {}
        self.rate_limits: dict[tuple[str, str], dict[str, str]] = {}

    def record(self, *, credential_kind: str, api_family: str, method: str, endpoint: str,
               status_code: int | None, elapsed_ms: int, headers: Any = None) -> None:
        if credential_kind not in {"installation", "app_jwt", "user", "job_token", "anonymous", "unknown"}:
            credential_kind = "unknown"
        if api_family not in {"rest", "graphql", "upload"}:
            api_family = "other"
        method = method.upper() if isinstance(method, str) and method.isalpha() and len(method) <= 12 else "OTHER"
        route = normalize_route_family(endpoint, api_family)
        status = _status_class(status_code)
        safe_headers = safe_rate_limit_headers(headers)
        resource = safe_headers.get("x-ratelimit-resource", "unknown")
        duration = max(0, int(elapsed_ms))
        key = (credential_kind, api_family, method, route, status, resource)
        self.request_count += 1
        self.elapsed_ms += duration
        group = self.groups.setdefault(key, {
            "credential_kind": credential_kind, "api_family": api_family, "method": method,
            "route_family": route, "status_class": status, "rate_limit_resource": resource,
            "count": 0, "elapsed_ms": 0,
        })
        group["count"] += 1
        group["elapsed_ms"] += duration
        if safe_headers:
            self.rate_limits[(credential_kind, resource)] = {
                key.removeprefix("x-ratelimit-"): value for key, value in safe_headers.items()
            }

    def snapshot(self) -> dict[str, Any]:
        return {
            "schema_version": 1,
            "operation": self.operation,
            "capability_id": self.capability_id,
            "request_count": self.request_count,
            "elapsed_ms": self.elapsed_ms,
            "groups": sorted(
                (dict(item) for item in self.groups.values()),
                key=lambda item: (item["credential_kind"], item["api_family"], item["route_family"],
                                  item["method"], item["status_class"], item["rate_limit_resource"]),
            ),
            "rate_limits": sorted(
                ({"credential_kind": key[0], "resource": key[1], **dict(value)}
                 for key, value in self.rate_limits.items()),
                key=lambda item: (item["credential_kind"], item["resource"]),
            ),
        }


def record_api_request(usage: ApiUsageCollector | None, **values: Any) -> None:
    """Record telemetry best-effort; accounting must never change collection behavior."""
    if usage is not None:
        try:
            usage.record(**values)
        except Exception:
            pass


def write_usage_artifact(usage: ApiUsageCollector, path: str | Path | None = None) -> bool:
    target_value = path or os.environ.get("GATEWAY_API_USAGE_FILE")
    if not target_value:
        return False
    try:
        Path(target_value).write_text(
            json.dumps(usage.snapshot(), ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
            encoding="utf-8",
        )
        return True
    except Exception:
        return False
