"""Validate minimized, structured human observations before evidence-ledger admission."""
from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "schemas" / "human-observation-v1.schema.json"


class HumanObservationError(ValueError):
    """Raised when a human observation is invalid or unsafe to admit."""


def load_schema() -> dict[str, Any]:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return schema


def _instant(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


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
    if errors or not isinstance(value, dict):
        return messages

    window = value["observation_window"]
    start, end = _instant(window["start"]), _instant(window["end"])
    captured = _instant(value["captured_at"])
    if start > end:
        messages.append("observation_window: start must not be later than end")
    if captured < end:
        messages.append("captured_at: report capture must not precede the observation window end")

    source_ids = set(value["source_resource_ids"])
    supporting = value["supporting_references"]
    contradicting = value["contradicting_references"]
    references = supporting + contradicting
    for index, reference in enumerate(references):
        if reference["resource_id"] not in source_ids:
            messages.append(
                f"source_references[{index}]: resource_id must be declared in source_resource_ids"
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
    if any(item["relationship"] == "contradicts" for item in supporting):
        messages.append("supporting_references: relationship must not be contradicts")
    if any(item["relationship"] == "supports" for item in contradicting):
        messages.append("contradicting_references: relationship must not be supports")
    return sorted(messages)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", type=Path)
    args = parser.parse_args()
    failed = False
    for path in args.paths:
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
            errors = validate_observation(value)
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
            errors = [str(exc)]
        if errors:
            failed = True
            print(json.dumps({"path": str(path), "status": "invalid", "errors": errors}, sort_keys=True))
        else:
            print(json.dumps({"path": str(path), "status": "valid"}, sort_keys=True))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
