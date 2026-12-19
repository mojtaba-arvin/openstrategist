"""Validate append-only Evidence Bundle provenance quarantine manifests."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker


ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "schemas" / "evidence-provenance-resolution-v1.schema.json"
RESOLUTION_DIR = Path("data") / "evidence-ledger" / "provenance-resolutions"


class ProvenanceResolutionError(ValueError):
    """Raised when a provenance quarantine cannot be replayed safely."""


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def evidence_ids_sha256(evidence_ids: list[str]) -> str:
    """Hash sorted evidence IDs as UTF-8 lines with one trailing LF."""
    material = "".join(f"{item}\n" for item in sorted(set(evidence_ids)))
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


def record_identity_sha256(records: list[dict[str, Any]]) -> str:
    """Hash immutable evidence_id/record_digest pairs in stable order."""
    ordered = sorted(records, key=lambda item: item["evidence_id"])
    material = "".join(
        f"{item['evidence_id']}\t{item['record_digest']}\n"
        for item in ordered
    )
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


def _load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ProvenanceResolutionError(f"{path}: invalid provenance resolution JSON ({type(exc).__name__})") from None
    if not isinstance(value, dict):
        raise ProvenanceResolutionError(f"{path}: provenance resolution must be a JSON object")
    return value


def load_provenance_resolutions(root: Path, ledger: dict[str, Any]) -> dict[str, Any]:
    """Load and replay quarantines against immutable ledger record identities.

    The ledger digest recorded in a migration is historical context, not a requirement
    that future append-only ledger versions remain byte-identical. The exact affected
    evidence-ID set is re-derived and must continue to match the migration's count and
    digest. Any changed membership fails closed.
    """
    root = Path(root)
    directory = root / RESOLUTION_DIR
    paths = sorted(directory.glob("*.json")) if directory.exists() else []
    empty_digest = hashlib.sha256(canonical_json([]).encode("utf-8")).hexdigest()
    if not paths:
        return {
            "schema_version": "1.0",
            "resolution_digest": empty_digest,
            "quarantined_bundle_ids": [],
            "quarantined_evidence_ids": [],
            "summary": {"bundle_count": 0, "record_count": 0},
        }

    try:
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        raise ProvenanceResolutionError(f"cannot load provenance resolution schema ({type(exc).__name__})") from None
    validator = Draft202012Validator(schema, format_checker=FormatChecker())

    ledger_id = ledger.get("ledger_id")
    schema_version = ledger.get("schema_version")
    normalizer_version = ledger.get("normalizer_version")
    records = ledger.get("records")
    if not isinstance(records, list):
        raise ProvenanceResolutionError("Evidence Ledger records must be an array")

    seen_resolution_ids: set[str] = set()
    seen_bundle_ids: set[str] = set()
    quarantined_ids: set[str] = set()
    manifests: list[dict[str, Any]] = []

    for path in paths:
        manifest = _load_json(path)
        errors = list(validator.iter_errors(manifest))
        if errors:
            raise ProvenanceResolutionError(f"{path}: schema validation failed: {errors[0].message}")

        resolution_id = manifest["resolution_id"]
        bundle_id = manifest["bundle_id"]
        if resolution_id in seen_resolution_ids:
            raise ProvenanceResolutionError(f"{path}: duplicate resolution_id {resolution_id}")
        if bundle_id in seen_bundle_ids:
            raise ProvenanceResolutionError(f"{path}: duplicate quarantine for bundle_id {bundle_id}")
        seen_resolution_ids.add(resolution_id)
        seen_bundle_ids.add(bundle_id)

        binding = manifest["ledger_binding"]
        if (
            binding["ledger_id"] != ledger_id
            or binding["schema_version"] != schema_version
            or binding["normalizer_version"] != normalizer_version
        ):
            raise ProvenanceResolutionError(f"{path}: Evidence Ledger identity or normalizer binding mismatch")

        bundle_matches = [
            item for item in ledger.get("bundles", [])
            if item.get("bundle_id") == bundle_id
        ]
        if len(bundle_matches) != 1:
            raise ProvenanceResolutionError(f"{path}: original bundle metadata is missing or ambiguous")
        bundle_metadata = bundle_matches[0]
        bundle_binding = manifest["bundle_binding"]
        if (
            bundle_metadata.get("bundle_digest") != bundle_binding["bundle_digest"]
            or bundle_metadata.get("project_id") != bundle_binding["project_id"]
        ):
            raise ProvenanceResolutionError(f"{path}: original bundle metadata mismatch")

        affected_records = [
            record for record in records
            if bundle_id in record.get("bundle_ids", [])
        ]
        affected = sorted(record["evidence_id"] for record in affected_records)
        if len(affected) != len(set(affected)):
            raise ProvenanceResolutionError(f"{path}: duplicate evidence IDs in affected ledger records")
        if any(not isinstance(record.get("record_digest"), str) for record in affected_records):
            raise ProvenanceResolutionError(f"{path}: affected record is missing its immutable record_digest")

        expected = manifest["affected_records"]
        if len(affected) != expected["count"]:
            raise ProvenanceResolutionError(
                f"{path}: affected record count mismatch: expected {expected['count']}, found {len(affected)}"
            )
        if (
            bundle_binding["record_count"] != manifest["source"]["bundle_record_count"]
            or bundle_binding["record_count"] != len(affected)
        ):
            raise ProvenanceResolutionError(f"{path}: original bundle record count mismatch")
        actual_digest = evidence_ids_sha256(affected)
        if actual_digest != expected["evidence_ids_sha256"]:
            raise ProvenanceResolutionError(f"{path}: affected evidence identity digest mismatch")
        actual_record_identity_digest = record_identity_sha256(affected_records)
        if actual_record_identity_digest != expected["record_identity_sha256"]:
            raise ProvenanceResolutionError(f"{path}: immutable record digest set mismatch")

        quarantined_ids.update(affected)
        manifests.append(manifest)

    manifests.sort(key=lambda item: item["resolution_id"])
    resolution_digest = hashlib.sha256(canonical_json(manifests).encode("utf-8")).hexdigest()
    return {
        "schema_version": "1.0",
        "resolution_digest": resolution_digest,
        "quarantined_bundle_ids": sorted(seen_bundle_ids),
        "quarantined_evidence_ids": sorted(quarantined_ids),
        "summary": {
            "bundle_count": len(seen_bundle_ids),
            "record_count": len(quarantined_ids),
        },
    }



