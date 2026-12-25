from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.execution_observer import main, observe_executions

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = json.loads((ROOT / "data/projects/registry.json").read_text(encoding="utf-8"))
PROJECT_ID = "project-openstrategist-demo"
REPOSITORY_ID = 1484734686
EXECUTION_ID = "execution:sha256:" + "1" * 64
PROPOSAL_ID = "decision-proposal:sha256:" + "2" * 64
EXECUTED_AT = "2026-12-12T00:00:00Z"
OBSERVED_AT = "2026-12-13T12:00:00Z"
HEAD_SHA = "b" * 40


def execution_record(*, repository_id=REPOSITORY_ID, disposition="executed", head_sha=HEAD_SHA):
    return {
        "execution_id": EXECUTION_ID,
        "proposal_id": PROPOSAL_ID,
        "decision_id": "decision-record:sha256:" + "3" * 64,
        "project_id": PROJECT_ID,
        "repository_id": repository_id,
        "timestamp": EXECUTED_AT,
        "source_sha": "a" * 40,
        "head_sha": head_sha,
        "merge_sha": "c" * 40,
        "result": {"status": "success", "pull_request_number": 7},
        "disposition": disposition,
        "measurement_contracts": [{
            "evaluation_window": {
                "start": "2026-12-12T00:00:00Z",
                "end": "2026-12-14T12:17:00Z",
            },
        }],
    }


class FakeGitHubClient:
    def __init__(self, *, partial_pulls=False, pull_head_sha=HEAD_SHA):
        self.partial_pulls = partial_pulls
        self.pull_head_sha = pull_head_sha
        self.calls = []

    def get_json(self, url):
        self.calls.append(url)
        if "/pulls/7" in url:
            return ({"number": 7, "head": {"sha": self.pull_head_sha}, "updated_at": OBSERVED_AT}, {})
        return ({
            "id": REPOSITORY_ID,
            "name": "openstrategist",
            "full_name": "mojtaba-arvin/openstrategist",
            "visibility": "public",
            "private": False,
            "default_branch": "main",
            "owner": {"id": 6056661, "login": "mojtaba-arvin"},
        }, {})

    def get_paginated(self, url, *, items_key=None, max_pages=10):
        self.calls.append(url)
        if "/pulls?" in url:
            items = [{
                "id": 71, "number": 7, "state": "closed", "draft": False,
                "merged_at": OBSERVED_AT, "created_at": "2026-12-11T00:00:00Z",
                "updated_at": OBSERVED_AT,
            }]
            if self.partial_pulls:
                return items, "partial", "fixture pagination truncation", "page=1"
            return items, "complete_for_declared_scope", None, "page=1"
        if "/commits?" in url:
            return ([{
                "sha": HEAD_SHA,
                "commit": {"author": {"date": OBSERVED_AT}},
            }], "complete_for_declared_scope", None, "page=1")
        if "/actions/runs?" in url:
            return ([{
                "id": 91, "name": "CI", "event": "pull_request",
                "status": "completed", "conclusion": "success",
                "created_at": OBSERVED_AT, "updated_at": OBSERVED_AT,
                "run_started_at": OBSERVED_AT, "head_sha": HEAD_SHA,
            }], "complete_for_declared_scope", None, "page=1")
        return [], "complete_for_declared_scope", None, "page=1"


