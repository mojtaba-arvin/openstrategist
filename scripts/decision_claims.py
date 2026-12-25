"""Build auditable DecisionClaims from immutable evidence and deterministic assessments."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from jsonschema import Draft202012Validator, FormatChecker

try:
    from scripts.evidence_ledger import digest, evidence_record_digest
    from scripts.freshness import assess_record_freshness
except ModuleNotFoundError:
    from evidence_ledger import digest, evidence_record_digest
    from freshness import assess_record_freshness

ROOT = Path(__file__).resolve().parents[1]
BUNDLE_SCHEMA = ROOT / "schemas" / "evidence-bundle.schema.json"
LEDGER_SCHEMA = ROOT / "schemas" / "evidence-ledger-v1.schema.json"
CLAIM_SCHEMA = ROOT / "schemas" / "decision-claim-v1.schema.json"
MANIFEST_SCHEMA = ROOT / "schemas" / "decision-claim-manifest-v1.schema.json"
POLICY_SCHEMA = ROOT / "schemas" / "autonomy-policy-v1.schema.json"
POLICY_PATH = ROOT / "policies" / "autonomy" / "v1" / "self-owned-pilot.json"
API_ROOT = "https://api.github.com"

OBJECT_SCOPE = {
    "repository": "repository",
    "issue": "issues",
    "pull_request": "pull_requests",
    "release": "releases",
    "commit": "commits",
    "workflow_run": "workflow_runs",
}
QUERY_CONTRACT = {
    "repository": ("repository-metadata", {}),
    "issues": ("issues", {"per_page": 100, "state": "all"}),
    "pull_requests": ("pulls", {"per_page": 100, "state": "all"}),
    "releases": ("releases", {"per_page": 100}),
    "commits": ("commits", {"per_page": 100}),
    "workflow_runs": ("actions/runs", {"per_page": 100}),
}


class DecisionClaimError(ValueError):
    """Raised when a DecisionClaim manifest cannot be constructed safely."""


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise DecisionClaimError(f"{path}: invalid JSON ({type(exc).__name__})") from None
    if not isinstance(value, dict):
        raise DecisionClaimError(f"{path}: expected a JSON object")
    return value


def _is_sha256(value: Any) -> bool:
    return isinstance(value, str) and re.fullmatch(r"sha256:[a-f0-9]{64}", value) is not None


def _exact_resource_scope_matches_record(scope: Any, record: dict[str, Any]) -> bool:
    """Accept an exact issue/PR capture only for the matching immutable resource."""
    match = re.fullmatch(r"exact:(issue|pull_request):(\\d+)", str(scope or ""))
    if match is None:
        return False
    object_type, number = match.groups()
    source = record.get("source", {})
    payload = record.get("payload", {})
    return (
        source.get("object_type") == object_type
        and str(payload.get("number", "")) == number
    )


def _captured_query_descriptor_errors(
    descriptor: dict[str, Any],
    coverage: dict[str, Any],
    record: dict[str, Any],
    project_registry: dict[str, Any] | None,
) -> list[str]:
    errors: list[str] = []
    source = record.get("source", {})
    repository_id = str(source.get("resource_id", ""))
    scope = coverage.get("scope")
    if descriptor.get("provider") != "github":
        errors.append("query_provider_mismatch")
    if descriptor.get("api_version") != "2022-11-28":
        errors.append("query_api_version_mismatch")
    if descriptor.get("method") != "GET":
        errors.append("query_method_mismatch")
    if descriptor.get("repository_ref") != repository_id:
        errors.append("query_repository_ref_mismatch")
    if descriptor.get("scope") != scope:
        errors.append("query_scope_mismatch")
    for field in ("coverage_status", "coverage_reason", "cursor"):
        if descriptor.get(field) != coverage.get("status" if field == "coverage_status" else "reason" if field == "coverage_reason" else "cursor"):
            errors.append(f"query_{field}_mismatch")
    max_pages = descriptor.get("max_pages")
    if not isinstance(max_pages, int) or isinstance(max_pages, bool) or not 1 <= max_pages <= 10:
        errors.append("query_max_pages_invalid")
    if scope == "repository" and max_pages != 1:
        errors.append("repository_metadata_query_must_be_single_page")

    resources = (project_registry or {}).get("source_resources", [])
    source_id = f"{source.get('provider')}:{source.get('resource_type')}:{repository_id}"
    resource = next((item for item in resources if item.get("source_resource_id") == source_id), None)
    locator = resource.get("locator") if isinstance(resource, dict) else None
    if not isinstance(locator, str) or not locator:
        errors.append("query_repository_locator_unresolved")
        return errors

    request_url = descriptor.get("request_url")
    try:
        parsed = urlparse(request_url) if isinstance(request_url, str) else None
    except ValueError:
        parsed = None
    if (
        parsed is None or parsed.scheme != "https" or parsed.netloc != "api.github.com"
        or parsed.username or parsed.password or parsed.fragment
    ):
        errors.append("query_request_url_invalid")
        return errors

    exact_resource = re.fullmatch(r"exact:(issue|pull_request):(\\d+)", str(scope or ""))
    contract = QUERY_CONTRACT.get(scope)
    if exact_resource is not None:
        object_type, number = exact_resource.groups()
        if (
            source.get("object_type") != object_type
            or str(record.get("payload", {}).get("number", "")) != number
        ):
            errors.append("query_exact_scope_record_mismatch")
        endpoint = "issues" if object_type == "issue" else "pulls"
        valid_paths = {f"/repos/{locator}/{endpoint}/{number}"}
        expected_params: dict[str, list[str]] = {}
    elif scope == "repository":
        valid_paths = {f"/repositories/{repository_id}", f"/repos/{locator}"}
        expected_params = {}
    elif contract is not None:
        endpoint, params = contract
        valid_paths = {f"/repos/{locator}/{endpoint}"}
        expected_params = {key: [str(value)] for key, value in params.items()}
    else:
        errors.append("query_scope_unsupported")
        return errors
    if parsed.path not in valid_paths:
        errors.append("query_endpoint_repository_mismatch")
    if parse_qs(parsed.query, keep_blank_values=True) != expected_params:
        errors.append("query_endpoint_parameters_mismatch")
    return errors


def _query_hash(
    coverage: dict[str, Any],
    record: dict[str, Any],
    project_registry: dict[str, Any] | None,
) -> tuple[str | None, str, dict[str, Any] | None]:
    captured = coverage.get("query_hash")
    descriptor = coverage.get("query_descriptor")
    if captured is not None or descriptor is not None:
        if not _is_sha256(captured) or not isinstance(descriptor, dict):
            return None, "invalid", descriptor if isinstance(descriptor, dict) else None
        actual = "sha256:" + sha256_bytes(canonical_json(descriptor).encode("utf-8"))
        if actual != captured:
            return None, "invalid", descriptor
        if _captured_query_descriptor_errors(descriptor, coverage, record, project_registry):
            return None, "invalid", descriptor
        return captured, "captured", descriptor
    scope = coverage.get("scope")
    contract = QUERY_CONTRACT.get(scope)
    provenance = record.get("provenance", {})
    if contract is None or provenance.get("collector_version") != "0.1.0":
        return None, "unavailable", None
    endpoint, params = contract
    source = record.get("source", {})
    material = {
        "provider": source.get("provider"),
        "api_version": "2022-11-28",
        "method": "GET",
        "resource_type": source.get("resource_type"),
        "resource_id": source.get("resource_id"),
        "scope": scope,
        "endpoint_contract": endpoint,
        "query_params": params,
        "pagination": "GitHub Link-header pagination; bounded by collector max-pages setting",
        "coverage_status": coverage.get("status"),
        "coverage_reason": coverage.get("reason"),
        "cursor": coverage.get("cursor"),
        "observed_from": coverage.get("observed_from"),
        "observed_to": coverage.get("observed_to"),
        "collector_version": provenance.get("collector_version"),
        "normalizer_version": provenance.get("normalizer_version"),
    }
    return "sha256:" + sha256_bytes(canonical_json(material).encode("utf-8")), "reconstructed", material


def _bundle_logical_identity(bundle: dict[str, Any]) -> dict[str, Any]:
    """Match the ledger's immutable bundle identity, excluding recapture times."""
    coverage = [
        {key: value for key, value in item.items() if key not in {"observed_from", "observed_to"}}
        for item in bundle.get("coverage", [])
    ]
    return {
        "project_id": bundle.get("project_id"),
        "evidence_ids": sorted(bundle.get("evidence_ids", [item.get("evidence_id") for item in bundle.get("evidence", [])])),
        "coverage": sorted(coverage, key=canonical_json),
    }


