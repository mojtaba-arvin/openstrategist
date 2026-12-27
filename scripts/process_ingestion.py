#!/usr/bin/env python3
"""Validate accepted ingestion inputs and build a deterministic inventory projection."""
from __future__ import annotations
import argparse, hashlib, json, os, sys
from datetime import datetime, timezone
from collections import Counter
from pathlib import Path
from typing import Any
from jsonschema import Draft202012Validator, FormatChecker
try:
    from scripts.evidence_ledger import build_analysis_ledger, build_ledger
except ModuleNotFoundError:
    from evidence_ledger import build_analysis_ledger, build_ledger
try:
    from scripts.evidence_ledger_storage import load_evidence_ledger
except ModuleNotFoundError:
    from evidence_ledger_storage import load_evidence_ledger
try:
    from scripts.provenance_resolution import load_provenance_resolutions
except ModuleNotFoundError:
    from provenance_resolution import load_provenance_resolutions
try:
    from scripts.pra import run_pra
except ModuleNotFoundError:
    from pra import run_pra
try:
    from scripts.sbd import run_sbd
except ModuleNotFoundError:
    from sbd import run_sbd
try:
    from scripts.nba import run_nba
except ModuleNotFoundError:
    from nba import run_nba
try:
    from scripts.audit_evidence_bundle import audit_bundle
except ModuleNotFoundError:
    from audit_evidence_bundle import audit_bundle
try:
    from scripts.decision_claims import build_decision_claim_manifest
except ModuleNotFoundError:
    from decision_claims import build_decision_claim_manifest
try:
    from scripts.decision_output_audit import audit_decision_outputs
except ModuleNotFoundError:
    from decision_output_audit import audit_decision_outputs
try:
    from scripts.semantic_context import extract_semantic_context
except ModuleNotFoundError:
    from semantic_context import extract_semantic_context
try:
    from scripts.project_registry import validate_registry
except ModuleNotFoundError:
    from project_registry import validate_registry

ROOT = Path(__file__).resolve().parents[1]
BUNDLE_SCHEMA = ROOT / "schemas" / "evidence-bundle.schema.json"
CANDIDATE_SCHEMA = ROOT / "schemas" / "source-candidate.schema.json"
PROJECTION_VERSION = "3"
PROPOSAL_HISTORY_SCHEMA = ROOT / "schemas" / "decision-proposal-history-v1.schema.json"
PROPOSAL_SCHEMA = ROOT / "schemas" / "decision-proposal-v1.schema.json"
DECISION_RECORD_SCHEMA = ROOT / "schemas" / "decision-record.schema.json"
DECISION_RECORD_V1_2_SCHEMA = ROOT / "schemas" / "decision-record-v1.2.schema.json"

def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"{path}: invalid JSON ({type(exc).__name__})") from None

def load_proposal_history(root: Path) -> dict[str, Any]:
    path = root / "data" / "decision-proposals" / "history.json"
    if not path.exists():
        body = {"schema_version": "1.0", "proposals": []}
        return {**body, "history_digest": hashlib.sha256(canonical_json(body).encode("utf-8")).hexdigest()}
    history = load_json(path)
    history_schema = load_json(PROPOSAL_HISTORY_SCHEMA)
    proposal_schema = load_json(PROPOSAL_SCHEMA)
    Draft202012Validator.check_schema(history_schema)
    Draft202012Validator.check_schema(proposal_schema)
    errors = list(Draft202012Validator(history_schema, format_checker=FormatChecker()).iter_errors(history))
    if errors:
        raise ValueError(f"{path}: Decision Proposal history schema validation failed ({len(errors)} errors)")
    body = {key: value for key, value in history.items() if key != "history_digest"}
    actual_digest = hashlib.sha256(canonical_json(body).encode("utf-8")).hexdigest()
    if history["history_digest"] != actual_digest:
        raise ValueError(f"{path}: Decision Proposal history digest mismatch")
    validator = Draft202012Validator(proposal_schema, format_checker=FormatChecker())
    identifiers = set()
    for proposal in history["proposals"]:
        if list(validator.iter_errors(proposal)):
            raise ValueError(f"{path}: invalid Decision Proposal in durable history")
        identifier = proposal["proposal_id"]
        if identifier in identifiers:
            raise ValueError(f"{path}: duplicate proposal_id in durable history")
        identifiers.add(identifier)
    return history


