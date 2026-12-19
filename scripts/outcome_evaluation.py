"""Evaluate repository outcomes only against predeclared, attributable measurements."""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

try:
    from scripts.evidence_ledger import build_ledger, digest
    from scripts.project_registry import validate_registry
    from scripts.evidence_ledger_storage import load_evidence_ledger
except ModuleNotFoundError:
    from evidence_ledger import build_ledger, digest
    from project_registry import validate_registry
    from evidence_ledger_storage import load_evidence_ledger

ROOT = Path(__file__).resolve().parents[1]
OUTCOME_SCHEMA = ROOT / "schemas" / "outcome-evaluation-v1.schema.json"
EXECUTION_LEDGER_SCHEMA = ROOT / "schemas" / "execution-ledger-v1.schema.json"
EXECUTION_RECORD_SCHEMA = ROOT / "schemas" / "execution-record-v1.schema.json"
ALLOWED_CLASSES = {"source_observed", "external_observed", "human_reported"}


class OutcomeError(ValueError):
    """Raised when execution or outcome evidence is inconsistent."""


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise OutcomeError(f"{path}: invalid JSON ({type(exc).__name__})") from None
    if not isinstance(value, dict):
        raise OutcomeError(f"{path}: expected a JSON object")
    return value


def _validate(value: dict[str, Any], schema_path: Path, label: str) -> None:
    schema = _load(schema_path)
    Draft202012Validator.check_schema(schema)
    errors = list(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(value))
    if errors:
        raise OutcomeError(f"{label} schema validation failed: {errors[0].message}")


def _source_id(record: dict[str, Any]) -> str:
    source = record["source"]
    return f"{source['provider']}:{source['resource_type']}:{source['resource_id']}"


def _eligible(record: dict[str, Any], project_id: str, source_resource_id: str) -> bool:
    return (
        record["evidence_class"] in ALLOWED_CLASSES
        and record["attribution"]["state"] == "project_specific"
        and record["attribution"]["project_ids"] == [project_id]
        and _source_id(record) == source_resource_id
    )


def _time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _target_met(value: float, operator: str, target: float) -> bool:
    if operator == "gte":
        return value >= target
    if operator == "lte":
        return value <= target
    return value == target


