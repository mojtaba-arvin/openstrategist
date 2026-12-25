import hashlib
import json
import tempfile
import unittest
import urllib.error
from email.message import Message
from pathlib import Path
from unittest.mock import patch

from scripts.evidence_contract import validate_bundle
from scripts.audit_evidence_bundle import audit_payload
from scripts.evidence_ledger import build_ledger
from scripts.github_collector import (
    collect_project,
    canonical_json,
    deduplicate_evidence,
    make_evidence,
    GitHubAPIError,
    GitHubClient,
    safe_filename,
    query_provenance,
    sanitize_object,
    validate_mapping,
    write_bundles,
)


class MappingTests(unittest.TestCase):
    OWNER = {"github_user_id": 6056661, "login": "mojtaba-arvin"}

    def test_accepts_explicit_project_mapping(self):
        projects = validate_mapping({
            "schema_version": "1.0", "owner": self.OWNER,
            "projects": [
                {"project_id": "project-alpha", "repositories": ["owner/api", "owner/web"]},
                {"project_id": "project-beta", "repositories": ["owner/platform"]},
            ]
        })
        self.assertEqual(len(projects), 2)
        self.assertEqual(projects[0]["repositories"], ["owner/api", "owner/web"])
        self.assertEqual(projects[0]["owner"], self.OWNER)

    def test_accepts_immutable_repository_id_mapping(self):
        projects = validate_mapping({
            "schema_version": "1.0", "owner": self.OWNER,
            "projects": [{"project_id": "project-alpha", "repository_ids": [123, "456"]}],
        })
        self.assertEqual(projects[0]["repository_ids"], ["123", "456"])
        self.assertEqual(projects[0]["repositories"], [])

    def test_production_map_uses_verified_immutable_repository_id(self):
        mapping = json.loads((Path(__file__).resolve().parents[1] / "data/projects/collector-map.json").read_text(encoding="utf-8"))
        projects = validate_mapping(mapping)
        expected = {
                "project-agent-native": [
                        "1459775151"
                ],
                "project-ai-service-marketplace": [
                        "1463819374"
                ],
                "project-android-sim-call-recorder": [
                        "1461659929"
                ],
                "project-data-to-decision-copilot": [
                        "1467436189"
                ],
                "project-demand-forecast-kit": [
                        "1467434739"
                ],
                "project-fastfeed": [
                        "1482064690"
                ],
                "project-github-repository-bootstrap": [
                        "1486049318"
                ],
                "project-health-monitoring-helmet": [
                        "1468247139"
                ],
                "project-ios-sim-call-recorder": [
                        "1462722944"
                ],
                "project-open-ielts-strategy": [
                        "1466261132"
                ],
                "project-openstrategist-demo": [
                        "1484734686"
                ],
                "project-phdnews-md": [
                        "1493661212"
                ],
                "project-video-service": [
                        "340950715"
                ]
        }
        self.assertEqual(
            {project["project_id"]: project["repository_ids"] for project in projects},
            expected,
        )
        self.assertEqual(len(projects), 13)
        self.assertEqual(projects[0]["owner"]["github_user_id"], 6056661)

    def test_rejects_implicit_or_ambiguous_mapping(self):
        for mapping in (
            {},
            {"projects": []},
            {"owner": self.OWNER, "projects": [{"project_id": "p", "repositories": []}]},
            {"owner": self.OWNER, "projects": [{"project_id": "p", "repositories": ["not-a-repository"]}]},
            {"owner": self.OWNER, "projects": [{"project_id": "p", "repositories": ["owner/api", "owner/api"]}]},
            {"owner": self.OWNER, "projects": [{"project_id": "p", "repository_ids": ["0"]}]},
            {"owner": self.OWNER, "projects": [{"project_id": "p", "repositories": ["owner/api"], "repository_ids": ["123"]}]},
            {"owner": self.OWNER, "projects": [{"project_id": "p", "repositories": ["owner/api"]},
                                                {"project_id": "p", "repositories": ["owner/web"]}]},
            {"owner": {"github_user_id": 0, "login": "owner"}, "projects": [{"project_id": "p", "repositories": ["owner/api"]}]},
        ):
            with self.subTest(mapping=mapping):
                with self.assertRaises(ValueError):
                    validate_mapping(mapping)



