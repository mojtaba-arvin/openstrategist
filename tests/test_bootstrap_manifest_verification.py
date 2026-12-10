from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class BootstrapManifestVerificationTests(unittest.TestCase):
    def test_bootstrap_identity_remains_separate_from_task_v1_authorization(self) -> None:
        manifest = json.loads((ROOT / "bootstrap-manifest.json").read_text(encoding="utf-8"))
        policy = json.loads((ROOT / ".github" / "agent-policy.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["identity"]["trusted_actor_ids"], [])
        self.assertEqual(policy["trusted_actor_ids"], [6056661])
        self.assertEqual(manifest["verification"]["evidence"]["task_v1"]["trusted_actor_ids"], [6056661])

    def test_bootstrap_verification_is_recorded_after_managed_paths_are_observed(self) -> None:
        manifest = json.loads((ROOT / "bootstrap-manifest.json").read_text(encoding="utf-8"))
        verification = manifest["verification"]
        self.assertEqual(verification["state"], "VERIFIED")
        self.assertIsNotNone(verification["last_verified_at"])
        self.assertEqual(manifest["observed_state"]["status"], "OBSERVED")
        observed = manifest["observed_state"]["managed_paths"]
        self.assertEqual(len(observed), 52)
        self.assertTrue(all(item["exists"] and item["readable"] for item in observed.values()))
        self.assertTrue(all(len(item["sha256"]) == 64 for item in observed.values()))
        self.assertEqual(verification["evidence"]["bootstrap_adoption"]["verification_disposition"], "VERIFIED")
        audit = verification["evidence"]["bootstrap_adoption"]["latest_template_update"]["hash_audit"]
        self.assertEqual(audit["matched"], 52)
        self.assertEqual(audit["mismatched"], 0)
        self.assertEqual(verification["evidence"]["external_collector_app_acceptance"]["verified"], False)

    def test_operational_acceptance_evidence_is_preserved(self) -> None:
        manifest = json.loads((ROOT / "bootstrap-manifest.json").read_text(encoding="utf-8"))
        evidence = manifest["verification"]["evidence"]
        self.assertEqual(evidence["local_collector_smoke"]["target_run"]["id"], 48509869645)
        self.assertEqual(evidence["processing"]["target_run"]["id"], 48510820696)
        self.assertEqual(evidence["processing"]["projection"]["evidence_count"], 146)


if __name__ == "__main__":
    unittest.main()
