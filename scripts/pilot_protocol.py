from __future__ import annotations

from datetime import datetime
import hashlib
import json
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
CASE_SCHEMA_PATHS = {
    "1.1": ROOT / "schemas" / "strategic-pilot-case-v1.schema.json",
    "1.2": ROOT / "schemas" / "strategic-pilot-case-v1.2.schema.json",
}
PROTOCOL_SCHEMA_PATHS = {
    "1.1": ROOT / "schemas" / "strategic-pilot-protocol-v1.schema.json",
    "1.2": ROOT / "schemas" / "strategic-pilot-protocol-v1.2.schema.json",
}
DECISION_RECORD_SCHEMA_PATHS = {
    "1.0": ROOT / "schemas" / "decision-record.schema.json",
    "1.2": ROOT / "schemas" / "decision-record-v1.2.schema.json",
}
EXECUTION_RECORD_SCHEMA_PATHS = {
    "1.1": ROOT / "schemas" / "execution-record-v1.schema.json",
    "1.2": ROOT / "schemas" / "execution-record-v1.2.schema.json",
}
OWNER_ID = 6056661
DELEGATION_REF = "data/projects/gate1-cohort-v1.json#delegation"
ACTION_CLASSES = {"prioritize", "scope", "maintenance", "release", "stop_continue"}
ACTION_CLASS_ACTIONS = {
    "prioritize": {"issue.create", "issue.update", "pull_request.create", "pull_request.merge"},
    "scope": {"issue.create", "issue.update", "pull_request.create", "pull_request.merge"},
    "maintenance": {"branch.create", "branch.update", "pull_request.create", "pull_request.merge"},
    "release": {"release.publish", "pull_request.create", "pull_request.merge"},
    "stop_continue": {"issue.update", "pull_request.create", "pull_request.merge"},
}
DECISION_DIMENSIONS = {"objective_alignment", "evidence_grounding", "serious_alternatives", "uncertainty_calibration", "reversibility_and_risk"}
OUTCOME_DIMENSIONS = {"target_attainment", "measurement_quality", "implementation_fidelity", "unintended_effects", "durability"}
LIFECYCLE_STRATA = {"exploration_validation", "active_development_growth", "maintenance_transition"}