def load_prior_decisions(root: Path, project_id: str) -> list[dict[str, Any]]:
    """Load completed no-action falsification decisions for one project."""
    directory = root / "data" / "decision-records"
    if not directory.exists():
        return []
    records: list[dict[str, Any]] = []
    schema_cache: dict[str, dict[str, Any]] = {}
    for path in sorted(directory.glob("*.json")):
        record = load_json(path)
        if record.get("project_id") != project_id:
            continue
        version = record.get("schema_version")
        schema_path = (
            DECISION_RECORD_SCHEMA if version == "1.0"
            else DECISION_RECORD_V1_2_SCHEMA if version == "1.2"
            else None
        )
        if schema_path is None:
            raise ValueError(f"{path}: unsupported Decision Record schema version {version!r}")
        if version not in schema_cache:
            schema_cache[version] = load_json(schema_path)
            Draft202012Validator.check_schema(schema_cache[version])
        errors = list(Draft202012Validator(
            schema_cache[version], format_checker=FormatChecker()
        ).iter_errors(record))
        if errors:
            raise ValueError(f"{path}: Decision Record schema validation failed ({len(errors)} errors)")
        records.append(record)

    accepted_tests = {
        record["decision_id"]: record
        for record in records
        if record.get("disposition") in {"accepted", "modified"}
        and isinstance(record.get("selected_option_id"), str)
        and record["selected_option_id"].startswith("test-")
    }
    completed: list[dict[str, Any]] = []
    for record in records:
        if record.get("disposition") != "no_action":
            continue
        accepted = accepted_tests.get(record.get("override_of"))
        if accepted is None or record.get("proposal_id") != accepted.get("proposal_id"):
            continue
        selected_option_id = accepted["selected_option_id"]
        hypothesis_refs = sorted({
            ref for ref in record.get("evidence_refs", [])
            if isinstance(ref, str) and ref.startswith("sbd-hypothesis:sha256:")
        })
        matched = [
            hypothesis_id for hypothesis_id in hypothesis_refs
            if selected_option_id == "test-" + hypothesis_id.rsplit(":", 1)[-1][:16]
        ]
        if not matched:
            continue
        completed.append({
            "decision_id": record["decision_id"],
            "project_id": project_id,
            "disposition": "no_action",
            "override_of": record["override_of"],
            "completed_hypothesis_ids": matched,
        })
    return sorted(completed, key=lambda item: item["decision_id"])


def build_proposal_history(prior: dict[str, Any], current: list[dict[str, Any]]) -> dict[str, Any]:
    proposals = list(prior["proposals"])
    known_ids = {item["proposal_id"] for item in proposals}
    for proposal in current:
        if proposal["proposal_id"] not in known_ids:
            proposals.append(proposal)
            known_ids.add(proposal["proposal_id"])
    body = {"schema_version": "1.0", "proposals": proposals}
    return {**body, "history_digest": hashlib.sha256(canonical_json(body).encode("utf-8")).hexdigest()}

def collect_json(directory: Path, *, exclude_checkpoints: bool = False) -> list[Path]:
    if not directory.exists():
        return []
    paths = sorted(directory.rglob("*.json"))
    if exclude_checkpoints:
        paths = [path for path in paths if "checkpoints" not in path.relative_to(directory).parts]
    return paths


def collect_decision_claim_bundle_paths(
    root: Path,
    imported_bundle_paths: list[Path],
    excluded_bundle_ids: set[str] | list[str] | None = None,
) -> list[Path]:
    """Resolve trusted ledger-referenced bundles, preferring exact imported recaptures."""
    excluded = set(excluded_bundle_ids or [])
    bundles_by_id: dict[str, Path] = {}
    canonical_dir = root / "data" / "ingestion" / "github"
    for path in collect_json(canonical_dir, exclude_checkpoints=True):
        bundle = load_json(path)
        bundle_id = bundle.get("bundle_id")
        if not isinstance(bundle_id, str) or not bundle_id:
            raise ValueError(f"{path}: missing bundle_id in canonical ingestion corpus")
        if bundle_id in excluded:
            continue
        if bundle_id in bundles_by_id:
            raise ValueError(f"{path}: duplicate bundle_id in canonical ingestion corpus")
        bundles_by_id[bundle_id] = path
    for path in imported_bundle_paths:
        bundle = load_json(path)
        bundle_id = bundle.get("bundle_id")
        if not isinstance(bundle_id, str) or not bundle_id:
            raise ValueError(f"{path}: missing bundle_id in imported evidence")
        if bundle_id in excluded:
            continue
        bundles_by_id[bundle_id] = path
    return sorted(bundles_by_id.values(), key=lambda item: item.as_posix())

