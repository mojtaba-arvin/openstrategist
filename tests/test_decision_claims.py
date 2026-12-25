from __future__ import annotations

import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.decision_claims import DecisionClaimError, build_decision_claim_manifest, canonical_json
from scripts.evidence_ledger import EvidenceLedgerError, build_ledger, digest
from scripts.github_collector import query_provenance

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = json.loads((ROOT / "examples/evidence-bundles/github-pull-request.json").read_text(encoding="utf-8"))
GENERATED_AT = "2026-12-13T14:00:00Z"

def write_json(path: Path, value: dict) -> Path:
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True), encoding="utf-8")
    return path


def make_bundle(*, captured_query: bool = True) -> dict:
    bundle = copy.deepcopy(EXAMPLE)
    evidence = bundle["evidence"][0]
    evidence["provenance"]["payload_digest"] = "sha256:" + hashlib.sha256(
        canonical_json(evidence["payload"]).encode("utf-8")
    ).hexdigest()
    if captured_query:
        bundle["coverage"][0].update(query_provenance(
            "12345", "pull_requests",
            "https://api.github.com/repos/example/repo/pulls?per_page=100&state=all",
            max_pages=10, status="complete_for_declared_scope", reason=None, cursor=None,
        ))
    return bundle


def make_project_bundle() -> dict:
    bundle = make_bundle()
    bundle["project_id"] = "github-repository-1484734686"
    bundle["evidence"][0]["source"]["resource_id"] = "1484734686"
    bundle["coverage"][0]["source_ref"] = "github:repository:1484734686"
    bundle["coverage"][0].update(query_provenance(
        "1484734686", "pull_requests",
        "https://api.github.com/repos/mojtaba-arvin/openstrategist/pulls?per_page=100&state=all",
        max_pages=10, status="complete_for_declared_scope", reason=None, cursor=None,
    ))
    return bundle


def make_exact_project_bundle() -> dict:
    bundle = make_project_bundle()
    bundle["coverage"][0]["scope"] = "exact:pull_request:678"
    bundle["coverage"][0].update(query_provenance(
        "1484734686", "exact:pull_request:678",
        "https://api.github.com/repos/mojtaba-arvin/openstrategist/pulls/678",
        max_pages=1, status="complete_for_declared_scope", reason=None, cursor=None,
    ))
    return bundle


def make_pra(evidence_id: str, *, subject_type: str = "source_candidate") -> dict:
    source_id = "github:repository:12345"
    subject = {
        "type": subject_type,
        "subject_id": source_id if subject_type == "source_candidate" else "project-example-001",
        "project_id": None if subject_type == "source_candidate" else "project-example-001",
        "source_resource_id": source_id if subject_type == "source_candidate" else None,
    }
    return {
        "schema_version": "1.0",
        "protocol": "project-reality-assessment",
        "protocol_version": "1.0",
        "run_id": "pra:sha256:" + "b" * 64,
        "generated_at": GENERATED_AT,
        "inputs": {},
        "assessments": [{
            "subject": subject,
            "dimensions": [{
                "dimension": "product",
                "claim": "One source observation relates to the product dimension.",
                "support_label": "partially_evidenced",
                "evidence_ids": [evidence_id],
                "limitations": [],
            }],
        }],
    }


class DecisionClaimTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.bundle = make_bundle()
        self.bundle_path = write_json(self.root / "bundle.json", self.bundle)
        self.ledger = build_ledger([self.bundle_path])
        self.evidence_id = self.bundle["evidence"][0]["evidence_id"]

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def build(
        self, *, pra: dict | None = None, ledger: dict | None = None,
        bundle_path: Path | None = None, provenance_resolution: dict | None = None,
    ):
        return build_decision_claim_manifest(
            pra or make_pra(self.evidence_id),
            ledger or self.ledger,
            [bundle_path or self.bundle_path],
            project_registry={"source_resources": [{
                "source_resource_id": "github:repository:12345",
                "locator": "example/repo",
            }]},
            build_sha="c" * 40,
            generated_at=GENERATED_AT,
            provenance_resolution=provenance_resolution,
        )

    def test_captured_query_and_result_hashes_produce_a_captured_claim(self):
        manifest = self.build()
        claim = manifest["claims"][0]
        ref = claim["evidence_refs"][0]
        self.assertEqual(claim["traceability_status"], "captured", f"blockers={claim['blockers']!r}; refs={claim['evidence_refs']!r}")
        self.assertEqual(ref["result_hash"], self.bundle["evidence"][0]["provenance"]["payload_digest"])
        self.assertEqual(ref["query_hashes"][0]["query_hash"], self.bundle["coverage"][0]["query_hash"])
        self.assertEqual(ref["query_hashes"][0]["query_descriptor"], self.bundle["coverage"][0]["query_descriptor"])
        self.assertEqual(ref["query_hashes"][0]["basis"], "captured")
        self.assertEqual(claim["planner"]["version"], "1.0")
        self.assertEqual(claim["policy"]["schema_version"], "1.3")
        self.assertTrue(claim["journal"]["integrity_verified"])
        self.assertEqual(claim["schema_freshness"]["state"], "current")
        self.assertEqual(manifest["summary"]["traceability_ratio"], 1.0)
        self.assertEqual(manifest["summary"]["captured_query_ratio"], 1.0)


    def test_quarantined_bundle_blocks_claim_even_when_bundle_payload_is_available(self):
        resolution_digest = "d" * 64
        manifest = self.build(provenance_resolution={
            "resolution_digest": resolution_digest,
            "quarantined_bundle_ids": [self.bundle["bundle_id"]],
        })
        claim = manifest["claims"][0]

        self.assertEqual(claim["traceability_status"], "blocked")
        self.assertIn(
            f"{self.evidence_id}:bundle_provenance_quarantined:{self.bundle['bundle_id']}",
            claim["blockers"],
        )
        self.assertEqual(manifest["inputs"]["provenance_resolution_digest"], resolution_digest)

    def test_captured_query_descriptor_must_match_repository_endpoint_and_coverage(self):
        mutations = [
            ("repository_ref", "99999"),
            ("scope", "issues"),
            ("request_url", "https://api.github.com/repos/other/repo/pulls?per_page=100&state=all"),
            ("request_url", "https://api.github.com/repos/example/repo/pulls?per_page=100&state=open"),
            ("api_version", "2025-01-01"),
            ("max_pages", 11),
            ("method", "POST"),
            ("coverage_status", "partial"),
            ("cursor", "page=2"),
        ]
        for field, value in mutations:
            with self.subTest(field=field):
                changed = make_bundle()
                descriptor = changed["coverage"][0]["query_descriptor"]
                descriptor[field] = value
                changed["coverage"][0]["query_hash"] = "sha256:" + hashlib.sha256(
                    canonical_json(descriptor).encode("utf-8")
                ).hexdigest()
                path = write_json(self.root / f"bad-{field}.json", changed)
                if field == "method":
                    with self.assertRaisesRegex(EvidenceLedgerError, "schema validation failed"):
                        build_ledger([path])
                    continue
                ledger = build_ledger([path])
                claim = self.build(ledger=ledger, bundle_path=path)["claims"][0]
                self.assertEqual(claim["traceability_status"], "blocked")
                self.assertTrue(any("query_hash_invalid" in item for item in claim["blockers"]))

    def test_legacy_query_hash_is_reconstructed_and_explicitly_labelled(self):
        legacy = make_bundle(captured_query=False)
        path = write_json(self.root / "legacy.json", legacy)
        ledger = build_ledger([path])
        manifest = self.build(ledger=ledger, bundle_path=path)
        claim = manifest["claims"][0]
        self.assertEqual(claim["traceability_status"], "reconstructed")
        self.assertEqual(claim["evidence_refs"][0]["query_hashes"][0]["basis"], "reconstructed")
        self.assertEqual(manifest["summary"]["reconstructed_query_claim_count"], 1)
        self.assertEqual(manifest["summary"]["captured_query_ratio"], 0.0)

    def test_unknown_collector_version_cannot_receive_a_fabricated_query_hash(self):
        legacy = make_bundle(captured_query=False)
        legacy["collector"]["version"] = "9.9.9"
        legacy["evidence"][0]["provenance"]["collector_version"] = "9.9.9"
        path = write_json(self.root / "unknown-collector.json", legacy)
        ledger = build_ledger([path])
        manifest = self.build(ledger=ledger, bundle_path=path)
        claim = manifest["claims"][0]
        self.assertEqual(claim["traceability_status"], "blocked")
        self.assertTrue(any("query_hash_unavailable" in item for item in claim["blockers"]))

    def test_payload_and_record_tampering_blocks_the_claim(self):
        ledger = copy.deepcopy(self.ledger)
        ledger["records"][0]["payload"]["state"] = "closed"
        body = {key: value for key, value in ledger.items() if key != "ledger_digest"}
        ledger["ledger_digest"] = digest(body)
        claim = self.build(ledger=ledger)["claims"][0]
        self.assertEqual(claim["traceability_status"], "blocked")
        self.assertTrue(any("result_hash_mismatch" in item for item in claim["blockers"]))
        self.assertTrue(any("record_digest_mismatch" in item for item in claim["blockers"]))

    def test_missing_evidence_id_is_explicitly_skipped_without_fabricating_a_reference(self):
        ledger = copy.deepcopy(self.ledger)
        ledger["records"] = []
        ledger["summary"]["record_count"] = 0
        ledger["summary"]["evidence_by_class"] = {}
        ledger["summary"]["attribution_by_state"] = {}
        ledger["summary"]["coverage_by_status"] = {}
        ledger["ledger_digest"] = digest({key: value for key, value in ledger.items() if key != "ledger_digest"})
        manifest = self.build(ledger=ledger)
        self.assertEqual(manifest["claims"], [])
        self.assertEqual(manifest["summary"]["skipped_unlinked_dimension_count"], 1)
        skipped = manifest["skipped_unlinked_dimensions"][0]
        self.assertEqual(skipped["reason"], "claim_has_no_resolvable_evidence_refs")
        self.assertEqual(skipped["evidence_ids"], [self.evidence_id])
        self.assertIn(f"evidence_id_unresolved:{self.evidence_id}", skipped["blockers"])

    def test_missing_bundle_payload_is_explicitly_skipped(self):
        manifest = build_decision_claim_manifest(
            make_pra(self.evidence_id), self.ledger, [],
            project_registry={"source_resources": [{
                "source_resource_id": "github:repository:12345",
                "locator": "example/repo",
            }]},
            build_sha="c" * 40,
            generated_at=GENERATED_AT,
        )
        self.assertEqual(manifest["claims"], [])
        self.assertEqual(manifest["summary"]["skipped_unlinked_dimension_count"], 1)
        skipped = manifest["skipped_unlinked_dimensions"][0]
        self.assertEqual(skipped["reason"], "claim_has_no_resolvable_evidence_refs")
        self.assertIn("bundle_reference_unresolved", skipped["blockers"][0])

    def test_strategic_project_claim_uses_registry_not_legacy_bundle_project_id(self):
        registry = json.loads((ROOT / "data/projects/registry.json").read_text(encoding="utf-8"))
        bundle = make_project_bundle()
        path = write_json(self.root / "legacy-project-id.json", bundle)
        ledger = build_ledger([path], project_registry=registry)
        pra = make_pra(self.evidence_id, subject_type="strategic_project")
        pra["assessments"][0]["subject"]["subject_id"] = "project-openstrategist-demo"
        pra["assessments"][0]["subject"]["project_id"] = "project-openstrategist-demo"

        manifest = build_decision_claim_manifest(
            pra, ledger, [path], project_registry=registry,
            build_sha="c" * 40, generated_at=GENERATED_AT,
        )
        claim = manifest["claims"][0]

        self.assertEqual(claim["traceability_status"], "captured")
        self.assertEqual(claim["blockers"], [])
        self.assertEqual(
            claim["evidence_refs"][0]["attribution"],
            {"state": "project_specific", "project_ids": ["project-openstrategist-demo"], "freshness_state": "current"},
        )
        self.assertEqual(ledger["records"][0]["bundle_project_ids"], ["github-repository-1484734686"])
        self.assertEqual(claim["evidence_refs"][0]["bundle_refs"][0]["bundle_id"], bundle["bundle_id"])

    def test_exact_pull_request_coverage_scope_resolves_the_matching_project_claim(self):
        registry = json.loads((ROOT / "data/projects/registry.json").read_text(encoding="utf-8"))
        bundle = make_exact_project_bundle()
        path = write_json(self.root / "exact-project-bundle.json", bundle)
        ledger = build_ledger([path], project_registry=registry)
        pra = make_pra(bundle["evidence"][0]["evidence_id"], subject_type="strategic_project")
        pra["assessments"][0]["subject"]["subject_id"] = "project-openstrategist-demo"
        pra["assessments"][0]["subject"]["project_id"] = "project-openstrategist-demo"

        manifest = build_decision_claim_manifest(
            pra, ledger, [path], project_registry=registry,
            build_sha="c" * 40, generated_at=GENERATED_AT,
        )
        claim = manifest["claims"][0]

        self.assertEqual(claim["traceability_status"], "captured")
        self.assertEqual(claim["blockers"], [])
        self.assertEqual(
            claim["evidence_refs"][0]["bundle_refs"][0]["query_descriptor"]["scope"],
            "exact:pull_request:678",
        )

    def test_exact_pull_request_scope_does_not_match_a_different_resource_number(self):
        registry = json.loads((ROOT / "data/projects/registry.json").read_text(encoding="utf-8"))
        bundle = make_exact_project_bundle()
        bundle["coverage"][0]["scope"] = "exact:pull_request:679"
        bundle["coverage"][0].update(query_provenance(
            "1484734686", "exact:pull_request:679",
            "https://api.github.com/repos/mojtaba-arvin/openstrategist/pulls/679",
            max_pages=1, status="complete_for_declared_scope", reason=None, cursor=None,
        ))
        path = write_json(self.root / "wrong-exact-project-bundle.json", bundle)
        ledger = build_ledger([path], project_registry=registry)
        pra = make_pra(bundle["evidence"][0]["evidence_id"], subject_type="strategic_project")
        pra["assessments"][0]["subject"]["subject_id"] = "project-openstrategist-demo"
        pra["assessments"][0]["subject"]["project_id"] = "project-openstrategist-demo"

        manifest = build_decision_claim_manifest(
            pra, ledger, [path], project_registry=registry,
            build_sha="c" * 40, generated_at=GENERATED_AT,
        )
        self.assertEqual(manifest["claims"], [])
        self.assertEqual(manifest["summary"]["claim_count"], 0)
        self.assertEqual(manifest["summary"]["skipped_unlinked_dimension_count"], 1)
        self.assertEqual(
            manifest["skipped_unlinked_dimensions"][0]["reason"],
            "claim_has_no_resolvable_evidence_refs",
        )

    def test_strategic_project_claim_still_rejects_disputed_registry_attribution(self):
        registry = json.loads((ROOT / "data/projects/registry.json").read_text(encoding="utf-8"))
        next(item for item in registry["associations"] if item["source_resource_id"] == "github:repository:1484734686")["attribution_scope"] = "disputed"
        bundle = make_project_bundle()
        path = write_json(self.root / "disputed-project-id.json", bundle)
        ledger = build_ledger([path], project_registry=registry)
        pra = make_pra(self.evidence_id, subject_type="strategic_project")
        pra["assessments"][0]["subject"]["subject_id"] = "project-openstrategist-demo"
        pra["assessments"][0]["subject"]["project_id"] = "project-openstrategist-demo"

        manifest = build_decision_claim_manifest(
            pra, ledger, [path], project_registry=registry,
            build_sha="c" * 40, generated_at=GENERATED_AT,
        )
        claim = manifest["claims"][0]

        self.assertEqual(claim["traceability_status"], "blocked")
        self.assertTrue(any("project_attribution_not_verified" in item for item in claim["blockers"]))

    def test_strategic_project_claim_rejects_unattributed_source_evidence(self):
        claim = self.build(pra=make_pra(self.evidence_id, subject_type="strategic_project"))["claims"][0]
        self.assertEqual(claim["traceability_status"], "blocked")
        self.assertTrue(any("project_attribution_not_verified" in item for item in claim["blockers"]))

    def test_corrupted_journal_digest_fails_closed_before_claim_generation(self):
        ledger = copy.deepcopy(self.ledger)
        ledger["ledger_digest"] = "0" * 64
        with self.assertRaisesRegex(DecisionClaimError, "journal schema or digest"):
            self.build(ledger=ledger)

    def test_timestamp_only_recapture_matches_the_ledger_immutable_bundle_identity(self):
        recaptured = copy.deepcopy(self.bundle)
        recaptured["created_at"] = "2026-12-13T13:59:00Z"
        recaptured["coverage"][0]["observed_from"] = "2026-12-13T13:59:00Z"
        recaptured["coverage"][0]["observed_to"] = "2026-12-13T13:59:00Z"
        recaptured["evidence"][0]["observed_at"] = "2026-12-13T13:59:00Z"
        recaptured["evidence"][0]["recorded_at"] = "2026-12-13T13:59:01Z"
        path = write_json(self.root / "recaptured.json", recaptured)
        claim = self.build(bundle_path=path)["claims"][0]
        self.assertEqual(claim["traceability_status"], "captured")
        self.assertFalse(any("bundle_digest_mismatch" in item for item in claim["blockers"]))

    def test_bundle_semantic_mismatch_still_blocks_claim(self):
        changed = copy.deepcopy(self.bundle)
        changed["coverage"][0]["cursor"] = "different-page-cursor"
        path = write_json(self.root / "changed-coverage.json", changed)
        claim = self.build(bundle_path=path)["claims"][0]
        self.assertEqual(claim["traceability_status"], "blocked")
        self.assertTrue(any("bundle_digest_mismatch" in item for item in claim["blockers"]))

    def test_stale_bundle_schema_fails_closed(self):
        stale = copy.deepcopy(self.bundle)
        stale["schema_version"] = "2.0"
        path = write_json(self.root / "stale.json", stale)
        with self.assertRaisesRegex(DecisionClaimError, "schema validation failed"):
            self.build(bundle_path=path)

    def test_dimension_without_evidence_is_audited_but_not_emitted_as_a_claim(self):
        pra = make_pra(self.evidence_id)
        pra["assessments"][0]["dimensions"][0]["evidence_ids"] = []
        manifest = self.build(pra=pra)

        self.assertEqual(manifest["claims"], [])
        self.assertEqual(manifest["summary"]["claim_count"], 0)
        self.assertEqual(manifest["summary"]["skipped_unlinked_dimension_count"], 1)
        self.assertEqual(len(manifest["skipped_unlinked_dimensions"]), 1)
        self.assertEqual(
            manifest["skipped_unlinked_dimensions"][0]["reason"],
            "claim_has_no_evidence_ids",
        )
        self.assertIsNone(manifest["summary"]["traceability_ratio"])


if __name__ == "__main__":
    unittest.main()
