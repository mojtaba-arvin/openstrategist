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

    def test_compact_ledger_guard_stays_below_github_blob_limit(self):
        root = Path(__file__).resolve().parents[1]
        workflow = (root / ".github/workflows/openstrategist-evidence-processing.yml").read_text(encoding="utf-8")
        guard = next(line for line in workflow.splitlines() if "if size_bytes >=" in line)
        limit = int(guard.split(">=")[1].split(":")[0].strip())
        self.assertGreaterEqual(limit, 95_000_000)
        self.assertLess(limit, 104_857_600)

    def test_gateway_api_token_is_initialized_before_first_api_read(self):
        root = Path(__file__).resolve().parents[1]
        workflow = (root / ".github/workflows/execution-controller.yml").read_text(encoding="utf-8")
        self.assertLess(workflow.index('token = os.environ["GH_TOKEN"]'), workflow.index("issue = get_json("))

    def test_squash_merged_source_head_is_verified_by_pr_metadata_not_main_ancestry(self):
        root = Path(__file__).resolve().parents[1]
        workflow = (root / ".github/workflows/execution-controller.yml").read_text(
            encoding="utf-8"
        )
        self.assertIn('(item.get("head") or {}).get("sha") == context["source_sha"]', workflow)
        self.assertIn('item.get("head_sha") == context["source_sha"]', workflow)
        self.assertIn('["git", "merge-base", "--is-ancestor", source_pr["merge_commit_sha"], "origin/main"]', workflow)
        self.assertNotIn('for sha in (context["source_sha"], source_pr["merge_commit_sha"]):', workflow)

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

    def test_imported_collector_artifact_can_persist_merged_ledger_when_opted_in(self):
        root = Path(__file__).resolve().parents[1]
        workflow = (root / ".github/workflows/openstrategist-evidence-processing.yml").read_text(
            encoding="utf-8"
        )
        self.assertIn(
            "inputs.persist_ledger == true || inputs.persist_decision_proposals == true",
            workflow,
        )
        self.assertIn("if os.environ['PERSIST_LEDGER'] == 'true':", workflow)
        self.assertIn('if [ "$PERSIST_LEDGER" = "true" ]; then', workflow)
        self.assertIn('default: false', workflow)


if __name__ == "__main__":
    unittest.main()
