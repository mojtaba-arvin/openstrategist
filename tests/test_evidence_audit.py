import unittest

from scripts.audit_evidence_bundle import audit_bundle, audit_payload


class EvidenceBundleAuditTests(unittest.TestCase):
    def test_accepts_minimized_payloads(self):
        bundle = {
            "evidence": [
                {"payload": {"number": 12, "state": "closed", "labels": ["bug"]}},
                {"payload": {"sha": "abc123", "author_date": "2026-12-01T00:00:00Z"}},
            ]
        }
        self.assertEqual(audit_bundle(bundle), [])

    def test_rejects_excluded_free_text_and_secret_fields_recursively(self):
        payload = {
            "metadata": {
                "body": "must not be present",
                "credentials": {"access_token": "not-printed"},
            }
        }
        errors = audit_payload(payload)
        self.assertTrue(any("metadata.body" in error for error in errors))
        self.assertTrue(any("access_token" in error for error in errors))
        self.assertNotIn("must not be present", " ".join(errors))
        self.assertNotIn("not-printed", " ".join(errors))

    def test_rejects_credential_patterns_without_echoing_values(self):
        secrets = [
            "ghp_abcdefghijklmnopqrstuvwxyz123456",
            "github_pat_abcdefghijklmnopqrstuvwxyz123456",
            "Bearer abcdefghijklmnopqrstuvwxyz0123456789",
            "AKIA1234567890ABCDEF",
            "-----BEGIN PRIVATE KEY-----",
        ]
        for secret in secrets:
            with self.subTest(secret=secret):
                errors = audit_bundle({"evidence": [{"payload": {"field": secret}}]})
                self.assertTrue(errors)
                self.assertNotIn(secret, " ".join(errors))

    def test_requires_evidence_array_and_object_root(self):
        self.assertTrue(audit_bundle([]))
        self.assertTrue(audit_bundle({"evidence": {}}))


if __name__ == "__main__":
    unittest.main()
