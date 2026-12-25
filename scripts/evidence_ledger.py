"""Build an append-only, deterministic ledger from validated Evidence Bundles."""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

try:
    from scripts.audit_evidence_bundle import audit_bundle
    from scripts.evidence_contract import validate_bundle
    from scripts.evidence_ledger_storage import EvidenceLedgerStorageError, load_evidence_ledger
except ModuleNotFoundError:
    from audit_evidence_bundle import audit_bundle
    from evidence_contract import validate_bundle
    from evidence_ledger_storage import EvidenceLedgerStorageError, load_evidence_ledger

ROOT = Path(__file__).resolve().parents[1]
LEDGER_SCHEMA = ROOT / "schemas" / "evidence-ledger-v1.schema.json"
BUNDLE_SCHEMA = ROOT / "schemas" / "evidence-bundle.schema.json"
NORMALIZER_VERSION = "1"


class EvidenceLedgerError(ValueError):
    """Raised when ledger replay or reconciliation is unsafe."""


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def evidence_record_digest(evidence: dict[str, Any]) -> str:
    """Digest immutable snapshot identity, not per-capture envelope metadata.

    evidence_id is stable for an unchanged normalized source snapshot. Re-observing
    that snapshot changes observed_at/recorded_at and may change bundle coverage, but
    must not turn the same evidence identity into a conflicting record. Those capture
    details remain preserved by the immutable Evidence Bundles and bundle ledger.
    """
    provenance = evidence["provenance"]
    identity = {
        "evidence_id": evidence["evidence_id"],
        "source": evidence["source"],
        "evidence_class": evidence["evidence_class"],
        "observation_type": evidence["observation_type"],
        "occurred_at": evidence["occurred_at"],
        "payload_digest": provenance["payload_digest"],
        "normalizer_version": provenance["normalizer_version"],
        "payload": evidence["payload"],
        "supersedes": evidence["supersedes"],
    }
    return digest(identity)