def _time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _validate_schema(path: Path, record: dict) -> list[str]:
    schema = json.loads(path.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    return [f"schema: {error.message}" for error in validator.iter_errors(record)]


def validate_pilot_protocol(record: dict) -> list[str]:
    version = str(record.get("schema_version", ""))
    schema_path = PROTOCOL_SCHEMA_PATHS.get(version)
    if schema_path is None:
        return [f"unsupported pilot protocol schema version: {version}"]
    errors = _validate_schema(schema_path, record)
    if errors:
        return sorted(errors)
    ids = [item["id"] for item in record["lifecycle_strata"]]
    if set(ids) != LIFECYCLE_STRATA or len(ids) != 3:
        errors.append("the frozen protocol must define each lifecycle stratum exactly once")
    design = record["sample_design"]
    if design["minimum_projects"] != 12 or design["minimum_lifecycle_stages"] != 3:
        errors.append("Gate 1 requires at least 12 distinct Strategic Projects across at least three lifecycle stages")
    if design["quota_per_stratum"] != 4 or design["strata_count"] != 3:
        errors.append("the registered base cohort requires four distinct projects in each of the three strata")
    return sorted(errors)


def validate_pilot_case(record: dict) -> list[str]:
    version = str(record.get("schema_version", ""))
    schema_path = CASE_SCHEMA_PATHS.get(version)
    if schema_path is None:
        return [f"unsupported pilot case schema version: {version}"]
    errors = _validate_schema(schema_path, record)
    if errors:
        return sorted(errors)
    if record["sampling"]["decision"] != "included":
        if record["protocol_cycle"]["status"] == "completed":
            errors.append("an excluded or unresolved project cannot have a completed pilot cycle")
        return sorted(errors)

    project = record["project"]
    if project["mapping_status"] != "supported":
        errors.append("only an explicitly evidence-backed Strategic Project mapping can count toward Gate 1")
    if project["project_id"] == "project-openstrategist-demo" or any(item["full_name"].lower() == "mojtaba-arvin/openstrategist" for item in project["repository_refs"]):
        errors.append("the self-owned OpenStrategist engineering pilot is excluded from the Gate 1 cohort")
    repository_ids = {item["repository_id"] for item in project["repository_refs"]}
    if project["project_id"] in repository_ids:
        errors.append("a Strategic Project ID must not be equated with a repository ID")
    if project["lifecycle_stratum"] not in LIFECYCLE_STRATA:
        errors.append("an unresolved lifecycle stage cannot count toward a Gate 1 stratum")
    if project["classification"]["basis"] != "repository_ledger_plus_existing_user_side_evidence":
        errors.append("lifecycle classification requires repository/Ledger evidence plus existing user-side evidence")
    if not project["existing_user_side_evidence_refs"]:
        errors.append("a project objective/lifecycle claim cannot rely on GitHub state alone")

    sampling = record["sampling"]
    registered = _time(record["pre_registration"]["registered_at"])
    screened = _time(sampling["screened_at"])
    classified = _time(project["classification"]["classified_at"])
    selected = _time(sampling["selected_at"])
    locked = _time(sampling["selection_locked_at"])
    if not registered <= screened <= classified <= selected <= locked:
        errors.append("protocol registration, screening, classification, and selection must be chronological")
    if sampling["activity_age_days"] > 14:
        errors.append("repositories inactive for more than 14 days are not eligible")
    if not sampling["outcome_blinded_at_selection"]:
        errors.append("candidate selection must be locked before outcome inspection")

    authorization = record["authorization"]
    if version == "1.1":
        if authorization["permission_mode"] != "read_only" or authorization["target_repo_write_allowed"]:
            errors.append("the v1.1 pilot must use the read-only GitHub App and must not write to target repositories")
    else:
        if authorization["permission_mode"] != "read_only_with_owner_delegated_p3_write" or not authorization["target_repo_write_allowed"]:
            errors.append("v1.2 requires read-only evidence collection plus explicitly bounded owner-delegated P3 writes")
        if authorization["delegation_ref"] != DELEGATION_REF or authorization["owner_id"] != OWNER_ID:
            errors.append("v1.2 authorization must bind to the frozen owner delegation and accountable owner ID")
        if authorization["policy_id"] != "openstrategist-owner-portfolio-gate1" or authorization["policy_version"] != "1.2":
            errors.append("v1.2 authorization must bind to the frozen Gate 1 owner-portfolio policy")
        if set(authorization["allowed_action_classes"]) != ACTION_CLASSES:
            errors.append("v1.2 authorization must use the exact five bounded P3 action classes")
        primary_repositories = [item for item in project["repository_refs"] if item["relationship"] == "primary"]
        scope = authorization["project_scope"]
        if len(primary_repositories) != 1 or scope["project_id"] != project["project_id"] or scope["full_name"] != primary_repositories[0]["full_name"] or str(scope["repository_id"]) != str(primary_repositories[0]["repository_id"]):
            errors.append("v1.2 authorization project scope must match the project's single primary repository mapping")
    if authorization["manual_owner_input_required"] or authorization["consent_form_required"]:
        errors.append("target repository owners must not be asked for manual data entry or consent forms")
    sources = record["evidence_sources"]
    if sources["new_manual_owner_input_used"]:
        errors.append("new manual owner data entry is not allowed")
    if version == "1.1":
        if sources["new_external_evidence_collection"]:
            errors.append("v1.1 permits only existing user-side evidence and repository/Ledger sources")
    elif sources["new_external_evidence_collection"] and sources["collection_method"] != "gateway_app_read_only":
        errors.append("new repository evidence collection must use the Gateway App's bounded read-only collector")
    elif not sources["new_external_evidence_collection"] and sources["collection_method"] != "none":
        errors.append("collection_method must be none when no new external collection occurred")
    if any(sources[key] for key in ("raw_source_text_persisted", "comments_persisted", "source_files_persisted", "workflow_logs_persisted", "secrets_persisted", "personal_data_persisted")):
        errors.append("the pilot case must not persist raw text, comments, source files, logs, secrets, or personal data")

    baseline = record["baseline"]
    p1, p2, p3 = record["p1"], record["p2"], record["p3"]
    counterfactual, review, cycle = record["counterfactual"], record["review"], record["protocol_cycle"]
    baseline_complete = baseline["status"] == "complete" and baseline["captured_at"] is not None
    if baseline_complete:
        if not baseline["evidence_bundle_ref"] or not baseline["measurement_method_id"] or not baseline["metrics"]:
            errors.append("a complete baseline requires Evidence Bundle, measurement method, and metrics")
        if _time(baseline["captured_at"]) >= _time(p1["started_at"]):
            errors.append("baseline must be captured before P1 begins")
        if not (_time(baseline["captured_at"]) <= _time(p1["started_at"]) <= _time(p1["completed_at"]) <= _time(p2["started_at"]) <= _time(p2["completed_at"]) <= _time(p3["started_at"]) <= _time(p3["completed_at"])):
            errors.append("the baseline → P1 → P2 → P3 sequence must be chronological")
    else:
        errors.append("a case without a complete pre-P1 baseline cannot complete the Gate 1 cycle")

    if p2["hypothesis_status"] == "no_defensible_hypothesis" and p3["action_category"] != "gather-objective-linked-evidence":
        errors.append("when P2 has no defensible hypothesis, P3 must gather objective-linked evidence")

    counterfactual_recorded = counterfactual["status"] == "recorded" and counterfactual["recorded_at"] is not None
    if counterfactual_recorded:
        if not counterfactual["scenario"] or not counterfactual["expected_action_without_openstrategist"] or not counterfactual["evidence_refs"]:
            errors.append("a recorded counterfactual requires a scenario, expected no-OpenStrategist action, and evidence references")
        if counterfactual["owner_input_used"]:
            errors.append("the counterfactual must use existing evidence without target-owner data entry")
        if _time(p3["completed_at"]) > _time(counterfactual["recorded_at"]):
            errors.append("counterfactual must be recorded after P3 and before review")
    elif counterfactual["status"] == "missing" and not counterfactual["missingness_reason"]:
        errors.append("a missing counterfactual requires an explicit reason")

    if review["status"] == "completed":
        if not review["reviewed_at"] or not review["reviewer_ref"] or not review["decision_quality_scored_at"]:
            errors.append("completed review requires an internal reviewer and decision-quality scoring timestamp")
        if not counterfactual_recorded:
            errors.append("review cannot complete without a pre-review counterfactual")
        elif _time(counterfactual["recorded_at"]) > _time(review["reviewed_at"]):
            errors.append("counterfactual must be recorded before review")
        if review["decision_quality_scored_at"] and review["reviewed_at"] and _time(review["decision_quality_scored_at"]) < _time(review["reviewed_at"]):
            errors.append("decision-quality scoring must occur at or after review")
        dims = [item["dimension"] for item in review["decision_quality_dimensions"]]
        if set(dims) != DECISION_DIMENSIONS or len(dims) != len(DECISION_DIMENSIONS):
            errors.append("decision quality must score each of the five dimensions exactly once")

    if version == "1.2":
        delegated = record["owner_delegated_execution"]
        if delegated["delegation_ref"] != DELEGATION_REF or delegated["project_id"] != project["project_id"]:
            errors.append("owner-delegated execution must bind to this cohort delegation and exact Strategic Project")
        mapped = {str(item["repository_id"]): item["full_name"] for item in project["repository_refs"]}
        if str(delegated["repository_id"]) not in mapped or mapped[str(delegated["repository_id"])] != delegated["repository_full_name"]:
            errors.append("owner-delegated execution repository must be explicitly mapped to this project")
        if delegated["status"] == "executed":
            if delegated["allowed_action_class"] not in ACTION_CLASSES:
                errors.append("executed owner-delegated execution must use an allowed P3 action class")
            if delegated["action"] == "none" or delegated["action"] not in ACTION_CLASS_ACTIONS.get(delegated["allowed_action_class"], set()):
                errors.append("executed owner-delegated execution action must be permitted by its declared action class")
            if not p3["proposal_id"] or not p3["selected_option_id"]:
                errors.append("executed P3 action must bind to an exact proposal and selected option")
            if p3["action_category"] != delegated["allowed_action_class"]:
                errors.append("executed owner-delegated action class must match the P3 recommendation")
            if not delegated["decision_record_ref"] or not delegated["execution_record_ref"]:
                errors.append("executed owner-delegated P3 action requires linked Decision and Execution Records")
            if not delegated["target_repo_write_performed"] or not delegated["checks_passed"]:
                errors.append("executed owner-delegated P3 action requires a verified target write and successful checks")
            if delegated["event_type"] == "none" or not delegated["event_at"] or not delegated["evidence_refs"]:
                errors.append("executed owner-delegated P3 action requires a traceable GitHub event and evidence references")
            if delegated["event_at"] and _time(delegated["event_at"]) < _time(p3["completed_at"]):
                errors.append("owner-delegated execution evidence must follow the P3 recommendation")
            if delegated["event_type"] == "pull_request_merged":
                if not delegated["pull_request_number"] or not delegated["pull_request_url"] or not delegated["head_sha"] or not delegated["merge_sha"]:
                    errors.append("a merged P3 pull request requires its PR number/URL and exact head/merge SHAs")
            if p3["decision_record_ref"] != delegated["decision_record_ref"] or p3["execution_record_ref"] != delegated["execution_record_ref"]:
                errors.append("P3 and owner-delegated execution must reference the same Decision and Execution Records")
            if p3["action_class"] != delegated["allowed_action_class"] or p3["repository_id"] != delegated["repository_id"] or p3["repository_full_name"] != delegated["repository_full_name"]:
                errors.append("P3 repository and action-class bindings must match the owner-delegated execution")
        else:
            if delegated["target_repo_write_performed"] or delegated["event_type"] != "none" or delegated["event_at"] is not None:
                errors.append("a pending, blocked, or not-executed delegation cannot claim a target write or GitHub event")
            if delegated["status"] == "blocked" and not delegated["limitation"]:
                errors.append("a blocked owner-delegated action requires a concrete limitation")
        if p3["action_category"] == "gather-objective-linked-evidence" and delegated["status"] == "executed":
            errors.append("read-only evidence gathering is not a material owner-delegated P3 write")
    approval = record["maintainer_approved_change"]
    if approval["status"] == "observed":
        required = ("event_at", "repository_ref", "object_ref", "actor_ref_pseudonymous", "actor_role_evidence_ref", "proposal_link_ref")
        if approval["event_type"] == "none" or not all(approval[key] for key in required):
            errors.append("an observed maintainer change requires a traceable GitHub event, role evidence, and P3 proposal link")
        if approval["github_actor_role"] != "maintainer":
            errors.append("the pass criterion requires a GitHub maintainer-approved event")
        if approval["action_change_category"] == "unknown":
            errors.append("an observed maintainer change must identify a material decision-change category")
        if approval["proposal_link_ref"] != p3["recommendation_ref"]:
            errors.append("the observed maintainer change must link to this project's P3 recommendation")
        if approval["repository_ref"] not in repository_ids:
            errors.append("the maintainer event must belong to a repository explicitly mapped to this project")
        if approval["event_at"] and _time(approval["event_at"]) < _time(p3["completed_at"]):
            errors.append("the maintainer-approved event must follow the P3 recommendation")
    if approval["manual_confirmation_used"] or approval["target_repo_write_performed"]:
        errors.append("maintainer approval must be observed from GitHub; OpenStrategist must not write to the target repository")

    outcome = record["outcome"]
    if outcome["status"] == "observed":
        if not outcome["window_start"] or not outcome["window_end"] or not outcome["quality_scored_at"]:
            errors.append("an observed outcome requires a declared horizon and scoring timestamp")
        else:
            start, end = _time(outcome["window_start"]), _time(outcome["window_end"])
            if review["reviewed_at"] and not _time(review["reviewed_at"]) <= start < end:
                errors.append("the outcome observation window must follow review")
            if _time(outcome["quality_scored_at"]) < end:
                errors.append("outcome quality must be scored after the declared horizon")
            dims = [item["dimension"] for item in outcome["quality_dimensions"]]
            if set(dims) != OUTCOME_DIMENSIONS or len(dims) != len(OUTCOME_DIMENSIONS):
                errors.append("outcome quality must score each of its five dimensions exactly once")
    if not baseline_complete or not counterfactual_recorded:
        if outcome["classification"] not in {"inconclusive", "not_attributable", "not_assessable"}:
            errors.append("missing baseline or counterfactual excludes the case from incremental-effect evaluation")
        if outcome["attribution"] != "not_attributable":
            errors.append("missing baseline or counterfactual requires not_attributable status")
    if outcome["attribution"] == "high" and not all(outcome["attribution_checks"].values()):
        errors.append("high attribution requires every predeclared attribution check")
    if outcome["attribution"] == "medium" and sum(outcome["attribution_checks"].values()) < 4:
        errors.append("medium attribution requires at least four predeclared attribution checks")
    if outcome["attribution"] == "low" and not any(outcome["attribution_checks"].values()):
        errors.append("low attribution requires at least one explicit supporting attribution check")
    if outcome["causal_claim"] or outcome["business_outcome_claim"]:
        errors.append("Gate 1 does not authorize causal or business-outcome claims")

    if cycle["status"] == "completed":
        if not cycle["started_at"] or not cycle["completed_at"] or not baseline_complete or not counterfactual_recorded or not review["decision_quality_scored_at"]:
            errors.append("a completed protocol cycle requires a complete baseline, counterfactual, review, and scoring")
        else:
            if _time(cycle["started_at"]) > _time(baseline["captured_at"]) or _time(cycle["completed_at"]) < _time(review["decision_quality_scored_at"]):
                errors.append("protocol-cycle bounds must contain baseline through scoring")
    return sorted(errors)


def _record_map(records: list[dict] | dict | None, id_field: str) -> dict[str, dict] | None:
    if records is None:
        return None
    if isinstance(records, dict) and isinstance(records.get("records"), list):
        records = records["records"]
    if isinstance(records, dict):
        return {str(key): value for key, value in records.items() if isinstance(value, dict)}
    return {
        str(record.get(id_field)): record
        for record in records
        if isinstance(record, dict) and record.get(id_field)
    }


def _linked_record(mapping: dict[str, dict] | None, reference: str | None, id_field: str) -> dict | None:
    if mapping is None or not reference:
        return None
    direct = mapping.get(reference)
    if direct:
        return direct
    fragment = reference.rsplit("#", 1)[-1]
    if fragment in mapping:
        return mapping[fragment]
    for record in mapping.values():
        if str(record.get(id_field, "")) == fragment:
            return record
    return None


def _validate_owner_delegated_links(
    case: dict,
    decision_records: dict[str, dict] | None,
    execution_records: dict[str, dict] | None,
) -> list[str]:
    errors = []
    delegated = case.get("owner_delegated_execution", {})
    if delegated.get("status") != "executed":
        return errors
    if decision_records is None or execution_records is None:
        return ["Gate 1 cannot validate an executed v1.2 case without the Decision Record and Execution Ledger"]
    decision = _linked_record(decision_records, delegated.get("decision_record_ref"), "decision_id")
    execution = _linked_record(execution_records, delegated.get("execution_record_ref"), "execution_id")
    if decision is None:
        errors.append("referenced owner-delegated Decision Record is missing")
        return errors
    if execution is None:
        errors.append("referenced owner-delegated Execution Record is missing")
        return errors
    for label, record, paths in (
        ("Decision Record", decision, DECISION_RECORD_SCHEMA_PATHS),
        ("Execution Record", execution, EXECUTION_RECORD_SCHEMA_PATHS),
    ):
        version = str(record.get("schema_version", ""))
        schema_path = paths.get(version)
        if schema_path is None:
            errors.append(f"referenced {label} has an unsupported schema version")
            continue
        errors.extend(f"referenced {label}: {error}" for error in _validate_schema(schema_path, record))
    project_id = case["project"]["project_id"]
    repository_id = delegated["repository_id"]
    repository_full_name = delegated["repository_full_name"]
    if decision.get("schema_version") == "1.2":
        scope = decision.get("repository_scope", {})
        if decision.get("project_id") != project_id or scope.get("project_id") != project_id:
            errors.append("Decision Record Strategic Project binding does not match the case")
        if decision.get("proposal_id") != case.get("p3", {}).get("proposal_id") or decision.get("selected_option_id") != case.get("p3", {}).get("selected_option_id"):
            errors.append("Decision Record proposal and selected-option bindings do not match P3")
        if scope.get("repository_id") != repository_id or scope.get("full_name") != repository_full_name:
            errors.append("Decision Record repository scope does not match the executed target repository")
        if decision.get("allowed_action_class") != delegated.get("allowed_action_class"):
            errors.append("Decision Record action class does not match the executed P3 action")
        if decision.get("measurement_contract_ref") != case.get("p3", {}).get("measurement_contract_ref") or decision.get("measurement_contract_sha256") != case.get("p3", {}).get("measurement_contract_sha256"):
            errors.append("Decision Record measurement contract does not match the P3 registration")
        if decision.get("delegation_ref") != DELEGATION_REF:
            errors.append("Decision Record does not reference the frozen owner delegation")
        if decision.get("policy_id") != "openstrategist-owner-portfolio-gate1" or decision.get("policy_version") != "1.2":
            errors.append("Decision Record does not bind to the Gate 1 owner-portfolio policy")
        if decision.get("decision_owner", {}).get("actor_id") != str(OWNER_ID) or decision.get("owner_status") != "assigned":
            errors.append("Decision Record is not assigned to the accountable repository owner")
        if decision.get("disposition") not in {"accepted", "modified"}:
            errors.append("Decision Record does not contain an accepted or modified owner disposition")
    if execution.get("schema_version") == "1.2":
        contract_ref = decision.get("measurement_contract_ref")
        contract_matches = [
            contract for contract in execution.get("measurement_contracts", [])
            if contract_ref in {contract.get("contract_ref"), contract.get("ref"), contract.get("indicator_id")}
            or (contract.get("indicator_id") and contract_ref.endswith(":" + str(contract["indicator_id"])))
        ]
        if len(contract_matches) != 1:
            errors.append("Execution Record does not contain exactly one copy of the registered measurement contract")
        else:
            canonical_contract = json.dumps(contract_matches[0], sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
            if hashlib.sha256(canonical_contract).hexdigest() != decision.get("measurement_contract_sha256"):
                errors.append("registered measurement contract digest does not match the Decision Record")
        comparisons = {
            "decision_id": decision.get("decision_id"),
            "decision_record_ref": delegated.get("decision_record_ref"),
            "action": delegated.get("action"),
            "project_id": project_id,
            "repository_id": repository_id,
            "repository_full_name": repository_full_name,
            "action_class": delegated.get("allowed_action_class"),
            "delegation_ref": DELEGATION_REF,
            "policy_id": "openstrategist-owner-portfolio-gate1",
            "policy_version": "1.2",
            "measurement_contract_ref": decision.get("measurement_contract_ref"),
            "measurement_contract_sha256": decision.get("measurement_contract_sha256"),
            "event_type": delegated.get("event_type"),
            "event_at": delegated.get("event_at"),
            "pull_request_number": delegated.get("pull_request_number"),
            "pull_request_url": delegated.get("pull_request_url"),
            "head_sha": delegated.get("head_sha"),
            "merge_sha": delegated.get("merge_sha"),
            "target_repo_write_performed": True,
            "checks_passed": True,
            "disposition": "executed",
        }
        for field, expected in comparisons.items():
            if execution.get(field) != expected:
                errors.append(f"Execution Record {field} does not match the case and Decision Record")
        if execution.get("proposal_id") != decision.get("proposal_id") or execution.get("proposal_id") != case.get("p3", {}).get("proposal_id"):
            errors.append("Execution Record proposal binding does not match the Decision Record and P3")
        if execution.get("measurement_contract_ref") != decision.get("measurement_contract_ref") or execution.get("measurement_contract_sha256") != decision.get("measurement_contract_sha256"):
            errors.append("Execution Record measurement contract does not match the Decision Record")
    return errors


def validate_pilot_cohort(
    cases: list[dict],
    decision_records: list[dict] | dict | None = None,
    execution_records: list[dict] | dict | None = None,
) -> list[str]:
    errors = []
    decision_map = _record_map(decision_records, "decision_id")
    execution_map = _record_map(execution_records, "execution_id")
    for case in cases:
        for error in validate_pilot_case(case):
            errors.append(f"{case.get('case_id', 'unknown-case')}: {error}")
        if case.get("schema_version") == "1.2":
            for error in _validate_owner_delegated_links(case, decision_map, execution_map):
                errors.append(f"{case.get('case_id', 'unknown-case')}: {error}")
    included = [case for case in cases if case.get("sampling", {}).get("decision") == "included" and case.get("project", {}).get("mapping_status") == "supported" and case.get("project", {}).get("project_id") != "project-openstrategist-demo" and not any(item.get("full_name", "").lower() == "mojtaba-arvin/openstrategist" for item in case.get("project", {}).get("repository_refs", []))]
    project_ids = [case.get("project", {}).get("project_id") for case in included]
    if len(set(project_ids)) < 12:
        errors.append("Gate 1 requires at least 12 distinct evidence-backed Strategic Projects")
    if len(project_ids) != len(set(project_ids)):
        errors.append("a Strategic Project must be counted only once in the cohort")
    stage_counts = {stage: sum(1 for case in included if case.get("project", {}).get("lifecycle_stratum") == stage) for stage in LIFECYCLE_STRATA}
    if sum(1 for count in stage_counts.values() if count >= 4) < 3:
        errors.append("Gate 1 requires at least four distinct projects in each of the three lifecycle strata")
    v12_cases = [case for case in included if case.get("schema_version") == "1.2"]
    if v12_cases:
        delegated_projects = {
            case["project"]["project_id"] for case in v12_cases
            if case.get("owner_delegated_execution", {}).get("status") == "executed"
            and case["owner_delegated_execution"].get("target_repo_write_performed") is True
            and case["owner_delegated_execution"].get("decision_record_ref")
            and case["owner_delegated_execution"].get("execution_record_ref")
            and case["owner_delegated_execution"].get("checks_passed") is True
        }
        if len(delegated_projects) < 3:
            errors.append("Gate 1 v1.2 requires traceable owner-delegated P3 decisions and executions in at least three distinct projects")
        if len(delegated_projects) >= 3 and (decision_map is None or execution_map is None):
            errors.append("Gate 1 v1.2 cannot pass without validating the linked Decision Records and Execution Ledger")
    else:
        approved_projects = {
            case["project"]["project_id"] for case in included
            if case.get("maintainer_approved_change", {}).get("status") == "observed"
            and case["maintainer_approved_change"].get("github_actor_role") == "maintainer"
            and case["maintainer_approved_change"].get("proposal_link_ref")
        }
        if len(approved_projects) < 3:
            errors.append("Gate 1 v1.1 requires a traceable maintainer-approved change in at least three distinct projects")
    return sorted(errors)
