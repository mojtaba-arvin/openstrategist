"""Create read-only, evidence-bounded Decision Proposals from PRA and SBD runs."""
from __future__ import annotations

import argparse
import json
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
PROPOSAL_SCHEMA = ROOT / "schemas" / "decision-proposal-v1.schema.json"
PRA_SCHEMA = ROOT / "schemas" / "pra-run-v1.schema.json"
SBD_SCHEMA = ROOT / "schemas" / "sbd-run-v1.schema.json"


class NBAError(ValueError):
    """Raised when proposal inputs or provenance are inconsistent."""


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise NBAError(f"{path}: invalid JSON ({type(exc).__name__})") from None
    if not isinstance(value, dict):
        raise NBAError(f"{path}: expected a JSON object")
    return value


def _load_prior_proposals(path: Path) -> list[dict[str, Any]]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise NBAError(f"{path}: invalid prior-proposals JSON ({type(exc).__name__})") from None
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise NBAError("prior proposals file must contain an array of Decision Proposal objects")
    return value


def _validate(value: dict[str, Any], schema_path: Path, label: str) -> None:
    schema = _load(schema_path)
    Draft202012Validator.check_schema(schema)
    errors = list(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(value))
    if errors:
        error = errors[0]
        instance_path = ".".join(str(part) for part in error.absolute_path) or "$"
        schema_path = ".".join(str(part) for part in error.absolute_schema_path) or "$"
        raise NBAError(
            f"{label} schema validation failed at {instance_path} "
            f"(schema {schema_path}): {error.message}"
        )


def _option(
    option_id: str, option_type: str, label: str, rationale: str, *,
    target_hypothesis_ids: list[str] | None = None,
    expected_mechanism: str,
    evidence_basis: list[str] | None = None,
    expected_outcome: str,
    leading_indicators: list[str] | None = None,
    lagging_indicators: list[str] | None = None,
    reversibility: str = "Unknown; no intervention is authorized.",
    dependencies: list[str] | None = None,
    time_to_signal: str = "Unknown; define an experiment-specific horizon before action.",
    uncertainty: str = "High or unknown; no numeric confidence is assigned.",
    stop_change_conditions: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "option_id": option_id, "option_type": option_type, "label": label, "rationale": rationale,
        "target_hypothesis_ids": target_hypothesis_ids or [], "expected_mechanism": expected_mechanism,
        "evidence_basis": evidence_basis or [], "expected_outcome": expected_outcome,
        "leading_indicators": leading_indicators or [], "lagging_indicators": lagging_indicators or [],
        "cost_effort": "Unknown; no estimate is available in the evidence inputs.",
        "risks": ["The option may produce incomplete or inconclusive evidence.", "No intervention or repository/product write is authorized by this proposal."],
        "reversibility": reversibility,
        "dependencies": dependencies or ["An accountable human must own the decision.", "Any consequential test requires separate explicit authorization."],
        "time_to_signal": time_to_signal, "uncertainty": uncertainty,
        "stop_change_conditions": stop_change_conditions or ["Stop or revise if the predeclared measure is unavailable, the cohort changes, or the test cannot distinguish the competing explanations."],
    }


def _unambiguous_contract_owner(contracts: list[dict[str, Any]], field: str) -> str | None:
    """Return a declared owner only when every selected contract agrees."""
    if not contracts:
        return None
    owners = [item.get(field) for item in contracts]
    if any(not isinstance(owner, str) or not owner.strip() for owner in owners):
        return None
    unique = set(owners)
    return next(iter(unique)) if len(unique) == 1 else None



