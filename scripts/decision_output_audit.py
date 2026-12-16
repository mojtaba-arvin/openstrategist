"""End-to-end evidence-to-claim-to-hypothesis-to-option traceability audit."""
from __future__ import annotations

from typing import Any


EXPLICIT_NON_EVIDENCE_LABELS = {"assumption", "model_inference", "unknown"}
SAFE_NO_HYPOTHESIS_OPTIONS = {"gather_evidence", "defer", "no_action", "clarify_objective"}
ACTION_OPTIONS = {"intervention", "reversible_experiment"}


def audit_decision_outputs(
    pra_run: dict[str, Any],
    sbd_runs: list[dict[str, Any]],
    nba_proposals: list[dict[str, Any]],
    evidence_ledger: dict[str, Any],
    decision_claims: dict[str, Any],
) -> dict[str, Any]:
    """Return a deterministic audit; never converts missing references into support."""
    issues: list[dict[str, str]] = []
    records = {
        item.get("evidence_id"): item
        for item in evidence_ledger.get("records", [])
        if isinstance(item, dict) and isinstance(item.get("evidence_id"), str)
    }
    hypotheses: dict[str, dict[str, Any]] = {}
    project_hypotheses: dict[str, set[str]] = {}
    sbd_project_ids: set[str] = set()
    nba_project_ids: set[str] = set()
    counts = {
        "pra_dimension_count": 0,
        "decision_claim_count": 0,
        "sbd_candidate_count": 0,
        "nba_proposal_count": 0,
        "evidence_reference_count": 0,
        "unresolved_reference_count": 0,
        "unlabeled_claim_count": 0,
        "blocked_claim_count": 0,
    }

    def add(code: str, path: str) -> None:
        issues.append({"code": code, "path": path})

    def check_evidence_id(evidence_id: Any, path: str) -> dict[str, Any] | None:
        counts["evidence_reference_count"] += 1
        if not isinstance(evidence_id, str) or not evidence_id:
            counts["unresolved_reference_count"] += 1
            add("invalid_evidence_reference", path)
            return None
        record = records.get(evidence_id)
        if record is None:
            counts["unresolved_reference_count"] += 1
            add("unresolved_evidence_reference", path)
        return record

    def check_evidence_list(values: Any, path: str) -> None:
        if not isinstance(values, list):
            add("evidence_reference_list_missing", path)
            return
        for index, evidence_id in enumerate(values):
            check_evidence_id(evidence_id, f"{path}[{index}]")

    for assessment_index, assessment in enumerate(pra_run.get("assessments", [])):
        subject = assessment.get("subject", {})
        subject_id = subject.get("project_id") or subject.get("subject_id") or "unknown-subject"
        for dimension_index, dimension in enumerate(assessment.get("dimensions", [])):
            counts["pra_dimension_count"] += 1
            path = f"pra_run.assessments[{assessment_index}].dimensions[{dimension_index}]"
            label = dimension.get("support_label")
            evidence_ids = dimension.get("evidence_ids", [])
            inferred_ids = dimension.get("model_inferred_evidence_ids", [])
            check_evidence_list(evidence_ids, f"{path}.evidence_ids")
            check_evidence_list(inferred_ids, f"{path}.model_inferred_evidence_ids")
            if dimension.get("claim") and not evidence_ids and not inferred_ids and label not in EXPLICIT_NON_EVIDENCE_LABELS:
                counts["unlabeled_claim_count"] += 1
                add("pra_claim_without_evidence_or_explicit_label", path)
            if label not in {"unknown", "partially_evidenced", "evidence_supported", "contradicted", "assumption", "model_inference"}:
                add("unknown_pra_support_label", f"{path}.support_label")
            for index, evidence_id in enumerate(inferred_ids):
                record = records.get(evidence_id) if isinstance(evidence_id, str) else None
                if record and record.get("evidence_class") != "model_inferred":
                    add("model_inference_label_mismatch", f"{path}.model_inferred_evidence_ids[{index}]")

    claim_ids: set[str] = set()
    for claim_index, claim in enumerate(decision_claims.get("claims", [])):
        counts["decision_claim_count"] += 1
        path = f"decision_claims.claims[{claim_index}]"
        claim_id = claim.get("claim_id")
        if not isinstance(claim_id, str) or not claim_id or claim_id in claim_ids:
            add("missing_or_duplicate_claim_id", f"{path}.claim_id")
        else:
            claim_ids.add(claim_id)
        evidence_ids = claim.get("evidence_ids", [])
        check_evidence_list(evidence_ids, f"{path}.evidence_ids")
        label = claim.get("support_label")
        status = claim.get("traceability_status")
        if status == "blocked":
            counts["blocked_claim_count"] += 1
            if label not in EXPLICIT_NON_EVIDENCE_LABELS:
                add("decision_claim_blocked", path)
        if not evidence_ids and label not in EXPLICIT_NON_EVIDENCE_LABELS:
            counts["unlabeled_claim_count"] += 1
            add("decision_claim_without_evidence_or_explicit_label", path)
        if status not in {"captured", "reconstructed", "explicitly_labeled"} and label not in EXPLICIT_NON_EVIDENCE_LABELS:
            add("decision_claim_not_traceable", f"{path}.traceability_status")

    for run_index, sbd_run in enumerate(sbd_runs):
        project_id = sbd_run.get("inputs", {}).get("project_id")
        if isinstance(project_id, str):
            sbd_project_ids.add(project_id)
        for candidate_index, candidate in enumerate(sbd_run.get("candidates", [])):
            counts["sbd_candidate_count"] += 1
            path = f"sbd_runs[{run_index}].candidates[{candidate_index}]"
            hypothesis_id = candidate.get("hypothesis_id")
            if not isinstance(hypothesis_id, str) or not hypothesis_id or hypothesis_id in hypotheses:
                add("missing_or_duplicate_hypothesis_id", f"{path}.hypothesis_id")
            else:
                hypotheses[hypothesis_id] = candidate
                project_hypotheses.setdefault(project_id, set()).add(hypothesis_id)
            if candidate.get("project_id") != project_id:
                add("hypothesis_project_mismatch", path)
            supporting = candidate.get("supporting_evidence", [])
            if not supporting:
                add("hypothesis_without_supporting_evidence", f"{path}.supporting_evidence")
            for group_name in ("supporting_evidence", "contradicting_evidence"):
                for reference_index, reference in enumerate(candidate.get(group_name, [])):
                    ref_path = f"{path}.{group_name}[{reference_index}]"
                    record = check_evidence_id(reference.get("evidence_id"), f"{ref_path}.evidence_id")
                    if record is None:
                        continue
                    if reference.get("evidence_class") != record.get("evidence_class"):
                        add("evidence_class_mismatch", f"{ref_path}.evidence_class")
                    if reference.get("evidence_class") == "model_inferred":
                        add("model_inference_used_as_source_evidence", ref_path)
                    expected_attribution = reference.get("attribution_state")
                    actual_attribution = record.get("attribution", {}).get("state")
                    if expected_attribution != actual_attribution:
                        add("evidence_attribution_mismatch", f"{ref_path}.attribution_state")
                    if expected_attribution in {"project_specific", "shared"}:
                        if project_id not in record.get("attribution", {}).get("project_ids", []):
                            add("evidence_not_attributed_to_hypothesis_project", ref_path)
            for edge_index, edge in enumerate(candidate.get("causal_map", [])):
                edge_path = f"{path}.causal_map[{edge_index}]"
                edge_type = edge.get("edge_type")
                if edge_type == "observed":
                    if not edge.get("evidence_ids"):
                        add("observed_causal_edge_without_evidence", edge_path)
                    check_evidence_list(edge.get("evidence_ids", []), f"{edge_path}.evidence_ids")
                elif edge_type in {"hypothesized", "model_inferred"}:
                    if not edge.get("from") or not edge.get("to"):
                        add("unlabeled_inference_edge", edge_path)
                    check_evidence_list(edge.get("evidence_ids", []), f"{edge_path}.evidence_ids")
                else:
                    add("unknown_causal_edge_type", f"{edge_path}.edge_type")
            if not candidate.get("alternatives"):
                add("hypothesis_without_competing_explanation", f"{path}.alternatives")
            for alternative_index, alternative in enumerate(candidate.get("alternatives", [])):
                alt_path = f"{path}.alternatives[{alternative_index}]"
                if not alternative.get("explanation") or not alternative.get("distinguishing_evidence"):
                    add("incomplete_competing_explanation", alt_path)
            falsification = candidate.get("falsification_test", {})
            required_falsification_fields = (
                "measure", "baseline", "cohort", "evaluation_horizon", "owner",
                "strengthens_if", "weakens_if", "authorization_required",
            )
            for field in required_falsification_fields:
                if field not in falsification or falsification[field] in (None, ""):
                    add("incomplete_falsification_test", f"{path}.falsification_test.{field}")
            if not isinstance(candidate.get("uncertainty"), dict) or not candidate["uncertainty"].get("rationale"):
                add("hypothesis_uncertainty_not_explained", f"{path}.uncertainty")

    for proposal_index, proposal in enumerate(nba_proposals):
        counts["nba_proposal_count"] += 1
        path = f"nba_proposals[{proposal_index}]"
        project_id = proposal.get("project_id")
        if isinstance(project_id, str):
            nba_project_ids.add(project_id)
        upstream = proposal.get("upstream", {})
        check_evidence_list(upstream.get("evidence_ids", []), f"{path}.upstream.evidence_ids")
        check_evidence_list(upstream.get("bottleneck_signal_evidence_ids", []), f"{path}.upstream.bottleneck_signal_evidence_ids")
        option_ids: set[str] = set()
        options = proposal.get("options", [])
        for option_index, option in enumerate(options):
            option_path = f"{path}.options[{option_index}]"
            option_id = option.get("option_id")
            if not isinstance(option_id, str) or not option_id or option_id in option_ids:
                add("missing_or_duplicate_option_id", f"{option_path}.option_id")
            else:
                option_ids.add(option_id)
            check_evidence_list(option.get("evidence_basis", []), f"{option_path}.evidence_basis")
            target_ids = option.get("target_hypothesis_ids", [])
            for target_index, hypothesis_id in enumerate(target_ids):
                if hypothesis_id not in hypotheses or hypothesis_id not in project_hypotheses.get(project_id, set()):
                    add("unresolved_option_hypothesis", f"{option_path}.target_hypothesis_ids[{target_index}]")
            option_type = option.get("option_type")
            if option_type in ACTION_OPTIONS:
                if not target_ids or not option.get("evidence_basis"):
                    add("action_option_without_hypothesis_or_evidence", option_path)
            if option_type == "falsification_test" and not target_ids:
                add("falsification_option_without_hypothesis", option_path)
            for field in ("rationale", "expected_mechanism", "expected_outcome", "risks", "stop_change_conditions"):
                if not option.get(field):
                    add("incomplete_decision_option", f"{option_path}.{field}")
        recommended = proposal.get("recommended_option_id")
        if recommended is not None and recommended not in option_ids:
            add("unresolved_recommended_option", f"{path}.recommended_option_id")
        if not project_hypotheses.get(project_id):
            option_types = {option.get("option_type") for option in options}
            if "no_action" not in option_types:
                add("no_action_option_missing_without_hypothesis", f"{path}.options")
            if option_types.intersection(ACTION_OPTIONS | {"falsification_test"}):
                add("action_option_present_without_hypothesis", f"{path}.options")
            if recommended is not None:
                selected = next((option for option in options if option.get("option_id") == recommended), None)
                if selected and selected.get("option_type") not in SAFE_NO_HYPOTHESIS_OPTIONS:
                    add("unsafe_recommendation_without_hypothesis", f"{path}.recommended_option_id")
        if not isinstance(proposal.get("human_boundary"), str) or not proposal.get("human_boundary").strip():
            add("missing_human_boundary", f"{path}.human_boundary")
        authorization = proposal.get("execution_authorization")
        if authorization is not None:
            for field in ("authorization_id", "authorized_by", "authorized_at", "scope", "action"):
                if not authorization.get(field):
                    add("incomplete_execution_authorization", f"{path}.execution_authorization.{field}")
        if not proposal.get("problem_statement"):
            add("missing_proposal_problem_statement", f"{path}.problem_statement")

    for project_id in sorted(sbd_project_ids - nba_project_ids):
        add("nba_proposal_missing_for_sbd_project", f"sbd_runs.project_id:{project_id}")
    summary = decision_claims.get("summary", {})
    if summary.get("blocked_claim_count", 0) != counts["blocked_claim_count"]:
        add("blocked_claim_summary_mismatch", "decision_claims.summary.blocked_claim_count")
    status = "passed" if not issues else "failed"
    return {
        "schema_version": "1.0",
        "status": status,
        "summary": {
            **counts,
            "unique_evidence_count": len(records),
            "traceability_ratio": summary.get("traceability_ratio"),
        },
        "issues": sorted(issues, key=lambda item: (item["code"], item["path"])),
    }