def _indicator_result(contract: dict[str, Any], records: dict[str, dict[str, Any]], project_id: str, execution: dict[str, Any], concurrent_records: list[dict[str, Any]]) -> dict[str, Any]:
    baseline_ids = contract["baseline"]["evidence_ids"]
    baseline = [records.get(item) for item in baseline_ids]
    base = baseline[0] if len(baseline) == 1 else None
    post_candidates = [
        item for item in records.values()
        if item["observation_type"] == "outcome.measurement"
        and item["payload"].get("indicator_id") == contract["indicator_id"]
        and item["payload"].get("measurement_phase") == "post"
        and item["payload"].get("execution_id") == execution["execution_id"]
        and _time(item["recorded_at"]) > _time(execution["timestamp"])
    ]
    post = post_candidates[0] if len(post_candidates) == 1 else None
    confounders: list[str] = []
    baseline_value = base["payload"].get("value") if base else None
    post_value = post["payload"].get("value") if post else None
    sample_size = post["payload"].get("sample_size", 0) if post else 0
    classification = "inconclusive"
    reason = "Baseline or a unique post-action observation is missing."
    if base is None or not _eligible(base, project_id, contract["source_resource_id"]):
        classification, reason = "not_attributable", "Baseline evidence is missing or not project-specific."
    elif base["observation_type"] != "outcome.measurement" or base["payload"].get("measurement_phase") != "baseline":
        classification, reason = "not_attributable", "Baseline reference is not a baseline outcome.measurement record."
    elif base["recorded_at"] > execution["timestamp"]:
        classification, reason = "not_attributable", "Baseline evidence was recorded after the execution."
    elif base["payload"].get("indicator_id") != contract["indicator_id"] or base["payload"].get("value") != contract["baseline"]["value"]:
        classification, reason = "not_attributable", "Baseline evidence does not match the predeclared measurement contract."
    elif base["payload"].get("unit") != contract["unit"] or base["payload"].get("cohort") != contract["cohort"]:
        classification, reason = "not_attributable", "Baseline unit or cohort differs from the predeclared contract."
    elif not isinstance(base["payload"].get("sample_size"), int) or isinstance(base["payload"].get("sample_size"), bool):
        classification, reason = "inconclusive", "Baseline sample size is missing or invalid."
    elif base["payload"]["sample_size"] < contract["minimum_sample_size"]:
        classification, reason = "inconclusive", "Baseline sample is below the predeclared minimum."
    elif post is None:
        classification, reason = "inconclusive", "No unique post-action measurement was observed; CI success is not a project outcome."
    elif not _eligible(post, project_id, contract["source_resource_id"]):
        classification, reason = "not_attributable", "Post-action evidence is not project-specific source evidence."
    elif post["payload"].get("unit") != contract["unit"] or post["payload"].get("cohort") != contract["cohort"]:
        classification, reason = "not_attributable", "Post-action unit or cohort differs from the predeclared contract."
    elif not isinstance(post["payload"].get("window"), dict) or not {"start", "end"} <= set(post["payload"]["window"]):
        classification, reason = "not_attributable", "Post-action measurement window is missing or malformed."
    elif not isinstance(post_value, (int, float)) or isinstance(post_value, bool):
        classification, reason = "inconclusive", "Post-action measurement value is not numeric."
    elif not isinstance(sample_size, int) or isinstance(sample_size, bool):
        classification, reason = "inconclusive", "Post-action sample size is missing or invalid."
    elif post["payload"].get("measurement_phase") != "post":
        classification, reason = "not_attributable", "Post-action evidence has an invalid measurement phase."
    else:
        declared_confounders = post["payload"].get("confounders", [])
        confounders = list(declared_confounders) if isinstance(declared_confounders, list) else ["Malformed confounder list."]
        confounders.extend(
            f"concurrent execution {item['execution_id']}"
            for item in concurrent_records
            if item["repository_id"] == execution["repository_id"]
            and item["execution_id"] != execution["execution_id"]
            and _time(execution["timestamp"]) < _time(item["timestamp"]) <= _time(post["recorded_at"])
            and item["disposition"] == "executed"
        )
        target_refs = contract["target"].get("evidence_ids", [])
        if any(ref not in records or not _eligible(records[ref], project_id, contract["source_resource_id"]) for ref in target_refs):
            classification, reason = "not_attributable", "Target threshold evidence is missing or not project-specific."
        elif confounders:
            classification, reason = "not_attributable", "Concurrent changes or declared confounders prevent attribution."
        elif sample_size < contract["minimum_sample_size"]:
            classification, reason = "inconclusive", "Post-action sample is below the predeclared minimum."
        elif _time(post["payload"]["window"]["start"]) < _time(contract["evaluation_window"]["start"]) or _time(post["payload"]["window"]["end"]) > _time(contract["evaluation_window"]["end"]):
            classification, reason = "not_attributable", "Post-action measurement window is outside the declared evaluation window."
        else:
            target = contract["target"]["value"]
            target_met = _target_met(float(post_value), contract["target"]["operator"], float(target))
            direction = contract["expected_direction"]
            improved = (
                float(post_value) > float(baseline_value) if direction == "increase"
                else float(post_value) < float(baseline_value) if direction == "decrease"
                else float(post_value) == float(baseline_value)
            )
            worsened = (
                float(post_value) < float(baseline_value) if direction == "increase"
                else float(post_value) > float(baseline_value) if direction == "decrease"
                else float(post_value) != float(baseline_value)
            )
            if target_met and improved:
                classification, reason = "supported_contribution", "The predeclared target was met and the measure moved in the expected direction; this is contribution evidence, not proof of causality."
            elif worsened:
                classification, reason = "contradicted", "The post-action measure moved opposite to the predeclared direction."
            elif target_met and direction == "maintain":
                classification, reason = "supported_contribution", "The predeclared maintenance target was preserved over the evaluation window."
            else:
                classification, reason = "unsupported", "The post-action measure did not meet the predeclared target."
    return {
        "indicator_id": contract["indicator_id"], "indicator_type": contract["indicator_type"],
        "metric": contract["metric"], "unit": contract["unit"],
        "baseline_value": baseline_value if isinstance(baseline_value, (int, float)) else None,
        "post_value": post_value if isinstance(post_value, (int, float)) else None,
        "target_value": contract["target"]["value"], "sample_size": sample_size,
        "classification": classification, "baseline_evidence_ids": baseline_ids,
        "post_evidence_ids": [post["evidence_id"]] if post else [],
        "confounders": sorted(set(confounders)), "reason": reason,
    }


