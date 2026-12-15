import base64
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.policy import validate_branch, validate_commit


class BranchPolicyTests(unittest.TestCase):
    def test_main_and_each_prefix(self):
        self.assertEqual(validate_branch("main"), [])
        self.assertEqual(validate_branch("work/issue-123-execution"), [])
        for prefix in ("feat", "fix", "test", "docs", "refactor", "perf", "ci", "build", "chore", "audit", "quality", "work"):
            with self.subTest(prefix=prefix):
                self.assertEqual(validate_branch(f"{prefix}/issue-123-add-valid-slug"), [])

    def test_rejects_legacy_or_malformed_names(self):
        for name in ("master", "develop", "agent/issue-1-work", "dependabot/issue-1-work",
                     "feat/foo", "feat/issue-x-work", "feat/issue-1-", "Feat/issue-1-work",
                     "feat/issue-1-Upper", "feat/issue-1_a", "feat/issue-1-a--b",
                     "feat/issue-1-a/b", "feat/issue-1-work\n"):
            with self.subTest(name=name):
                self.assertTrue(validate_branch(name))


class CommitPolicyTests(unittest.TestCase):
    def test_valid_subjects(self):
        for subject in ("feat(api): add portfolio scoring", "fix: preserve empty input",
                        "test(engine): cover invalid weights", "revert(api): restore legacy response",
                        "docs: explain v2.1 migration"):
            with self.subTest(subject=subject):
                self.assertEqual(validate_commit(subject), [])

    def test_breaking_change_requires_footer(self):
        self.assertTrue(validate_commit("feat(api)!: remove legacy field"))
        self.assertEqual(validate_commit("feat(api)!: remove legacy field\n\nBREAKING CHANGE: migrate to score_v2"), [])
        self.assertTrue(validate_commit("feat(api)!: remove legacy field\nBREAKING CHANGE: migrate clients"))
        self.assertTrue(validate_commit("feat(api): remove legacy field\n\nBREAKING CHANGE: migrate clients"))

    def test_rejects_malformed_and_vague_subjects(self):
        for subject in ("", "Updates", "feat: Updates", "fix stuff", "feat(API): add endpoint",
                        "feat: Add endpoint", "feat: add endpoint.", "feat: add endpoint" + "x" * 100):
            with self.subTest(subject=subject):
                self.assertTrue(validate_commit(subject))

    def test_cli_exit_codes(self):
        root = Path(__file__).resolve().parents[1]
        valid = subprocess.run([sys.executable, str(root / "scripts/policy.py"), "branch",
                                "feat/issue-7-add-validator"], capture_output=True, text=True)
        invalid = subprocess.run([sys.executable, str(root / "scripts/policy.py"), "branch",
                                  "feature/add-validator"], capture_output=True, text=True)
        self.assertEqual(valid.returncode, 0)
        self.assertNotEqual(invalid.returncode, 0)

    def test_commit_file_checks_non_head_and_all_101_records(self):
        root = Path(__file__).resolve().parents[1]
        valid_messages = [f"feat: add component {i}" for i in range(101)]
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "messages.b64"
            path.write_text("\n".join(base64.b64encode(m.encode()).decode() for m in valid_messages))
            good = subprocess.run([sys.executable, str(root / "scripts/policy.py"), "commit-file", str(path)],
                                  capture_output=True, text=True)
            self.assertEqual(good.returncode, 0, good.stderr)
            # Corrupt a non-head (second) commit; the complete batch must fail.
            invalid_messages = list(valid_messages)
            invalid_messages[1] = "Updates"
            path.write_text("\n".join(base64.b64encode(m.encode()).decode() for m in invalid_messages))
            bad = subprocess.run([sys.executable, str(root / "scripts/policy.py"), "commit-file", str(path)],
                                 capture_output=True, text=True)
            self.assertEqual(bad.returncode, 1)
            self.assertIn("commit 2:", bad.stderr)

    def test_commit_file_fails_closed_on_empty_or_malformed_input(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "messages.b64"
            for value in ("", "not-base64!"):
                path.write_text(value)
                result = subprocess.run([sys.executable, str(root / "scripts/policy.py"), "commit-file", str(path)],
                                         capture_output=True, text=True)
                self.assertEqual(result.returncode, 2)


class AggregateGateTests(unittest.TestCase):
    def test_only_all_success_passes(self):
        root = Path(__file__).resolve().parents[1]
        script = root / "scripts/policy_gate.py"
        good = subprocess.run([sys.executable, str(script), "--branch-result", "success",
                               "--commit-result", "success", "--test-result", "success"], capture_output=True, text=True)
        self.assertEqual(good.returncode, 0)
        for branch, commits in (("failure", "success"), ("success", "failure"),
                                ("skipped", "success"), ("success", "cancelled"),
                                ("success", "skipped")):
            with self.subTest(branch=branch, commits=commits):
                bad = subprocess.run([sys.executable, str(script), "--branch-result", branch,
                                       "--commit-result", commits, "--test-result", "success"], capture_output=True, text=True)
                self.assertEqual(bad.returncode, 1)
        test_failure = subprocess.run([sys.executable, str(script), "--branch-result", "success",
                                       "--commit-result", "success", "--test-result", "failure"],
                                      capture_output=True, text=True)
        self.assertEqual(test_failure.returncode, 1)


if __name__ == "__main__":
    unittest.main()
