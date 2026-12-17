import unittest
from pathlib import Path


class WorkflowDispatchContractTests(unittest.TestCase):
    def test_denied_execution_preflight_still_publishes_the_plan_artifact(self):
        root = Path(__file__).resolve().parents[1]
        workflow = (root / ".github/workflows/execution-controller.yml").read_text(
            encoding="utf-8"
        )
        self.assertIn("name: Verify execution plan artifact exists", workflow)
        self.assertIn('test -s "$RUNNER_TEMP/execution-plan.json"', workflow)
        self.assertIn("name: Publish immutable plan artifact for Gateway consumption", workflow)
        self.assertIn("${{ runner.temp }}/execution-plan.json", workflow)
        self.assertIn("${{ runner.temp }}/gateway-request.json", workflow)
        self.assertIn("if-no-files-found: warn", workflow)
        self.assertNotIn("if-no-files-found: error", workflow)

    def test_repeat_verification_nonce_is_optional_and_auditable(self):
        root = Path(__file__).resolve().parents[1]
        workflow = (root / ".github/workflows/openstrategist-evidence-processing.yml").read_text(
            encoding="utf-8"
        )
        self.assertIn("      verification_nonce:", workflow)
        self.assertIn("        required: false\n        default: \"\"\n        type: string", workflow)
        self.assertIn("VERIFICATION_NONCE: ${{ inputs.verification_nonce }}", workflow)
        self.assertIn("verification_nonce must be 1-64 letters", workflow)
        self.assertIn("Verification nonce: ${VERIFICATION_NONCE:-none}", workflow)


if __name__ == "__main__":
    unittest.main()
