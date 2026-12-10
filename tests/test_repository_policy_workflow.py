from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = (ROOT / ".github/workflows/repository-policy.yml").read_text(encoding="utf-8")


class RepositoryPolicyWorkflowTests(unittest.TestCase):
    def test_pull_request_and_gateway_dispatch_share_the_same_policy_gate(self):
        self.assertIn("pull_request:", WORKFLOW)
        self.assertIn("workflow_dispatch:", WORKFLOW)
        self.assertIn("pull_request_number:", WORKFLOW)
        self.assertIn("expected_head_sha:", WORKFLOW)
        self.assertIn("name: policy-gate", WORKFLOW)

    def test_dispatch_validates_open_pr_and_exact_checked_out_head(self):
        self.assertIn("github.event_name == 'workflow_dispatch'", WORKFLOW)
        self.assertIn("EXPECTED_HEAD_SHA: ${{ inputs.expected_head_sha }}", WORKFLOW)
        self.assertIn("CHECKOUT_SHA: ${{ github.sha }}", WORKFLOW)
        self.assertIn("pr.get('state') != 'open'", WORKFLOW)
        self.assertIn("pr.get('head',{}).get('sha') != expected", WORKFLOW)
        self.assertIn("checkout != expected", WORKFLOW)

    def test_policy_jobs_resolve_pull_request_number_for_both_trigger_types(self):
        self.assertIn("github.event.pull_request.number || inputs.pull_request_number", WORKFLOW)
        self.assertIn("github.event_name == 'pull_request' && github.head_ref || github.ref_name", WORKFLOW)


if __name__ == "__main__":
    unittest.main()