class ImmutableRepositoryClient:
    def __init__(self):
        self.metadata_url = None
        self.endpoint_urls = []

    def get_json(self, url):
        self.metadata_url = url
        return ({
            "id": 123, "name": "renamed-repo", "full_name": "mojtaba-arvin/renamed-repo",
            "visibility": "public", "private": False, "default_branch": "main",
            "owner": {"id": 6056661, "login": "mojtaba-arvin"},
        }, {})

    def get_paginated(self, url, *, items_key=None, max_pages=10):
        self.endpoint_urls.append(url)
        return ([], "complete_for_declared_scope", None, "page=1")


class ImmutableRepositoryMappingTests(unittest.TestCase):
    def test_collection_resolves_immutable_id_after_repository_rename(self):
        mapping = validate_mapping({
            "schema_version": "1.0",
            "owner": {"github_user_id": 6056661, "login": "mojtaba-arvin"},
            "projects": [{"project_id": "project-alpha", "repository_ids": ["123"]}],
        })
        client = ImmutableRepositoryClient()
        bundle = collect_project(client, mapping[0], require_public=True)
        self.assertTrue(client.metadata_url.endswith("/repositories/123"))
        self.assertTrue(any("/repos/mojtaba-arvin/renamed-repo/issues?" in url for url in client.endpoint_urls))
        self.assertEqual(bundle["evidence"][0]["source"]["resource_id"], "123")

    def test_collection_rejects_repository_owned_by_another_actor(self):
        mapping = validate_mapping({
            "schema_version": "1.0",
            "owner": {"github_user_id": 6056661, "login": "mojtaba-arvin"},
            "projects": [{"project_id": "project-alpha", "repository_ids": ["123"]}],
        })
        client = ImmutableRepositoryClient()
        original = client.get_json
        def wrong_owner(url):
            metadata, headers = original(url)
            metadata["owner"] = {"id": 999, "login": "someone-else"}
            return metadata, headers
        client.get_json = wrong_owner
        with self.assertRaisesRegex(ValueError, "owner does not match"):
            collect_project(client, mapping[0], require_public=True)


