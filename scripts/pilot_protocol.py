from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
CASE_SCHEMA_PATH = ROOT / "schemas" / "strategic-pilot-case-v1.schema.json"
PROTOCOL_SCHEMA_PATH = ROOT / "schemas" / "strategic-pilot-protocol-v1.schema.json"
DECISION_DIMENSIONS = {"evidence_grounding", "alternatives", "uncertainty_calibration", "objective_alignment", "reversibility_and_risk"}
OUTCOME_DIMENSIONS = {"target_attainment", "measurement_quality", "implementation_fidelity", "unintended_effects", "durability"}


def _time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _validate_schema(path: Path, record: dict) -> list[str]:
    schema = json.loads(path.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    return [f"schema: {error.message}" for error in validator.iter_errors(record)]


def validate_pilot_protocol(record: dict) -> list[str]:
    errors = _validate_schema(PROTOCOL_SCHEMA_PATH, record)
    if errors:
        return sorted(errors)
    strata = [item["id"] for item in record["lifecycle_strata"]]
    expected = {"exploration_validation", "active_development_growth", "maintenance_transition"}
    if set(strata) != expected or len(strata) != 3:
        errors.append("the frozen protocol must define each lifecycle stratum exactly once")
    if record["sample_design"]["target_projects"] != 12 or record["sample_design"]["quota_per_stratum"] != 4:
        errors.append("the frozen feasibility cohort must remain 12 projects with four per stratum")
    return sorted(errors)


def validate_pilot_case(record: dict) -> list[str]:
    errors = _validate_schema(CASE_SCHEMA_PATH, record)
    if errors:
        return sorted(errors)
    sampling = record["sampling"]
    registered = _time(record["pre_registration"]["registered_at"])
    screened = _time(sampling["screened_at"])
    classified = _time(record["project"]["classification"]["classified_at"])
    selected = _time(sampling["selected_at"])
    locked = _time(sampling["selection_locked_at"])
    if not registered <= screened <= classified <= selected <= locked:
        errors.append("protocol registration, screening, classification, and selection must be chronological")
    if sampling["outcome_known_at_selection"]:
        errors.append("candidate selection must be locked before outcome inspection")
    if sampling["decision"] != "included":
        if record["protocol_cycle"]["status"] == "completed":
            errors.append("a declined or excluded candidate cannot have a completed protocol cycle")
        return sorted(errors)

    project = record["project"]
    if project["lifecycle_stratum"] == "classification_unresolved":
        errors.append("an unclassified project cannot enter the enrolled cohort")
    if project["lifecycle_stratum"] != "classification_unresolved" and project["classification"]["basis"] != "owner_declared_with_evidence":
        errors.append("a classified project requires owner-declared stage supported by evidence")

    consent = record["consent"]
    if consent["required"] and consent["status"] != "granted":
        errors.append("an enrolled case requires recorded consent")
    if consent["non_repository_evidence_used"] and consent["status"] != "granted":
        errors.append("non-repository evidence requires explicit consent before use")
    if consent["recorded_at"] and _time(consent["recorded_at"]) > selected:
        errors.append("consent must be recorded before enrollment")

    baseline = record["baseline"]
    counterfactual = record["counterfactual"]
    cycle = record["protocol_cycle"]
    if baseline["status"] == "complete":
        if not baseline["captured_at"] or not baseline["measurement_method_id"] or not baseline["indicators"]:
            errors.append("a complete baseline requires timestamp, method, and indicators")
        if baseline["missingness_reason"] is not None:
            errors.append("a complete baseline cannot carry a missingness reason")
        for indicator in baseline["indicators"]:
            if indicator["measurement_method_id"] != baseline["measurement_method_id"]:
                errors.append("baseline indicator method must match the declared baseline method")
    elif baseline["status"] in {"partial", "missing"} and not baseline["missingness_reason"]:
        errors.append("a partial or missing baseline requires an explicit reason")

    if counterfactual["status"] == "recorded":
        if not all(counterfactual[key] for key in ("recorded_at", "maintainer_ref", "expected_action", "rationale")):
            errors.append("a recorded counterfactual requires timestamp, maintainer, expected action, and rationale")
        if not counterfactual["before_review"]:
            errors.append("the counterfactual must be recorded before protocol review")
    elif counterfactual["status"] == "missing" and not counterfactual["missingness_reason"]:
        errors.append("a missing counterfactual requires an explicit reason")

    eligible = baseline["status"] == "complete" and counterfactual["status"] == "recorded"
    outcome = record["outcome"]
    if outcome["incremental_effect_eligible"] != eligible:
        errors.append("incremental-effect eligibility requires both a complete baseline and a pre-review counterfactual")
    if not eligible:
        if outcome["classification"] not in {"inconclusive", "not_attributable", "missing_evidence"}:
            errors.append("a case without baseline or counterfactual cannot claim an incremental effect")
        if outcome["attribution"] != "not_attributable":
            errors.append("a case without baseline or counterfactual must be not attributable")

    decision = record["decision"]
    before, after = decision["before"], decision["after"]
    changes = []
    if before["action"] != after["action"]: changes.append("action")
    if before["timing"] != after["timing"]: changes.append("timing")
    if before["scope"] != after["scope"]: changes.append("scope")
    if before["priority"] != after["priority"] or before["resource_allocation"] != after["resource_allocation"]:
        changes.append("priority_resource_allocation")
    if before["stop_continue"] != after["stop_continue"]: changes.append("stop_continue")
    if decision["change_categories"] != changes:
        errors.append("material-change categories must exactly match before/after decision fields; confidence change alone is not material")
    if decision["material_change"] != bool(changes):
        errors.append("material_change must reflect an action, timing, scope, priority/resource, or stop/continue change")
    if decision["material_change"] and not decision["maintainer_confirmed"]:
        errors.append("a material decision change requires maintainer confirmation")
    decision_dimensions = {item["dimension"] for item in decision["quality"]["dimensions"]}
    if decision_dimensions != DECISION_DIMENSIONS or len(decision["quality"]["dimensions"]) != len(DECISION_DIMENSIONS):
        errors.append("decision quality must score each of the five dimensions exactly once")

    if cycle["status"] == "completed":
        started, completed = _time(cycle["started_at"]), _time(cycle["completed_at"])
        reviewed = _time(decision["reviewed_at"])
        if not registered <= started <= completed <= reviewed:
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
            errors.append("decision quality must be scored no later than the decision disposition")
        if outcome["status"] == "observed":
            if not outcome["window_start"] or not outcome["window_end"] or not outcome["indicators"]:
                errors.append("an observed outcome requires a declared window and measured indicators")
            else:
                start, end = _time(outcome["window_start"]), _time(outcome["window_end"])
                if not reviewed <= start < end:
                    errors.append("the outcome window must follow the decision review")
                if not outcome["quality_scored_at"] or _time(outcome["quality_scored_at"]) < end:
                    errors.append("outcome quality must be scored after the declared outcome window")
                dimensions = {item["dimension"] for item in outcome["quality_dimensions"]}
                if dimensions != OUTCOME_DIMENSIONS or len(outcome["quality_dimensions"]) != len(OUTCOME_DIMENSIONS):
                    errors.append("outcome quality must score each of the five dimensions exactly once")
                if baseline["status"] == "complete":
                    if outcome["measurement_method_id"] != baseline["measurement_method_id"]:
                        errors.append("follow-up must use the exact baseline measurement method")
                    prior = {item["indicator_id"]: item for item in baseline["indicators"]}
                    later = {item["indicator_id"]: item for item in outcome["indicators"]}
                    if set(prior) != set(later):
                        errors.append("follow-up must measure the same pre-registered indicator set as baseline")
                    for key in set(prior) & set(later):
                        if prior[key]["unit"] != later[key]["unit"] or prior[key]["cohort"] != later[key]["cohort"]:
                            errors.append("follow-up unit and cohort must match baseline")
                        if later[key]["measurement_method_id"] != prior[key]["measurement_method_id"]:
                            errors.append("follow-up must use the exact baseline measurement method")

    checks = outcome["attribution_checks"]
    if outcome["attribution"] == "high" and not all(checks.values()):
        errors.append("high attribution requires every predeclared attribution check")
    if outcome["attribution"] == "medium" and sum(checks.values()) < 3:
        errors.append("medium attribution requires at least three predeclared attribution checks")
    if outcome["attribution"] == "low" and not any(checks.values()):
        errors.append("low attribution requires at least one explicit supporting attribution check")
    if outcome["status"] == "pending" and (
        outcome["quality_dimensions"] or outcome["indicators"] or outcome["window_start"] or outcome["window_end"]
    ):
        errors.append("a pending outcome cannot contain post-intervention measurements or outcome-quality scores")
    return sorted(errors)
