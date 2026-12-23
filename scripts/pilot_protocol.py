from __future__ import annotations

from datetime import datetime
from pathlib import Path
import json

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "schemas" / "strategic-pilot-case-v1.schema.json"
QUALITY_DIMENSIONS = {"evidence_grounding", "alternatives", "uncertainty_calibration", "objective_alignment", "reversibility_and_risk"}
OUTCOME_DIMENSIONS = {"target_attainment", "measurement_quality", "implementation_fidelity", "unintended_effects", "durability"}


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
    if record["project"]["classification"]["basis"] != "owner_declared_with_evidence":
        errors.append("an enrolled case requires a resolved, evidence-backed lifecycle classification")
    project = record["project"]
    if project["lifecycle_stratum"] == "classification_unresolved":
        errors.append("an unclassified project cannot enter the enrolled cohort")
    if project["lifecycle_stratum"] == "classification_unresolved" and project["classification"]["basis"] != "unclassified_pending_evidence":
        errors.append("an unclassified project requires an explicit pending-evidence basis")
    if project["lifecycle_stratum"] != "classification_unresolved" and project["classification"]["basis"] != "owner_declared_with_evidence":
        errors.append("a classified project requires owner-declared stage supported by evidence")
    if record["consent"]["required"] and record["consent"]["status"] != "granted":
        errors.append("an enrolled case requires recorded consent")
    baseline = record["baseline"]
    if baseline["status"] == "complete":
        if not baseline["captured_at"] or not baseline["measurement_method_id"] or not baseline["indicators"]:
            errors.append("a complete baseline requires timestamp, method, and indicators")
    elif baseline["status"] in {"partial", "missing"} and not baseline["missingness_reason"]:
        errors.append("a partial or missing baseline requires an explicit reason")
    counterfactual = record["counterfactual"]
    if counterfactual["status"] == "recorded" and not all(
        counterfactual[key] for key in ("recorded_at", "maintainer_ref", "expected_action", "rationale")
    ):
        errors.append("a recorded counterfactual requires timestamp, maintainer, action, and rationale")
    decision = record["decision"]
    if decision["material_change"] and not decision["maintainer_confirmed"]:
        errors.append("a material decision change requires maintainer confirmation")
    dimensions = {item["dimension"] for item in decision["quality"]["dimensions"]}
    if dimensions != QUALITY_DIMENSIONS:
        errors.append("decision quality must score each of the five rubric dimensions exactly once")
    outcome = record["outcome"]
    if outcome["classification"] in {"supported_contribution", "contradicted"}:
        if baseline["status"] != "complete" or counterfactual["status"] != "recorded":
            errors.append("supported or contradicted attribution requires a valid baseline and counterfactual")
        if outcome["attribution"] == "not_attributable":
            errors.append("supported or contradicted classification requires an attribution level")
    if outcome["status"] == "observed":
        if not outcome["evidence_refs"] or not outcome["window_start"] or not outcome["window_end"]:
            errors.append("an observed outcome requires a window and evidence references")
        if {item["dimension"] for item in outcome["quality_dimensions"]} != OUTCOME_DIMENSIONS:
            errors.append("observed outcome quality must score each of the five dimensions exactly once")
    elif outcome["quality_dimensions"]:
        errors.append("outcome quality must remain unscored until the declared horizon")
    cycle = record["protocol_cycle"]
    if cycle["status"] == "completed":
        if not all(cycle[key] for key in ("started_at", "completed_at", "pra_ref", "sbd_ref", "nba_ref")):
            errors.append("a completed protocol cycle requires timestamps and PRA/SBD/NBA output references")
            return sorted(errors)
        started, completed = _time(cycle["started_at"]), _time(cycle["completed_at"])
        reviewed = _time(decision["reviewed_at"])
        if not registered < started <= completed <= reviewed:
            errors.append("registration, protocol cycle, and decision review must be chronological")
        if baseline["status"] == "complete" and (
            not baseline["captured_before_review"] or _time(baseline["captured_at"]) >= started
        ):
            errors.append("a complete baseline must be captured before protocol review")
        if counterfactual["status"] == "recorded" and (
            not counterfactual["before_review"] or _time(counterfactual["recorded_at"]) >= started
        ):
            errors.append("the counterfactual must be recorded before protocol review")
        if _time(decision["quality"]["scored_at"]) > reviewed:
            errors.append("decision quality must be scored no later than the decision")
        if outcome["status"] == "observed":
            start, end = _time(outcome["window_start"]), _time(outcome["window_end"])
            if not reviewed <= start < end:
                errors.append("the outcome window must follow the decision review")
    return sorted(errors)
