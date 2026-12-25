import unittest
from pathlib import Path

from scripts.check_branch_name import valid_name

ROOT = Path(__file__).resolve().parents[1]


class RepositoryBranchNameOverrideTests(unittest.TestCase):
    def test_repository_slugged_task_branches_are_accepted(self):
        for name in (
            "chore/issue-411-bootstrap-template-update",
            "fix/issue-353-enable-gateway-readonly-evidence-requests",
            "work/issue-171-execution",
        ):
            with self.subTest(name=name):
                self.assertTrue(valid_name(name))

    def test_branch_enforcement_workflow_is_read_only_and_uses_local_policy(self):
        workflow = (ROOT / ".github/workflows/branch-name-enforcement.yml").read_text(encoding="utf-8")
        self.assertIn("contents: read", workflow)
        self.assertNotIn("contents: write", workflow)
        self.assertIn("scripts/policy.py branch", workflow)
        self.assertNotIn("scripts/enforce_branch_name.py", workflow)

        enforcer = (ROOT / "scripts/enforce_branch_name.py").read_text(encoding="utf-8")
        self.assertNotIn("urllib.request", enforcer)
        self.assertNotIn('"DELETE"', enforcer)

        architecture = (ROOT / "docs/architecture/branch-naming-agent-enforcement.md").read_text(encoding="utf-8")
        self.assertIn("Gateway GH-005", architecture)
        self.assertIn("must never delete", architecture)
    def test_slugless_and_malformed_branches_are_rejected(self):
        for name in (
            "chore/issue-411",
            "fix/issue-353-Uppercase",
            "work/issue-171-other",
            "feature/issue-12-add-feature",
        ):
            with self.subTest(name=name):
                self.assertFalse(valid_name(name))


if __name__ == "__main__":
    unittest.main()