class ExecutionObserverTests(unittest.TestCase):
    def observe(self, record, *, current_repository_id=REPOSITORY_ID, partial_pulls=False, pull_head_sha=HEAD_SHA):
        client = FakeGitHubClient(partial_pulls=partial_pulls, pull_head_sha=pull_head_sha)
        ledger = {"records": [record]}
        manifest, bundles = observe_executions(
            ledger, copy.deepcopy(REGISTRY),
            current_repository_id=current_repository_id,
            client=client, generated_at=OBSERVED_AT, max_pages=2,
        )
        return manifest, bundles, client

    def test_links_post_action_commit_pull_and_workflow_evidence_to_execution(self):
        manifest, bundles, client = self.observe(execution_record())
        observation = manifest["observations"][0]
        self.assertEqual(observation["status"], "observed")
        self.assertEqual(len(bundles), 1)
        self.assertEqual(observation["evidence_bundle_id"], bundles[0]["bundle_id"])
        self.assertEqual(len(observation["post_action_evidence_ids"]), 3)
        self.assertTrue(set(observation["post_action_evidence_ids"]).issubset(set(observation["evidence_ids"])))
        self.assertTrue(any("/actions/runs?" in url for url in client.calls))

    def test_cross_repository_observation_is_skipped_without_api_calls(self):
        manifest, bundles, client = self.observe(execution_record(), current_repository_id=999)
        observation = manifest["observations"][0]
        self.assertEqual(observation["status"], "unavailable")
        self.assertEqual(bundles, [])
        self.assertEqual(client.calls, [])
        self.assertIn("not attempted", observation["limitations"][0])

    def test_pull_request_evidence_requires_exact_recorded_head_sha(self):
        manifest, bundles, _ = self.observe(execution_record(), pull_head_sha="e" * 40)
        observation = manifest["observations"][0]
        self.assertEqual(observation["status"], "observed")
        self.assertEqual(len(observation["post_action_evidence_ids"]), 2)
        self.assertTrue(any("exact recorded head SHA" in item for item in observation["limitations"]))

    def test_incomplete_coverage_is_preserved_as_partial(self):
        manifest, bundles, _ = self.observe(execution_record(), partial_pulls=True)
        observation = manifest["observations"][0]
        self.assertEqual(observation["status"], "partial")
        self.assertTrue(observation["post_action_evidence_ids"])
        self.assertTrue(any("pull_requests" in item for item in observation["limitations"]))

    def test_no_matching_post_action_records_does_not_infer_zero_or_success(self):
        record = execution_record(head_sha="d" * 40)
        record["result"] = {"status": "success"}
        manifest, bundles, _ = self.observe(record)
        observation = manifest["observations"][0]
        self.assertEqual(observation["status"], "no_matching_post_action_evidence")
        self.assertEqual(observation["post_action_evidence_ids"], [])
        self.assertEqual(len(bundles), 1)
        self.assertEqual(observation["evidence_bundle_id"], bundles[0]["bundle_id"])

    def test_failed_or_rolled_back_executions_are_not_observed_as_success(self):
        manifest, bundles, client = self.observe(execution_record(disposition="rolled_back"))
        self.assertEqual(manifest["observations"], [])
        self.assertEqual(bundles, [])
        self.assertEqual(client.calls, [])

    def test_not_executed_records_do_not_trigger_api_calls_or_bundles(self):
        manifest, bundles, client = self.observe(execution_record(disposition="not_executed"))
        self.assertEqual(manifest["observations"], [])
        self.assertEqual(bundles, [])
        self.assertEqual(client.calls, [])

    def test_expired_measurement_contract_is_skipped_before_api_access(self):
        record = execution_record()
        record["measurement_contracts"][0]["evaluation_window"]["end"] = "2026-12-13T11:59:59Z"
        manifest, bundles, client = self.observe(record)
        self.assertEqual(manifest["observations"], [])
        self.assertEqual(bundles, [])
        self.assertEqual(client.calls, [])
        self.assertTrue(any("not active at observation time" in item for item in manifest["limitations"]))

    def test_missing_decision_or_measurement_contract_is_skipped_before_api_access(self):
        for mutation in ("decision", "contract"):
            record = execution_record()
            if mutation == "decision":
                record["decision_id"] = None
            else:
                record["measurement_contracts"] = []
            manifest, bundles, client = self.observe(record)
            self.assertEqual(manifest["observations"], [])
            self.assertEqual(bundles, [])
            self.assertEqual(client.calls, [])

    def test_cli_does_not_load_github_token_without_active_execution(self):
        with tempfile.TemporaryDirectory() as output_dir:
            argv = [
                "execution_observer.py",
                "--current-repository-id", str(REPOSITORY_ID),
                "--output-dir", output_dir,
                "--generated-at", OBSERVED_AT,
            ]
            with patch("sys.argv", argv), patch(
                "scripts.execution_observer.load_token",
                side_effect=AssertionError("token must not be loaded for an empty authorized cohort"),
            ):
                self.assertEqual(main(), 0)

    def test_observer_workflow_is_scheduled_and_read_only(self):
        workflow = (ROOT / ".github/workflows/execution-outcome-observation.yml").read_text(encoding="utf-8")
        self.assertIn("schedule:", workflow)
        self.assertIn("workflow_dispatch:", workflow)
        self.assertIn("inputs.gateway_request_id || github.run_id", workflow)
        self.assertIn("branches:", workflow)
        self.assertIn("- main", workflow)
        self.assertIn("data/executions/ledger.json", workflow)
        self.assertIn("contents: read", workflow)
        self.assertIn("pull-requests: read", workflow)
        self.assertIn("actions: read", workflow)
        self.assertNotIn("contents: write", workflow)
        self.assertIn('tee "$RUNNER_TEMP/observer-summary.json"', workflow)
        self.assertIn("jq -r '.observations // 0'", workflow)
        self.assertEqual(workflow.count("if: steps.observation.outputs.has_bundles == 'true'"), 2)
        self.assertEqual(workflow.count("if: steps.observation.outputs.has_observations == 'true'"), 1)
        self.assertIn("retention-days: 90", workflow)
        self.assertIn("steps.observation.outputs.has_observations == 'true' && steps.observation.outputs.has_bundles == 'true'", workflow)
        artifact_section = workflow.split("name: Publish immutable observation and outcome artifacts", 1)[1]
        artifact_path = artifact_section.split("if-no-files-found:", 1)[0]
        self.assertIn("execution-observation-manifest.json", artifact_path)
        self.assertIn("outcome-evaluation.json", artifact_path)
        self.assertIn("bundles/", artifact_path)
        self.assertNotIn("evidence-ledger.json", artifact_path)
        self.assertNotIn("path: ${{ runner.temp }}/execution-observations/", artifact_section)

    def test_observer_requires_project_specific_source_attribution(self):
        registry = copy.deepcopy(REGISTRY)
        next(item for item in registry["associations"] if item["source_resource_id"] == "github:repository:1484734686")["attribution_scope"] = "shared"
        next(item for item in registry["projects"] if item["project_id"] == "project-openstrategist-demo")["objectives"][0]["measurement_contracts"] = []
        manifest, bundles = observe_executions(
            {"records": [execution_record()]}, registry,
            current_repository_id=REPOSITORY_ID, client=FakeGitHubClient(),
            generated_at=OBSERVED_AT, max_pages=2,
        )
        self.assertEqual(manifest["observations"][0]["status"], "unavailable")
        self.assertEqual(bundles, [])


if __name__ == "__main__":
    unittest.main()
