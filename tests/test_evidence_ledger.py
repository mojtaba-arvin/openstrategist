from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from scripts.evidence_ledger import EvidenceLedgerError, build_ledger
from scripts.github_collector import query_provenance

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "schemas/evidence-ledger-v1.schema.json").read_text(encoding="utf-8"))
EXAMPLE = json.loads((ROOT / "examples/evidence-bundles/github-pull-request.json").read_text(encoding="utf-8"))


def write_bundle(root: Path, name: str, bundle: dict) -> Path:
    path = root / name
    path.write_text(json.dumps(bundle), encoding="utf-8")
    return path


class EvidenceLedgerTests(unittest.TestCase):
    def test_empty_ledger_is_valid_and_does_not_infer_zero_evidence(self):
        ledger = build_ledger([])
        Draft202012Validator(SCHEMA, format_checker=FormatChecker()).validate(ledger)
        self.assertEqual(ledger["summary"]["record_count"], 0)
        self.assertEqual(ledger["metrics"], [])
        self.assertEqual(ledger["summary"]["evidence_by_class"], {})

    def test_replay_is_deterministic_and_duplicate_bundle_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            path = write_bundle(root, "one.json", copy.deepcopy(EXAMPLE))
            first = build_ledger([path])
            self.assertEqual(first, build_ledger([path], existing_ledger=first))
            self.assertEqual(first["summary"]["bundle_count"], 1)

    def test_same_evidence_in_multiple_bundles_is_deduplicated_with_provenance(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            first_bundle = copy.deepcopy(EXAMPLE)
            second_bundle = copy.deepcopy(EXAMPLE)
            second_bundle["bundle_id"] = "github-bundle:replay-copy"
            one = write_bundle(root, "one.json", first_bundle)
            two = write_bundle(root, "two.json", second_bundle)
            ledger = build_ledger([one, two])
            self.assertEqual(ledger["summary"]["record_count"], len(first_bundle["evidence"]))
            self.assertEqual(ledger["summary"]["bundle_count"], 2)
            self.assertEqual(ledger["records"][0]["bundle_ids"], sorted([first_bundle["bundle_id"], second_bundle["bundle_id"]]))

    def test_same_snapshot_with_new_capture_timestamps_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            first_bundle = copy.deepcopy(EXAMPLE)
            second_bundle = copy.deepcopy(EXAMPLE)
            second_bundle["bundle_id"] = "github-bundle:later-observation"
            second_bundle["created_at"] = "2026-12-13T12:00:00Z"
            for evidence in second_bundle["evidence"]:
                evidence["observed_at"] = "2026-12-13T11:59:00Z"
                evidence["recorded_at"] = "2026-12-13T12:00:00Z"
                evidence["coverage"]["status"] = "partial"
                evidence["coverage"]["reason"] = "later_capture_scope"
            one = write_bundle(root, "one.json", first_bundle)
            two = write_bundle(root, "two.json", second_bundle)

            ledger = build_ledger([one, two])
            replayed = build_ledger([two], existing_ledger=build_ledger([one]))

            self.assertEqual(ledger["summary"]["record_count"], len(first_bundle["evidence"]))
            self.assertEqual(ledger["summary"]["bundle_count"], 2)
            self.assertEqual(ledger, replayed)
            for record in ledger["records"]:
                self.assertEqual(record["bundle_ids"], sorted([
                    first_bundle["bundle_id"], second_bundle["bundle_id"]
                ]))
                self.assertEqual(record["observed_at"], first_bundle["evidence"][0]["observed_at"])

    def test_stable_bundle_id_timestamp_only_recapture_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            original = copy.deepcopy(EXAMPLE)
            recapture = copy.deepcopy(EXAMPLE)
            recapture["created_at"] = "2026-12-14T14:39:11Z"
            for item in recapture["coverage"]:
                if item.get("observed_from"):
                    item["observed_from"] = "2026-12-14T14:39:00Z"
                if item.get("observed_to"):
                    item["observed_to"] = "2026-12-14T14:39:00Z"
            for item in recapture["evidence"]:
                item["observed_at"] = "2026-12-14T14:39:00Z"
                item["recorded_at"] = "2026-12-14T14:39:11Z"
            one = write_bundle(root, "one.json", original)
            two = write_bundle(root, "two.json", recapture)

            first = build_ledger([one])
            replayed = build_ledger([two], existing_ledger=first)

        self.assertEqual(replayed, first)
        self.assertEqual(replayed["ledger_digest"], first["ledger_digest"])
        self.assertEqual(replayed["summary"]["bundle_count"], 1)

    def test_stable_bundle_id_rejects_changed_coverage_semantics(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            original = copy.deepcopy(EXAMPLE)
            changed = copy.deepcopy(EXAMPLE)
            changed["coverage"][0]["cursor"] = "different-page-cursor"
            one = write_bundle(root, "one.json", original)
            two = write_bundle(root, "two.json", changed)

            first = build_ledger([one])
            with self.assertRaisesRegex(EvidenceLedgerError, "bundle_id reused with different logical content"):
                build_ledger([two], existing_ledger=first)

    def test_conflicting_reuse_of_evidence_id_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            first_bundle = copy.deepcopy(EXAMPLE)
            second_bundle = copy.deepcopy(EXAMPLE)
            second_bundle["bundle_id"] = "github-bundle:conflict"
            second_bundle["evidence"][0]["payload"]["state"] = "closed"
            one = write_bundle(root, "one.json", first_bundle)
            two = write_bundle(root, "two.json", second_bundle)
            with self.assertRaisesRegex(EvidenceLedgerError, "evidence_id reused"):
                build_ledger([one, two])

    def test_correction_requires_new_id_and_retains_superseded_record(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            original = copy.deepcopy(EXAMPLE)
            corrected = copy.deepcopy(EXAMPLE)
            corrected["bundle_id"] = "github-bundle:corrected"
            corrected["evidence"][0]["evidence_id"] += ":correction-1"
            corrected["evidence"][0]["supersedes"] = original["evidence"][0]["evidence_id"]
            one = write_bundle(root, "one.json", original)
            two = write_bundle(root, "two.json", corrected)
            ledger = build_ledger([one, two])
            ids = {item["evidence_id"] for item in ledger["records"]}
            self.assertIn(original["evidence"][0]["evidence_id"], ids)
            self.assertIn(corrected["evidence"][0]["evidence_id"], ids)

    def test_unknown_supersedes_fails_closed(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            invalid = copy.deepcopy(EXAMPLE)
            invalid["evidence"][0]["supersedes"] = "missing-evidence-id"
            path = write_bundle(root, "invalid.json", invalid)
            with self.assertRaisesRegex(EvidenceLedgerError, "invalid supersedes"):
                build_ledger([path])

    def test_unregistered_source_attribution_is_unknown_not_bundle_project_claim(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            path = write_bundle(root, "bundle.json", copy.deepcopy(EXAMPLE))
            registry = {"source_resources": [], "associations": []}
            ledger = build_ledger([path], project_registry=registry)
            self.assertTrue(all(item["attribution"]["state"] == "unknown" for item in ledger["records"]))


    def test_query_descriptor_is_preserved_per_bundle_capture(self):
        bundle = copy.deepcopy(EXAMPLE)
        bundle["coverage"][0].update(query_provenance(
            "12345", "pull_requests",
            "https://api.github.com/repos/example/repo/pulls?per_page=100&state=all",
            max_pages=10, status="complete_for_declared_scope", reason=None, cursor=None,
        ))
        with tempfile.TemporaryDirectory() as temporary:
            path = write_bundle(Path(temporary), "query.json", bundle)
            ledger = build_ledger([path])
        coverage = ledger["bundles"][0]["coverage"][0]
        self.assertEqual(coverage["query_hash"], bundle["coverage"][0]["query_hash"])
        self.assertEqual(coverage["query_descriptor"], bundle["coverage"][0]["query_descriptor"])

    def test_metrics_include_lineage_formula_window_and_unknown_semantics(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            path = write_bundle(root, "bundle.json", copy.deepcopy(EXAMPLE))
            ledger = build_ledger([path])
            metric = ledger["metrics"][0]
            self.assertTrue(metric["formula_version"])
            self.assertTrue(metric["source_evidence_ids"])
            self.assertTrue(metric["source_bundle_ids"])
            self.assertIn("absence is not zero", metric["missing_data_semantics"])


    def test_bundle_input_order_produces_the_same_ledger_digest(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            first_bundle = copy.deepcopy(EXAMPLE)
            second_bundle = copy.deepcopy(EXAMPLE)
            second_bundle["bundle_id"] = "bundle-example-002"
            second_bundle["evidence"][0]["evidence_id"] = "evidence-example-002"
            second_bundle["evidence"][0]["source"]["object_id"] = "679"
            second_bundle["evidence"][0]["payload"]["number"] = 679
            one = write_bundle(root, "one.json", first_bundle)
            two = write_bundle(root, "two.json", second_bundle)

            forward = build_ledger([one, two])
            reverse = build_ledger([two, one])

        self.assertEqual(forward, reverse)
        self.assertEqual(
            [item["evidence_id"] for item in forward["records"]],
            ["evidence-example-001", "evidence-example-002"],
        )

    def test_partial_collection_coverage_is_preserved_and_not_promoted_to_complete(self):
        bundle = copy.deepcopy(EXAMPLE)
        bundle["coverage"][0]["status"] = "partial"
        bundle["coverage"][0]["reason"] = "permissions_limited"
        bundle["coverage"][0]["query_hash"] = "sha256:" + "a" * 64
        bundle["evidence"][0]["coverage"]["status"] = "partial"
        bundle["evidence"][0]["coverage"]["reason"] = "permissions_limited"

        with tempfile.TemporaryDirectory() as temporary:
            path = write_bundle(Path(temporary), "partial.json", bundle)
            ledger = build_ledger([path])

        self.assertEqual(ledger["bundles"][0]["coverage"][0]["status"], "partial")
        self.assertEqual(ledger["bundles"][0]["coverage"][0]["query_hash"], "sha256:" + "a" * 64)
        self.assertEqual(ledger["records"][0]["coverage"]["status"], "partial")
        self.assertEqual(ledger["summary"]["coverage_by_status"], {"partial": 1})
        self.assertEqual(ledger["records"][0]["attribution"]["freshness_state"], "not_assessed")

    def test_old_observation_remains_not_assessed_without_a_freshness_policy(self):
        bundle = copy.deepcopy(EXAMPLE)
        bundle["created_at"] = "2020-12-07T04:00:00Z"
        bundle["coverage"][0]["observed_from"] = "2020-12-01T00:00:00Z"
        bundle["coverage"][0]["observed_to"] = "2020-12-07T04:00:00Z"
        evidence = bundle["evidence"][0]
        evidence["occurred_at"] = "2020-12-06T10:00:00Z"
        evidence["observed_at"] = "2020-12-07T03:59:00Z"
        evidence["recorded_at"] = "2020-12-07T03:59:01Z"

        with tempfile.TemporaryDirectory() as temporary:
            path = write_bundle(Path(temporary), "old.json", bundle)
            ledger = build_ledger([path])

        record = ledger["records"][0]
        self.assertEqual(record["observed_at"], "2020-12-07T03:59:00Z")
        self.assertEqual(record["attribution"]["freshness_state"], "not_assessed")
        self.assertNotIn("stale", record["attribution"]["freshness_state"])


    def test_invalid_derived_ledger_is_rebuilt_from_complete_immutable_bundle_history(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = write_bundle(Path(temporary), "one.json", copy.deepcopy(EXAMPLE))
            canonical = build_ledger([path])
            corrupted = copy.deepcopy(canonical)
            corrupted["records"][-1].pop("bundle_ids")
            corrupted["records"][-1].pop("bundle_project_ids")
            corrupted["summary"]["record_count"] = len(canonical["records"])
            rebuilt = build_ledger([path], existing_ledger=corrupted)
        self.assertEqual(rebuilt, canonical)

    def test_invalid_ledger_is_not_rebuilt_when_any_prior_bundle_is_missing(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = write_bundle(Path(temporary), "one.json", copy.deepcopy(EXAMPLE))
            corrupted = build_ledger([path])
            corrupted["records"][0].pop("bundle_ids")
            with self.assertRaisesRegex(EvidenceLedgerError, "complete append-only bundle history"):
                build_ledger([], existing_ledger=corrupted)

    def test_existing_ledger_digest_is_verified_before_append(self):
        existing = build_ledger([])
        existing["summary"]["record_count"] = 1
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaisesRegex(EvidenceLedgerError, "digest mismatch"):
                build_ledger([], existing_ledger=existing)



    def test_bundle_project_id_is_provenance_not_attribution_authority(self):
        registry = copy.deepcopy(json.loads((ROOT / "data/projects/registry.json").read_text(encoding="utf-8")))
        source_id = next(item for item in registry["associations"] if item["source_resource_id"] == "github:repository:1484734686")["source_resource_id"]
        resource = next(item for item in registry["source_resources"] if item["source_resource_id"] == source_id)
        bundle = copy.deepcopy(EXAMPLE)
        bundle["project_id"] = f"github-repository-{resource['immutable_id']}"
        bundle["evidence"][0]["source"]["resource_id"] = resource["immutable_id"]

        with tempfile.TemporaryDirectory() as temporary:
            path = write_bundle(Path(temporary), "legacy-project-id.json", bundle)
            ledger = build_ledger([path], project_registry=registry)

        record = ledger["records"][0]
        self.assertEqual(record["attribution"]["state"], "project_specific")
        self.assertEqual(record["attribution"]["project_ids"], ["project-openstrategist-demo"])
        self.assertEqual(record["bundle_project_ids"], [bundle["project_id"]])
        self.assertEqual(ledger["summary"]["attribution_by_state"], {"project_specific": 1})

    def test_explicitly_disputed_registry_association_remains_disputed(self):
        registry = copy.deepcopy(json.loads((ROOT / "data/projects/registry.json").read_text(encoding="utf-8")))
        next(item for item in registry["associations"] if item["source_resource_id"] == "github:repository:1484734686")["attribution_scope"] = "disputed"
        source_id = next(item for item in registry["associations"] if item["source_resource_id"] == "github:repository:1484734686")["source_resource_id"]
        resource = next(item for item in registry["source_resources"] if item["source_resource_id"] == source_id)
        bundle = copy.deepcopy(EXAMPLE)
        bundle["project_id"] = f"github-repository-{resource['immutable_id']}"
        bundle["evidence"][0]["source"]["resource_id"] = resource["immutable_id"]

        with tempfile.TemporaryDirectory() as temporary:
            path = write_bundle(Path(temporary), "disputed-registry.json", bundle)
            ledger = build_ledger([path], project_registry=registry)

        record = ledger["records"][0]
        self.assertEqual(record["attribution"]["state"], "disputed")
        self.assertEqual(record["attribution"]["project_ids"], ["project-openstrategist-demo"])
        self.assertEqual(record["bundle_project_ids"], [bundle["project_id"]])
        self.assertEqual(ledger["summary"]["attribution_by_state"], {"disputed": 1})

if __name__ == "__main__":
    unittest.main()