def _delegated_cohort_owner(
    registry: dict[str, Any],
    project_id: str,
    cohort_context: dict[str, Any] | None,
) -> str | None:
    """Resolve the accountable owner only from the frozen, exact Gate 1 delegation."""
    if not isinstance(cohort_context, dict):
        return None
    owner = cohort_context.get("owner")
    delegation = cohort_context.get("delegation")
    cohort_project = cohort_context.get("project")
    if not all(isinstance(item, dict) for item in (owner, delegation, cohort_project)):
        return None
    owner_id = owner.get("github_user_id")
    owner_login = owner.get("login")
    if not isinstance(owner_id, int) or not isinstance(owner_login, str) or not owner_login.strip():
        return None
    if delegation.get("owner_id") != owner_id:
        return None
    if delegation.get("mode") != "standing-owner-delegation-for-bounded-p3-selection-and-execution":
        return None
    if delegation.get("policy_id") != "openstrategist-owner-portfolio-gate1" or str(delegation.get("policy_version")) != "1.2":
        return None
    if delegation.get("authorization_ref") != "owner-instruction:2026-12-25-complete-remaining-repository-work":
        return None
    if delegation.get("per_action_human_review_claimed") is not False:
        return None
    if delegation.get("decision_record_required") is not True or delegation.get("execution_record_required") is not True:
        return None
    if delegation.get("direct_main_write_allowed") is not False:
        return None
    if set(delegation.get("allowed_action_classes", [])) != {
        "prioritize", "scope", "maintenance", "release", "stop_continue"
    }:
        return None
    if (
        delegation.get("max_files_per_pr") != 20
        or delegation.get("max_lines_per_pr") != 500
        or delegation.get("max_changes_per_cycle") != 3
        or delegation.get("max_prs_per_cycle") != 2
        or delegation.get("max_prs_per_project") != 1
        or delegation.get("max_concurrent_projects") != 2
        or delegation.get("auto_merge_after_checks") is not True
        or delegation.get("require_all_checks_success") is not True
        or delegation.get("require_review_threads_resolved") is not True
        or delegation.get("branch_deletion_after_merge") is not True
    ):
        return None
    if cohort_project.get("project_id") != project_id:
        return None
    source_resource_id = cohort_project.get("source_resource_id")
    source_repository = cohort_project.get("source_repository")
    if not isinstance(source_resource_id, str) or not isinstance(source_repository, str):
        return None
    associations = [
        item for item in registry.get("associations", [])
        if item.get("project_id") == project_id
        and item.get("source_resource_id") == source_resource_id
        and item.get("state") == "active"
        and item.get("attribution_scope") == "project_specific"
        and item.get("effective_to") is None
    ]
    resources = [
        item for item in registry.get("source_resources", [])
        if item.get("source_resource_id") == source_resource_id
    ]
    if len(associations) != 1 or len(resources) != 1:
        return None
    resource_owner = resources[0].get("owner") or {}
    if (
        resources[0].get("locator") != source_repository
        or resource_owner.get("provider_id") != owner_id
        or resource_owner.get("login") != owner_login
    ):
        return None
    return owner_login

