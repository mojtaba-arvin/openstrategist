import unittest

from scripts.check_branch_name import valid_name


class RepositoryBranchNameOverrideTests(unittest.TestCase):
    def test_repository_slugged_task_branches_are_accepted(self):
        for name in (
            "chore/issue-411-bootstrap-template-update",
            "fix/issue-353-enable-gateway-readonly-evidence-requests",
            "work/issue-171-execution",
        ):
            with self.subTest(name=name):
                self.assertTrue(valid_name(name))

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
