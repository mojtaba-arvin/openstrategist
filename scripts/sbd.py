"""Generate bounded, falsifiable bottleneck hypotheses without inferring causes from activity."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

try:
    from scripts.evidence_ledger import build_ledger, digest
    from scripts.project_registry import validate_registry
    from scripts.freshness import assess_record_freshness, FRESHNESS_POLICY_VERSION
    from scripts.evidence_ledger_storage import load_evidence_ledger
except ModuleNotFoundError:
    from evidence_ledger import build_ledger, digest
    from project_registry import validate_registry
    from freshness import assess_record_freshness, FRESHNESS_POLICY_VERSION
    from evidence_ledger_storage import load_evidence_ledger

ROOT = Path(__file__).resolve().parents[1]
SBD_SCHEMA = ROOT / "schemas" / "sbd-run-v1.schema.json"
PRA_SCHEMA = ROOT / "schemas" / "pra-run-v1.schema.json"
ALLOWED_CLASSES = {"source_observed", "external_observed", "human_reported"}
LEVELS = {"low": 1, "moderate": 2, "high": 3}
REVERSIBILITY = {"hard_to_reverse": 1, "costly_to_reverse": 2, "easy_to_reverse": 3}


class SBDError(ValueError):
    """Raised when SBD inputs or evidence links are invalid."""


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise SBDError(f"{path}: invalid JSON ({type(exc).__name__})") from None
    if not isinstance(value, dict):
        raise SBDError(f"{path}: expected a JSON object")
    return value


def _validate(value: dict[str, Any], schema_path: Path, label: str) -> None:
    schema = _load(schema_path)
    Draft202012Validator.check_schema(schema)
    errors = list(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(value))
    if errors:
        raise SBDError(f"{label} schema validation failed: {errors[0].message}")


def _source_id(record: dict[str, Any]) -> str:
    source = record["source"]
    return f"{source['provider']}:{source['resource_type']}:{source['resource_id']}"


def _evidence_reference(record: dict[str, Any], claim: str, field: str) -> dict[str, Any]:
    return {
        "evidence_id": record["evidence_id"],
        field: claim,
        "evidence_class": record["evidence_class"],
        "source_resource_id": _source_id(record),
        "coverage_state": record["coverage"]["status"],
        "attribution_state": record["attribution"]["state"],
        "freshness_state": record["attribution"]["freshness_state"],
    }


def _qualitative(value: Any, allowed: set[str], field: str) -> dict[str, str]:
    if not isinstance(value, dict) or value.get("level") not in allowed or not isinstance(value.get("rationale"), str) or not value["rationale"].strip():
        raise SBDError(f"signal requires a qualitative {field}.level and non-empty rationale")
    return {"level": value["level"], "rationale": value["rationale"]}


def _candidate(
    record: dict[str, Any],
    payload: dict[str, Any],
    project_id: str,
    objective_ids: set[str],
    records: dict[str, dict[str, Any]],
    assessment_window: dict[str, Any],
) -> dict[str, Any]:
    required = [
        "objective_id", "dimension", "symptom", "proposed_constraint", "causal_mechanism",
        "alternative_explanations", "predicted_implication", "falsification_test",
        "severity", "leverage", "reversibility", "uncertainty", "decision_implication",
    ]
    missing = [field for field in required if field not in payload]
    if missing:
        raise SBDError("missing required signal fields: " + ", ".join(missing))
    objective_id = payload["objective_id"]
    if objective_id not in objective_ids:
        raise SBDError(f"signal references undeclared objective: {objective_id}")
    dimension = payload["dimension"]
    if dimension not in {"value", "product", "engineering", "operational", "sustainability"}:
        raise SBDError("signal dimension is not one of the five strategic dimensions")
    for field in ("symptom", "proposed_constraint", "causal_mechanism", "predicted_implication", "decision_implication"):
        if not isinstance(payload[field], str) or not payload[field].strip():
            raise SBDError(f"signal field {field} must be a non-empty string")
    alternatives = payload["alternative_explanations"]
    if not isinstance(alternatives, list) or not alternatives:
        raise SBDError("at least one alternative explanation is required")
    normalized_alternatives = []
    for item in alternatives:
        if isinstance(item, str):
            explanation, distinguishing = item, "Collect evidence that distinguishes this explanation from the proposed mechanism."
        elif isinstance(item, dict):
            explanation = item.get("explanation")
            distinguishing = item.get("distinguishing_evidence")
        else:
            raise SBDError("alternative explanations must be strings or objects")
        if not isinstance(explanation, str) or not explanation.strip() or not isinstance(distinguishing, str) or not distinguishing.strip():
            raise SBDError("each alternative requires an explanation and distinguishing evidence")
        normalized_alternatives.append({"explanation": explanation, "distinguishing_evidence": distinguishing})

    test = payload["falsification_test"]
    test_fields = ["measure", "cohort", "baseline", "evaluation_horizon", "weakens_if", "strengthens_if"]
    if not isinstance(test, dict) or any(not isinstance(test.get(field), str) or not test[field].strip() for field in test_fields):
        raise SBDError("falsification_test requires measure, cohort, baseline, evaluation_horizon, weakens_if, and strengthens_if")
    falsification_test = {
        **{field: test[field] for field in test_fields},
        "owner": test.get("owner"),
        "authorization_required": True,
    }
    if falsification_test["owner"] is not None and not isinstance(falsification_test["owner"], str):
        raise SBDError("falsification_test.owner must be a string or null")

    support_ids = sorted(set(payload.get("supporting_evidence_ids", [])) | {record["evidence_id"]})
    contradict_ids = sorted(set(payload.get("contradicting_evidence_ids", [])))
    if set(support_ids) & set(contradict_ids):
        raise SBDError("evidence cannot support and contradict the same hypothesis")
    for evidence_id in support_ids + contradict_ids:
        linked = records.get(evidence_id)
        if linked is None:
            raise SBDError(f"signal references unknown evidence: {evidence_id}")
        if linked["evidence_class"] not in ALLOWED_CLASSES or linked["attribution"]["state"] != "project_specific" or linked["attribution"]["project_ids"] != [project_id]:
            raise SBDError(f"signal evidence is not project-specific source evidence: {evidence_id}")
        if linked["attribution"]["freshness_state"] != "current":
            raise SBDError(f"signal evidence is not current under freshness policy v{FRESHNESS_POLICY_VERSION}: {evidence_id}")

    support_claims = payload.get("supporting_evidence_claims", {})
    contradict_claims = payload.get("contradicting_evidence_claims", {})
    if not isinstance(support_claims, dict) or not isinstance(contradict_claims, dict):
        raise SBDError("supporting_evidence_claims and contradicting_evidence_claims must be objects")
    supporting = [
        _evidence_reference(records[item], support_claims.get(item, payload["symptom"] if item == record["evidence_id"] else records[item]["observation_type"]), "claim_supported")
        for item in support_ids
    ]
    contradicting = [
        _evidence_reference(records[item], contradict_claims.get(item, records[item]["observation_type"]), "claim_challenged")
        for item in contradict_ids
    ]
    target_window = payload.get("target_window", assessment_window)
    if not isinstance(target_window, dict) or "start" not in target_window or "end" not in target_window:
        raise SBDError("target_window must declare start and end, which may be null")
    hypothesis_input = {
        "project_id": project_id, "objective_id": objective_id,
        "signal_evidence_id": record["evidence_id"], "protocol_version": "1.0",
    }
    hypothesis_id = "sbd-hypothesis:sha256:" + digest(hypothesis_input)
    cross_links = sorted(set(payload.get("cross_dimension_links", [])))
    return {
        "hypothesis_id": hypothesis_id, "status": "proposed", "project_id": project_id,
        "objective_id": objective_id, "dimension": dimension, "cross_dimension_links": cross_links,
        "observed_symptom": payload["symptom"], "proposed_bottleneck": payload["proposed_constraint"],
        "causal_mechanism": payload["causal_mechanism"],
        "causal_map": [
            {"from": "source observation", "to": "observed symptom", "edge_type": "observed", "evidence_ids": support_ids},
            {"from": "proposed bottleneck", "to": "causal mechanism", "edge_type": "hypothesized", "evidence_ids": []},
            {"from": "causal mechanism", "to": "observed symptom", "edge_type": "hypothesized", "evidence_ids": []},
            {"from": "observed symptom", "to": "declared objective gap", "edge_type": "hypothesized", "evidence_ids": []},
        ],
        "supporting_evidence": supporting, "contradicting_evidence": contradicting,
        "assumptions_unknowns": sorted(set(payload.get("assumptions_unknowns", []))),
        "alternatives": normalized_alternatives, "predicted_implication": payload["predicted_implication"],
        "falsification_test": falsification_test,
        "severity": _qualitative(payload["severity"], LEVELS, "severity"),
        "leverage": _qualitative(payload["leverage"], LEVELS, "leverage"),
        "reversibility": _qualitative(payload["reversibility"], set(REVERSIBILITY), "reversibility"),
        "uncertainty": _qualitative(payload["uncertainty"], LEVELS, "uncertainty"),
        "decision_implication": payload["decision_implication"],
        "target_window": target_window,
    }


def _dominates(left: dict[str, Any], right: dict[str, Any]) -> bool:
    values = []
    for field in ("severity", "leverage"):
        a, b = left[field]["level"], right[field]["level"]
        if a not in LEVELS or b not in LEVELS:
            return False
        values.append((LEVELS[a], LEVELS[b]))
    a, b = left["reversibility"]["level"], right["reversibility"]["level"]
    if a not in REVERSIBILITY or b not in REVERSIBILITY:
        return False
    values.append((REVERSIBILITY[a], REVERSIBILITY[b]))
    a, b = left["uncertainty"]["level"], right["uncertainty"]["level"]
    if a not in LEVELS or b not in LEVELS:
        return False
    values.append((LEVELS[b], LEVELS[a]))
    return all(x >= y for x, y in values) and any(x > y for x, y in values)


def _compare(candidates: list[dict[str, Any]]) -> dict[str, Any]:
    if not candidates:
        return {"result": "no_defensible_hypothesis", "dominance_edges": [], "rationale": "No eligible project-specific, objective-linked bottleneck signal passed the evidence screen."}
    if len(candidates) == 1:
        return {"result": "single_candidate_not_ranked", "dominance_edges": [], "rationale": "A single hypothesis is not a ranking; it remains proposed until its falsification test is performed."}
    evidence_references = [
        item
        for candidate in candidates
        for item in candidate["supporting_evidence"] + candidate["contradicting_evidence"]
    ]
    if any(item["attribution_state"] != "project_specific" for item in evidence_references):
        return {
            "result": "insufficient_evidence_to_rank", "dominance_edges": [],
            "rationale": "At least one candidate evidence record lacks confirmed project-specific attribution; no ranking is emitted.",
        }
    if any(item["freshness_state"] != "current" for item in evidence_references):
        return {
            "result": "insufficient_evidence_to_rank", "dominance_edges": [],
            "rationale": "At least one candidate evidence record is not assessed as current; freshness is insufficient for ranking.",
        }
    comparable = all(
        item["objective_id"] == candidates[0]["objective_id"]
        and item["dimension"] == candidates[0]["dimension"]
        and item["target_window"] == candidates[0]["target_window"]
        for item in candidates
    )
    if not comparable:
        return {"result": "insufficient_evidence_to_rank", "dominance_edges": [], "rationale": "Candidates do not share the same objective and target window."}
    edges = []
    for left in candidates:
        for right in candidates:
            if left["hypothesis_id"] != right["hypothesis_id"] and _dominates(left, right):
                edges.append({
                    "preferred_hypothesis_id": left["hypothesis_id"],
                    "compared_hypothesis_id": right["hypothesis_id"],
                    "rationale": "The first hypothesis is no worse on severity, leverage, reversibility, and uncertainty, and is strictly better on at least one; no aggregate score is used.",
                })
    if edges:
        return {"result": "partial_order", "dominance_edges": edges, "rationale": "Only explicit qualitative dominance relations are shown; incomparable tradeoffs remain unranked."}
    return {"result": "insufficient_evidence_to_rank", "dominance_edges": [], "rationale": "Available qualitative dimensions do not establish a dominance relation; no weighted or aggregate score is calculated."}


def _evidence_request(
    *,
    request_type: str,
    project_id: str,
    objective_id: str | None,
    reason: str,
    minimal_observation: str,
    priority: str,
    decision_question: str,
    required_fields: list[str],
    source_resource_ids: list[str],
    assessment_window: dict[str, Any],
    expected_discriminating_result: str,
    decision_impact: str,
    reassessment_trigger: str,
    terminal_rule: str,
    manual_owner_input_allowed: bool = True,
    gateway_app_read_only_allowed: bool = False,
) -> dict[str, Any]:
    source_ids = sorted(set(source_resource_ids))
    gateway_collection_allowed = (
        gateway_app_read_only_allowed
        and not manual_owner_input_allowed
        and request_type == "capture-objective-linked-bottleneck-signal"
    )
    identity = {
        "request_type": request_type,
        "project_id": project_id,
        "objective_id": objective_id,
        "source_resource_ids": source_ids,
        "required_fields": sorted(set(required_fields)),
    }
    if not manual_owner_input_allowed:
        identity["collection_policy"] = (
            "gateway_app_read_only" if gateway_collection_allowed else "no_manual_owner_input"
        )
    request_id = "evidence-request:sha256:" + digest(identity)

    if manual_owner_input_allowed:
        provider = "human"
        resource_type = "structured_project_observation"
        actor = "Declared decision/evidence owner; otherwise the accountable project maintainer."
        access_mode = "explicit_human_report"
        privacy_boundary = (
            "Submit only the structured observation and its source references. "
            "Do not ingest raw GitHub Issue/PR bodies or comments; any provider-side semantic capture "
            "requires a separately reviewed privacy and retention contract."
        )
    elif gateway_collection_allowed:
        provider = "github"
        resource_type = "repository_metadata_snapshot"
        actor = (
            "Existing owner-installed Gateway App using a per-repository read-only token; "
            "no manual owner input is requested."
        )
        access_mode = "gateway_app_read_only"
        privacy_boundary = (
            "Collect only bounded, allowlisted repository metadata and source references from the exact "
            "pre-registered repository IDs in project_scope. Do not capture raw Issue/PR bodies or comments, "
            "source-file contents, workflow logs, secrets, or personal data; do not write to source repositories "
            "or persist raw source content. Repository activity counts alone are not causal evidence."
        )
    else:
        provider = "none"
        resource_type = "no_permitted_source"
        actor = (
            "No manual owner input or Gateway App collection is permitted for this request; no request will be sent."
        )
        access_mode = "not_available_under_current_policy"
        privacy_boundary = (
            "Do not collect manual owner data or perform external evidence collection. Use only already-persisted "
            "permitted evidence; if none exists, preserve missingness and report inconclusive."
        )

    return {
        "request_id": request_id,
        "reason": reason,
        "minimal_observation": minimal_observation,
        "priority": priority,
        "decision_question": decision_question,
        "project_scope": {
            "project_id": project_id,
            "objective_id": objective_id,
            "source_resource_ids": source_ids,
        },
        "source_requirements": [{
            "provider": provider,
            "resource_type": resource_type,
            "actor": actor,
            "required_fields": sorted(set(required_fields)),
            "access_mode": access_mode,
            "privacy_boundary": privacy_boundary,
        }],
        "time_window": {
            "start": assessment_window.get("start"),
            "end": assessment_window.get("end"),
        },
        "expected_discriminating_result": expected_discriminating_result,
        "decision_impact": decision_impact,
        "reassessment_trigger": reassessment_trigger,
        "terminal_rule": terminal_rule,
    }

def run_sbd(registry: dict[str, Any], ledger: dict[str, Any], pra_run: dict[str, Any], project_id: str, *, manual_owner_input_allowed: bool = True, gateway_app_read_only_allowed: bool = False) -> dict[str, Any]:
    validate_registry(registry)
    _validate(pra_run, PRA_SCHEMA, "PRA run")
    validated_ledger = build_ledger([], project_registry=registry, existing_ledger=ledger)
    if pra_run["inputs"]["registry_digest"] != digest(registry) or pra_run["inputs"]["ledger_digest"] != validated_ledger["ledger_digest"]:
        raise SBDError("PRA run does not match the supplied project registry and evidence ledger")
    projects = {item["project_id"]: item for item in registry["projects"]}
    if project_id not in projects:
        raise SBDError(f"unknown Strategic Project: {project_id}")
    if not any(item["subject"]["type"] == "strategic_project" and item["subject"]["project_id"] == project_id for item in pra_run["assessments"]):
        raise SBDError("PRA run does not contain the requested project assessment")

    project = projects[project_id]
    objective_ids = {item["objective_id"] for item in project["objectives"]}
    assessment_at = pra_run["generated_at"]
    records = {}
    for original in validated_ledger["records"]:
        record = dict(original)
        record["attribution"] = dict(original["attribution"])
        record["attribution"]["freshness_state"] = assess_record_freshness(original, assessment_at)["state"]
        records[record["evidence_id"]] = record
    candidates, rejected, model_hints = [], [], []
    for record in records.values():
        if record["observation_type"] != "bottleneck.signal":
            continue
        if record["evidence_class"] == "model_inferred":
            model_hints.append({"evidence_id": record["evidence_id"], "reason": "Model-inferred material may guide retrieval but is never supporting evidence."})
            continue
        if record["evidence_class"] not in ALLOWED_CLASSES:
            rejected.append({"evidence_id": record["evidence_id"], "reason": "Signal evidence class is not eligible for hypothesis support."})
            continue
        if record["attribution"]["state"] != "project_specific" or record["attribution"]["project_ids"] != [project_id]:
            rejected.append({"evidence_id": record["evidence_id"], "reason": "Signal is not explicitly attributed to this project."})
            continue
        freshness_state = record["attribution"]["freshness_state"]
        if freshness_state != "current":
            rejected.append({
                "evidence_id": record["evidence_id"],
                "reason": f"Signal freshness is {freshness_state} under policy v{FRESHNESS_POLICY_VERSION}; only current evidence can support a proposed bottleneck hypothesis.",
            })
            continue
        if not objective_ids:
            rejected.append({"evidence_id": record["evidence_id"], "reason": "Project has no declared objective; SBD will not manufacture an objective."})
            continue
        try:
            candidates.append(_candidate(record, record["payload"], project_id, objective_ids, records, pra_run["inputs"]["assessment_window"]))
        except SBDError as exc:
            rejected.append({"evidence_id": record["evidence_id"], "reason": str(exc)})

    next_requests = []
    project_source_ids = sorted({
        record["source"]["resource_id"]
        for record in validated_ledger["records"]
        if record["attribution"]["state"] == "project_specific"
        and record["attribution"]["project_ids"] == [project_id]
    } | {
        association["source_resource_id"]
        for association in registry.get("associations", [])
        if association.get("project_id") == project_id
        and isinstance(association.get("source_resource_id"), str)
    })
    request_window = pra_run["inputs"]["assessment_window"]
    signal_fields = [
        "objective_id", "dimension", "symptom", "proposed_constraint", "causal_mechanism",
        "alternative_explanations", "falsification_test", "supporting_evidence_ids",
        "contradicting_evidence_ids",
    ]
    gateway_snapshot_fields = [
        "repository_identity", "declared_objective_reference", "active_work_item_metadata",
        "recent_release_metadata", "workflow_run_conclusions", "branch_and_pr_metadata",
        "source_reference_ids", "observed_at",
    ]
    if not objective_ids:
        next_requests.append(_evidence_request(
            request_type="declare-project-objective",
            project_id=project_id,
            objective_id=None,
            reason="The project has no declared objective or measurable target; no bottleneck can be decision-relevant without one.",
            minimal_observation="A human-declared objective with target, measurement method, population/cohort, and evaluation horizon.",
            priority="high",
            decision_question="Which declared project objective and measurable target should this assessment evaluate?",
            required_fields=["objective_id", "statement", "target", "measurement_method", "population_or_cohort", "evaluation_horizon", "decision_owner"],
            source_resource_ids=project_source_ids,
            assessment_window=request_window,
            expected_discriminating_result="A single owner-approved objective and measurement context are available; otherwise the assessment remains objective-ambiguous.",
            decision_impact="Without this declaration, PRA gaps cannot be tied to a decision and SBD must not rank bottlenecks or propose interventions.",
            reassessment_trigger="Re-run PRA, SBD, and NBA after the approved objective record is added to the registry.",
            terminal_rule="Do not repeat this request unchanged. If no authorized owner declaration is available, retain objective_clarification_required and stop intervention selection.",
            manual_owner_input_allowed=manual_owner_input_allowed,
            gateway_app_read_only_allowed=gateway_app_read_only_allowed,
        ))
    if not candidates and len(objective_ids) > 1:
        next_requests.append(_evidence_request(
            request_type="select-project-objective",
            project_id=project_id,
            objective_id=None,
            reason="The project has multiple active objectives and no objective is selected for this assessment; symptom collection before selection could mix unrelated decision contexts.",
            minimal_observation="An accountable-owner selection of the single objective to assess, including its target, measurement method, cohort, and evaluation horizon.",
            priority="high",
            decision_question="Which one declared objective is the subject of this PRA/SBD/NBA decision?",
            required_fields=["objective_id", "decision_owner", "decision_context"],
            source_resource_ids=project_source_ids,
            assessment_window=request_window,
            expected_discriminating_result="Exactly one declared objective is selected for this assessment; otherwise the decision remains objective-ambiguous.",
            decision_impact="Selecting one objective prevents unrelated symptoms and evidence from being combined into a misleading bottleneck hypothesis.",
            reassessment_trigger="Re-run PRA, SBD, and NBA with the selected objective after the owner decision is recorded.",
            terminal_rule="Do not collect a new symptom or select an intervention while multiple objectives remain unselected; retain objective_clarification_required.",
            manual_owner_input_allowed=manual_owner_input_allowed,
            gateway_app_read_only_allowed=gateway_app_read_only_allowed,
        ))
    if not candidates and len(objective_ids) == 1:
        selected_objective_id = next(iter(objective_ids))
        use_gateway_collection = gateway_app_read_only_allowed and not manual_owner_input_allowed
        next_requests.append(_evidence_request(
            request_type="capture-objective-linked-bottleneck-signal",
            project_id=project_id,
            objective_id=selected_objective_id,
            reason="No eligible objective-linked signal passed attribution and falsifiability checks. Existing GitHub snapshots are metadata and cannot be promoted into a causal bottleneck signal.",
            minimal_observation=(
                "A bounded, sanitized metadata snapshot from the exact registered repository, including the declared objective reference, active work-item metadata, recent release and workflow outcomes, source references, and observation time. Do not infer causality from activity counts."
                if use_gateway_collection
                else "A current project-specific symptom, its link to the declared objective, at least one competing explanation, source references, and a falsification test."
            ),
            priority="medium",
            decision_question=(
                "Does the permitted repository metadata provide objective-linked, falsifiable evidence of a current bottleneck, or must the project remain inconclusive?"
                if use_gateway_collection
                else "What directly observed, current symptom is preventing progress toward the selected objective, and what alternative explanation would distinguish its cause?"
            ),
            required_fields=gateway_snapshot_fields if use_gateway_collection else signal_fields,
            source_resource_ids=project_source_ids,
            assessment_window=request_window,
            expected_discriminating_result=(
                "The snapshot either supplies source-backed objective-linked signals for later falsification review or confirms that the available metadata is insufficient; repository activity alone is not causal evidence."
                if use_gateway_collection
                else "The observation identifies a measurable symptom and at least one alternative with a source-backed result that would strengthen or weaken each explanation."
            ),
            decision_impact="Only a current, project-specific, falsifiable signal may support SBD; otherwise NBA must retain evidence gathering/defer/no-action and must not propose an intervention.",
            reassessment_trigger="Re-run PRA, SBD, and NBA only after the structured observation and referenced source evidence are appended to the canonical Evidence Ledger.",
            terminal_rule="The request identity is stable for the same project/objective/source/field set. If an identical attempt yields no new qualifying evidence, terminate as insufficient evidence rather than issuing another equivalent collection request.",
            manual_owner_input_allowed=manual_owner_input_allowed,
            gateway_app_read_only_allowed=gateway_app_read_only_allowed,
        ))
    if rejected:
        next_requests.append(_evidence_request(
            request_type="repair-rejected-bottleneck-signals",
            project_id=project_id,
            objective_id=next(iter(objective_ids)) if len(objective_ids) == 1 else None,
            reason="One or more candidate signals were rejected because required structure, freshness, or project-specific evidence attribution was missing.",
            minimal_observation="Corrected signal records whose evidence IDs resolve to current, explicitly project-specific source observations and whose required hypothesis fields validate.",
            priority="medium",
            decision_question="Can each rejected signal be repaired with current source evidence and explicit project/objective attribution without changing its underlying meaning?",
            required_fields=["evidence_id", "objective_id", "supporting_evidence_ids", "contradicting_evidence_ids", *signal_fields],
            source_resource_ids=project_source_ids,
            assessment_window=request_window,
            expected_discriminating_result="Every repaired signal either passes the complete attribution/freshness/falsifiability screen or remains explicitly rejected with a field-level reason.",
            decision_impact="Only repaired, eligible records may enter the candidate set; rejected records cannot support a hypothesis or intervention.",
            reassessment_trigger="Re-run SBD after corrected immutable evidence records are appended; do not mutate prior evidence identities.",
            terminal_rule="Do not retry a rejected record without new source evidence or a corrected immutable record. Preserve the rejection reason and stop unchanged retries.",
            manual_owner_input_allowed=manual_owner_input_allowed,
            gateway_app_read_only_allowed=gateway_app_read_only_allowed,
        ))

    inputs = {
        "project_id": project_id, "pra_run_id": pra_run["run_id"],
        "registry_digest": digest(registry), "ledger_digest": validated_ledger["ledger_digest"],
        "assessment_window": pra_run["inputs"]["assessment_window"],
    }
    run_id = "sbd:sha256:" + digest({
        "protocol": "strategic-bottleneck-detection",
        "protocol_version": "1.0",
        **inputs,
        "manual_owner_input_allowed": manual_owner_input_allowed,
        "gateway_app_read_only_allowed": gateway_app_read_only_allowed,
    })
    limitations = []
    if not objective_ids:
        limitations.append("No declared project objective; no bottleneck ranking or intervention hypothesis is defensible.")
    if not validated_ledger["records"]:
        limitations.append("The evidence ledger is empty; absence of evidence is not evidence of a bottleneck.")
    if not candidates:
        limitations.append("No bottleneck hypothesis was generated; repository activity and missing data are not treated as causes.")
    if not manual_owner_input_allowed and not gateway_app_read_only_allowed and not candidates:
        limitations.append("No manual owner input or Gateway App collection path is permitted for this project; preserve missingness and report inconclusive.")
    elif gateway_app_read_only_allowed and not candidates:
        limitations.append("The pre-registered Gate 1 cohort permits bounded sanitized Gateway App read-only metadata collection; metadata alone is not causal evidence, so preserve missingness if no falsifiable objective-linked signal emerges.")
    report = {
        "schema_version": "1.0", "run_id": run_id, "protocol": "strategic-bottleneck-detection",
        "protocol_version": "1.0", "generated_at": pra_run["generated_at"], "inputs": inputs,
        "candidates": candidates, "rejected_signals": rejected, "model_inference_hints": model_hints,
        "comparison": _compare(candidates), "next_evidence_requests": next_requests,
        "human_boundary": (
            "Hypotheses are not decisions or execution permission. Falsification tests and any intervention require a separate accountable human decision and authorization."
            if manual_owner_input_allowed
            else (
                "No manual owner input is requested. For this pre-registered Gate 1 cohort project, the existing Gateway App may collect only bounded, sanitized, read-only repository metadata from the exact registered source IDs. This does not authorize source writes, raw content capture, persistent source content, or P3 intervention by itself. A bounded P3 intervention may proceed only under the frozen v1.2 owner delegation after its exact Measurement Contract, Decision Record, Execution Record, and Gateway preflight are validated; no per-action owner approval is required within that scope."
                if gateway_app_read_only_allowed
                else "No manual owner input or Gateway App collection is requested for this project. If existing permitted evidence is insufficient, preserve missingness and report inconclusive; do not infer a bottleneck or intervene."
            )
        ),
        "limitations": limitations,
    }
    _validate(report, SBD_SCHEMA, "SBD run")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, default=ROOT / "data" / "projects" / "registry.json")
    parser.add_argument("--ledger", type=Path, default=ROOT / "data" / "evidence-ledger" / "ledger.json")
    parser.add_argument("--pra-run", type=Path, required=True)
    parser.add_argument("--project-id", required=True)
    parser.add_argument("--no-manual-owner-input", action="store_true")
    parser.add_argument("--gateway-app-read-only-allowed", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        report = run_sbd(
            _load(args.registry),
            load_evidence_ledger(args.ledger),
            _load(args.pra_run),
            args.project_id,
            manual_owner_input_allowed=not args.no_manual_owner_input,
            gateway_app_read_only_allowed=args.gateway_app_read_only_allowed,
        )
        _validate(report, SBD_SCHEMA, "SBD run")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    except (OSError, SBDError, ValueError) as exc:
        print(json.dumps({"status": "error", "reason": str(exc)}, sort_keys=True))
        return 2
    print(json.dumps({"run_id": report["run_id"], "candidate_count": len(report["candidates"]), "comparison": report["comparison"]["result"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