class NormalizationTests(unittest.TestCase):
    def test_issue_normalization_excludes_body_and_author(self):
        kind, object_id, occurred_at, payload = sanitize_object("issue", {
            "id": 101, "number": 7, "state": "open", "created_at": "2026-12-01T00:00:00Z",
            "updated_at": "2026-12-02T00:00:00Z", "body": "private text",
            "user": {"login": "person"}, "labels": [{"name": "bug"}],
        })
        self.assertEqual((kind, object_id), ("issue", "101"))
        self.assertEqual(occurred_at, "2026-12-02T00:00:00Z")
        self.assertNotIn("body", payload)
        self.assertNotIn("user", payload)
        self.assertEqual(payload["labels"], ["bug"])


    def test_coverage_matrix_matches_every_normalized_field_and_privacy_allowlist(self):
        fixtures = {
            "repository": {
                "id": 1, "name": "repo", "full_name": "owner/repo", "visibility": "public",
                "default_branch": "main", "created_at": "2026-12-01T00:00:00Z",
                "updated_at": "2026-12-02T00:00:00Z", "pushed_at": "2026-12-03T00:00:00Z",
                "archived": False, "fork": False, "stargazers_count": 1, "forks_count": 2,
                "open_issues_count": 3, "language": "Python", "description": "excluded",
                "owner": {"login": "excluded"}, "topics": ["excluded"],
            },
            "issue": {
                "id": 2, "number": 7, "state": "open", "created_at": "2026-12-01T00:00:00Z",
                "updated_at": "2026-12-02T00:00:00Z", "closed_at": None,
                "labels": [{"name": "bug"}], "title": "excluded", "body": "excluded",
                "user": {"login": "excluded"}, "assignees": [{"login": "excluded"}],
            },
            "pull_request": {
                "id": 3, "number": 8, "state": "closed", "draft": False,
                "merged_at": "2026-12-03T00:00:00Z", "created_at": "2026-12-01T00:00:00Z",
                "updated_at": "2026-12-03T00:00:00Z", "closed_at": "2026-12-03T00:00:00Z",
                "title": "excluded", "body": "excluded", "user": {"login": "excluded"},
                "head": {"ref": "excluded", "sha": "a" * 40, "repo": {"id": 123}},
                "base": {"ref": "main", "repo": {"id": 123}},
            },
            "release": {
                "id": 4, "tag_name": "v1.0.0", "draft": False, "prerelease": False,
                "created_at": "2026-12-01T00:00:00Z", "published_at": "2026-12-02T00:00:00Z",
                "name": "excluded", "body": "excluded", "assets": [{"name": "excluded"}],
            },
            "commit": {
                "sha": "a" * 40, "commit": {
                    "author": {"date": "2026-12-02T00:00:00Z", "name": "excluded", "email": "excluded"},
                    "message": "excluded",
                },
            },
            "workflow_run": {
                "id": 5, "name": "policy-gate", "event": "pull_request", "status": "completed",
                "conclusion": "success", "created_at": "2026-12-01T00:00:00Z",
                "updated_at": "2026-12-02T00:00:00Z", "run_started_at": "2026-12-01T00:01:00Z",
                "head_sha": "b" * 40, "display_title": "excluded", "logs_url": "excluded",
                "actor": {"login": "excluded"},
            },
            "check_run": {
                "id": 6, "name": "policy-gate", "status": "completed", "conclusion": "success",
                "started_at": "2026-12-01T00:01:00Z", "completed_at": "2026-12-01T00:02:00Z",
                "head_sha": "c" * 40, "check_suite": {"id": 7}, "app": {"slug": "github-actions"},
                "details_url": "excluded", "external_id": "excluded", "output": {"summary": "excluded"},
            },
            "commit_status": {
                "id": 8, "context": "policy-gate", "state": "success",
                "created_at": "2026-12-01T00:01:00Z", "updated_at": "2026-12-01T00:02:00Z",
                "sha": "d" * 40, "description": "excluded", "target_url": "excluded",
                "creator": {"login": "excluded"},
            },
        }
        matrix = (Path(__file__).resolve().parents[1] / "docs/architecture/evidence-coverage-matrix.md").read_text(encoding="utf-8")
        self.assertIn("objective-evidence-grounded-decision-support-pilot", matrix)
        self.assertIn("policy-gate-success-rate", matrix)
        self.assertIn("PR-head check runs", matrix)
        self.assertIn("PR-head commit statuses", matrix)
        self.assertIn("Missing or partial check coverage remains unknown, never success.", matrix)
        for kind, item in fixtures.items():
            with self.subTest(kind=kind):
                _, _, _, payload = sanitize_object(kind, item)
                self.assertTrue(payload)
                self.assertEqual(audit_payload(payload), [])
                for field in payload:
                    self.assertIn(f"`{field}`", matrix)
                for forbidden in ("body", "title", "user", "message", "email", "logs_url", "actor"):
                    self.assertNotIn(forbidden, payload)

    def test_sparse_api_fields_remain_unknown_without_fabrication(self):
        kind, object_id, occurred_at, payload = sanitize_object("issue", {"id": 102})
        self.assertEqual((kind, object_id), ("issue", "102"))
        self.assertIsNone(occurred_at)
        self.assertIsNone(payload["created_at"])
        self.assertIsNone(payload["updated_at"])
        self.assertEqual(payload["labels"], [])

    def test_exact_duplicate_evidence_is_deduplicated_in_first_seen_order(self):
        first = make_evidence(
            "123", "issue", {"id": 101, "number": 7, "state": "open", "labels": []},
            project_id="p", observed_at="2026-12-03T00:00:00Z", recorded_at="2026-12-03T00:00:01Z",
            capture_method="cli", coverage_status="complete_for_declared_scope", coverage_reason=None,
        )
        second = make_evidence(
            "123", "issue", {"id": 102, "number": 8, "state": "open", "labels": []},
            project_id="p", observed_at="2026-12-03T00:00:00Z", recorded_at="2026-12-03T00:00:01Z",
            capture_method="cli", coverage_status="complete_for_declared_scope", coverage_reason=None,
        )

        self.assertEqual(deduplicate_evidence([first, second, first]), [first, second])

    def test_conflicting_duplicate_evidence_id_fails_closed(self):
        first = make_evidence(
            "123", "issue", {"id": 101, "number": 7, "state": "open", "labels": []},
            project_id="p", observed_at="2026-12-03T00:00:00Z", recorded_at="2026-12-03T00:00:01Z",
            capture_method="cli", coverage_status="complete_for_declared_scope", coverage_reason=None,
        )
        conflicting = {**first, "coverage": {**first["coverage"], "reason": "conflicting_scope"}}

        with self.assertRaisesRegex(ValueError, "conflicting duplicate evidence_id"):
            deduplicate_evidence([first, conflicting])

    def test_evidence_identity_is_stable_for_same_normalized_snapshot(self):
        item = {"id": 101, "number": 7, "state": "open", "created_at": "2026-12-01T00:00:00Z",
                "updated_at": "2026-12-02T00:00:00Z", "labels": []}
        first = make_evidence("123", "issue", item, project_id="p", observed_at="2026-12-03T00:00:00Z",
                              recorded_at="2026-12-03T00:00:01Z", capture_method="cli",
                              coverage_status="complete_for_declared_scope", coverage_reason=None)
        second = make_evidence("123", "issue", item, project_id="p", observed_at="2026-12-04T00:00:00Z",
                               recorded_at="2026-12-04T00:00:01Z", capture_method="cli",
                               coverage_status="complete_for_declared_scope", coverage_reason=None)
        changed = dict(item, state="closed")
        third = make_evidence("123", "issue", changed, project_id="p", observed_at="2026-12-04T00:00:00Z",
                              recorded_at="2026-12-04T00:00:01Z", capture_method="cli",
                              coverage_status="complete_for_declared_scope", coverage_reason=None)
        self.assertEqual(first["evidence_id"], second["evidence_id"])
        self.assertNotEqual(first["evidence_id"], third["evidence_id"])
        self.assertTrue(first["provenance"]["payload_digest"].startswith("sha256:"))


