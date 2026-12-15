""""Validate minimized, structured human observations before evidence-ledger admission."""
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
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("timestamp must include a timezone")
    return parsed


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
    if not isinstance(value, dict):
        return messages

    timestamp_values = []
    if isinstance(value.get("captured_at"), str):
        timestamp_values.append(("captured_at", value["captured_at"]))
    window = value.get("observation_window")
    if isinstance(window, dict):
        for field in ("start", "end"):
            if isinstance(window.get(field), str):
                timestamp_values.append((f"observation_window.{field}", window[field]))
    for collection in ("supporting_references", "contradicting_references"):
        references = value.get(collection)
        if isinstance(references, list):
            for index, reference in enumerate(references):
                if isinstance(reference, dict) and isinstance(reference.get("observed_at"), str):
                    timestamp_values.append((f"{collection}[{index}].observed_at", reference["observed_at"]))

    parsed_times = {}
    for path, timestamp in timestamp_values:
        try:
            parsed_times[path] = _instant(timestamp)
        except (TypeError, ValueError):
            messages.append(f"{path}: must be a valid timezone-aware date-time")

    if errors or any(path not in parsed_times for path, _ in timestamp_values):
        return sorted(messages)

    window = value["observation_window"]
    start = parsed_times["observation_window.start"]
    end = parsed_times["observation_window.end"]
    captured = parsed_times["captured_at"]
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
    for index, reference in enumerate(supporting):
        if reference["relationship"] != "supports":
            messages.append(f"supporting_references[{index}]: relationship must be supports")
    for index, reference in enumerate(contradicting):
        if reference["relationship"] != "contradicts":
            messages.append(f"contradicting_references[{index}]: relationship must be contradicts")
    for collection, items in (("supporting_references", supporting), ("contradicting_references", contradicting)):
        for index, reference in enumerate(items):
            observed_at = parsed_times[f"{collection}[{index}].observed_at"]
            if observed_at < start or observed_at > end:
                messages.append(f"{collection}[{index}].observed_at: timestamp must fall within observation_window")
    return sorted(messages)



def to_sbd_signal_payload(value: dict[str, Any]) -> dict[str, Any]:
    """Map a validated report to the existing SBD human-signal payload contract."""
    errors = validate_observation(value)
    if errors:
        raise HumanObservationError("; ".join(errors))
    return {
        "author": value["author"]["actor_id"],
        "capture_method": value["capture_method"],
        "objective_id": value["objective_id"],
        "dimension": value["dimension"],
        "symptom": value["symptom"]["statement"],
        "proposed_constraint": value["proposed_constraint"],
        "causal_mechanism": value["causal_mechanism"],
        "alternative_explanations": value["alternative_explanations"],
        "predicted_implication": value["predicted_implication"],
        "falsification_test": value["falsification_test"],
        "severity": value["severity"],
        "leverage": value["leverage"],
        "reversibility": value["reversibility"],
        "uncertainty": value["uncertainty"],
        "decision_implication": value["decision_implication"],
        "target_window": value["target_window"],
        "assumptions_unknowns": value["assumptions_unknowns"],
        "supporting_evidence_ids": value.get("supporting_evidence_ids", []),
        "contradicting_evidence_ids": value.get("contradicting_evidence_ids", []),
    }

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sbd-payload", action="store_true", help="emit the validated SBD signal payload without admitting it to the ledger")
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
        elif args.sbd_payload:
            print(json.dumps({"path": str(path), "status": "valid", "sbd_payload": to_sbd_signal_payload(value)}, sort_keys=True))
        else:
            print(json.dumps({"path": str(path), "status": "valid"}, sort_keys=True))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
