"""Run deterministic, evidence-bounded Project Reality Assessments."""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

try:
    from scripts.evidence_ledger import build_ledger, digest
    from scripts.project_registry import validate_registry, resolve_source_attribution
    from scripts.freshness import assess_record_freshness, aggregate_freshness, FRESHNESS_POLICY_VERSION
    from scripts.evidence_ledger_storage import load_evidence_ledger
except ModuleNotFoundError:
    from evidence_ledger import build_ledger, digest
    from project_registry import validate_registry, resolve_source_attribution
    from freshness import assess_record_freshness, aggregate_freshness, FRESHNESS_POLICY_VERSION
    from evidence_ledger_storage import load_evidence_ledger

ROOT = Path(__file__).resolve().parents[1]
PRA_SCHEMA = ROOT / "schemas" / "pra-run-v1.schema.json"
PORTFOLIO_SCHEMA = ROOT / "schemas" / "portfolio-manifest-v1.schema.json"

DIMENSIONS = {
    "value": {
        "question": "Is meaningful customer or stakeholder value demonstrated against a declared objective?",
        "prefixes": ("customer.", "analytics.", "usage.", "revenue.", "market.", "value.", "external.customer.", "external.analytics.",),
        "classes": {"external_observed", "human_reported"},
        "limitation": "Repository activity and implementation artifacts cannot establish customer value, adoption, retention, or revenue.",
    },
    "product": {
        "question": "Are user-facing capabilities usable for the intended workflow?",
        "prefixes": ("product.", "feature.", "issue.", "pull_request.", "release.", "user_feedback.", "usability.", "github.issue.", "github.pull_request.", "github.release.", "github.repository."),
        "classes": {"source_observed", "external_observed", "human_reported"},
        "limitation": "Repository artifacts do not establish usability or successful completion of a real user workflow.",
    },
    "engineering": {
        "question": "Is the technical foundation appropriately designed, secure, maintainable, and tested?",
        "prefixes": ("pull_request.", "workflow.", "repository.", "dependency.", "security.", "test.", "build.", "code.", "github.pull_request.", "github.workflow_run.", "github.repository.", "github.commit."),
        "classes": {"source_observed", "external_observed", "human_reported", "deterministic_derived"},
        "limitation": "Repository observations do not prove production performance, runtime security, or behavior under real workloads.",
    },
    "operational": {
        "question": "Can the product be installed, operated, monitored, and recovered in its real environment?",
        "prefixes": ("deployment.", "incident.", "monitoring.", "recovery.", "runtime.", "workflow.", "operations.", "github.workflow_run.", "github.deployment."),
        "classes": {"source_observed", "external_observed", "human_reported", "deterministic_derived"},
        "limitation": "Configuration and workflow artifacts do not prove production operation, successful recovery, or operating cost.",
    },
    "sustainability": {
        "question": "Are people and resources available to sustain development and maintenance?",
        "prefixes": ("contributor.", "maintainer.", "team.", "funding.", "staffing.", "release.", "capacity.", "issue.", "github.commit.", "github.issue.", "github.pull_request.", "github.release."),
        "classes": {"source_observed", "external_observed", "human_reported"},
        "limitation": "Activity patterns cannot establish maintainer capacity, wellbeing, motivation, funding, or staffing.",
    },
}


class PRAError(ValueError):
    """Raised when PRA inputs are invalid or cannot be safely attributed."""


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise PRAError(f"{path}: invalid JSON ({type(exc).__name__})") from None
    if not isinstance(value, dict):
        raise PRAError(f"{path}: expected a JSON object")
    return value


def _validate_schema(value: dict[str, Any], path: Path, label: str) -> None:
    schema = _load(path)
    Draft202012Validator.check_schema(schema)
    errors = list(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(value))
    if errors:
        raise PRAError(f"{label} schema validation failed: {errors[0].message}")


def _source_id(record: dict[str, Any]) -> str:
    source = record["source"]
    return f"{source['provider']}:{source['resource_type']}:{source['resource_id']}"


