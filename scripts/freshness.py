"""Versioned, deterministic evidence freshness assessment.

Freshness is derived at assessment time and never mutates immutable source records.
Unknown source classes remain not_assessed rather than inheriting an arbitrary TTL.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

FRESHNESS_POLICY_VERSION = "2"
FRESHNESS_THRESHOLDS_DAYS = {
    "human_reported": 30,
    "bottleneck.signal": 14,
    "github.issue.snapshot": 30,
    "github.pull_request.snapshot": 30,
    "pull_request.merged": 30,
    "pull_request.opened": 30,
    "pull_request.closed": 30,
    "issue.opened": 30,
    "issue.closed": 30,
    "github.workflow_run.snapshot": 14,
    "github.commit.snapshot": 30,
    "github.release.snapshot": 90,
}


def _timestamp(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("timestamp must include a timezone")
    return parsed.astimezone(timezone.utc)


def threshold_days(record: dict[str, Any]) -> int | None:
    if record.get("evidence_class") == "human_reported":
        return FRESHNESS_THRESHOLDS_DAYS["human_reported"]
    return FRESHNESS_THRESHOLDS_DAYS.get(record.get("observation_type"))


def assess_record_freshness(record: dict[str, Any], assessment_at: str) -> dict[str, Any]:
    """Return a derived state without changing the source record or its digest."""
    days = threshold_days(record)
    if days is None:
        return {"state": "not_assessed", "reason": "no_policy_for_observation_type", "threshold_days": None}
    occurred_at = record.get("occurred_at")
    timestamp_basis = "occurred_at"
    if record.get("evidence_class") == "human_reported" and not occurred_at:
        # For a human report, observed_at is the explicit intake/capture instant.
        # It is a valid timestamp for freshness of the report itself, not proof
        # that the underlying symptom began at that instant.
        occurred_at = record.get("observed_at")
        timestamp_basis = "observed_at"
    if not isinstance(occurred_at, str) or not occurred_at:
        return {"state": "not_assessed", "reason": "source_timestamp_missing", "threshold_days": days}
    try:
        observed = _timestamp(occurred_at)
        assessed = _timestamp(assessment_at)
    except (TypeError, ValueError):
        return {"state": "not_assessed", "reason": "invalid_or_timezone_naive_timestamp", "threshold_days": days}
    age_seconds = (assessed - observed).total_seconds()
    if age_seconds < 0:
        return {"state": "not_assessed", "reason": "source_timestamp_in_future", "threshold_days": days}
    age_days = age_seconds / 86400
    return {
        "state": "current" if age_days <= days else "stale",
        "reason": "within_threshold" if age_days <= days else "threshold_exceeded",
        "threshold_days": days,
        "timestamp_basis": timestamp_basis,
        "age_days": round(age_days, 6),
    }


def aggregate_freshness(states: list[str]) -> str:
    """Summarize a dimension without hiding mixed or unassessed evidence."""
    if not states:
        return "not_assessed"
    unique = set(states)
    if len(unique) == 1:
        return next(iter(unique))
    return "mixed"
