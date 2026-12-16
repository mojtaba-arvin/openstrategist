"""Privacy-bounded, deterministic extraction of owner-declared semantic context."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource

try:
    from scripts.human_observation import validate_observation, validate_observation_against_registry
except ModuleNotFoundError:
    from human_observation import validate_observation, validate_observation_against_registry

try:
    from scripts.freshness import assess_record_freshness, FRESHNESS_POLICY_VERSION
except ModuleNotFoundError:
    from freshness import assess_record_freshness, FRESHNESS_POLICY_VERSION

ROOT = Path(__file__).resolve().parents[1]


SECRET_PATTERNS = (
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"-----BEGIN (?:RSA|OPENSSH|EC|DSA) PRIVATE KEY-----"),
    re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/-]{20,}"),
)
EMAIL_PATTERN = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
PHONE_PATTERN = re.compile(r"(?<!\w)(?!(?:19|20)\d{2}-\d{2}-\d{2}\b)(?:\+\d{1,3}[\s.-]?)?\(?\d{2,4}\)?(?:[\s.-]\d{2,4}){2,3}(?!\w)")
IP_PATTERN = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")

EXCLUDED_FIELDS = [
    "schema_version",
    "privacy_attestation.contains_secrets",
    "privacy_attestation.contains_personal_data",
    "privacy_attestation.contains_raw_source_text",
    "author.actor_id",
    "falsification_test.owner",
    "capture_method",
    "target_window",
    "raw_issue_body",
    "raw_pull_request_body",
    "issue.body",
    "pull_request.body",
    "comments",
    "review_comments",
    "review_text",
    "commit_messages",
    "patches",
    "logs",
    "workflow_artifacts",
    "check_annotations",
    "source_code",
    "user_profile",
    "credentials",
    "raw_source_payload",
    "raw_source_text",
]


def _canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8")).hexdigest()


def _reference_key(reference: dict[str, Any]) -> tuple[str, str, str, str, str]:
    return (
        str(reference.get("provider", "")),
        str(reference.get("resource_type", "")),
        str(reference.get("resource_id", "")),
        str(reference.get("object_type", "")),
        str(reference.get("object_id", "")),
    )


def _record_key(record: dict[str, Any]) -> tuple[str, str, str, str, str]:
    source = record.get("source", {})
    return (
        str(source.get("provider", "")),
        str(source.get("resource_type", "")),
        str(source.get("resource_id", "")),
        str(source.get("object_type", "")),
        str(source.get("object_id", "")),
    )


def _secret_fields(value: Any, path: str = "$") -> list[str]:
    found = []
    if isinstance(value, str):
        if any(pattern.search(value) for pattern in SECRET_PATTERNS):
            found.append(path)
    elif isinstance(value, dict):
        for key, child in value.items():
            found.extend(_secret_fields(child, f"{path}.{key}"))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            found.extend(_secret_fields(child, f"{path}[{index}]"))
    return found


def _sanitize_text(value: Any, path: str, privacy: dict[str, Any]) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        return str(value)
    if any(pattern.search(value) for pattern in SECRET_PATTERNS):
        privacy["secret_detected"] = True
        privacy["redacted_fields"].append(path)
        return None
    sanitized = value
    redactions = 0
    for pattern, replacement in (
        (EMAIL_PATTERN, "[REDACTED_EMAIL]"),
        (PHONE_PATTERN, "[REDACTED_PHONE]"),
        (IP_PATTERN, "[REDACTED_IP]"),
    ):
        sanitized, count = pattern.subn(replacement, sanitized)
        redactions += count
    if redactions:
        privacy["personal_data_redacted_count"] += redactions
        privacy["redacted_fields"].append(path)
    return sanitized


def _sanitize_level(value: dict[str, Any] | None, path: str, privacy: dict[str, Any]) -> dict[str, Any] | None:
    if not isinstance(value, dict):
        return None
    return {
        "level": _sanitize_text(value.get("level"), f"{path}.level", privacy),
        "rationale": _sanitize_text(value.get("rationale"), f"{path}.rationale", privacy),
    }


def _record_attribution(record: dict[str, Any], project_id: str) -> str:
    attribution = record.get("attribution", {})
    state = attribution.get("state", "unattributed")
    project_ids = attribution.get("project_ids", [])
    if state in {"project_specific", "shared"} and project_id in project_ids:
        return state
    return "unattributed"


def _record_freshness(record: dict[str, Any], assessment_at: str) -> dict[str, Any]:
    """Use the shared versioned policy; never infer freshness from capture time alone."""
    return assess_record_freshness(record, assessment_at)


def _resolve_references(
    references: list[dict[str, Any]],
    declared_ids: list[str],
    records: dict[str, dict[str, Any]],
    project_id: str,
    assessment_at: str,
) -> tuple[list[dict[str, Any]], list[str], list[str]]:
    declared_by_key: dict[tuple[str, str, str, str, str], list[str]] = {}
    unmatched_declared: list[str] = []
    for evidence_id in declared_ids:
        record = records.get(evidence_id)
        if record is None:
            unmatched_declared.append(evidence_id)
            continue
        declared_by_key.setdefault(_record_key(record), []).append(evidence_id)

    resolved_ids: list[str] = []
    reference_results: list[dict[str, Any]] = []

    for reference in references:
        key = _reference_key(reference)
        declared_matches = declared_by_key.get(key, [])
        record = None
        evidence_id = None
        resolution_method = "unresolved"
        status = "unresolved"
        if len(declared_matches) == 1:
            evidence_id = declared_matches[0]
            record = records.get(evidence_id)
            resolution_method = "declared_evidence_id"
            status = "resolved"
        elif len(declared_matches) > 1:
            resolution_method = "ambiguous_declared_ids"
            status = "ambiguous"
        else:
            candidates = [
                (candidate_id, candidate)
                for candidate_id, candidate in records.items()
                if _record_key(candidate) == key
                and candidate.get("evidence_class") == "source_observed"
                and _record_attribution(candidate, project_id) in {"project_specific", "shared"}
            ]
            if len(candidates) == 1:
                evidence_id, record = candidates[0]
                resolution_method = "exact_source_locator"
                status = "matched_not_declared"
            elif len(candidates) > 1:
                resolution_method = "ambiguous_source_locator"
                status = "ambiguous"

        attribution_state = _record_attribution(record, project_id) if record else "unattributed"
        freshness_assessment = _record_freshness(record, assessment_at) if record else {
            "state": "not_assessed",
            "reason": "evidence_record_unresolved",
            "threshold_days": None,
        }
        freshness_state = freshness_assessment["state"]
        ledger_freshness_state = record.get("attribution", {}).get("freshness_state", "not_assessed") if record else "not_assessed"
        if record and attribution_state in {"project_specific", "shared"}:
            resolved_ids.append(evidence_id)
        elif record:
            status = "unattributed"
            resolution_method = "attribution_rejected"
        reference_results.append({
            **reference,
            "declared_evidence_id": declared_matches[0] if len(declared_matches) == 1 else None,
            "resolved_evidence_id": evidence_id if status in {"resolved", "matched_not_declared"} and attribution_state != "unattributed" else None,
            "resolution_method": resolution_method,
            "status": status,
            "attribution_state": attribution_state,
            "ledger_freshness_state": ledger_freshness_state,
            "freshness_state": freshness_state,
            "freshness_assessment": {
                "policy_version": FRESHNESS_POLICY_VERSION,
                **freshness_assessment,
            },
        })

    mapped_declared = {
        item["declared_evidence_id"]
        for item in reference_results
        if item.get("declared_evidence_id")
    }
    for evidence_id in declared_ids:
        if evidence_id not in mapped_declared and evidence_id not in unmatched_declared:
            unmatched_declared.append(evidence_id)

    return reference_results, sorted(set(resolved_ids)), sorted(set(unmatched_declared))


def _aggregate_freshness(states: list[str]) -> str:
    if not states:
        return "unknown"
    if "stale" in states:
        return "stale"
    if "not_assessed" in states:
        return "not_assessed"
    if all(state == "current" for state in states):
        return "current"
    if all(state == "unknown" for state in states):
        return "unknown"
    return "mixed"


def _aggregate_attribution(states: list[str]) -> str:
    if not states:
        return "unattributed"
    if "unattributed" in states:
        return "partial"
    if "project_specific" in states and "shared" in states:
        return "mixed"
    if "shared" in states:
        return "shared"
    return "project_specific"


def _build_evidence_request(snapshot: dict[str, Any], reason_codes: list[str]) -> dict[str, Any]:
    evidence = snapshot["evidence"]
    source_requirements = []
    for reference in evidence["references"]:
        if (
            reference["status"] != "resolved"
            or reference["freshness_state"] in {"not_assessed", "stale", "unknown"}
            or (reference["relationship"] == "contradicts" and "contradictory_evidence_requires_review" in reason_codes)
        ):
            source_requirements.append({
                "provider": reference["provider"],
                "resource_type": reference["resource_type"],
                "resource_id": reference["resource_id"],
                "object_type": reference["object_type"],
                "object_id": reference["object_id"],
                "observed_at": reference["observed_at"],
                "relationship": reference["relationship"],
                "reason_codes": sorted(set(reason_codes)),
            })
    if not source_requirements and reason_codes:
        source_requirements = [{
            "provider": "unspecified",
            "resource_type": "objective_evidence",
            "resource_id": snapshot["project_id"],
            "object_type": "evidence_gap",
            "object_id": snapshot["objective_id"],
            "observed_at": snapshot["captured_at"],
            "relationship": "supports",
            "reason_codes": sorted(set(reason_codes)),
        }]
    questions = []
    if "evidence_reference_incomplete" in reason_codes:
        questions.append("Confirm the Evidence Ledger ID for every objective-linked source locator, or explicitly exclude the locator.")
    if any(code.startswith("freshness_") for code in reason_codes):
        questions.append("Refresh or provide valid source timestamps for the affected evidence locators so the shared freshness policy can assess them.")
    if "contradictory_evidence_requires_review" in reason_codes:
        questions.append("Review the supporting and contradicting records together and document the decision-relevant distinction.")
    if "evidence_attribution_incomplete" in reason_codes:
        questions.append("Resolve project and objective attribution for every referenced source record.")
    if "personal_data_redacted" in reason_codes:
        questions.append("Review the redacted structured context and confirm that the remaining fields still express the intended objective.")
    request = {
        "project_id": snapshot["project_id"],
        "objective_id": snapshot["objective_id"],
        "question": " ".join(questions),
        "source_requirements": source_requirements,
        "time_window": snapshot["observation_window"],
        "expected_discriminating_result": (
            "Each retained supporting and contradicting locator has an owner-declared Evidence ID that resolves to exactly one project-attributed "
            "Evidence Ledger record and is current under the shared versioned freshness policy; contradictions remain explicitly classified."
        ),
        "decision_impact": (
            "Until these gaps are resolved, this semantic context remains partial and cannot "
            "support a consequential claim or authorize an action."
        ),
        "reassessment_trigger": (
            "Re-run extraction after the owner updates the structured observation or the source "
            "evidence is re-collected with valid source timestamps."
        ),
        "terminal_rule": (
            "Do not repeat unchanged collection; retain the partial state until new qualifying "
            "evidence or owner clarification arrives."
        ),
        "owner_role": snapshot["privacy_audit"]["owner_role"],
    }
    request["request_id"] = "semantic-context-evidence-request:sha256:" + _digest(request)
    return request


def extract_semantic_context(
    root: Path,
    project_registry: dict[str, Any],
    evidence_ledger: dict[str, Any],
    assessment_at: str,
) -> dict[str, Any]:
    """Extract only validated owner-declared context; never mine repository activity."""
    observation_dir = root / "data" / "human-observations"
    records = {
        item.get("evidence_id"): item
        for item in evidence_ledger.get("records", [])
        if isinstance(item, dict) and isinstance(item.get("evidence_id"), str)
    }
    snapshots: list[dict[str, Any]] = []
    evidence_requests: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    registry_additions: list[dict[str, Any]] = []

    for path in sorted(observation_dir.glob("*.json")) if observation_dir.exists() else []:
        try:
            observation = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            rejected.append({
                "observation_id": path.stem,
                "project_id": None,
                "objective_id": None,
                "reason_codes": ["invalid_observation_json"],
            })
            continue

        observation_id = observation.get("observation_id", path.stem)
        project_id = observation.get("project_id")
        objective_id = observation.get("objective_id")
        if _secret_fields(observation):
            rejected.append({
                "observation_id": observation_id,
                "project_id": project_id,
                "objective_id": objective_id,
                "reason_codes": ["secret_pattern_detected"],
            })
            continue
        schema_errors = validate_observation(observation)
        registry_errors = validate_observation_against_registry(observation, project_registry)
        if schema_errors or registry_errors:
            rejected.append({
                "observation_id": observation_id,
                "project_id": project_id,
                "objective_id": objective_id,
                "reason_codes": sorted({
                    "observation_schema_invalid" if schema_errors else "",
                    "observation_registry_invalid" if registry_errors else "",
                } - {""}),
            })
            continue

        privacy = {
            "secret_detected": False,
            "personal_data_redacted_count": 0,
            "redacted_fields": [],
        }
        def clean(value: Any, field: str) -> str | None:
            return _sanitize_text(value, field, privacy)

        symptom = observation["symptom"]
        problem_statement = clean(symptom["statement"], "symptom.statement")
        observed_effect = clean(symptom["observed_effect"], "symptom.observed_effect")
        purpose = clean(observation["privacy_attestation"]["purpose"], "privacy_attestation.purpose")
        proposed_constraint = clean(observation.get("proposed_constraint"), "proposed_constraint")
        causal_mechanism = clean(observation.get("causal_mechanism"), "causal_mechanism")
        predicted_implication = clean(observation.get("predicted_implication"), "predicted_implication")
        decision_implication = clean(observation.get("decision_implication"), "decision_implication")
        assumptions_unknowns = [
            clean(item, f"assumptions_unknowns[{index}]")
            for index, item in enumerate(observation.get("assumptions_unknowns", []))
        ]
        limitations = [
            clean(item, f"limitations[{index}]")
            for index, item in enumerate(observation.get("limitations", []))
        ]
        alternatives = [
            {
                "explanation": clean(item["explanation"], f"alternative_explanations[{index}].explanation"),
                "distinguishing_evidence": clean(item["distinguishing_evidence"], f"alternative_explanations[{index}].distinguishing_evidence"),
            }
            for index, item in enumerate(observation.get("alternative_explanations", []))
        ]
        falsification = observation.get("falsification_test", {})
        falsification_test = {
            "measure": clean(falsification.get("measure"), "falsification_test.measure"),
            "baseline": clean(falsification.get("baseline"), "falsification_test.baseline"),
            "cohort": clean(falsification.get("cohort"), "falsification_test.cohort"),
            "evaluation_horizon": clean(falsification.get("evaluation_horizon"), "falsification_test.evaluation_horizon"),
            "strengthens_if": clean(falsification.get("strengthens_if"), "falsification_test.strengthens_if"),
            "weakens_if": clean(falsification.get("weakens_if"), "falsification_test.weakens_if"),
            "owner_role": observation.get("author", {}).get("role"),
        }
        severity = _sanitize_level(observation.get("severity"), "severity", privacy)
        leverage = _sanitize_level(observation.get("leverage"), "leverage", privacy)
        reversibility = _sanitize_level(observation.get("reversibility"), "reversibility", privacy)
        uncertainty = _sanitize_level(observation.get("uncertainty"), "uncertainty", privacy)
        if privacy["secret_detected"]:
            rejected.append({
                "observation_id": observation_id,
                "project_id": project_id,
                "objective_id": objective_id,
                "reason_codes": ["secret_pattern_detected"],
            })
            continue

        supporting_refs, supporting_resolved, supporting_unmatched = _resolve_references(
            observation.get("supporting_references", []),
            observation.get("supporting_evidence_ids", []),
            records,
            project_id,
            assessment_at,
        )
        contradicting_refs, contradicting_resolved, contradicting_unmatched = _resolve_references(
            observation.get("contradicting_references", []),
            observation.get("contradicting_evidence_ids", []),
            records,
            project_id,
            assessment_at,
        )
        reference_results = supporting_refs + contradicting_refs
        observation_records = [
            record for record in records.values()
            if record.get("evidence_class") == "human_reported"
            and record.get("payload", {}).get("observation_id") == observation_id
            and _record_attribution(record, project_id) == "project_specific"
        ]
        observation_evidence_id = observation_records[0]["evidence_id"] if len(observation_records) == 1 else None
        observation_report_freshness_assessment = (
            _record_freshness(observation_records[0], assessment_at)
            if len(observation_records) == 1
            else {"state": "not_assessed", "reason": "human_observation_evidence_record_missing", "threshold_days": None}
        )
        freshness_state = _aggregate_freshness([item["freshness_state"] for item in reference_results])
        attribution_state = _aggregate_attribution([item["attribution_state"] for item in reference_results])
        contradiction_state = "present" if contradicting_refs or contradicting_resolved else "none_reported"
        all_refs = supporting_refs + contradicting_refs
        reference_complete = all(item["status"] == "resolved" for item in all_refs)
        declared_complete = not supporting_unmatched and not contradicting_unmatched
        observation_provenance_complete = observation_evidence_id is not None
        completeness_state = (
            "complete"
            if all_refs and reference_complete and declared_complete and observation_provenance_complete
            else "partial" if all_refs or observation.get("supporting_evidence_ids") or observation_evidence_id
            else "missing"
        )

        reason_codes = []
        if not reference_complete or not declared_complete or not observation_provenance_complete:
            reason_codes.append("evidence_reference_incomplete")
        if freshness_state != "current":
            reason_codes.append({
                "stale": "freshness_stale",
                "not_assessed": "freshness_not_assessed",
                "mixed": "freshness_mixed",
                "unknown": "freshness_unknown",
            }.get(freshness_state, "freshness_unknown"))
        if attribution_state not in {"project_specific", "shared"}:
            reason_codes.append("evidence_attribution_incomplete")
        if contradiction_state == "present":
            reason_codes.append("contradictory_evidence_requires_review")
        if privacy["personal_data_redacted_count"]:
            reason_codes.append("personal_data_redacted")
        status = "accepted" if not reason_codes else "partial"

        constraints = [
            item for item in [proposed_constraint, *assumptions_unknowns, *limitations]
            if item
        ]
        privacy_audit = {
            "contract_version": "openstrategist-semantic-context-v1",
            "raw_source_text_persisted": False,
            "secret_detected": False,
            "personal_data_redacted_count": privacy["personal_data_redacted_count"],
            "redacted_fields": sorted(set(privacy["redacted_fields"])),
            "excluded_fields": EXCLUDED_FIELDS,
            "included_fields": [
                "project_id", "objective_id", "observation_id", "captured_at",
                "observation_window", "author.role", "privacy_attestation.purpose",
                "source_resource_ids", "dimension", "symptom.statement",
                "symptom.observed_effect", "proposed_constraint", "causal_mechanism",
                "predicted_implication", "decision_implication", "severity", "leverage",
                "reversibility", "uncertainty", "assumptions_unknowns", "limitations",
                "alternative_explanations", "falsification_test.measure",
                "falsification_test.baseline", "falsification_test.cohort",
                "falsification_test.evaluation_horizon", "falsification_test.strengthens_if",
                "falsification_test.weakens_if", "supporting_references",
                "contradicting_references", "supporting_evidence_ids",
                "contradicting_evidence_ids",
            ],
            "owner_role": observation.get("author", {}).get("role", "project_owner"),
        }
        evidence = {
            "observation_evidence_id": observation_evidence_id,
            "declared_supporting_evidence_ids": observation.get("supporting_evidence_ids", []),
            "declared_contradicting_evidence_ids": observation.get("contradicting_evidence_ids", []),
            "resolved_supporting_evidence_ids": supporting_resolved,
            "resolved_contradicting_evidence_ids": contradicting_resolved,
            "unmatched_declared_evidence_ids": sorted(set(supporting_unmatched + contradicting_unmatched)),
            "references": reference_results,
            "completeness_state": completeness_state,
            "freshness_policy_version": FRESHNESS_POLICY_VERSION,
            "assessment_at": assessment_at,
            "observation_report_freshness_state": observation_report_freshness_assessment["state"],
            "observation_report_freshness_assessment": {
                "policy_version": FRESHNESS_POLICY_VERSION,
                **observation_report_freshness_assessment,
            },
            "freshness_state": freshness_state,
            "attribution_state": attribution_state,
            "contradiction_state": contradiction_state,
        }
        snapshot_body = {
            "schema_version": "1.0",
            "project_id": project_id,
            "objective_id": objective_id,
            "observation_id": observation_id,
            "captured_at": observation["captured_at"],
            "observation_window": observation["observation_window"],
            "status": status,
            "purpose": purpose,
            "problem_statement": problem_statement,
            "observed_effect": observed_effect,
            "constraints": constraints,
            "lifecycle_stage": None,
            "hypothesis_context": {
                "dimension": observation.get("dimension"),
                "support_label": "human_reported_hypothesis",
                "proposed_constraint": proposed_constraint,
                "causal_mechanism": causal_mechanism,
                "predicted_implication": predicted_implication,
                "decision_implication": decision_implication,
                "severity": severity,
                "leverage": leverage,
                "reversibility": reversibility,
                "uncertainty": uncertainty,
                "alternative_explanations": alternatives,
                "falsification_test": falsification_test,
                "assumptions_unknowns": assumptions_unknowns,
                "limitations": limitations,
            },
            "evidence": evidence,
            "privacy_audit": privacy_audit,
            "provenance": {
                "kind": "human_declared",
                "reference": observation_id,
                "evidence_id": observation_evidence_id,
                "source_resource_ids": observation.get("source_resource_ids", []),
            },
        }
        snapshot_digest = _digest(snapshot_body)
        snapshot = {
            **snapshot_body,
            "snapshot_id": "semantic-context:sha256:" + snapshot_digest,
            "content_digest": "sha256:" + snapshot_digest,
        }
        snapshots.append(snapshot)

        if status == "partial":
            request = _build_evidence_request(snapshot, reason_codes)
            request["owner_role"] = privacy_audit["owner_role"]
            request["request_id"] = "semantic-context-evidence-request:sha256:" + _digest({
                key: value for key, value in request.items() if key != "request_id"
            })
            evidence_requests.append(request)
        else:
            registry_additions.append({
                "project_id": project_id,
                "snapshot": {
                    "snapshot_id": snapshot["snapshot_id"],
                    "captured_at": snapshot["captured_at"],
                    "purpose": snapshot["purpose"],
                    "problem_statement": snapshot["problem_statement"],
                    "constraints": snapshot["constraints"],
                    "lifecycle_stage": snapshot["lifecycle_stage"],
                    "provenance": {
                        "kind": "human_declared",
                        "reference": observation_id,
                    },
                },
            })

    summary = {
        "accepted_snapshot_count": sum(item["status"] == "accepted" for item in snapshots),
        "partial_snapshot_count": sum(item["status"] == "partial" for item in snapshots),
        "rejected_observation_count": len(rejected),
        "evidence_request_count": len(evidence_requests),
        "raw_source_text_persisted": False,
    }
    report = {
        "schema_version": "1.0",
        "snapshots": snapshots,
        "evidence_requests": evidence_requests,
        "rejected_observations": rejected,
        "registry_additions": registry_additions,
        "summary": summary,
    }
    format_checker = FormatChecker()
    schema_resources = []
    for filename, values in (
        ("semantic-context-snapshot-v1.schema.json", snapshots),
        ("semantic-context-evidence-request-v1.schema.json", evidence_requests),
    ):
        schema = json.loads((ROOT / "schemas" / filename).read_text(encoding="utf-8"))
        validator = Draft202012Validator(schema, format_checker=format_checker)
        for value in values:
            validator.validate(value)
        if schema.get("$id"):
            schema_resources.append((schema["$id"], Resource.from_contents(schema)))
    report_schema = json.loads(
        (ROOT / "schemas" / "semantic-context-extraction-v1.schema.json").read_text(encoding="utf-8")
    )
    local_registry = Registry().with_resources(schema_resources)
    Draft202012Validator(
        report_schema,
        registry=local_registry,
        format_checker=format_checker,
    ).validate(report)
    return report