def run_nba(registry: dict[str, Any], ledger: dict[str, Any], pra_run: dict[str, Any], sbd_run: dict[str, Any], project_id: str, prior_outcomes: list[dict[str, Any]] | None = None, prior_proposals: list[dict[str, Any]] | None = None, provenance_resolution: dict[str, Any] | None = None, cohort_context: dict[str, Any] | None = None, prior_decisions: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    validate_registry(registry)
    _validate(pra_run, PRA_SCHEMA, "PRA run")
    _validate(sbd_run, SBD_SCHEMA, "SBD run")
    validated_ledger = build_ledger([], project_registry=registry, existing_ledger=ledger)
    provenance_resolution = provenance_resolution or {
        "resolution_digest": digest([]),
        "quarantined_bundle_ids": [],
    }
    resolution_digest = provenance_resolution.get("resolution_digest")
    quarantined_bundle_ids = provenance_resolution.get("quarantined_bundle_ids", [])
    if not isinstance(resolution_digest, str) or len(resolution_digest) != 64:
        raise NBAError("provenance resolution digest is missing or invalid")
    if any(char not in "0123456789abcdef" for char in resolution_digest):
        raise NBAError("provenance resolution digest is missing or invalid")
    if not isinstance(quarantined_bundle_ids, list) or any(
        not isinstance(item, str) or not item for item in quarantined_bundle_ids
    ):
        raise NBAError("provenance resolution bundle IDs are invalid")
    quarantined_bundle_ids = sorted(set(quarantined_bundle_ids))
    if pra_run["inputs"]["registry_digest"] != digest(registry) or sbd_run["inputs"]["registry_digest"] != digest(registry):
        raise NBAError("upstream assessment runs do not match the supplied project registry")
    if pra_run["inputs"]["ledger_digest"] != validated_ledger["ledger_digest"] or sbd_run["inputs"]["ledger_digest"] != validated_ledger["ledger_digest"]:
        raise NBAError("upstream assessment runs do not match the supplied evidence ledger")
    if sbd_run["inputs"]["pra_run_id"] != pra_run["run_id"]:
        raise NBAError("SBD run references a different PRA run")
    projects = {item["project_id"]: item for item in registry["projects"]}
    if project_id not in projects:
        raise NBAError(f"unknown Strategic Project: {project_id}")
    project = projects[project_id]
    project_quarantined_bundle_ids = sorted(
        item["bundle_id"]
        for item in validated_ledger["bundles"]
        if item["project_id"] == project_id and item["bundle_id"] in set(quarantined_bundle_ids)
    )
    objectives = project["objectives"]
    hypotheses = sbd_run["candidates"]
    hypothesis_ids = [item["hypothesis_id"] for item in hypotheses]
    evidence_ids = sorted({
        reference["evidence_id"]
        for hypothesis in hypotheses
        for reference in hypothesis["supporting_evidence"] + hypothesis["contradicting_evidence"]
    })
    project_signal_evidence_ids = sorted({
        reference["evidence_id"]
        for hypothesis in hypotheses
        for reference in hypothesis["supporting_evidence"] + hypothesis["contradicting_evidence"]
        if reference["attribution_state"] == "project_specific"
        and reference["evidence_class"] in {"source_observed", "external_observed", "human_reported"}
    })
    prior_proposals = prior_proposals or []
    current_requests = [dict(item) for item in sbd_run["next_evidence_requests"]]
    for request in current_requests:
        matches = [
            proposal for proposal in prior_proposals
            if isinstance(proposal, dict)
            and proposal.get("project_id") == project_id
            and any(
                isinstance(previous, dict) and previous.get("request_id") == request["request_id"]
                for previous in proposal.get("evidence_requests", [])
            )
        ]
        matches.sort(key=lambda proposal: str(proposal.get("created_at", "")))
        request["attempt_count"] = len(matches) + 1
        previous_signal_ids = set(matches[-1].get("upstream", {}).get("bottleneck_signal_evidence_ids", [])) if matches else set()
        new_signal_ids = sorted(set(project_signal_evidence_ids) - previous_signal_ids)
        policy_blocked = any(
            source.get("access_mode") == "not_available_under_current_policy"
            for source in request.get("source_requirements", [])
        )
        if policy_blocked:
            request["disposition"] = "blocked_by_policy"
            request["new_qualifying_evidence_ids"] = []
        elif not matches:
            request["disposition"] = "new"
            request["new_qualifying_evidence_ids"] = new_signal_ids
        elif new_signal_ids:
            request["disposition"] = "new_qualifying_evidence"
            request["new_qualifying_evidence_ids"] = new_signal_ids
        else:
            request["disposition"] = "terminal_no_new_qualifying_evidence"
            request["new_qualifying_evidence_ids"] = []
    hypothesis_objectives = {item["objective_id"] for item in hypotheses}
    if len(objectives) == 1:
        objective = objectives[0]
    elif len(hypothesis_objectives) == 1:
        objective = next((item for item in objectives if item["objective_id"] in hypothesis_objectives), None)
    else:
        objective = None
    objective_id = objective["objective_id"] if objective else None
    objective_statement = objective["statement"] if objective else None
    measurement_contracts = objective.get("measurement_contracts", []) if objective else []
    decision_owner = _unambiguous_contract_owner(measurement_contracts, "decision_owner")
    evidence_owner = _unambiguous_contract_owner(measurement_contracts, "evidence_owner")
    delegated_owner = _delegated_cohort_owner(registry, project_id, cohort_context) if not measurement_contracts else None
    if delegated_owner:
        decision_owner = decision_owner or delegated_owner
        evidence_owner = evidence_owner or delegated_owner
    if evidence_owner:
        request_actor = evidence_owner
    elif decision_owner:
        request_actor = f"Decision owner {decision_owner} must assign an evidence owner before collection."
    else:
        request_actor = "Accountable project maintainer must be declared before collection."
    for request in current_requests:
        for source_requirement in request.get("source_requirements", []):
            if source_requirement.get("access_mode") == "explicit_human_report":
                source_requirement["actor"] = request_actor
    project_constraints = sorted({
        constraint
        for snapshot in project["context_snapshots"]
        for constraint in snapshot["constraints"]
    })
    assessment_window = pra_run["inputs"]["assessment_window"]
    prior_outcomes = prior_outcomes or []
    if not isinstance(prior_outcomes, list) or any(not isinstance(item, dict) for item in prior_outcomes):
        raise NBAError("prior outcomes must be a list of outcome summary objects")
    outcome_ids = [item.get("outcome_id") for item in prior_outcomes]
    if any(not isinstance(item, str) or not item for item in outcome_ids) or len(set(outcome_ids)) != len(outcome_ids):
        raise NBAError("prior outcomes require unique non-empty outcome IDs")
    outcome_ids = sorted(outcome_ids)
    prior_decisions = prior_decisions or []
    decision_ids = [item.get("decision_id") for item in prior_decisions if isinstance(item, dict)]
    if any(not isinstance(item, str) or not item for item in decision_ids):
        raise NBAError("prior decisions require non-empty decision_id values")
    if len(decision_ids) != len(set(decision_ids)):
        raise NBAError("prior decision IDs must be unique")
    for item in prior_decisions:
        if item.get("project_id") != project_id or item.get("disposition") != "no_action":
            raise NBAError("prior decisions must be no_action decisions for the current project")
        completed = item.get("completed_hypothesis_ids")
        if not isinstance(completed, list) or not completed or any(not isinstance(value, str) or not value for value in completed):
            raise NBAError("prior no_action decisions require completed_hypothesis_ids")
    decision_ids = sorted(set(decision_ids))
    completed_hypothesis_ids = {value for item in prior_decisions for value in item["completed_hypothesis_ids"]}
    proposal_dependencies = []
    if decision_owner is None:
        proposal_dependencies.append("Accountable project owner must be identified.")
    if delegated_owner:
        proposal_dependencies.extend([
            "A project-specific Measurement Contract and complete pre-P1 baseline are required before any P3 intervention.",
            "Any P3 dispatch must be bound to this proposal by a v1.2 Decision Record and Execution Record for the exact project repository and allowed action class.",
        ])
    else:
        proposal_dependencies.append("Any consequential action requires separate scoped authorization.")

    options = []
    recommended_option_id = None
    leading, lagging = [], []
    expected_mechanism = "No intervention mechanism is proposed; first resolve the evidence or objective gap."
    target_outcome = {
        "statement": objective_statement or "A human-declared project objective and measurable target are required.",
        "target": objective.get("target") if objective else None,
        "population": (
            "Unknown; define in the project-specific Measurement Contract before P1."
            if delegated_owner else "Unknown; must be declared by the project owner."
        ),
        "horizon": (
            "Unknown; define in the project-specific Measurement Contract before P1."
            if delegated_owner else "Unknown; must be declared before any experiment."
        ),
    }

    if not objectives or objective is None:
        option = _option(
            "clarify-project-objective", "clarify_objective", "Clarify project objective and measurement",
            "The project has no single objective selected for this decision; intervention selection would be speculative.",
            expected_mechanism="The accountable owner selects or declares the objective, target, cohort, and measurement method relevant to this decision.",
            expected_outcome="A versioned project objective record with target, measurement method, population, and review horizon.",
            leading_indicators=["Objective and measurement method are explicitly recorded and approved by the accountable owner."],
            lagging_indicators=["Not defined until the owner declares an objective and target."],
            time_to_signal="After the accountable owner records and approves the objective.",
            uncertainty="High; project intent and success criteria are not yet declared.",
            stop_change_conditions=["Do not propose an intervention until the objective, target, and measurement method are explicit."],
        )
        options.append(option)
        recommended_option_id = option["option_id"]
        leading = option["leading_indicators"]
        lagging = option["lagging_indicators"]
        expected_mechanism = option["expected_mechanism"]
        comparison_result = "objective_clarification_required"
        problem_statement = (
            "No project objective or measurable target is declared; no bottleneck or intervention recommendation is justified."
            if not objectives else "Multiple project objectives exist but none is selected for this decision; no intervention recommendation is justified."
        )
    elif not hypotheses:
        requests = current_requests
        request_text = "\n".join(
            f"{item['request_id']}: {item['decision_question']} "
            + "Required source/fields: " + "; ".join(
                f"{source['provider']}:{source['resource_type']} [{', '.join(source['required_fields'])}]"
                for source in item["source_requirements"]
            )
            + f". Expected discriminating result: {item['expected_discriminating_result']} "
            + f"Reassess when: {item['reassessment_trigger']} "
            + f"Terminal rule: {item['terminal_rule']}"
            for item in requests
        ) or "No specific evidence request is available; preserve the evidence gap."
        terminal_requests = [item for item in requests if item["disposition"] == "terminal_no_new_qualifying_evidence"]
        policy_blocked_requests = [item for item in requests if item["disposition"] == "blocked_by_policy"]
        actionable_requests = [
            item for item in requests
            if item["disposition"] not in {"terminal_no_new_qualifying_evidence", "blocked_by_policy"}
        ]
        if policy_blocked_requests and not actionable_requests:
            comparison_result = "insufficient_evidence_to_recommend"
            problem_statement = (
                "No permitted evidence collection path is available under the cohort's no-manual-owner-input policy. "
                "No manual owner request or intervention is issued; preserve missingness and report inconclusive."
            )
            recommended_option_id = None
            expected_mechanism = "No collection or intervention is initiated; only already-persisted permitted evidence may change this result."
            leading = ["A permitted, already-persisted, project-attributed objective signal becomes available."]
            lagging = ["No outcome is claimed until a valid baseline and counterfactual are established."]
        elif terminal_requests and not actionable_requests:
            comparison_result = "terminal_repeated_evidence_request"
            problem_statement = "The same evidence request has already been attempted and no new qualifying project-specific bottleneck signal has arrived. Stop automatic re-collection; preserve insufficient evidence and defer/no-action."
            recommended_option_id = None
            expected_mechanism = "No new collection is initiated. A human may supply a genuinely new structured observation or change the declared objective/source scope."
            leading = ["A new immutable, project-attributed bottleneck.signal record is added before reassessment."]
            lagging = ["No outcome is claimed; the current result remains insufficient evidence."]
        else:
            option = _option(
                "gather-objective-linked-evidence", "gather_evidence", "Gather objective-linked evidence",
                "SBD produced no defensible bottleneck hypothesis; evidence gathering is safer than inventing an intervention.",
                expected_mechanism="A bounded observation linked to the declared objective can distinguish whether a material gap or constraint exists.",
                evidence_basis=evidence_ids,
                expected_outcome=request_text,
                leading_indicators=["Evidence bundle records the source, scope, coverage, provenance, and objective attribution."],
                lagging_indicators=["No outcome indicator is available until the objective owner declares one."],
                time_to_signal="After a source and cohort are explicitly selected for collection.",
                uncertainty="High; the absence of a bottleneck hypothesis is not evidence that no constraint exists.",
            )
            options.append(option)
            recommended_option_id = option["option_id"]
            leading = option["leading_indicators"]
            lagging = option["lagging_indicators"]
            expected_mechanism = option["expected_mechanism"]
            comparison_result = "recommended_evidence_gathering"
            problem_statement = "The objective exists, but SBD found no eligible objective-linked bottleneck signal; the next step is evidence gathering, not intervention."
    else:
        active_hypotheses = [
            hypothesis for hypothesis in hypotheses
            if hypothesis["hypothesis_id"] not in completed_hypothesis_ids
        ]
        completed_current_hypotheses = [
            hypothesis for hypothesis in hypotheses
            if hypothesis["hypothesis_id"] in completed_hypothesis_ids
        ]
        if completed_current_hypotheses and not active_hypotheses:
            comparison_result = "terminal_completed_falsification_test"
            problem_statement = (
                "A prior no-action Decision Record supersedes the accepted falsification-test decision "
                "and records its one authorized test as completed for the current hypothesis. No new "
                "qualifying evidence supports repeating that test or recommending an intervention; "
                "preserve the inconclusive result and take no action."
            )
            expected_mechanism = (
                "No further test, evidence collection, or intervention is initiated; a new independently "
                "sourced, project-attributed signal is required before reassessment."
            )
            leading = ["A new immutable, independently sourced, project-attributed bottleneck.signal record is appended."]
            lagging = ["No project outcome is claimed without an executed action and an attributable post-action measurement."]
        else:
            for hypothesis in active_hypotheses:
                test = hypothesis["falsification_test"]
                option = _option(
                    "test-" + hypothesis["hypothesis_id"].split(":")[-1][:16],
                    "falsification_test",
                    "Run falsification test for " + hypothesis["dimension"] + " hypothesis",
                    "The hypothesis remains proposed; test the mechanism before considering an intervention.",
                    target_hypothesis_ids=[hypothesis["hypothesis_id"]],
                    expected_mechanism="Measure whether the proposed mechanism predicts the observed symptom under the declared cohort and horizon.",
                    evidence_basis=[
                        item["evidence_id"]
                        for item in hypothesis["supporting_evidence"] + hypothesis["contradicting_evidence"]
                    ],
                    expected_outcome="Determine whether the hypothesis is strengthened, weakened, rejected, or remains inconclusive.",
                    leading_indicators=[test["measure"]],
                    lagging_indicators=[objective.get("target") or "Target outcome is not declared."] if objective else [],
                    reversibility=hypothesis["reversibility"]["rationale"],
                    time_to_signal=test["evaluation_horizon"],
                    uncertainty=hypothesis["uncertainty"]["rationale"],
                    stop_change_conditions=[
                        test["weakens_if"],
                        "Do not proceed to an intervention based only on a proposed hypothesis.",
                    ],
                )
                options.append(option)
            active_ids = {item["hypothesis_id"] for item in active_hypotheses}
            no_incoming = {
                edge["preferred_hypothesis_id"]
                for edge in sbd_run["comparison"]["dominance_edges"]
                if edge["preferred_hypothesis_id"] in active_ids
            }
            incoming = {
                edge["compared_hypothesis_id"]
                for edge in sbd_run["comparison"]["dominance_edges"]
                if edge["compared_hypothesis_id"] in active_ids
            }
            top = [
                item for item in active_hypotheses
                if item["hypothesis_id"] in no_incoming and item["hypothesis_id"] not in incoming
            ]
            if len(active_hypotheses) == 1:
                recommended_option_id = options[0]["option_id"]
                comparison_result = "recommended_falsification_test"
            elif sbd_run["comparison"]["result"] == "partial_order" and len(top) == 1:
                selected = top[0]
                recommended_option_id = next(
                    item["option_id"] for item in options
                    if selected["hypothesis_id"] in item["target_hypothesis_ids"]
                )
                comparison_result = "recommended_falsification_test"
            else:
                comparison_result = "insufficient_evidence_to_recommend"
            if recommended_option_id:
                chosen = next(item for item in options if item["option_id"] == recommended_option_id)
                leading, lagging = chosen["leading_indicators"], chosen["lagging_indicators"]
                expected_mechanism = chosen["expected_mechanism"]
            problem_statement = (
                "SBD produced proposed bottleneck hypotheses; only falsification tests are considered "
                "until a hypothesis is strengthened by independent evidence."
            )

    options.extend([
        _option(
            "defer-until-trigger", "defer", "Defer until a declared trigger",
            "Wait for the declared evidence, owner, or review condition before committing to a course of action.",
            expected_mechanism="Avoids premature commitment while preserving a defined reconsideration trigger.",
            expected_outcome="Reconsider only after the stated trigger or new evidence is recorded.",
            time_to_signal="At the next explicitly recorded review trigger.",
        ),
        _option(
            "no-action", "no_action", "Take no action",
            "Preserve the status quo and avoid introducing unsupported changes.",
            expected_mechanism="No intervention is made; existing state and uncertainty are preserved.",
            expected_outcome="No project change is attributed to this proposal.",
            time_to_signal="Not applicable unless a future review trigger is declared.",
        ),
    ])
    if recommended_option_id is None and comparison_result == "insufficient_evidence_to_recommend":
        options.insert(0, _option(
            "gather-distinguishing-evidence", "gather_evidence", "Gather distinguishing evidence",
            "The available candidates cannot be compared defensibly; collect the smallest observation that resolves the key uncertainty.",
            expected_mechanism="A targeted observation can distinguish competing explanations without committing to an intervention.",
            expected_outcome="An evidence record with explicit source, cohort, attribution, coverage, and result.",
        ))

    if project_quarantined_bundle_ids:
        recommended_option_id = None
        comparison_result = "insufficient_evidence_to_recommend"
        leading, lagging = [], []
        expected_mechanism = "No recommendation is issued while source-bundle provenance remains quarantined."
        problem_statement += (
            " A recommendation is withheld until the original source bundle is restored and its exact bytes "
            "are verified; quarantined evidence cannot qualify a proposal."
        )
        proposal_dependencies.append(
            "Restore and verify the exact original bytes for quarantined source bundle(s): "
            + ", ".join(project_quarantined_bundle_ids)
            + "."
        )

    if delegated_owner:
        for option in options:
            option["dependencies"] = [
                "Use only the exact registered project repository through the Gateway App for read-only evidence gathering."
                if item == "An accountable human must own the decision."
                else "A P3 intervention requires a linked v1.2 Decision Record and Execution Record before Gateway dispatch."
                if item == "Any consequential test requires separate explicit authorization."
                else item
                for item in option.get("dependencies", [])
            ]
    proposal_inputs = {
        "project_id": project_id, "pra_run_id": pra_run["run_id"], "sbd_run_id": sbd_run["run_id"],
        "hypothesis_ids": hypothesis_ids, "evidence_ids": evidence_ids, "outcome_ids": outcome_ids,
        **({"prior_decision_ids": decision_ids} if decision_ids else {}),
        "comparison_result": comparison_result, "recommended_option_id": recommended_option_id,
    }
    if delegated_owner and isinstance(cohort_context, dict):
        delegation = cohort_context["delegation"]
        cohort_project = cohort_context["project"]
        proposal_inputs["owner_delegation"] = {
            "owner_id": cohort_context["owner"]["github_user_id"],
            "owner_login": delegated_owner,
            "policy_id": delegation["policy_id"],
            "policy_version": delegation["policy_version"],
            "authorization_ref": delegation["authorization_ref"],
            "project_id": project_id,
            "source_resource_id": cohort_project["source_resource_id"],
        }
    if project_quarantined_bundle_ids:
        proposal_inputs["provenance_resolution_digest"] = resolution_digest
        proposal_inputs["quarantined_bundle_ids"] = project_quarantined_bundle_ids
    proposal_id = "decision-proposal:sha256:" + digest(proposal_inputs)
    report = {
        "schema_version": "1.0", "proposal_id": proposal_id, "version": 1,
        "project_id": project_id, "created_at": sbd_run["generated_at"], "author": "openstrategist",
        "proposal_status": "proposed",
        "context": {
            "objective_id": objective_id, "objective_statement": objective_statement,
            "assessment_window": assessment_window, "constraints": project_constraints,
            "decision_question": (
                "Which bounded evidence-gathering, clarification, defer, or no-action choice is justified under the frozen Gate 1 owner delegation?"
                if delegated_owner else
                "Which bounded evidence-gathering, clarification, defer, or no-action choice should an accountable human consider next?"
            ),
        },
        "upstream": {"pra_run_id": pra_run["run_id"], "sbd_run_id": sbd_run["run_id"], "hypothesis_ids": hypothesis_ids, "evidence_ids": evidence_ids, "outcome_ids": outcome_ids, **({"prior_decision_ids": decision_ids} if decision_ids else {}), "ledger_digest": validated_ledger["ledger_digest"], "bottleneck_signal_evidence_ids": project_signal_evidence_ids, **({"provenance_resolution_digest": resolution_digest, "quarantined_bundle_ids": project_quarantined_bundle_ids} if project_quarantined_bundle_ids else {})},
        "evidence_requests": current_requests,
        "problem_statement": problem_statement, "options": options,
        "recommended_option_id": recommended_option_id, "comparison_result": comparison_result,
        "expected_mechanism": expected_mechanism, "target_outcome": target_outcome,
        "indicators": {"leading": leading, "lagging": lagging},
        "baseline": {"value": None, "window": None, "cohort": None, "quality": "Unknown; no baseline has been declared or measured."},
        "counterfactual": {"strategy": "Not declared; no causal comparison is available.", "limitations": ["A before/after comparison alone will not establish causality.", "Concurrent changes, cohort selection, and missing observations must be recorded."]},
        "evaluation_plan": {
            "horizon": next((item["time_to_signal"] for item in options if item["option_id"] == recommended_option_id), "Not defined; no recommended option."),
            "review_trigger": (
                "Reassess only after a new independently sourced, project-attributed bottleneck signal is admitted; do not repeat the completed test."
                if comparison_result == "terminal_completed_falsification_test"
                else (
                    "After the Gateway read-only evidence request completes or the predeclared observation horizon closes; escalate only if the action exceeds the frozen delegation."
                    if delegated_owner
                    else "After the accountable owner accepts a bounded evidence plan and records its review trigger."
                )
            ),
            "evidence_owner": evidence_owner,
            "analysis_method": "Compare predeclared observations against the stated falsification conditions; preserve inconclusive and not-attributable outcomes.",
            "stop_change_conditions": (
                [
                    "Stop if the action exceeds the frozen owner delegation, project objective, repository policy, or execution limits.",
                    "Do not begin P3 until the project-specific Measurement Contract, pre-P1 baseline, Decision Record, and Execution Record are validated.",
                    "Revise if evidence coverage, attribution, or cohort validity is inadequate.",
                ] if delegated_owner else
                ["No execution or intervention until separate human authorization exists.", "Revise if evidence coverage, attribution, or cohort validity is inadequate."]
            ),
        },
        "costs_and_risks": {
            "effort": "Unknown; no estimate is available.", "financial_cost": "Unknown; no estimate is available.",
            "operating_cost": "Unknown; no estimate is available.", "opportunity_cost": "Unknown; no estimate is available.",
            "adverse_effects": ["Evidence collection may be incomplete or inconclusive.", "Any test may create privacy, security, or operational risk and requires separate review."],
            "uncertainty": "High or unknown; no numeric estimate is assigned.",
        },
        "reversibility": "No product/repository intervention is proposed; reversibility of future tests must be declared separately.",
        "dependencies": proposal_dependencies,
        "assumptions": [
            (
                "Accountable owner is resolved from the frozen Gate 1 delegation; no objective, baseline, target, or cost is inferred when absent from the registry or evidence."
                if delegated_owner else
                "No objective, baseline, target, owner, or cost is inferred when absent from the registry or evidence."
            )
        ],
        "decision_owner": decision_owner,
        "human_boundary": (
            "The accountable owner and bounded P3 delegation are taken from the frozen Gate 1 cohort. This proposal is not itself a Decision Record or Execution Record; read-only evidence gathering may proceed through the Gateway App within the exact project scope. P3 writes require a validated Measurement Contract, pre-P1 baseline, linked Decision Record, Execution Record, and Gateway authorization."
            if delegated_owner else
            "This artifact is a recommendation only. It is not a human decision, commitment, execution authorization, or permission to write to a repository or product."
        ),
        "decision_record": None, "execution_authorization": None,
        "measurement_contracts": measurement_contracts,
        "prior_outcomes": prior_outcomes,
    }
    _validate(report, PROPOSAL_SCHEMA, "Decision Proposal")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, default=ROOT / "data" / "projects" / "registry.json")
    parser.add_argument("--ledger", type=Path, default=ROOT / "data" / "evidence-ledger" / "ledger.json")
    parser.add_argument("--pra-run", type=Path, required=True)
    parser.add_argument("--sbd-run", type=Path, required=True)
    parser.add_argument("--project-id", required=True)
    parser.add_argument("--prior-outcomes", type=Path, help="Optional outcome-evaluation report used as historical feedback.")
    parser.add_argument("--prior-proposals", type=Path, help="Optional JSON array of prior Decision Proposals used to terminate repeated evidence requests.")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        prior_outcomes = []
        if args.prior_outcomes:
            outcome_report = _load(args.prior_outcomes)
            raw_outcomes = outcome_report.get("outcomes")
            if not isinstance(raw_outcomes, list):
                raise NBAError("prior outcome report must contain an outcomes array")
            for item in raw_outcomes:
                evidence_ids = sorted(set(item.get("supported_evidence_ids", []) + item.get("contradicting_evidence_ids", []) + item.get("not_attributable_evidence_ids", [])))
                prior_outcomes.append({
                    "outcome_id": item["outcome_id"], "execution_id": item["execution_id"],
                    "classification": item["classification"], "evidence_ids": evidence_ids,
                    "limitations": item["limitations"],
                })
        prior_proposals = []
        if args.prior_proposals:
            prior_proposals = _load_prior_proposals(args.prior_proposals)
        report = run_nba(_load(args.registry), load_evidence_ledger(args.ledger), _load(args.pra_run), _load(args.sbd_run), args.project_id, prior_outcomes=prior_outcomes, prior_proposals=prior_proposals)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    except (OSError, NBAError, ValueError) as exc:
        print(json.dumps({"status": "error", "reason": str(exc)}, sort_keys=True))
        return 2
    print(json.dumps({"proposal_id": report["proposal_id"], "recommended_option_id": report["recommended_option_id"], "status": report["proposal_status"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