class FakeClient:
    def get_json(self, url):
        return ({
            "id": 123,
            "name": "sample",
            "full_name": "owner/sample",
            "visibility": "public",
            "default_branch": "main",
            "updated_at": "2026-12-06T00:00:00Z",
        }, {})

    def get_paginated(self, url, *, items_key=None, max_pages=10):
        if "/issues?" in url:
            return ([{"id": 11, "number": 1, "state": "open", "created_at": "2026-12-01T00:00:00Z",
                      "updated_at": "2026-12-02T00:00:00Z", "labels": []},
                     {"id": 12, "number": 2, "state": "open", "pull_request": {},
                      "created_at": "2026-12-01T00:00:00Z", "updated_at": "2026-12-02T00:00:00Z"}],
                    "complete_for_declared_scope", None, "page=1")
        if "/pulls?" in url:
            return ([{"id": 21, "number": 3, "state": "closed", "draft": False, "merged_at": None,
                      "created_at": "2026-12-01T00:00:00Z", "updated_at": "2026-12-03T00:00:00Z"}],
                    "partial", "max-pages-per-endpoint limit (1) reached", "page=1")
        if "/releases?" in url:
            return ([{"id": 31, "tag_name": "v1", "draft": False, "prerelease": False,
                      "created_at": "2026-12-01T00:00:00Z", "published_at": "2026-12-02T00:00:00Z"}],
                    "complete_for_declared_scope", None, "page=1")
        if "/commits?" in url:
            return ([{"sha": "abc123", "commit": {"author": {"date": "2026-12-02T00:00:00Z"}}}],
                    "complete_for_declared_scope", None, "page=1")
        if "/actions/runs?" in url:
            return ([{"id": 41, "name": "CI", "event": "push", "status": "completed",
                      "conclusion": "success", "created_at": "2026-12-02T00:00:00Z",
                      "updated_at": "2026-12-02T00:01:00Z", "head_sha": "abc123"}],
                    "complete_for_declared_scope", None, "page=1")
        raise AssertionError(url)