def _bundle_scope(record: dict[str, Any]) -> str | None:
    return OBJECT_SCOPE.get(record.get("source", {}).get("object_type"))


def _evidence_ref(
    record: dict[str, Any],
    *,
    bundle_map: dict[str, dict[str, Any]],
    ledger_bundle_map: dict[str, dict[str, Any]],
    bundle_digest_map: dict[str, str],
    bundle_evidence_map: dict[str, dict[str, dict[str, Any]]],
    project_registry: dict[str, Any] | None,
    assessment_at: str,
) -> tuple[dict[str, Any], list[str], bool]:
    blockers: list[str] = []
    source = record.get("source", {})
    resource_id = str(source.get("resource_id", ""))
    expected_source_ref = f"github:repository:{resource_id}"
    expected_scope = _bundle_scope(record)
    bundle_refs: list[dict[str, Any]] = []
    query_bases: set[str] = set()
    for bundle_id in sorted(record.get("bundle_ids", [])):
        bundle = bundle_map.get(bundle_id)
        ledger_bundle = ledger_bundle_map.get(bundle_id)
        if bundle is None or ledger_bundle is None:
            blockers.append(f"bundle_reference_unresolved:{bundle_id}")
            continue
        if bundle_digest_map.get(bundle_id) != ledger_bundle.get("bundle_digest"):
            if _bundle_logical_identity(bundle) != _bundle_logical_identity({
                "project_id": ledger_bundle.get("project_id"),
                "evidence_ids": ledger_bundle.get("evidence_ids", []),
                "coverage": ledger_bundle.get("coverage", []),
            }):
                blockers.append(f"bundle_digest_mismatch:{bundle_id}")
        bundle_record = bundle_evidence_map.get(bundle_id, {}).get(record.get("evidence_id"))
        if bundle_record is None:
            blockers.append(f"bundle_evidence_id_missing:{bundle_id}")
        else:
            try:
                if evidence_record_digest(bundle_record) != record.get("record_digest"):
                    blockers.append(f"bundle_record_digest_mismatch:{bundle_id}")
            except (KeyError, TypeError):
                blockers.append(f"bundle_record_invalid:{bundle_id}")
        matches = [
            item for item in ledger_bundle.get("coverage", [])
            if item.get("source_ref") == expected_source_ref
            and (
                item.get("scope") == expected_scope
                or _exact_resource_scope_matches_record(item.get("scope"), record)
            )
        ]
        if not matches:
            blockers.append(f"bundle_coverage_missing:{bundle_id}")
            continue
        for coverage in matches:
            query_hash, query_basis, query_descriptor = _query_hash(coverage, record, project_registry)
            if query_hash is None:
                blockers.append(f"query_hash_{query_basis}:{bundle_id}:{expected_scope}")
            else:
                query_bases.add(query_basis)
            bundle_refs.append({
                "bundle_id": bundle_id,
                "bundle_digest": ledger_bundle["bundle_digest"],
                "schema_version": bundle.get("schema_version", ""),
                "collector_version": bundle.get("collector", {}).get("version", ""),
                "normalizer_version": record.get("provenance", {}).get("normalizer_version", ""),
                "query_hash": query_hash,
                "query_descriptor": query_descriptor,
                "query_hash_basis": query_basis,
                "coverage_status": coverage.get("status", "unknown"),
                "cursor": coverage.get("cursor"),
            })

    payload_digest = "sha256:" + sha256_bytes(canonical_json(record.get("payload", {})).encode("utf-8"))
    result_hash = record.get("provenance", {}).get("payload_digest")
    if result_hash != payload_digest:
        blockers.append("result_hash_mismatch")
    try:
        calculated_record_digest = evidence_record_digest(record)
    except (KeyError, TypeError):
        calculated_record_digest = None
    if calculated_record_digest != record.get("record_digest"):
        blockers.append("record_digest_mismatch")
    if not record.get("evidence_id"):
        blockers.append("evidence_id_missing")
    if not bundle_refs:
        blockers.append("evidence_bundle_reference_missing")
    if record.get("evidence_class") == "model_inferred":
        blockers.append("model_inferred_evidence_not_eligible")

    attribution = dict(record.get("attribution", {
        "state": "unknown", "project_ids": [], "freshness_state": "not_assessed"
    }))
    freshness = assess_record_freshness(record, assessment_at)
    attribution["freshness_state"] = freshness["state"]

    ref = {
        "evidence_id": record.get("evidence_id", ""),
        "source": {
            "provider": source.get("provider", ""),
            "resource_type": source.get("resource_type", ""),
            "resource_id": resource_id,
            "object_type": source.get("object_type", ""),
            "object_id": source.get("object_id") or "",
        },
        "query_hashes": [
            {
                "bundle_id": item["bundle_id"],
                "query_hash": item["query_hash"],
                "basis": item["query_hash_basis"],
                "query_descriptor": item["query_descriptor"],
            }
            for item in bundle_refs if item["query_hash"] is not None
        ],
        "result_hash": result_hash if _is_sha256(result_hash) else payload_digest,
        "record_digest": record.get("record_digest", ""),
        "evidence_class": record.get("evidence_class", "model_inferred"),
        "observed_at": record.get("observed_at", ""),
        "recorded_at": record.get("recorded_at", ""),
        "attribution": attribution,
        "bundle_refs": bundle_refs,
    }
    return ref, blockers, bool(query_bases) and query_bases == {"captured"}