def _time(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise PRAError("assessment timestamp must include a timezone")
    return parsed.astimezone(timezone.utc)


def _window(records: list[dict[str, Any]]) -> dict[str, str | None]:
    values = sorted((_time(item["observed_at"]), item["observed_at"]) for item in records)
    return {"start": values[0][1] if values else None, "end": values[-1][1] if values else None}


def _active_associations(registry: dict[str, Any]) -> list[dict[str, Any]]:
    return [item for item in registry["associations"] if item["state"] == "active"]


def _dimension_record(dimension: str, eligible: list[dict[str, Any]], attribution_state: str, freshness_by_id: dict[str, dict[str, Any]], *, derive_attribution_state: bool = False) -> dict[str, Any]:
    rule = DIMENSIONS[dimension]
    relevant = [
        item for item in eligible
        if item["evidence_class"] in rule["classes"]
        and item["observation_type"].startswith(rule["prefixes"])
    ]
    relevant.sort(key=lambda item: item["evidence_id"])
    if derive_attribution_state and relevant:
        states = {item["attribution"]["state"] for item in relevant}
        if len(states) == 1:
            attribution_state = next(iter(states))
        elif "disputed" in states:
            attribution_state = "disputed"
        else:
            attribution_state = "unknown"
    inferred = sorted(
        item["evidence_id"] for item in eligible
        if item["evidence_class"] == "model_inferred"
        and item["observation_type"].startswith(rule["prefixes"])
    )
    eligible_ids = {item["evidence_id"] for item in relevant}
    contradictions = sorted({
        identifier
        for item in relevant
        for identifier in item["payload"].get("contradicts_evidence_ids", [])
        if identifier in eligible_ids
    })
    supporting = sorted(eligible_ids - set(contradictions))
    ids = sorted(eligible_ids | set(contradictions))
    coverage = sorted({item["coverage"]["status"] for item in relevant})
    if not relevant:
        coverage = ["not_collected"]
    claim = None
    support = "unknown"
    rationale = "No eligible, attributable non-inferred evidence for this dimension was present in the frozen input ledger."
    limitations = [rule["limitation"]]
    if relevant:
        support = "contradicted" if contradictions else "partially_evidenced"
        claim = f"{len(relevant)} eligible source observation(s) relate to this dimension within the recorded scope."
        rationale = "The claim is limited to the existence of these observations; the evidence does not establish target attainment or a broader outcome."
        if contradictions:
            limitations.append("The input ledger contains explicit contradiction references; both sides are retained.")
        if any(state != "complete_for_declared_scope" for state in coverage):
            limitations.append("One or more evidence records have partial, unavailable, or otherwise non-complete coverage.")
    return {
        "dimension": dimension,
        "question": rule["question"],
        "claim": claim,
        "support_label": support,
        "evidence_ids": ids,
        "supporting_evidence_ids": supporting,
        "contradicting_evidence_ids": contradictions,
        "model_inferred_evidence_ids": inferred,
        "time_window": _window(relevant),
        "coverage_states": coverage,
        "attribution_state": attribution_state,
        "freshness_state": aggregate_freshness([freshness_by_id[item["evidence_id"]]["state"] for item in relevant]),
        "limitations": limitations,
        "confidence_rationale": rationale,
    }


def _project_assessment(project: dict[str, Any], registry: dict[str, Any], ledger: dict[str, Any], freshness_by_id: dict[str, dict[str, Any]]) -> dict[str, Any]:
    project_id = project["project_id"]
    associations = [item for item in _active_associations(registry) if item["project_id"] == project_id]
    project_sources = sorted({item["source_resource_id"] for item in associations if item["attribution_scope"] == "project_specific"})
    shared_sources = sorted({item["source_resource_id"] for item in associations if item["attribution_scope"] == "shared"})
    disputed_sources = sorted({item["source_resource_id"] for item in associations if item["attribution_scope"] == "disputed"})
    globally_associated = {item["source_resource_id"] for item in _active_associations(registry)}
    unattributed_sources = sorted(
        item["source_resource_id"] for item in registry["source_resources"]
        if item["source_resource_id"] not in globally_associated
    )
    eligible = [
        item for item in ledger["records"]
        if item["attribution"]["state"] == "project_specific"
        and item["attribution"]["project_ids"] == [project_id]
        and _source_id(item) in set(project_sources)
    ]
    dimensions = [_dimension_record(name, eligible, "project_specific", freshness_by_id) for name in DIMENSIONS]
    objectives = [
        {"objective_id": item["objective_id"], "statement": item["statement"], "target": item.get("target")}
        for item in project["objectives"]
    ]
    limitations = []
    if not objectives:
        limitations.append("No project objectives are declared; no target or baseline has been inferred.")
    if not project_sources:
        limitations.append("No project-specific source association is active; shared or disputed sources are not used as project evidence.")
    if not ledger["records"]:
        limitations.append("The accepted evidence ledger is empty; all five dimensions remain unknown.")
    return {
        "subject": {"type": "strategic_project", "subject_id": project_id, "project_id": project_id, "source_resource_id": None},
        "context": {
            "project_status": project["status"], "objectives": objectives,
            "context_snapshot_ids": sorted(item["snapshot_id"] for item in project["context_snapshots"]),
            "objective_gap": not bool(objectives),
        },
        "source_scope": {
            "project_specific_source_ids": project_sources, "shared_source_ids": shared_sources,
            "disputed_source_ids": disputed_sources, "unattributed_source_ids": unattributed_sources,
        },
        "dimensions": dimensions,
        "overall_limitations": limitations,
    }


def _candidate_assessment(resource: dict[str, Any], registry: dict[str, Any], ledger: dict[str, Any], freshness_by_id: dict[str, dict[str, Any]]) -> dict[str, Any]:
    source_id = resource["source_resource_id"]
    attribution = resolve_source_attribution(registry, source_id)
    eligible = [item for item in ledger["records"] if _source_id(item) == source_id]
    dimensions = [
        _dimension_record(name, eligible, attribution["state"], freshness_by_id, derive_attribution_state=True)
        for name in DIMENSIONS
    ]
    limitations = [
        "This is a source-candidate assessment, not a declaration that the repository is a Strategic Project.",
        "No project identity, objective, target, or lifecycle stage has been inferred from the repository locator or activity.",
        "Source-level observations do not establish customer value, usability, production operation, or maintainer wellbeing.",
    ]
    return {
        "subject": {"type": "source_candidate", "subject_id": source_id, "project_id": None, "source_resource_id": source_id},
        "context": {"project_status": None, "objectives": [], "context_snapshot_ids": [], "objective_gap": True},
        "source_scope": {
            "project_specific_source_ids": [source_id] if attribution["state"] == "project_specific" else [],
            "shared_source_ids": [source_id] if attribution["state"] == "shared" else [],
            "disputed_source_ids": [source_id] if attribution["state"] == "disputed" else [],
            "unattributed_source_ids": [source_id] if attribution["state"] == "unattributed" else [],
        },
        "dimensions": dimensions,
        "overall_limitations": limitations,
    }


def run_pra(
    registry: dict[str, Any],
    ledger: dict[str, Any],
    portfolio_manifest: dict[str, Any],
    *,
    generated_at: str,
) -> dict[str, Any]:
    """Run PRA for declared projects and unassigned source candidates."""
    try:
        _time(generated_at)
    except (TypeError, ValueError):
        raise PRAError("generated_at must be a timezone-aware ISO-8601 timestamp") from None
    validate_registry(registry)
    _validate_schema(portfolio_manifest, ROOT / "schemas" / "portfolio-manifest-v1.schema.json", "portfolio manifest")
    validated_ledger = build_ledger([], project_registry=registry, existing_ledger=ledger)
    freshness_by_id = {
        item["evidence_id"]: assess_record_freshness(item, generated_at)
        for item in validated_ledger["records"]
    }

    registry_digest = digest(registry)
    ledger_digest = validated_ledger["ledger_digest"]
    portfolio_digest = digest(portfolio_manifest)
    all_records = validated_ledger["records"]
    assessment_window = _window(all_records)
    run_inputs = {
        "protocol": "project-reality-assessment",
        "protocol_version": "1.0",
        "registry_digest": registry_digest,
        "ledger_digest": ledger_digest,
        "portfolio_manifest_digest": portfolio_digest,
        "assessment_window": assessment_window,
        "assessment_at": generated_at,
        "freshness_policy_version": FRESHNESS_POLICY_VERSION,
    }
    run_id = "pra:sha256:" + digest(run_inputs)
    assessments = [
        _project_assessment(project, registry, validated_ledger, freshness_by_id)
        for project in sorted(registry["projects"], key=lambda item: item["project_id"])
        if project["status"] in {"active", "provisional", "paused"}
    ]
    project_specific_resources = {
        item["source_resource_id"] for item in _active_associations(registry)
        if item["attribution_scope"] == "project_specific"
    }
    non_project_specific_evidence_sources = {
        _source_id(item) for item in all_records
        if item["attribution"]["state"] != "project_specific"
    }
    resources = [
        item for item in registry["source_resources"]
        if item["lifecycle_state"] in {"active", "provisional"}
        and (
            item["source_resource_id"] not in project_specific_resources
            or item["source_resource_id"] in non_project_specific_evidence_sources
        )
    ]
    assessments.extend(
        _candidate_assessment(resource, registry, validated_ledger, freshness_by_id)
        for resource in sorted(resources, key=lambda item: item["source_resource_id"])
    )
    return {
        "schema_version": "1.0", "run_id": run_id,
        "protocol": "project-reality-assessment", "protocol_version": "1.0",
        "generated_at": generated_at,
        "inputs": {
            "registry_digest": registry_digest, "ledger_digest": ledger_digest,
            "portfolio_manifest_digest": portfolio_digest, "assessment_window": assessment_window,
            "assessment_at": generated_at, "freshness_policy_version": FRESHNESS_POLICY_VERSION,
        },
        "assessments": assessments,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, default=ROOT / "data" / "projects" / "registry.json")
    parser.add_argument("--ledger", type=Path, default=ROOT / "data" / "evidence-ledger" / "ledger.json")
    parser.add_argument("--portfolio-manifest", type=Path, default=ROOT / "data" / "portfolio" / "manifest.json")
    parser.add_argument("--generated-at", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        report = run_pra(_load(args.registry), load_evidence_ledger(args.ledger), _load(args.portfolio_manifest), generated_at=args.generated_at)
        _validate_schema(report, PRA_SCHEMA, "PRA run")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    except (OSError, PRAError, ValueError) as exc:
        print(json.dumps({"status": "error", "reason": str(exc)}, sort_keys=True))
        return 2
    print(json.dumps({"run_id": report["run_id"], "assessment_count": len(report["assessments"])}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