class CheckEvidenceClient(FakeClient):
    HEAD_SHA = "a" * 40

    def get_paginated(self, url, *, items_key=None, max_pages=10):
        if "/issues?" in url:
            return ([], "complete_for_declared_scope", None, "page=1")
        if "/pulls?" in url:
            return ([
                {
                    "id": 21, "number": 226, "state": "closed", "draft": False,
                    "merged_at": "2026-12-16T11:12:26Z", "created_at": "2026-12-16T10:43:00Z",
                    "updated_at": "2026-12-16T11:12:26Z",
                    "head": {"sha": self.HEAD_SHA, "repo": {"id": 123}},
                    "base": {"ref": "main", "repo": {"id": 123}},
                },
                {
                    "id": 22, "number": 227, "state": "closed", "draft": False,
                    "merged_at": "2026-12-16T10:00:00Z", "created_at": "2026-12-16T09:00:00Z",
                    "updated_at": "2026-12-16T10:00:00Z",
                    "head": {"sha": "b" * 40, "repo": {"id": 999}},
                    "base": {"ref": "main", "repo": {"id": 123}},
                },
                {
                    "id": 23, "number": 228, "state": "closed", "draft": False,
                    "merged_at": "2026-12-16T09:00:00Z", "created_at": "2026-12-16T08:00:00Z",
                    "updated_at": "2026-12-16T09:00:00Z",
                    "head": {"sha": "c" * 40, "repo": {"id": 123}},
                    "base": {"ref": "develop", "repo": {"id": 123}},
                },
            ], "complete_for_declared_scope", None, "page=1")
        if "/check-runs?" in url:
            return ([
                {
                    "id": 301, "name": "policy-tests", "status": "completed", "conclusion": "success",
                    "started_at": "2026-12-16T10:45:00Z", "completed_at": "2026-12-16T10:48:00Z",
                    "head_sha": self.HEAD_SHA, "check_suite": {"id": 401}, "app": {"slug": "github-actions"},
                    "details_url": "excluded", "output": {"summary": "excluded"},
                },
                {
                    "id": 302, "name": "policy-gate", "status": "completed", "conclusion": "success",
                    "started_at": "2026-12-16T10:48:00Z", "completed_at": "2026-12-16T10:49:00Z",
                    "head_sha": self.HEAD_SHA, "check_suite": {"id": 402}, "app": {"slug": "github-actions"},
                },
                {
                    "id": 303, "name": "wrong-head", "status": "completed", "conclusion": "success",
                    "started_at": "2026-12-16T10:48:00Z", "completed_at": "2026-12-16T10:49:00Z",
                    "head_sha": "b" * 40, "check_suite": {"id": 403}, "app": {"slug": "github-actions"},
                },
            ], "complete_for_declared_scope", None, "page=1")
        if "/statuses?" in url:
            return ([{
                "id": 501, "context": "policy-gate", "state": "success",
                "created_at": "2026-12-16T10:48:00Z", "updated_at": "2026-12-16T10:49:00Z",
                "sha": self.HEAD_SHA, "description": "excluded", "target_url": "excluded",
                "creator": {"login": "excluded"},
            }], "complete_for_declared_scope", None, "page=1")
        if "/releases?" in url or "/commits?" in url or "/actions/runs?" in url:
            return ([], "complete_for_declared_scope", None, "page=1")
        raise AssertionError(url)


