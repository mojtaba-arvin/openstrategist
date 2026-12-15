import unittest
from pathlib import Path


class WorkflowDispatchContractTests(unittest.TestCase):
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