def run_outcome_evaluation(
    registry: dict[str, Any], evidence_ledger: dict[str, Any],
    execution_ledger: dict[str, Any], project_id: str, generated_at: str,
) -> dict[str, Any]:
    validate_registry(registry)
    validated_evidence = build_ledger([], project_registry=registry, existing_ledger=evidence_ledger)
    _validate(execution_ledger, EXECUTION_LEDGER_SCHEMA, "execution ledger")
    body = {key: value for key, value in execution_ledger.items() if key != "ledger_digest"}
    actual_digest = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()
    if execution_ledger["ledger_digest"] != actual_digest:
        raise OutcomeError("execution ledger digest mismatch")
    for record in execution_ledger["records"]:
        _validate(record, EXECUTION_RECORD_SCHEMA, "execution record")
    projects = {item["project_id"] for item in registry["projects"]}
    if project_id not in projects:
        raise OutcomeError(f"unknown project: {project_id}")
    records = {item["evidence_id"]: item for item in validated_evidence["records"]}
    executions = [item for item in execution_ledger["records"] if item["project_id"] == project_id]
    outcomes = []
    feedback = []
    limitations = []
    for execution in executions:
        indicator_results = []
        if execution["disposition"] != "executed":
            classification = "not_attributable"
            limitations_for_outcome = ["Execution was not completed successfully; no project outcome is attributed."]
        elif not execution["measurement_contracts"]:
            classification = "inconclusive"
            limitations_for_outcome = ["No baseline/target measurement contract was captured before execution."]
        else:
            concurrent = execution_ledger["records"]
            indicator_results = [
                _indicator_result(contract, records, project_id, execution, concurrent)
                for contract in execution["measurement_contracts"]
            ]
            classes = {item["classification"] for item in indicator_results}
            if "not_attributable" in classes:
                classification = "not_attributable"
            elif "contradicted" in classes:
                classification = "contradicted"
            elif classes == {"supported_contribution"}:
                classification = "supported_contribution"
            elif "unsupported" in classes:
                classification = "unsupported"
            else:
                classification = "inconclusive"
            limitations_for_outcome = [
                "Repository CI/check success is not evidence of customer, market, or strategic success.",
                "Supported contribution is not proof of causality; concurrent changes and counterfactual limitations remain.",
            ]
        evidence_ids = sorted({
            evidence_id
            for item in indicator_results
            for evidence_id in item["baseline_evidence_ids"] + item["post_evidence_ids"]
        })
        supported = sorted({e for item in indicator_results if item["classification"] == "supported_contribution" for e in item["post_evidence_ids"]})
        contradicted = sorted({e for item in indicator_results if item["classification"] == "contradicted" for e in item["post_evidence_ids"]})
        not_attributable = sorted({e for item in indicator_results if item["classification"] == "not_attributable" for e in item["baseline_evidence_ids"] + item["post_evidence_ids"]})
        confounders = sorted({c for item in indicator_results for c in item["confounders"]})
        window = execution["measurement_contracts"][0]["evaluation_window"] if execution["measurement_contracts"] else {"start": None, "end": None}
        outcome_material = {
            "execution_id": execution["execution_id"], "proposal_id": execution["proposal_id"],
            "evidence_ledger_digest": validated_evidence["ledger_digest"],
            "indicator_results": indicator_results, "classification": classification,
        }
        outcome_id = "outcome:sha256:" + digest(outcome_material)
        outcomes.append({
            "outcome_id": outcome_id, "proposal_id": execution["proposal_id"],
            "execution_id": execution["execution_id"], "policy_id": execution["policy_id"],
            "policy_version": execution["policy_version"], "repository_id": execution["repository_id"],
            "action": execution["action"], "source_sha": execution["source_sha"],
            "base_sha": execution["base_sha"], "head_sha": execution["head_sha"], "merge_sha": execution["merge_sha"],
            "classification": classification, "evaluation_window": window,
            "indicator_results": indicator_results, "supported_evidence_ids": supported,
            "contradicting_evidence_ids": contradicted, "not_attributable_evidence_ids": not_attributable,
            "confounders": confounders,
            "sample_size": max((item["sample_size"] for item in indicator_results), default=0),
            "limitations": limitations_for_outcome,
        })
        suggested = (
            "supported_provisional" if classification == "supported_contribution"
            else "weakened" if classification == "contradicted" else "inconclusive"
        )
        for hypothesis_id in execution["hypothesis_ids"]:
            feedback.append({
                "hypothesis_id": hypothesis_id, "suggested_status": suggested,
                "reason": f"Outcome classification: {classification}. Historical hypothesis status is not rewritten.",
                "requires_human_review": True,
            })
    if not executions:
        limitations.append("No execution records exist for this project; no outcome is claimed.")
    if executions and not any(item["indicator_results"] for item in outcomes):
        limitations.append("No predeclared, attributable measurement was available; execution and CI status alone cannot establish project outcome.")
    limitations.extend([
        "Customer adoption, revenue, market, and user-value outcomes remain unknown unless separately measured by authorized sources.",
        "Historical proposals, decisions, executions, and outcome records are not rewritten by this evaluator.",
    ])
    material = {
        "project_id": project_id, "evidence_ledger_digest": validated_evidence["ledger_digest"],
        "execution_ids": [item["execution_id"] for item in executions],
        "outcome_ids": [item["outcome_id"] for item in outcomes],
    }
    report = {
        "schema_version": "1.0",
        "run_id": "outcome-evaluation:sha256:" + digest(material),
        "project_id": project_id, "generated_at": generated_at,
        "execution_records_evaluated": len(executions), "outcomes": outcomes,
        "hypothesis_feedback": feedback, "limitations": limitations,
    }
    _validate(report, OUTCOME_SCHEMA, "outcome evaluation")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, default=ROOT / "data/projects/registry.json")
    parser.add_argument("--evidence-ledger", type=Path, default=ROOT / "data/evidence-ledger/ledger.json")
    parser.add_argument("--execution-ledger", type=Path, default=ROOT / "data/executions/ledger.json")
    parser.add_argument("--project-id", required=True)
    parser.add_argument("--generated-at", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        report = run_outcome_evaluation(_load(args.registry), load_evidence_ledger(args.evidence_ledger), _load(args.execution_ledger), args.project_id, args.generated_at)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    except (OSError, OutcomeError, ValueError) as exc:
        print(json.dumps({"status": "error", "reason": str(exc)}, sort_keys=True))
        return 2
    print(json.dumps({"run_id": report["run_id"], "outcomes": len(report["outcomes"])}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
