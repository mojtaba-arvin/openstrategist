from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
GATEWAY_REPOSITORY = "mojtaba-arvin/github-agent-gateway"
GATEWAY_REF = "3a4c433942f0f35d253efb3114a7ec351d3f075b"
GATEWAY_VERSION = "0.2.0"
CATALOG_BLOB_SHA = "66a3344912f9dcff353b2ae66fd0e1fbb0c5c8ec"


def git_blob_sha(path: Path) -> str:
    content = path.read_bytes()
    header = f"blob {len(content)}\0".encode("ascii")
    return hashlib.sha1(header + content).hexdigest()


class GatewayInstallationLockTests(unittest.TestCase):
    def setUp(self) -> None:
        self.config = json.loads((ROOT / ".github/agent-gateway.json").read_text(encoding="utf-8"))
        self.lock = json.loads((ROOT / ".github/agent-gateway-skill.json").read_text(encoding="utf-8"))
        self.source = self.lock["source"]
        self.catalog = ROOT / ".github/agent-capabilities.md"

    def test_gateway_locator_and_skill_lock_pin_one_qualified_immutable_source(self) -> None:
        self.assertEqual(self.config["gateway_repository"], GATEWAY_REPOSITORY)
        self.assertEqual(self.config["gateway_ref"], GATEWAY_REF)
        self.assertEqual(self.config["gateway_skill_version"], GATEWAY_VERSION)
        self.assertEqual(self.lock["version"], GATEWAY_VERSION)
        self.assertEqual(self.source["ref"], GATEWAY_REF)
        self.assertEqual(self.source["repository_config"], ".github/agent-gateway.json")
        self.assertEqual(self.source["repository_field"], "gateway_repository")
        self.assertEqual(self.source["ref_field"], "gateway_ref")
        self.assertEqual(self.source["path"], "skills/github-agent-gateway/SKILL.md")
        self.assertNotIn("skill_blob_sha", self.source)
        self.assertEqual(self.source["version_file"], "VERSION")
        self.assertRegex(GATEWAY_REF, r"^[0-9a-f]{40}$")

    def test_installed_capability_catalog_matches_the_pinned_gateway_blob(self) -> None:
        self.assertNotIn("capability_catalog_path", self.source)
        self.assertNotIn("capability_catalog_blob_sha", self.source)
        self.assertEqual(git_blob_sha(self.catalog), CATALOG_BLOB_SHA)

    def test_gh005_documents_complete_sha_pinned_lifecycle_authorization(self) -> None:
        catalog = self.catalog.read_text(encoding="utf-8")
        required_contract = (
            "Contents:write",
            "Administration:read",
            "Pull requests:read",
            "Issues:read",
            "Actions:read",
            "`expected_sha`",
            "`expected_default_branch_sha`",
            "`lifecycle_disposition`",
            "`lifecycle_evidence`",
            "`confirm_no_linked_issue_work: true`",
            "`replacement_pr_number`",
            "`confirm_unique_content_discard: true`",
            "`archive_tag`",
            "`expected_archive_tag_sha`",
        )
        for field in required_contract:
            with self.subTest(field=field):
                self.assertIn(field, catalog)

    def test_target_specific_status_is_separate_from_canonical_gateway_catalog(self) -> None:
        status = (ROOT / ".github/agent-capability-status.md").read_text(encoding="utf-8")
        self.assertIn("openstrategist-main-policy-gate", status)
        self.assertIn("All-repositories installation", status)
        self.assertIn("inspect", status)
        self.assertIn("test", status)
        self.assertIn("build", status)
        self.assertIn("Pinned Gateway operation contract", status)
        self.assertIn("workflow.dispatch", status)
        self.assertIn("requires `actions:write`", status)
        self.assertIn("not qualified by the current permission attestation", status)
        self.assertIn("Do not rely on the stale reserved-input supplement", status)
        self.assertNotIn("gateway_source_issue_number", status)
        self.assertNotIn("gateway_requester_id", status)
        self.assertNotIn("gateway_requester_login", status)
        self.assertIn("exact UTF-8 Issue body", status)
        self.assertIn("same trusted actor", status)
        self.assertIn("gateway-authorization:v1", status)
        self.assertIn("non_atomic_sha_preflight_acknowledged: true", status)
        self.assertIn("batch_authorization_issue_number", status)
        self.assertIn("batch_authorization_sha256", status)
        self.assertIn("batch_authorization_default_branch", status)
        self.assertIn("expected_default_branch_sha", status)


if __name__ == "__main__":
    unittest.main()