class CheckEvidenceCollectionTests(unittest.TestCase):
    def test_collects_exact_same_repo_default_branch_pr_head_checks_and_statuses(self):
        bundle = collect_project(
            CheckEvidenceClient(),
            {"project_id": "project-alpha", "repositories": ["owner/sample"]},
            max_pages=1,
            capture_method="cli",
            max_pr_checks=5,
        )
        check_records = [x for x in bundle["evidence"] if x["source"]["object_type"] == "check_run"]
        status_records = [x for x in bundle["evidence"] if x["source"]["object_type"] == "commit_status"]
        self.assertEqual({x["source"]["object_id"] for x in check_records}, {"301", "302"})
        self.assertEqual({x["source"]["object_id"] for x in status_records}, {"501"})
        self.assertTrue(all(x["payload"]["head_sha"] == CheckEvidenceClient.HEAD_SHA for x in check_records))
        self.assertTrue(all(x["payload"]["sha"] == CheckEvidenceClient.HEAD_SHA for x in status_records))
        policy_gate = next(x for x in check_records if x["payload"]["name"] == "policy-gate")
        self.assertEqual(policy_gate["payload"]["conclusion"], "success")
        self.assertNotIn("details_url", policy_gate["payload"])
        self.assertNotIn("output", policy_gate["payload"])
        self.assertNotIn("description", status_records[0]["payload"])
        self.assertNotIn("target_url", status_records[0]["payload"])
        scopes = [x["scope"] for x in bundle["coverage"]]
        self.assertTrue(any(x.startswith("check_runs:pull/226:head/") for x in scopes))
        self.assertTrue(any(x.startswith("commit_statuses:pull/226:head/") for x in scopes))
        self.assertTrue(any(x == "pull_request_check_coverage:max_pr_checks=5" for x in scopes))
        self.assertEqual(validate_bundle(bundle), [])

    def test_check_run_rate_limit_is_recorded_without_failing_other_scopes(self):
        class RateLimitedCheckClient(CheckEvidenceClient):
            def get_paginated(self, url, *, items_key=None, max_pages=10):
                if "/check-runs?" in url:
                    raise GitHubAPIError(403, "HTTP 403 (GitHub API rate limit exhausted)")
                return super().get_paginated(url, items_key=items_key, max_pages=max_pages)

        bundle = collect_project(
            RateLimitedCheckClient(),
            {"project_id": "project-alpha", "repositories": ["owner/sample"]},
            max_pages=1,
            capture_method="cli",
        )
        self.assertFalse(any(x["source"]["object_type"] == "check_run" for x in bundle["evidence"]))
        self.assertTrue(any(
            x["scope"].startswith("check_runs:pull/226") and x["status"] == "unavailable"
            for x in bundle["coverage"]
        ))
        self.assertTrue(any(x["source"]["object_type"] == "commit_status" for x in bundle["evidence"]))
        self.assertEqual(validate_bundle(bundle), [])


class PaginationClient(GitHubClient):
    def __init__(self, pages):
        super().__init__("test-token")
        self.pages = list(pages)

    def get_json(self, url):
        return self.pages.pop(0)


class PaginationTests(unittest.TestCase):
    def test_paginates_until_next_link_is_absent(self):
        client = PaginationClient([
            ([{"id": 1}], {"link": '<https://api.github.com/repos/owner/repo/issues?page=2>; rel="next"'}),
            ([{"id": 2}], {}),
        ])
        items, status, reason, cursor = client.get_paginated(
            "https://api.github.com/repos/owner/repo/issues?per_page=100", max_pages=2
        )
        self.assertEqual([item["id"] for item in items], [1, 2])
        self.assertEqual(status, "complete_for_declared_scope")
        self.assertIsNone(reason)
        self.assertIn("page=2", cursor)

    def test_marks_truncated_pagination_as_partial(self):
        client = PaginationClient([
            ([{"id": 1}], {"link": '<https://api.github.com/repos/owner/repo/issues?page=2>; rel="next"'}),
        ])
        items, status, reason, _ = client.get_paginated(
            "https://api.github.com/repos/owner/repo/issues?per_page=100", max_pages=1
        )
        self.assertEqual(len(items), 1)
        self.assertEqual(status, "partial")
        self.assertIn("max-pages-per-endpoint", reason)

    def test_refuses_pagination_links_to_other_hosts(self):
        client = PaginationClient([
            ([{"id": 1}], {"link": '<https://example.com/steal?page=2>; rel="next"'}),
        ])
        with self.assertRaises(RuntimeError):
            client.get_paginated(
                "https://api.github.com/repos/owner/repo/issues?per_page=100", max_pages=2
            )


class APIErrorClient(FakeClient):
    def get_paginated(self, url, *, items_key=None, max_pages=10):
        if "/pulls?" in url:
            raise GitHubAPIError(403, "HTTP 403 (GitHub API rate limit exhausted)")
        return super().get_paginated(url, items_key=items_key, max_pages=max_pages)