def build_projection(evidence_dir: Path, candidate_dir: Path, *, root: Path = ROOT, assessment_at: str | None = None) -> dict[str, Any]:
    assessment_at = assessment_at or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    parsed_assessment_at = datetime.fromisoformat(assessment_at.replace("Z", "+00:00"))
    if parsed_assessment_at.tzinfo is None:
        raise ValueError("assessment_at must include a timezone")
    bundle_paths = collect_json(evidence_dir, exclude_checkpoints=True)
    candidate_paths = collect_json(candidate_dir)
    bundle_schema, candidate_schema = load_json(BUNDLE_SCHEMA), load_json(CANDIDATE_SCHEMA)
    Draft202012Validator.check_schema(bundle_schema)
    Draft202012Validator.check_schema(candidate_schema)
    bundle_validator = Draft202012Validator(bundle_schema, format_checker=FormatChecker())
    candidate_validator = Draft202012Validator(candidate_schema, format_checker=FormatChecker())
    bundle_ids: list[str] = []
    evidence_ids: set[str] = set()
    project_ids: set[str] = set()
    evidence_count = 0
    coverage_counts: Counter[str] = Counter()
    object_type_counts: Counter[str] = Counter()
    for path in bundle_paths:
        bundle = load_json(path)
        errors = list(bundle_validator.iter_errors(bundle))
        if errors:
            raise ValueError(f"{path}: Evidence Bundle schema validation failed ({len(errors)} errors)")
        privacy_errors = audit_bundle(bundle)
        if privacy_errors:
            raise ValueError(f"{path}: Evidence Bundle privacy audit failed ({len(privacy_errors)} findings)")
        bundle_id = bundle["bundle_id"]
        if bundle_id in bundle_ids:
            raise ValueError(f"{path}: duplicate bundle_id")
        bundle_ids.append(bundle_id)
        project_ids.add(bundle["project_id"])
        for item in bundle["evidence"]:
            identifier = item["evidence_id"]
            if identifier not in evidence_ids:
                evidence_ids.add(identifier)
                evidence_count += 1
                object_type_counts[item["source"]["object_type"]] += 1
        for item in bundle["coverage"]:
            coverage_counts[item["status"]] += 1
    candidates: list[dict[str, Any]] = []
    candidate_ids: set[str] = set()
    lifecycle_counts: Counter[str] = Counter()
    for path in candidate_paths:
        candidate = load_json(path)
        errors = list(candidate_validator.iter_errors(candidate))
        if errors:
            raise ValueError(f"{path}: source-candidate schema validation failed ({len(errors)} errors)")
        identifier = candidate["candidate_id"]
        if identifier in candidate_ids:
            raise ValueError(f"{path}: duplicate candidate_id")
        candidate_ids.add(identifier)
        lifecycle_counts[candidate["lifecycle"]["state"]] += 1
        candidates.append({
            "candidate_id": identifier,
            "project_id": candidate["project_id"],
            "display_name": candidate["display_name"],
            "lifecycle_state": candidate["lifecycle"]["state"],
        })
    inputs = {
        "projection_version": PROJECTION_VERSION,
        "bundle_ids": sorted(bundle_ids),
        "candidate_ids": sorted(candidate_ids),
        "assessment_at": assessment_at,
    }
    project_registry_path = root / "data" / "projects" / "registry.json"
    project_registry = load_json(project_registry_path) if project_registry_path.exists() else None
    cohort_path = root / "data" / "projects" / "gate1-cohort-v1.json"
    cohort_manifest = load_json(cohort_path) if cohort_path.exists() else {}
    cohort_projects_by_id = {
        item["project_id"]: item
        for item in cohort_manifest.get("projects", [])
        if isinstance(item, dict) and isinstance(item.get("project_id"), str)
    }
    cohort_project_ids = set(cohort_projects_by_id)
    excluded_project_ids = {
        project_id
        for project_id in cohort_manifest.get("excluded_project_ids", [])
        if isinstance(project_id, str)
    }
    cohort_project_ids.difference_update(excluded_project_ids)
    inputs["gate1_cohort_digest"] = hashlib.sha256(
        canonical_json(cohort_manifest).encode("utf-8")
    ).hexdigest()
    existing_ledger_path = root / "data" / "evidence-ledger" / "ledger.json"
    existing_ledger = (
        load_evidence_ledger(existing_ledger_path, validate_schema=True)
        if existing_ledger_path.exists() else None
    )
    evidence_ledger = build_ledger(bundle_paths, project_registry=project_registry, existing_ledger=existing_ledger)
    provenance_resolution = load_provenance_resolutions(root, evidence_ledger)
    analysis_evidence_ledger = build_analysis_ledger(
        evidence_ledger,
        provenance_resolution["quarantined_bundle_ids"],
        project_registry=project_registry,
    )
    full_bundle_ids = {item["bundle_id"] for item in evidence_ledger["bundles"]}
    analysis_bundle_ids = {item["bundle_id"] for item in analysis_evidence_ledger["bundles"]}
    excluded_bundle_ids = sorted(full_bundle_ids - analysis_bundle_ids)
    excluded_record_count = (
        evidence_ledger["summary"]["record_count"]
        - analysis_evidence_ledger["summary"]["record_count"]
    )
    semantic_context = extract_semantic_context(root, project_registry, analysis_evidence_ledger, assessment_at)
    for addition in semantic_context["registry_additions"]:
        project = next(item for item in project_registry["projects"] if item["project_id"] == addition["project_id"])
        existing_ids = {item["snapshot_id"] for item in project.get("context_snapshots", [])}
        if addition["snapshot"]["snapshot_id"] not in existing_ids:
            project.setdefault("context_snapshots", []).append(addition["snapshot"])
    if semantic_context["registry_additions"]:
        validate_registry(project_registry)
    inputs["semantic_context_snapshot_ids"] = sorted(item["snapshot_id"] for item in semantic_context["snapshots"])
    inputs["semantic_context_evidence_request_ids"] = sorted(item["request_id"] for item in semantic_context["evidence_requests"])
    inputs["provenance_resolution_digest"] = provenance_resolution["resolution_digest"]
    inputs["analysis_evidence_ledger_digest"] = analysis_evidence_ledger["ledger_digest"]
    inputs["excluded_quarantined_bundle_ids"] = excluded_bundle_ids
    input_digest = hashlib.sha256(canonical_json(inputs).encode("utf-8")).hexdigest()
    portfolio_manifest = load_json(root / "data" / "portfolio" / "manifest.json")
    generated_at = assessment_at
    pra_run = run_pra(project_registry, analysis_evidence_ledger, portfolio_manifest, generated_at=generated_at)
    sbd_runs = [
        run_sbd(
            project_registry,
            analysis_evidence_ledger,
            pra_run,
            project["project_id"],
            manual_owner_input_allowed=(
                project["project_id"] not in cohort_project_ids
                and project["project_id"] not in excluded_project_ids
            ),
            gateway_app_read_only_allowed=project["project_id"] in cohort_project_ids,
        )
        for project in project_registry["projects"]
        if project["status"] in {"active", "provisional", "paused"}
    ]
    prior_proposal_history = load_proposal_history(root)
    nba_proposals = [
        run_nba(
            project_registry, analysis_evidence_ledger, pra_run, sbd_run,
            sbd_run["inputs"]["project_id"],
            prior_proposals=prior_proposal_history["proposals"],
            prior_decisions=load_prior_decisions(root, sbd_run["inputs"]["project_id"]),
            provenance_resolution=provenance_resolution,
            cohort_context=(
                {
                    "owner": cohort_manifest.get("owner"),
                    "delegation": cohort_manifest.get("delegation"),
                    "project": cohort_projects_by_id[sbd_run["inputs"]["project_id"]],
                }
                if sbd_run["inputs"]["project_id"] in cohort_project_ids
                else None
            ),
        )
        for sbd_run in sbd_runs
    ]
    proposal_history = build_proposal_history(prior_proposal_history, nba_proposals)
    decision_claim_bundle_paths = collect_decision_claim_bundle_paths(root, bundle_paths, excluded_bundle_ids=excluded_bundle_ids)
    decision_claims = build_decision_claim_manifest(
        pra_run, analysis_evidence_ledger, decision_claim_bundle_paths,
        project_registry=project_registry,
        policy=load_json(root / "policies" / "autonomy" / "v1" / "self-owned-pilot.json"),
        build_sha=os.environ.get("GITHUB_SHA"),
        generated_at=generated_at,
        provenance_resolution=provenance_resolution,
    )
    decision_output_audit = audit_decision_outputs(
        pra_run, sbd_runs, nba_proposals, analysis_evidence_ledger, decision_claims
    )
    audit_schema = load_json(ROOT / "schemas" / "decision-output-audit-v1.schema.json")
    Draft202012Validator(audit_schema, format_checker=FormatChecker()).validate(decision_output_audit)
    return {
        "schema_version": "1.0",
        "projection": "github-ingestion-inventory",
        "projection_version": PROJECTION_VERSION,
        "projection_id": f"github-ingestion-index:sha256:{input_digest}",
        "input_digest": f"sha256:{input_digest}",
        "inputs": inputs,
        "summary": {
            "bundle_count": len(bundle_ids),
            "evidence_count": evidence_count,
            "project_count": len(project_ids),
            "candidate_count": len(candidates),
            "coverage_by_status": dict(sorted(coverage_counts.items())),
            "evidence_by_object_type": dict(sorted(object_type_counts.items())),
            "candidate_by_lifecycle_state": dict(sorted(lifecycle_counts.items())),
            "ledger_bundle_count": evidence_ledger["summary"]["bundle_count"],
            "ledger_record_count": evidence_ledger["summary"]["record_count"],
            "analysis_ledger_bundle_count": analysis_evidence_ledger["summary"]["bundle_count"],
            "analysis_ledger_record_count": analysis_evidence_ledger["summary"]["record_count"],
            "quarantined_bundle_excluded_count": len(excluded_bundle_ids),
            "quarantined_record_excluded_count": excluded_record_count,
            "pra_assessment_count": len(pra_run["assessments"]),
            "pra_run_id": pra_run["run_id"],
            "sbd_run_count": len(sbd_runs),
            "sbd_candidate_count": sum(len(item["candidates"]) for item in sbd_runs),
            "nba_proposal_count": len(nba_proposals),
            "gate1_cohort_project_count": len(cohort_project_ids),
            "nba_policy_blocked_request_count": sum(
                1 for proposal in nba_proposals
                for request in proposal.get("evidence_requests", [])
                if request.get("disposition") == "blocked_by_policy"
            ),
            "nba_insufficient_evidence_proposal_count": sum(
                1 for proposal in nba_proposals
                if proposal.get("comparison_result") == "insufficient_evidence_to_recommend"
            ),
            "decision_claim_count": decision_claims["summary"]["claim_count"],
            "decision_claims_captured": decision_claims["summary"]["captured_query_claim_count"],
            "decision_claims_reconstructed": decision_claims["summary"]["reconstructed_query_claim_count"],
            "decision_claims_blocked": decision_claims["summary"]["blocked_claim_count"],
            "provenance_quarantined_bundle_count": provenance_resolution["summary"]["bundle_count"],
            "provenance_quarantined_record_count": provenance_resolution["summary"]["record_count"],
            "decision_claim_traceability_ratio": decision_claims["summary"]["traceability_ratio"],
            "decision_claim_captured_query_ratio": decision_claims["summary"]["captured_query_ratio"],
            "decision_output_audit_status": decision_output_audit["status"],
            "decision_output_audit_issue_count": len(decision_output_audit["issues"]),
            "decision_output_audit_reference_count": decision_output_audit["summary"]["evidence_reference_count"],
            "semantic_context_snapshot_count": semantic_context["summary"]["accepted_snapshot_count"] + semantic_context["summary"]["partial_snapshot_count"],
            "semantic_context_partial_snapshot_count": semantic_context["summary"]["partial_snapshot_count"],
            "semantic_context_rejected_observation_count": semantic_context["summary"]["rejected_observation_count"],
            "semantic_context_evidence_request_count": semantic_context["summary"]["evidence_request_count"],
        },
        "evidence_ledger": evidence_ledger,
        "analysis_evidence_ledger": {
            "ledger_digest": analysis_evidence_ledger["ledger_digest"],
            "summary": analysis_evidence_ledger["summary"],
            "excluded_quarantined_bundle_ids": excluded_bundle_ids,
            "excluded_quarantined_record_count": excluded_record_count,
        },
        "pra_run": pra_run,
        "sbd_runs": sbd_runs,
        "nba_proposals": nba_proposals,
        "proposal_history": proposal_history,
        "decision_claims": decision_claims,
        "provenance_resolution": {
            "schema_version": provenance_resolution["schema_version"],
            "resolution_digest": provenance_resolution["resolution_digest"],
            "quarantined_bundle_ids": provenance_resolution["quarantined_bundle_ids"],
            "summary": provenance_resolution["summary"],
        },
        "decision_output_audit": decision_output_audit,
        "semantic_context": semantic_context,
        "candidates": sorted(candidates, key=lambda item: item["candidate_id"]),
    }

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-dir", type=Path, default=ROOT / "data" / "ingestion" / "github")
    parser.add_argument("--candidate-dir", type=Path, default=ROOT / "data" / "source-candidates" / "github")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--assessment-at", help="Timezone-aware ISO-8601 timestamp; pin this value to replay a projection deterministically.")
    args = parser.parse_args()
    try:
        projection = build_projection(args.evidence_dir, args.candidate_dir, root=args.root, assessment_at=args.assessment_at)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(projection, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"Processed accepted GitHub evidence: bundles={projection['summary']['bundle_count']} evidence={projection['summary']['evidence_count']} candidates={projection['summary']['candidate_count']}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
