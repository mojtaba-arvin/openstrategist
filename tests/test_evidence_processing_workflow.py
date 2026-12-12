from __future__ import annotations

import unittest
from pathlib import Path


class EvidenceProcessingWorkflowContractTests(unittest.TestCase):
    def test_gateway_dispatch_and_exact_artifact_import_are_configured(self) -> None:
        workflow = (Path(__file__).resolve().parents[1] / ".github" / "workflows" / "openstrategist-evidence-processing.yml").read_text(encoding="utf-8")
        self.assertIn("run-name: OpenStrategist evidence processing / ${{ inputs.gateway_request_id }}", workflow)
        self.assertIn("gateway_request_id:", workflow)
        self.assertIn("evidence_run_id:", workflow)
        self.assertIn("actions: read", workflow)
        self.assertIn('"path": ".github/workflows/collect-github-evidence.yml"', workflow)
        self.assertIn("evidence-bundles-${{ steps.source-run.outputs.run_id }}", workflow)
        self.assertIn("no successful, unexpired GitHub evidence collector artifact was found", workflow)
        self.assertIn("actions/download-artifact@d3f86a106a0bac45b974a628896c90dbdf5c8093", workflow)
        self.assertIn('--evidence-dir "$RUNNER_TEMP/openstrategist-imported-evidence"', workflow)
        self.assertIn("contents: read", workflow)


if __name__ == "__main__":
    unittest.main()