class GitHubAPIErrorTests(unittest.TestCase):
    def test_rate_limit_is_classified_without_exposing_response_body(self):
        headers = Message()
        headers["X-RateLimit-Remaining"] = "0"
        error = urllib.error.HTTPError(
            "https://api.github.com/repos/owner/repo", 403, "Forbidden", headers, None
        )
        with patch("scripts.github_collector.urllib.request.urlopen", side_effect=error):
            with self.assertRaisesRegex(GitHubAPIError, "rate limit exhausted"):
                GitHubClient("test-token").get_json("https://api.github.com/repos/owner/repo")

    def test_repository_identity_and_visibility_are_rechecked_for_app_collection(self):
        with self.assertRaisesRegex(ValueError, "identity changed"):
            collect_project(
                FakeClient(),
                {"project_id": "github-repository-123", "repositories": ["owner/sample"]},
                expected_repository_id="999",
                require_public=True,
            )

    def test_permission_or_rate_limit_gap_is_retained_in_bundle_coverage(self):
        bundle = collect_project(
            APIErrorClient(),
            {"project_id": "project-alpha", "repositories": ["owner/sample"]},
            max_pages=1,
            capture_method="cli",
        )
        pull_coverage = next(item for item in bundle["coverage"] if item["scope"] == "pull_requests")
        self.assertEqual(pull_coverage["status"], "unavailable")
        self.assertIn("rate limit exhausted", pull_coverage["reason"])
        self.assertRegex(pull_coverage["query_hash"], r"^sha256:[a-f0-9]{64}$")
        self.assertTrue(bundle["evidence"])



    def test_query_hash_binds_request_parameters_and_pagination_boundary(self):
        first = query_provenance(
            "123", "issues", "https://api.github.com/repos/owner/repo/issues?per_page=100&state=all",
            max_pages=5, status="complete_for_declared_scope", reason=None, cursor="page=2",
        )
        changed_cursor = query_provenance(
            "123", "issues", "https://api.github.com/repos/owner/repo/issues?per_page=100&state=all",
            max_pages=5, status="complete_for_declared_scope", reason=None, cursor="page=3",
        )
        changed_filter = query_provenance(
            "123", "issues", "https://api.github.com/repos/owner/repo/issues?per_page=100&state=open",
            max_pages=5, status="complete_for_declared_scope", reason=None, cursor="page=2",
        )
        self.assertRegex(first["query_hash"], r"^sha256:[a-f0-9]{64}$")
        self.assertEqual(first["query_hash"], "sha256:" + __import__("hashlib").sha256(
            __import__("json").dumps(first["query_descriptor"], sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        ).hexdigest())
        self.assertNotEqual(first["query_hash"], changed_cursor["query_hash"])
        self.assertNotEqual(first["query_hash"], changed_filter["query_hash"])

class CollectionTests(unittest.TestCase):
    def test_collects_bounded_minimized_evidence_and_preserves_partial_coverage(self):
        with patch("scripts.github_collector.utc_now", side_effect=["2026-12-13T12:00:00Z"] * 4):
            bundle = collect_project(
                FakeClient(),
                {"project_id": "project-alpha", "repositories": ["owner/sample"]},
                max_pages=1,
                capture_method="cli",
            )
            repeated = collect_project(
                FakeClient(),
                {"project_id": "project-alpha", "repositories": ["owner/sample"]},
                max_pages=1,
                capture_method="cli",
            )
        self.assertEqual(bundle["project_id"], "project-alpha")
        self.assertEqual(bundle["bundle_id"], repeated["bundle_id"])
        self.assertTrue(all(item.get("query_hash", "").startswith("sha256:") for item in bundle["coverage"]))
        self.assertEqual(validate_bundle(bundle), [])
        self.assertEqual(len(bundle["evidence"]), 6)
        self.assertFalse(any("body" in item["payload"] for item in bundle["evidence"]))
        self.assertFalse(any(item["payload"].get("number") == 2 for item in bundle["evidence"]))
        pull_coverage = next(item for item in bundle["coverage"] if item["scope"] == "pull_requests")
        self.assertEqual(pull_coverage["status"], "partial")
        pull_record = next(item for item in bundle["evidence"] if item["source"]["object_type"] == "pull_request")
        self.assertEqual(pull_record["coverage"]["status"], "partial")
        self.assertIsNone(pull_record["source"]["connection_id"])

    def test_bundle_id_commits_to_complete_bundle_content(self):
        captured_at = "2026-12-13T12:00:00Z"
        with patch("scripts.github_collector.utc_now", side_effect=[captured_at] * 8):
            cli_bundle = collect_project(
                FakeClient(), {"project_id": "project-alpha", "repositories": ["owner/sample"]},
                max_pages=1, capture_method="cli",
            )
            api_bundle = collect_project(
                FakeClient(), {"project_id": "project-alpha", "repositories": ["owner/sample"]},
                max_pages=1, capture_method="api_snapshot",
            )
        self.assertEqual(
            [item["evidence_id"] for item in cli_bundle["evidence"]],
            [item["evidence_id"] for item in api_bundle["evidence"]],
        )
        self.assertNotEqual(cli_bundle["collector"], api_bundle["collector"])
        self.assertNotEqual(cli_bundle["bundle_id"], api_bundle["bundle_id"])
        body = {key: value for key, value in cli_bundle.items() if key != "bundle_id"}
        self.assertEqual(
            cli_bundle["bundle_id"],
            "github-bundle:sha256:" + hashlib.sha256(canonical_json(body).encode("utf-8")).hexdigest(),
        )

    def test_workflow_run_query_descriptor_has_one_per_page_parameter(self):
        bundle = collect_project(
            FakeClient(),
            {"project_id": "project-alpha", "repositories": ["owner/sample"]},
            max_pages=1,
            capture_method="cli",
        )
        coverage = next(item for item in bundle["coverage"] if item["scope"] == "workflow_runs")
        expected_url = "https://api.github.com/repos/owner/sample/actions/runs?per_page=100"
        expected = query_provenance(
            "123", "workflow_runs", expected_url,
            max_pages=1, status=coverage["status"], reason=coverage["reason"], cursor=coverage["cursor"],
        )

        self.assertEqual(coverage["query_descriptor"]["request_url"], expected_url)
        self.assertEqual(coverage["query_hash"], expected["query_hash"])
        self.assertEqual(coverage["query_descriptor"], expected["query_descriptor"])

    def test_repeated_api_items_are_deduplicated_before_bundle_validation(self):
        class DuplicateIssueClient(FakeClient):
            def get_paginated(self, url, *, items_key=None, max_pages=10):
                items, status, reason, cursor = super().get_paginated(
                    url, items_key=items_key, max_pages=max_pages
                )
                if "/issues?" in url and items:
                    items = [*items, items[0]]
                return items, status, reason, cursor

        bundle = collect_project(
            DuplicateIssueClient(),
            {"project_id": "project-alpha", "repositories": ["owner/sample"]},
            max_pages=1,
            capture_method="cli",
        )

        evidence_ids = [item["evidence_id"] for item in bundle["evidence"]]
        self.assertEqual(len(evidence_ids), len(set(evidence_ids)))
        self.assertEqual(len(bundle["evidence"]), 6)
        self.assertEqual(validate_bundle(bundle), [])

    def test_repeated_capture_times_create_distinct_bundle_ids_and_replay_cleanly(self):
        first_at = "2026-12-13T12:00:00Z"
        second_at = "2026-12-13T18:00:00Z"
        with patch("scripts.github_collector.utc_now", side_effect=[first_at, first_at, second_at, second_at]):
            first = collect_project(
                FakeClient(), {"project_id": "project-alpha", "repositories": ["owner/sample"]},
                max_pages=1, capture_method="cli",
            )
            second = collect_project(
                FakeClient(), {"project_id": "project-alpha", "repositories": ["owner/sample"]},
                max_pages=1, capture_method="cli",
            )
        self.assertNotEqual(first["bundle_id"], second["bundle_id"])
        self.assertEqual(
            sorted(item["evidence_id"] for item in first["evidence"]),
            sorted(item["evidence_id"] for item in second["evidence"]),
        )
        with tempfile.TemporaryDirectory() as directory:
            paths = write_bundles([first, second], Path(directory))
            ledger = build_ledger(paths)
        self.assertEqual(len(ledger["bundles"]), 2)
        self.assertEqual(len(ledger["records"]), len(first["evidence"]))

    def test_output_filename_is_safe_and_repeated_bundles_do_not_overwrite(self):
        self.assertNotIn("/", safe_filename("../../project/alpha"))
        first = {"project_id": "../../project/alpha", "bundle_id": "run-one", "evidence": [], "coverage": []}
        second = {"project_id": "../../project/alpha", "bundle_id": "run-two", "evidence": [], "coverage": []}
        with tempfile.TemporaryDirectory() as directory:
            paths = write_bundles([first, second], Path(directory))
            self.assertEqual(len(paths), 2)
            loaded = [json.loads(path.read_text(encoding="utf-8")) for path in paths]
            self.assertEqual({item["bundle_id"] for item in loaded}, {"run-one", "run-two"})


if __name__ == "__main__":
    unittest.main()
