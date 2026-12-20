from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = (ROOT / ".github/workflows/bootstrap-cancel-closed-pr-runs.yml").read_text(
    encoding="utf-8"
)


class ClosedPullRequestRunCancellationTests(unittest.TestCase):
    def test_closed_pr_event_and_manual_recovery_are_supported(self):
        self.assertIn("pull_request:", WORKFLOW)
        self.assertIn("types: [closed]", WORKFLOW)
        self.assertIn("workflow_dispatch:", WORKFLOW)
        self.assertIn("pull_request_number:", WORKFLOW)
        self.assertIn("expected_head_sha:", WORKFLOW)

    def test_manual_recovery_requires_closed_pr_and_exact_head_sha(self):
        self.assertIn('pullRequest.state !== "closed"', WORKFLOW)
        self.assertIn("pullRequest.head.sha !== expectedHeadSha", WORKFLOW)
        self.assertIn("expected_head_sha must be a full lowercase 40-character SHA", WORKFLOW)

    def test_fallback_matches_exact_closed_pr_head_ref_and_sha(self):
        self.assertIn("const headRef = pullRequest.head.ref", WORKFLOW)
        self.assertIn("const headSha = pullRequest.head.sha", WORKFLOW)
        self.assertIn("run.head_branch === headRef && run.head_sha === headSha", WORKFLOW)
        self.assertIn("associatedByPrNumber || associatedByExactHead", WORKFLOW)

    def test_only_active_pull_request_runs_are_cancelled(self):
        self.assertIn('new Set(["queued", "in_progress", "waiting", "pending"])', WORKFLOW)
        self.assertIn('run.event !== "pull_request"', WORKFLOW)
        self.assertIn("run.id === context.runId", WORKFLOW)
        self.assertIn("github.rest.actions.cancelWorkflowRun", WORKFLOW)


if __name__ == "__main__":
    unittest.main()
