from __future__ import annotations

import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.evidence_ledger import build_ledger
from scripts.github_collector import query_provenance
from scripts.provenance_resolution import (
    ProvenanceResolutionError,
    evidence_ids_sha256,
    load_provenance_resolutions,
    record_identity_sha256,
)

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = json.loads((ROOT / "examples/evidence-bundles/github-pull-request.json").read_text(encoding="utf-8"))


def make_bundle() -> dict:
    bundle = copy.deepcopy(EXAMPLE)
    bundle["bundle_id"] = "github-bundle:sha256:" + "f" * 64
    evidence = bundle["evidence"][0]
    evidence["provenance"]["payload_digest"] = "sha256:" + hashlib.sha256(
        json.dumps(evidence["payload"], ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    bundle["coverage"][0].update(query_provenance(
        "12345",
        "pull_requests",
        "https://api.github.com/repos/example/repo/pulls?per_page=100&state=all",
        max_pages=10,
        status="complete_for_declared_scope",
        reason=None,
        cursor=None,
    ))
    return bundle


def make_manifest(ledger: dict, bundle_id: str) -> dict:
    affected_records = [
        record for record in ledger["records"]
        if bundle_id in record.get("bundle_ids", [])
    ]
    affected = sorted(record["evidence_id"] for record in affected_records)
    bundle_metadata = next(item for item in ledger["bundles"] if item["bundle_id"] == bundle_id)
    return {
        "schema_version": "1.0",
        "normalizer_version": "1",
        "resolution_id": "provenance-resolution:test-missing-bundle",
        "status": "quarantined",
        "migration_date": "2026-12-19",
        "bundle_id": bundle_id,
        "bundle_binding": {
            "bundle_digest": bundle_metadata["bundle_digest"],
            "project_id": bundle_metadata["project_id"],
            "record_count": len(affected),
        },
        "reason": "The original source artifact is unavailable.",
        "ledger_binding": {
            "ledger_id": ledger["ledger_id"],
            "schema_version": ledger["schema_version"],
            "normalizer_version": ledger["normalizer_version"],
            "ledger_digest": ledger["ledger_digest"],
            "record_count": ledger["summary"]["record_count"],
        },
        "source": {
            "workflow_path": ".github/workflows/collect-github-evidence.yml",
            "workflow_run_id": 1,
            "source_sha": "a" * 40,
            "run_created_at": "2026-12-18T03:47:37Z",
            "artifact_id": 2,
            "artifact_name": "evidence-bundles-test",
            "artifact_zip_sha256": "b" * 64,
            "artifact_size_bytes": 100,
            "artifact_retention_days": 1,
            "artifact_retrieval_status": "expired_404",
            "bundle_filename": "bundle-test.json",
            "bundle_record_count": len(affected),
            "bundle_validation_status": "passed",
            "bundle_privacy_audit_status": "passed",
            "coverage_unavailable_count": 0,
            "coverage_partial_count": 0,
            "example_evidence_id": affected[0],
        },
        "affected_records": {
            "count": len(affected),
            "evidence_ids_sha256": evidence_ids_sha256(affected),
            "record_identity_sha256": record_identity_sha256(affected_records),
            "record_identity_encoding": "sorted-utf8-evidence-id-tab-record-digest-lf-trailing-newline",
            "encoding": "sorted-utf8-ids-lf-trailing-newline",
            "identity_preserved": True,
            "bundle_reference_preserved": True,
        },
        "decision_claim_impact": {
            "count": len(affected),
            "evidence_ids_sha256": evidence_ids_sha256(affected),
            "encoding": "sorted-utf8-ids-lf-trailing-newline",
        },
        "recovery": {
            "original_collector_artifact_retrievable": False,
            "synthetic_replacement_created": False,
            "immutable_record_rewrite_allowed": False,
            "required_resolution": "remain-quarantined",
        },
    }


class ProvenanceResolutionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.bundle_path = self.root / "bundle.json"
        self.bundle = make_bundle()
        self.bundle_path.write_text(json.dumps(self.bundle), encoding="utf-8")
        self.ledger = build_ledger([self.bundle_path])
        self.resolution_dir = self.root / "data" / "evidence-ledger" / "provenance-resolutions"
        self.resolution_dir.mkdir(parents=True)

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def write_manifest(self, manifest: dict) -> Path:
        path = self.resolution_dir / "resolution.json"
        path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return path

    def test_quarantine_replays_against_exact_ledger_record_identity(self):
        manifest = make_manifest(self.ledger, self.bundle["bundle_id"])
        self.write_manifest(manifest)

        result = load_provenance_resolutions(self.root, self.ledger)

        self.assertEqual(result["quarantined_bundle_ids"], [self.bundle["bundle_id"]])
        self.assertEqual(result["quarantined_evidence_ids"], [self.bundle["evidence"][0]["evidence_id"]])
        self.assertEqual(result["summary"], {"bundle_count": 1, "record_count": 1})
        self.assertEqual(len(result["resolution_digest"]), 64)

    def test_changed_affected_record_count_fails_closed(self):
        manifest = make_manifest(self.ledger, self.bundle["bundle_id"])
        manifest["affected_records"]["count"] += 1
        self.write_manifest(manifest)

        with self.assertRaisesRegex(ProvenanceResolutionError, "affected record count mismatch"):
            load_provenance_resolutions(self.root, self.ledger)

    def test_changed_affected_record_identity_fails_closed(self):
        manifest = make_manifest(self.ledger, self.bundle["bundle_id"])
        manifest["affected_records"]["evidence_ids_sha256"] = "0" * 64
        self.write_manifest(manifest)

        with self.assertRaisesRegex(ProvenanceResolutionError, "identity digest mismatch"):
            load_provenance_resolutions(self.root, self.ledger)

    def test_changed_bundle_digest_fails_closed(self):
        manifest = make_manifest(self.ledger, self.bundle["bundle_id"])
        self.write_manifest(manifest)
        changed_ledger = copy.deepcopy(self.ledger)
        changed_ledger["bundles"][0]["bundle_digest"] = "0" * 64

        with self.assertRaisesRegex(ProvenanceResolutionError, "original bundle metadata mismatch"):
            load_provenance_resolutions(self.root, changed_ledger)

    def test_changed_record_digest_fails_closed(self):
        manifest = make_manifest(self.ledger, self.bundle["bundle_id"])
        self.write_manifest(manifest)
        changed_ledger = copy.deepcopy(self.ledger)
        changed_ledger["records"][0]["record_digest"] = "0" * 64

        with self.assertRaisesRegex(ProvenanceResolutionError, "immutable record digest set mismatch"):
            load_provenance_resolutions(self.root, changed_ledger)

    def test_ledger_identity_mismatch_fails_closed(self):
        manifest = make_manifest(self.ledger, self.bundle["bundle_id"])
        manifest["ledger_binding"]["ledger_id"] = "another-ledger"
        self.write_manifest(manifest)

        with self.assertRaisesRegex(ProvenanceResolutionError, "identity or normalizer binding mismatch"):
            load_provenance_resolutions(self.root, self.ledger)

    def test_empty_directory_has_stable_empty_digest(self):
        first = load_provenance_resolutions(self.root, self.ledger)
        second = load_provenance_resolutions(self.root, self.ledger)

        self.assertEqual(first, second)
        self.assertEqual(first["quarantined_bundle_ids"], [])
        self.assertEqual(first["summary"], {"bundle_count": 0, "record_count": 0})


if __name__ == "__main__":
    unittest.main()


