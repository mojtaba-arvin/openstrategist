from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class ExactSourceBundlePersistenceWorkflowTests(unittest.TestCase):
    def test_collection_retains_source_artifact_for_bounded_pr_window(self):
        workflow = (ROOT / ".github/workflows/collect-github-evidence.yml").read_text(encoding="utf-8")
        self.assertIn("persist_source_bundles:", workflow)
        self.assertIn("default: false", workflow)
        self.assertIn("retention-days: 7", workflow)
        self.assertIn("evidence-bundles-${{ github.run_id }}", workflow)

    def test_persistence_is_opt_in_and_uses_a_normal_pr(self):
        workflow = (ROOT / ".github/workflows/collect-github-evidence.yml").read_text(encoding="utf-8")
        self.assertIn("persist-source-bundles:", workflow)
        self.assertIn("needs: collect", workflow)
        self.assertIn("inputs.persist_source_bundles == true", workflow)
        self.assertIn("contents: write", workflow)
        self.assertIn("pull-requests: write", workflow)
        self.assertIn('gh pr create --repo "$GH_REPO" --base main', workflow)
        self.assertNotIn("git push origin main", workflow)

    def test_exact_artifact_is_revalidated_before_canonical_staging(self):
        workflow = (ROOT / ".github/workflows/collect-github-evidence.yml").read_text(encoding="utf-8")
        self.assertIn("actions/download-artifact@d3f86a106a0bac45b974a628896c90dbdf5c8093", workflow)
        self.assertIn("python3 -m scripts.evidence_contract", workflow)
        self.assertIn("python3 -m scripts.audit_evidence_bundle", workflow)
        self.assertIn("python3 -m scripts.persist_evidence_bundles", workflow)
        helper = (ROOT / "scripts/persist_evidence_bundles.py").read_text(encoding="utf-8")
        self.assertIn("source_path.read_bytes()", helper)
        self.assertIn("temporary.write_bytes(raw)", helper)
        self.assertIn("temporary.replace(destination)", helper)
        self.assertIn("github-bundle-sha256-", helper)
        self.assertIn("conflicting bytes already exist", helper)
        self.assertIn("ambiguous multi-repository bundle", helper)


if __name__ == "__main__":
    unittest.main()
