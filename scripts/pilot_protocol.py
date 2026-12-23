from __future__ import annotations

from datetime import datetime
from pathlib import Path
import json

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "schemas" / "strategic-pilot-case-v1.schema.json"


def _time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def validate_pilot_case(record: dict) -> list[str]:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = [f"schema: {error.message}" for error in validator.iter_errors(record)]
    if errors:
        return sorted(errors)
    classified = _time(record["project"]["classification"]["classified_at"])
    selected = _time(record["sampling"]["selected_at"])
    registered = _time(record["pre_registration"]["registered_at"])
    if not classified <= selected <= registered:
        errors.append("lifecycle classification, sampling, and registration must be chronological")
    if record["sampling"]["decision"] != "included":
        return errors
    if record["consent"]["required"] and record["consent"]["status"] != "granted":
        errors.append("an enrolled case requires recorded consent")
    cycle = record["protocol_cycle"]
    if cycle["status"] == "completed":
        started, completed = _time(cycle["started_at"]), _time(cycle["completed_at"])
        reviewed = _time(record["decision"]["reviewed_at"])
        if not registered < started <= completed <= reviewed:
            errors.append("registration, protocol cycle, and decision review must be chronological")
        baseline = record["baseline"]
        if baseline["status"] == "complete" and (
            not baseline["captured_before_review"] or _time(baseline["captured_at"]) >= started
        ):
            errors.append("a complete baseline must be captured before protocol review")
        counterfactual = record["counterfactual"]
        if counterfactual["status"] == "recorded" and (
            not counterfactual["before_review"] or _time(counterfactual["recorded_at"]) >= started
        ):
            errors.append("the counterfactual must be recorded before protocol review")
        decision = record["decision"]
        if _time(decision["quality"]["scored_at"]) > reviewed:
            errors.append("decision quality must be scored no later than the decision")
        outcome = record["outcome"]
        if outcome["status"] == "observed":
            start, end = _time(outcome["window_start"]), _time(outcome["window_end"])
            if not reviewed <= start < end:
                errors.append("the outcome window must follow the decision review")
    return sorted(errors)