def _schema(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(value)
    return value


def _bundle_logical_identity(entry: dict[str, Any]) -> dict[str, Any]:
    """Return the stable identity promised by the Evidence Bundle contract.

    Capture timestamps describe when an unchanged logical snapshot was observed;
    they do not create a new bundle identity. Source, evidence membership, and
    declared coverage semantics remain identity-bearing.
    """
    coverage = [
        {key: value for key, value in item.items() if key not in {"observed_from", "observed_to"}}
        for item in entry["coverage"]
    ]
    return {
        "project_id": entry["project_id"],
        "evidence_ids": sorted(entry["evidence_ids"]),
        "coverage": sorted(coverage, key=canonical_json),
    }


def _validate_ledger(ledger: dict[str, Any]) -> None:
    schema = _schema(LEDGER_SCHEMA)
    errors = list(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(ledger))
    if errors:
        raise EvidenceLedgerError(f"existing ledger schema validation failed: {errors[0].message}")
    body = {key: value for key, value in ledger.items() if key != "ledger_digest"}
    if digest(body) != ledger["ledger_digest"]:
        raise EvidenceLedgerError("existing ledger digest mismatch")
    bundle_ids = [item["bundle_id"] for item in ledger["bundles"]]
    evidence_ids = [item["evidence_id"] for item in ledger["records"]]
    if len(bundle_ids) != len(set(bundle_ids)) or len(evidence_ids) != len(set(evidence_ids)):
        raise EvidenceLedgerError("existing ledger contains duplicate immutable identities")


def _attribution(source: dict[str, Any], registry: dict[str, Any] | None) -> dict[str, Any]:
    if registry is None:
        return {"state": "unknown", "project_ids": [], "freshness_state": "not_assessed"}
    source_id = f"{source['provider']}:{source['resource_type']}:{source['resource_id']}"
    if not any(item["source_resource_id"] == source_id for item in registry.get("source_resources", [])):
        return {"state": "unknown", "project_ids": [], "freshness_state": "not_assessed"}
    try:
        from scripts.project_registry import resolve_source_attribution
    except ModuleNotFoundError:
        from project_registry import resolve_source_attribution
    resolved = resolve_source_attribution(registry, source_id)
    return {
        "state": resolved["state"],
        "project_ids": resolved["project_ids"],
        "freshness_state": "not_assessed",
    }


def build_ledger(
    bundle_paths: list[Path],
    *,
    project_registry: dict[str, Any] | None = None,
    existing_ledger: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Merge a full replay input with prior ledger state without rewriting history."""
    existing_ledger_error: EvidenceLedgerError | None = None
    if existing_ledger is not None:
        try:
            _validate_ledger(existing_ledger)
        except EvidenceLedgerError as exc:
            if "existing ledger schema validation failed" not in str(exc):
                raise
            existing_ledger_error = exc
        if existing_ledger.get("normalizer_version") != NORMALIZER_VERSION:
            raise EvidenceLedgerError("existing ledger normalizer version requires an explicit migration")

    bundle_validator = Draft202012Validator(_schema(BUNDLE_SCHEMA), format_checker=FormatChecker())
    bundles: dict[str, dict[str, Any]] = {}
    records: dict[str, dict[str, Any]] = {}
    if existing_ledger and existing_ledger_error is None:
        bundles.update({item["bundle_id"]: item for item in existing_ledger["bundles"]})
        records.update({item["evidence_id"]: item for item in existing_ledger["records"]})

    for path in sorted(bundle_paths, key=lambda item: item.as_posix()):
        try:
            bundle = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise EvidenceLedgerError(f"{path}: invalid bundle JSON ({type(exc).__name__})") from None
        errors = list(bundle_validator.iter_errors(bundle))
        if errors:
            raise EvidenceLedgerError(f"{path}: Evidence Bundle schema validation failed: {errors[0].message}")
        contract_errors = validate_bundle(bundle)
        if contract_errors:
            raise EvidenceLedgerError(f"{path}: Evidence Bundle contract failed: {contract_errors[0]}")
        privacy_errors = audit_bundle(bundle)
        if privacy_errors:
            raise EvidenceLedgerError(f"{path}: Evidence Bundle privacy audit failed: {privacy_errors[0]}")

        bundle_id = bundle["bundle_id"]
        bundle_digest = digest(bundle)
        entry = {
            "bundle_id": bundle_id,
            "project_id": bundle["project_id"],
            "created_at": bundle["created_at"],
            "bundle_digest": bundle_digest,
            "evidence_ids": sorted(item["evidence_id"] for item in bundle["evidence"]),
            "coverage": sorted(
                [{"source_ref": item["source_ref"], "scope": item["scope"], "status": item["status"],
                  "reason": item.get("reason"), "observed_from": item.get("observed_from"),
                  "observed_to": item.get("observed_to"), "cursor": item.get("cursor"),
                  **({"query_hash": item["query_hash"]} if item.get("query_hash") else {}),
                  **({"query_descriptor": item["query_descriptor"]} if item.get("query_descriptor") else {})}
                 for item in bundle["coverage"]],
                key=lambda item: (item["source_ref"], item["scope"], item["status"], item["reason"] or ""),
            ),
        }
        prior_bundle = bundles.get(bundle_id)
        if prior_bundle and prior_bundle["bundle_digest"] != bundle_digest:
            if _bundle_logical_identity(prior_bundle) != _bundle_logical_identity(entry):
                raise EvidenceLedgerError(f"bundle_id reused with different logical content: {bundle_id}")
            # Keep the first immutable capture in the append-only ledger. The
            # recapture changes only timestamps and must not rewrite history.
            entry = prior_bundle
        bundles[bundle_id] = entry

        for evidence in bundle["evidence"]:
            evidence_id = evidence["evidence_id"]
            record_digest = evidence_record_digest(evidence)
            prior = records.get(evidence_id)
            if prior:
                if prior["record_digest"] != record_digest:
                    raise EvidenceLedgerError(
                        f"evidence_id reused with different content; create a new ID and supersedes link: {evidence_id}"
                    )
                prior["bundle_ids"] = sorted(set(prior["bundle_ids"]) | {bundle_id})
                prior["bundle_project_ids"] = sorted(set(prior["bundle_project_ids"]) | {bundle["project_id"]})
                continue
            records[evidence_id] = {
                **evidence,
                "bundle_ids": [bundle_id],
                "bundle_project_ids": [bundle["project_id"]],
                "attribution": _attribution(evidence["source"], project_registry),
                "record_digest": record_digest,
            }

    if existing_ledger_error is not None:
        prior_bundles = existing_ledger.get("bundles")
        prior_records = existing_ledger.get("records")
        if not isinstance(prior_bundles, list) or not isinstance(prior_records, list):
            raise existing_ledger_error
        prior_bundle_ids = {item.get("bundle_id") for item in prior_bundles if isinstance(item, dict)}
        prior_evidence_ids = {item.get("evidence_id") for item in prior_records if isinstance(item, dict)}
        if (len(prior_bundle_ids) != len(prior_bundles)
                or len(prior_evidence_ids) != len(prior_records)
                or not prior_bundle_ids.issubset(bundles)
                or not prior_evidence_ids.issubset(records)):
            raise EvidenceLedgerError(
                "existing ledger is invalid and its complete append-only bundle history is not available for safe reconstruction"
            ) from existing_ledger_error
        for prior in prior_bundles:
            rebuilt = bundles[prior["bundle_id"]]
            if (prior.get("bundle_digest") != rebuilt["bundle_digest"]
                    or sorted(prior.get("evidence_ids", [])) != rebuilt["evidence_ids"]):
                raise EvidenceLedgerError(
                    "existing ledger is invalid and a prior immutable bundle does not match its canonical source bundle"
                ) from existing_ledger_error
        for prior in prior_records:
            rebuilt = records[prior["evidence_id"]]
            if prior.get("record_digest") != rebuilt["record_digest"]:
                raise EvidenceLedgerError(
                    "existing ledger is invalid and a prior evidence record does not match its canonical source bundle"
                ) from existing_ledger_error
        # The complete immutable bundle history is present and matches every surviving
        # digest. Rebuild derived ledger rows and summaries from those canonical bundles.
        # This repairs missing derived fields/rows without discarding source history.

    for evidence_id, record in records.items():
        supersedes = record["supersedes"]
        if supersedes is not None and (supersedes == evidence_id or supersedes not in records):
            raise EvidenceLedgerError(f"invalid supersedes reference from {evidence_id}")
    for evidence_id in records:
        visited = set()
        current = evidence_id
        while current in records and records[current]["supersedes"] is not None:
            current = records[current]["supersedes"]
            if current in visited or current == evidence_id:
                raise EvidenceLedgerError("supersedes cycle detected")
            visited.add(current)

    ordered_bundles = sorted(bundles.values(), key=lambda item: item["bundle_id"])
    ordered_records = sorted(records.values(), key=lambda item: item["evidence_id"])
    coverage_counts: Counter[str] = Counter()
    coverage_bundle_ids: dict[str, set[str]] = defaultdict(set)
    for bundle in ordered_bundles:
        for coverage in bundle["coverage"]:
            coverage_counts[coverage["status"]] += 1
            coverage_bundle_ids[coverage["status"]].add(bundle["bundle_id"])
    evidence_classes = Counter(item["evidence_class"] for item in ordered_records)
    attribution_counts = Counter(item["attribution"]["state"] for item in ordered_records)
    from datetime import datetime, timezone
    observed = sorted(
        ordered_records,
        key=lambda item: datetime.fromisoformat(item["observed_at"].replace("Z", "+00:00")).astimezone(timezone.utc),
    )
    window = {"start": observed[0]["observed_at"] if observed else None, "end": observed[-1]["observed_at"] if observed else None}
    all_evidence_ids = [item["evidence_id"] for item in ordered_records]
    all_bundle_ids = [item["bundle_id"] for item in ordered_bundles]
    metrics = []
    if ordered_records:
        metrics.append({
            "metric_id": "evidence-record-count-v1", "name": "distinct_evidence_record_count",
            "formula_version": "1", "cohort": {"scope": "all accepted records"}, "window": window,
            "value": len(ordered_records), "unit": "records", "source_evidence_ids": all_evidence_ids,
            "source_bundle_ids": all_bundle_ids,
            "missing_data_semantics": "Counts observed distinct evidence records only; absence is not zero.",
            "limitations": ["Count does not establish relevance, completeness, project value, or outcome."],
        })
        for evidence_class, count in sorted(evidence_classes.items()):
            selected = [item for item in ordered_records if item["evidence_class"] == evidence_class]
            metrics.append({
                "metric_id": f"evidence-class-{evidence_class}-v1", "name": "evidence_count_by_class",
                "formula_version": "1", "cohort": {"evidence_class": evidence_class}, "window": window,
                "value": count, "unit": "records", "source_evidence_ids": [item["evidence_id"] for item in selected],
                "source_bundle_ids": sorted({bundle_id for item in selected for bundle_id in item["bundle_ids"]}),
                "missing_data_semantics": "Counts observed records in this class; an absent class is not interpreted as zero.",
                "limitations": ["Evidence class describes capture semantics, not evidential strength."],
            })
    daily: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in ordered_records:
        day = record["observed_at"][:10]
        daily[day].append(record)
    for day, day_records in sorted(daily.items()):
        metrics.append({
            "metric_id": f"evidence-observed-day-{day}-v1", "name": "observed_evidence_count_by_day",
            "formula_version": "1", "cohort": {"observed_day_utc": day},
            "window": {"start": min(item["observed_at"] for item in day_records), "end": max(item["observed_at"] for item in day_records)},
            "value": len(day_records), "unit": "records",
            "source_evidence_ids": sorted(item["evidence_id"] for item in day_records),
            "source_bundle_ids": sorted({bundle_id for item in day_records for bundle_id in item["bundle_ids"]}),
            "missing_data_semantics": "Counts observed records on this UTC date; no record does not imply zero underlying activity.",
            "limitations": ["UTC calendar-day grouping is a reporting cohort, not a causal or completeness claim."],
        })
    for status, count in sorted(coverage_counts.items()):
        selected_bundles = coverage_bundle_ids[status]
        selected_records = [item for item in ordered_records if set(item["bundle_ids"]) & selected_bundles]
        metrics.append({
            "metric_id": f"coverage-{status}-v1", "name": "coverage_observation_count",
            "formula_version": "1", "cohort": {"coverage_status": status}, "window": window,
            "value": count, "unit": "coverage_observations",
            "source_evidence_ids": sorted({item["evidence_id"] for item in selected_records}),
            "source_bundle_ids": sorted(selected_bundles),
            "missing_data_semantics": "Counts declared coverage observations only; absent coverage is unknown, not complete.",
            "limitations": ["Coverage is limited to the scope declared by each collector."],
        })
    body = {
        "schema_version": "1.0", "ledger_id": "openstrategist-evidence-ledger",
        "normalizer_version": NORMALIZER_VERSION, "bundles": ordered_bundles, "records": ordered_records,
        "metrics": metrics,
        "summary": {
            "bundle_count": len(ordered_bundles), "record_count": len(ordered_records),
            "coverage_by_status": dict(sorted(coverage_counts.items())),
            "evidence_by_class": dict(sorted(evidence_classes.items())),
            "attribution_by_state": dict(sorted(attribution_counts.items())),
        },
    }
    return {**body, "ledger_digest": digest(body)}



def build_analysis_ledger(
    ledger: dict[str, Any],
    quarantined_bundle_ids: list[str] | set[str],
    *,
    project_registry: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a derived analysis view without mutating the append-only canonical ledger.

    Every record associated with a quarantined bundle is excluded from decision
    analysis. The original ledger remains unchanged and is retained for audit.
    """
    if not isinstance(quarantined_bundle_ids, (list, set, tuple)) or any(
        not isinstance(item, str) or not item for item in quarantined_bundle_ids
    ):
        raise EvidenceLedgerError("quarantined bundle IDs must be a collection of non-empty strings")
    excluded = set(quarantined_bundle_ids)
    known = {item["bundle_id"] for item in ledger.get("bundles", [])}
    excluded.intersection_update(known)
    if not excluded:
        return build_ledger([], project_registry=project_registry, existing_ledger=ledger)

    bundles = [
        item for item in ledger["bundles"]
        if item["bundle_id"] not in excluded
    ]
    records = [
        item for item in ledger["records"]
        if not (set(item.get("bundle_ids", [])) & excluded)
    ]
    # build_ledger validates this deterministic seed and recomputes all metrics
    # and summary counts from the retained immutable records.
    filtered_body = {
        "schema_version": ledger["schema_version"],
        "ledger_id": ledger["ledger_id"],
        "normalizer_version": ledger["normalizer_version"],
        "bundles": bundles,
        "records": records,
        "metrics": [],
        "summary": {
            "bundle_count": len(bundles),
            "record_count": len(records),
            "coverage_by_status": {},
            "evidence_by_class": {},
            "attribution_by_state": {},
        },
    }
    filtered_seed = {
        **filtered_body,
        "ledger_digest": digest(filtered_body),
    }
    return build_ledger(
        [],
        project_registry=project_registry,
        existing_ledger=filtered_seed,
    )

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-dir", type=Path, required=True)
    parser.add_argument("--project-registry", type=Path)
    parser.add_argument("--existing-ledger", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        paths = sorted(args.evidence_dir.rglob("*.json")) if args.evidence_dir.exists() else []
        registry = json.loads(args.project_registry.read_text(encoding="utf-8")) if args.project_registry else None
        existing = load_evidence_ledger(args.existing_ledger) if args.existing_ledger else None
        ledger = build_ledger(paths, project_registry=registry, existing_ledger=existing)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(ledger, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    except (OSError, UnicodeError, json.JSONDecodeError, EvidenceLedgerError, EvidenceLedgerStorageError) as exc:
        print(json.dumps({"status": "error", "reason": str(exc)}, sort_keys=True))
        return 2
    print(json.dumps(ledger["summary"], sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