def build_decision_claim_manifest(
    pra_run: dict[str, Any],
    ledger: dict[str, Any],
    bundle_paths: list[Path],
    *,
    project_registry: dict[str, Any] | None = None,
    policy: dict[str, Any] | None = None,
    build_sha: str | None = None,
    generated_at: str | None = None,
    provenance_resolution: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build source-scoped claims; project claims require exact project attribution."""
    if provenance_resolution is None:
        provenance_resolution = {
            "resolution_digest": sha256_bytes(canonical_json([]).encode("utf-8")),
            "quarantined_bundle_ids": [],
        }
    resolution_digest = provenance_resolution.get("resolution_digest")
    quarantined_bundle_ids = provenance_resolution.get("quarantined_bundle_ids", [])
    if not isinstance(resolution_digest, str) or re.fullmatch(r"[a-f0-9]{64}", resolution_digest) is None:
        raise DecisionClaimError("provenance resolution digest is missing or invalid")
    if not isinstance(quarantined_bundle_ids, list) or any(
        not isinstance(item, str) or not item for item in quarantined_bundle_ids
    ):
        raise DecisionClaimError("provenance resolution bundle IDs are invalid")
    quarantined_bundle_ids = set(quarantined_bundle_ids)
    policy = policy if policy is not None else _load_json(POLICY_PATH)
    policy_schema = _load_json(POLICY_SCHEMA)
    policy_errors = list(Draft202012Validator(policy_schema).iter_errors(policy))
    if policy_errors:
        raise DecisionClaimError(f"autonomy policy schema validation failed: {policy_errors[0].message}")

    ledger_schema = _load_json(LEDGER_SCHEMA)
    ledger_errors = list(Draft202012Validator(
        ledger_schema, format_checker=FormatChecker()
    ).iter_errors(ledger))
    ledger_body = {key: value for key, value in ledger.items() if key != "ledger_digest"}
    ledger_integrity = digest(ledger_body) == ledger.get("ledger_digest")
    if ledger_errors or not ledger_integrity:
        raise DecisionClaimError("evidence journal schema or digest validation failed")

    bundle_schema = _load_json(BUNDLE_SCHEMA)
    Draft202012Validator.check_schema(bundle_schema)
    bundle_validator = Draft202012Validator(bundle_schema, format_checker=FormatChecker())
    bundle_map: dict[str, dict[str, Any]] = {}
    bundle_schema_versions: set[str] = set()
    for path in sorted(bundle_paths, key=lambda item: item.as_posix()):
        bundle = _load_json(path)
        errors = list(bundle_validator.iter_errors(bundle))
        if errors:
            raise DecisionClaimError(f"{path}: current Evidence Bundle schema validation failed: {errors[0].message}")
        bundle_id = bundle["bundle_id"]
        if bundle_id in bundle_map:
            raise DecisionClaimError(f"duplicate bundle ID in DecisionClaim inputs: {bundle_id}")
        bundle_map[bundle_id] = bundle
        bundle_schema_versions.add(bundle["schema_version"])

    ledger_bundle_map = {item["bundle_id"]: item for item in ledger.get("bundles", [])}
    bundle_digest_map = {bundle_id: digest(bundle) for bundle_id, bundle in bundle_map.items()}
    bundle_evidence_map = {
        bundle_id: {item["evidence_id"]: item for item in bundle.get("evidence", [])}
        for bundle_id, bundle in bundle_map.items()
    }
    evidence_map = {item["evidence_id"]: item for item in ledger.get("records", [])}
    if len(evidence_map) != len(ledger.get("records", [])):
        raise DecisionClaimError("evidence journal contains duplicate Evidence IDs")
    current_bundle_schema_version = bundle_schema.get("properties", {}).get("schema_version", {}).get("const")
    bundle_schema_sha256 = sha256_bytes(BUNDLE_SCHEMA.read_bytes())
    ledger_schema_sha256 = sha256_bytes(LEDGER_SCHEMA.read_bytes())
    policy_digest = digest(policy)
    policy_context = {
        "policy_id": policy["policy_id"],
        "schema_version": policy["schema_version"],
        "policy_digest": policy_digest,
        "status": policy["status"],
        "role": "execution_boundary_context_only",
    }
    planner = {
        "name": pra_run["protocol"],
        "version": pra_run["protocol_version"],
        "run_id": pra_run["run_id"],
        "build_sha": build_sha if isinstance(build_sha, str) and re.fullmatch(r"[a-f0-9]{40}", build_sha) else None,
    }
    journal = {
        "ledger_id": ledger["ledger_id"],
        "schema_version": ledger["schema_version"],
        "normalizer_version": ledger["normalizer_version"],
        "ledger_digest": ledger["ledger_digest"],
        "integrity_verified": True,
    }
    schema_freshness = {
        "bundle_schema_versions": sorted(bundle_schema_versions),
        "current_bundle_schema_version": current_bundle_schema_version,
        "bundle_schema_sha256": bundle_schema_sha256,
        "ledger_schema_version": ledger["schema_version"],
        "ledger_schema_sha256": ledger_schema_sha256,
        "validated_at": generated_at or pra_run["generated_at"],
        "state": "current" if not bundle_schema_versions or bundle_schema_versions == {current_bundle_schema_version} else "stale",
    }

    claim_schema = _load_json(CLAIM_SCHEMA)
    evidence_ref_cache: dict[str, tuple[dict[str, Any], list[str], bool]] = {}
    claims: list[dict[str, Any]] = []
    skipped_unlinked_dimensions: list[dict[str, Any]] = []
    for assessment in pra_run.get("assessments", []):
        subject = assessment["subject"]
        for dimension in assessment.get("dimensions", []):
            claim_text = dimension.get("claim")
            if not isinstance(claim_text, str) or not claim_text.strip():
                continue
            evidence_ids = sorted(set(dimension.get("evidence_ids", [])))
            if not evidence_ids:
                skipped_unlinked_dimensions.append({
                    "subject": subject,
                    "dimension": dimension["dimension"],
                    "claim": claim_text,
                    "support_label": dimension["support_label"],
                    "reason": "claim_has_no_evidence_ids",
                })
                continue
            blockers: list[str] = []
            limitations = list(dimension.get("limitations", []))
            if schema_freshness["state"] != "current":
                blockers.append("evidence_bundle_schema_version_stale")
            evidence_refs = []
            captured_only = True
            for evidence_id in evidence_ids:
                record = evidence_map.get(evidence_id)
                if record is None:
                    blockers.append(f"evidence_id_unresolved:{evidence_id}")
                    continue
                for quarantined_bundle_id in sorted(set(record.get("bundle_ids", [])) & quarantined_bundle_ids):
                    blockers.append(
                        f"{evidence_id}:bundle_provenance_quarantined:{quarantined_bundle_id}"
                    )
                if evidence_id not in evidence_ref_cache:
                    evidence_ref_cache[evidence_id] = _evidence_ref(
                        record, bundle_map=bundle_map, ledger_bundle_map=ledger_bundle_map,
                        bundle_digest_map=bundle_digest_map, bundle_evidence_map=bundle_evidence_map,
                        project_registry=project_registry,
                        assessment_at=generated_at or pra_run["generated_at"],
                    )
                ref, ref_blockers, captured_query = evidence_ref_cache[evidence_id]
                if ref.get("bundle_refs"):
                    evidence_refs.append(ref)
                else:
                    blockers.append(f"{evidence_id}:bundle_reference_unresolved")
                blockers.extend(f"{evidence_id}:{item}" for item in ref_blockers)
                captured_only = captured_only and captured_query
                source_id = (
                    f"{record['source']['provider']}:{record['source']['resource_type']}:"
                    f"{record['source']['resource_id']}"
                )
                if subject["type"] == "source_candidate":
                    if source_id != subject.get("source_resource_id"):
                        blockers.append(f"{evidence_id}:source_candidate_mismatch")
                elif subject["type"] == "strategic_project":
                    attribution = record.get("attribution", {})
                    if (
                        attribution.get("state") != "project_specific"
                        or attribution.get("project_ids") != [subject.get("project_id")]
                    ):
                        blockers.append(f"{evidence_id}:project_attribution_not_verified")
                else:
                    blockers.append("unsupported_claim_subject_type")
                if record.get("evidence_class") == "model_inferred":
                    blockers.append(f"{evidence_id}:model_inferred_evidence_not_eligible")
                if record.get("coverage", {}).get("status") != "complete_for_declared_scope":
                    limitations.append(f"{evidence_id}:source coverage is not complete for the declared scope.")
                if record.get("attribution", {}).get("state") in {"unattributed", "disputed"}:
                    limitations.append(
                        f"{evidence_id}:project attribution is {record['attribution']['state']}; this claim remains source-scoped."
                    )
            blockers = sorted(set(blockers))
            if blockers:
                status = "blocked"
            elif captured_only:
                status = "captured"
            else:
                status = "reconstructed"
            if not evidence_refs:
                skipped_unlinked_dimensions.append({
                    "subject": subject,
                    "dimension": dimension["dimension"],
                    "claim": claim_text,
                    "support_label": dimension["support_label"],
                    "evidence_ids": evidence_ids,
                    "reason": "claim_has_no_resolvable_evidence_refs",
                    "blockers": sorted(set(blockers)),
                })
                continue
            identity = {
                "subject": subject,
                "dimension": dimension["dimension"],
                "claim": claim_text,
                "support_label": dimension["support_label"],
                "evidence_ids": evidence_ids,
                "pra_run_id": pra_run["run_id"],
                "planner": planner,
                "policy_digest": policy_digest,
                "ledger_digest": ledger["ledger_digest"],
                "provenance_resolution_digest": resolution_digest,
                "bundle_schema_sha256": bundle_schema_sha256,
                "ledger_schema_sha256": ledger_schema_sha256,
            }
            claim_id = "decision-claim:sha256:" + sha256_bytes(canonical_json(identity).encode("utf-8"))
            claim = {
                "schema_version": "1.0",
                "claim_id": claim_id,
                "subject": subject,
                "dimension": dimension["dimension"],
                "claim": claim_text,
                "support_label": dimension["support_label"],
                "evidence_ids": evidence_ids,
                "evidence_refs": sorted(evidence_refs, key=lambda item: item["evidence_id"]),
                "planner": planner,
                "policy": policy_context,
                "journal": journal,
                "schema_freshness": schema_freshness,
                "traceability_status": status,
                "blockers": blockers,
                "limitations": sorted(set(limitations)),
                "created_at": generated_at or pra_run["generated_at"],
            }
            claim_errors = list(Draft202012Validator(
                claim_schema, format_checker=FormatChecker()
            ).iter_errors(claim))
            if claim_errors:
                raise DecisionClaimError(
                    f"DecisionClaim schema validation failed for {claim_id}: {claim_errors[0].message}"
                )
            claims.append(claim)

    skipped_unlinked_dimensions.sort(key=canonical_json)
    counts = {
        "claim_count": len(claims),
        "skipped_unlinked_dimension_count": len(skipped_unlinked_dimensions),
        "captured_query_claim_count": sum(item["traceability_status"] == "captured" for item in claims),
        "reconstructed_query_claim_count": sum(item["traceability_status"] == "reconstructed" for item in claims),
        "blocked_claim_count": sum(item["traceability_status"] == "blocked" for item in claims),
        "evidence_reference_count": sum(len(item["evidence_refs"]) for item in claims),
        "unique_evidence_reference_count": len({
            evidence_id for item in claims for evidence_id in item["evidence_ids"]
        }),
    }
    traceable = counts["captured_query_claim_count"] + counts["reconstructed_query_claim_count"]
    counts["traceable_claim_count"] = traceable
    counts["traceability_ratio"] = traceable / len(claims) if claims else None
    counts["captured_query_ratio"] = counts["captured_query_claim_count"] / len(claims) if claims else None
    inputs = {
        "pra_run_id": pra_run["run_id"],
        "ledger_digest": ledger["ledger_digest"],
        "policy_digest": policy_digest,
        "bundle_schema_sha256": bundle_schema_sha256,
        "ledger_schema_sha256": ledger_schema_sha256,
        "provenance_resolution_digest": resolution_digest,
        "planner_version": pra_run["protocol_version"],
        "build_sha": planner["build_sha"],
    }
    manifest_material = {
        "inputs": inputs,
        "claim_ids": [item["claim_id"] for item in claims],
        "skipped_unlinked_dimensions": skipped_unlinked_dimensions,
    }
    manifest = {
        "schema_version": "1.0",
        "manifest_id": "decision-claims:sha256:" + sha256_bytes(canonical_json(manifest_material).encode("utf-8")),
        "generated_at": generated_at or pra_run["generated_at"],
        "inputs": inputs,
        "summary": counts,
        "claims": claims,
        "skipped_unlinked_dimensions": skipped_unlinked_dimensions,
    }
    manifest_schema = _load_json(MANIFEST_SCHEMA)
    manifest_errors = list(Draft202012Validator(
        manifest_schema, format_checker=FormatChecker()
    ).iter_errors(manifest))
    if manifest_errors:
        raise DecisionClaimError(f"DecisionClaim manifest schema validation failed: {manifest_errors[0].message}")
    return manifest
