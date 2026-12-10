from __future__ import annotations

import json
import unittest
from copy import deepcopy
from pathlib import Path

from jsonschema import Draft202012Validator

from scripts.portfolio import PortfolioError, build_observation_record, reconcile_portfolio

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = json.loads((ROOT / "tests/fixtures/portfolio/complete-inventory.json").read_text(encoding="utf-8"))
SCHEMA = json.loads((ROOT / "schemas/portfolio-manifest-v1.schema.json").read_text(encoding="utf-8"))
OBSERVATION_SCHEMA = json.loads((ROOT / "schemas/portfolio-observation-v1.schema.json").read_text(encoding="utf-8"))
POLICY = json.loads((ROOT / "policies/autonomy/v1/self-owned-pilot.example.json").read_text(encoding="utf-8"))
POLICY["owner"] = {"github_user_id": 9001, "login": "portfolio-fixture"}


def snapshot():
    return deepcopy(FIXTURE)


def reconcile(existing=None, current=None, policy=None):
    return reconcile_portfolio(existing, current or snapshot(), policy or POLICY)


class PortfolioManifestTests(unittest.TestCase):
    def test_schema_is_valid_and_reconciled_manifest_conforms(self):
        Draft202012Validator.check_schema(SCHEMA)
        manifest, _ = reconcile()
        Draft202012Validator(SCHEMA).validate(manifest)

    def test_observation_record_preserves_last_seen_provenance_without_private_ids(self):
        manifest, summary = reconcile()
        observation = build_observation_record(FIXTURE, summary, manifest)
        Draft202012Validator.check_schema(OBSERVATION_SCHEMA)
        Draft202012Validator(OBSERVATION_SCHEMA).validate(observation)
        self.assertEqual(observation["observation_id"], "fixture-run-001")
        self.assertEqual(observation["inventory"]["observed_public_owner_repository_ids"], ["11", "12", "16"])
        serialized = json.dumps(observation)
        self.assertNotIn("private-sentinel", serialized)
        self.assertNotIn('"13"', serialized)
        invalid = snapshot()
        invalid["observation_id"] = "contains spaces"
        with self.assertRaises(PortfolioError):
            build_observation_record(invalid, summary, manifest)

    def test_only_public_repositories_owned_by_verified_account_are_persisted(self):
        manifest, summary = reconcile()
        ids = {item["repository_id"] for item in manifest["repositories"]}
        self.assertEqual(ids, {"11", "12", "16"})
        self.assertEqual(summary["eligible_count"], 1)
        serialized = json.dumps(manifest)
        self.assertNotIn("private-sentinel", serialized)
        self.assertNotIn("internal-sentinel", serialized)
        self.assertNotIn("collaborator-repo", serialized)

    def test_unchanged_complete_inventory_produces_no_manifest_diff(self):
        first, _ = reconcile()
        later = snapshot()
        later["observed_at"] = "2026-12-10T11:00:00Z"
        second, summary = reconcile(first, later)
        self.assertEqual(first, second)
        self.assertFalse(summary["manifest_changed"])

    def test_rename_preserves_previous_public_locator(self):
        first, _ = reconcile()
        renamed = snapshot()
        renamed["repositories"][0]["full_name"] = "portfolio-fixture/renamed-service"
        second, _ = reconcile(first, renamed)
        record = next(item for item in second["repositories"] if item["repository_id"] == "11")
        self.assertEqual(record["full_name"], "portfolio-fixture/renamed-service")
        self.assertEqual(record["previous_names"], ["portfolio-fixture/active-service"])
        self.assertEqual(record["last_transition"], "renamed")

    def test_transfer_tombstone_does_not_store_new_owner_metadata(self):
        first, _ = reconcile()
        transferred = snapshot()
        transferred["repositories"][0]["owner"] = {"id": 9002, "login": "another-owner"}
        transferred["repositories"][0]["full_name"] = "another-owner/private-name-sentinel"
        second, _ = reconcile(first, transferred)
        record = next(item for item in second["repositories"] if item["repository_id"] == "11")
        self.assertEqual(record["lifecycle_state"], "transferred")
        self.assertEqual(record["full_name"], "portfolio-fixture/active-service")
        self.assertEqual(record["owner"], {"github_user_id": 9001, "login": "portfolio-fixture"})
        self.assertNotIn("private-name-sentinel", json.dumps(second))

    def test_visibility_restriction_removes_eligibility_without_persisting_new_metadata(self):
        first, _ = reconcile()
        changed = snapshot()
        changed["repositories"][0]["visibility"] = "private"
        changed["repositories"][0]["full_name"] = "portfolio-fixture/private-name-sentinel"
        second, _ = reconcile(first, changed)
        record = next(item for item in second["repositories"] if item["repository_id"] == "11")
        self.assertEqual(record["lifecycle_state"], "not_observed")
        self.assertFalse(record["eligible_for_collection"])
        self.assertEqual(record["full_name"], "portfolio-fixture/active-service")
        self.assertNotIn("private-name-sentinel", json.dumps(second))

    def test_partial_or_truncated_snapshot_never_marks_missing_repositories_absent(self):
        first, _ = reconcile()
        partial = snapshot()
        partial["complete"] = False
        partial["pagination_exhausted"] = False
        partial["repositories"] = partial["repositories"][:1]
        second, summary = reconcile(first, partial)
        archived = next(item for item in second["repositories"] if item["repository_id"] == "12")
        self.assertEqual(second["inventory_state"], "partial")
        self.assertEqual(archived["lifecycle_state"], "archived")
        self.assertTrue(summary["complete"] is False)

    def test_complete_snapshot_marks_missing_as_not_observed_not_deleted(self):
        first, _ = reconcile()
        complete = snapshot()
        complete["repositories"] = [complete["repositories"][0]]
        second, _ = reconcile(first, complete)
        record = next(item for item in second["repositories"] if item["repository_id"] == "12")
        self.assertEqual(record["lifecycle_state"], "not_observed")
        self.assertEqual(record["last_transition"], "not_observed")
        self.assertFalse(record["eligible_for_collection"])

    def test_archived_and_disabled_states_are_recorded_but_not_queued(self):
        manifest, _ = reconcile()
        records = {item["repository_id"]: item for item in manifest["repositories"]}
        self.assertEqual(records["12"]["lifecycle_state"], "archived")
        self.assertFalse(records["12"]["eligible_for_collection"])
        self.assertEqual(records["16"]["lifecycle_state"], "disabled")
        self.assertFalse(records["16"]["eligible_for_collection"])

    def test_denylist_and_allowlist_are_enforced_before_collection(self):
        first, _ = reconcile()
        denied = deepcopy(POLICY)
        denied["scope"]["denylist"] = [11]
        manifest, _ = reconcile(existing=first, policy=denied)
        record = next(item for item in manifest["repositories"] if item["repository_id"] == "11")
        self.assertEqual(record["lifecycle_state"], "excluded_by_policy")
        self.assertFalse(record["eligible_for_collection"])

        allowed = deepcopy(POLICY)
        allowed["scope"]["repository_selection"] = "allowlist"
        allowed["scope"]["allowlist"] = [11]
        manifest, _ = reconcile(existing=first, policy=allowed)
        records = {item["repository_id"]: item for item in manifest["repositories"]}
        self.assertTrue(records["11"]["eligible_for_collection"])
        self.assertEqual(records["12"]["lifecycle_state"], "excluded_by_policy")

    def test_duplicate_ids_and_owner_mismatch_fail_closed(self):
        duplicate = snapshot()
        duplicate["repositories"].append(deepcopy(duplicate["repositories"][0]))
        with self.assertRaises(PortfolioError):
            reconcile(current=duplicate)

        wrong_owner = snapshot()
        wrong_owner["owner"] = {"github_user_id": 9002, "login": "another-owner"}
        with self.assertRaises(PortfolioError):
            reconcile(current=wrong_owner)

    def test_unknown_visibility_and_unknown_owner_never_enter_collection_queue(self):
        current = snapshot()
        current["repositories"][0]["visibility"] = "unknown"
        current["repositories"][1]["owner"] = {}
        manifest, _ = reconcile(current=current)
        ids = {item["repository_id"] for item in manifest["repositories"]}
        self.assertNotIn("11", ids)
        self.assertNotIn("12", ids)

    def test_missing_repository_state_proof_and_existing_owner_mismatch_fail_closed(self):
        missing_state = snapshot()
        del missing_state["repositories"][0]["disabled"]
        with self.assertRaises(PortfolioError):
            reconcile(current=missing_state)

        existing, _ = reconcile()
        wrong_owner_manifest = deepcopy(existing)
        wrong_owner_manifest["owner"] = {"github_user_id": 9002, "login": "another-owner"}
        with self.assertRaises(PortfolioError):
            reconcile(existing=wrong_owner_manifest)

    def test_wrong_source_and_incomplete_pagination_are_not_trusted_as_complete(self):
        invalid_source = snapshot()
        invalid_source["source"]["discovery_method"] = "github_user_oauth"
        with self.assertRaises(PortfolioError):
            reconcile(current=invalid_source)

        truncated = snapshot()
        truncated["pagination_exhausted"] = False
        manifest, summary = reconcile(current=truncated)
        self.assertEqual(manifest["inventory_state"], "partial")
        self.assertFalse(summary["complete"])


if __name__ == "__main__":
    unittest.main()
