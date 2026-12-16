"""Tests for the supported local-first command workflow."""
from __future__ import annotations

import io
import json
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from scripts.cli import initialize_project, read_json, run_local, validate_local
from scripts.github_collector import validate_mapping

ROOT = Path(__file__).resolve().parents[1]


class FakeGitHubClient:
    def __init__(self, *, repository_owner_id: int = 6056661):
        self.repository_owner_id = repository_owner_id

    def get_json(self, url: str):
        if url.endswith("/user"):
            raise AssertionError("local-first initialization must not require user-profile scope")
        return {
            "id": 99887766,
            "full_name": "mojtaba-arvin/example-service",
            "owner": {"id": self.repository_owner_id, "login": "mojtaba-arvin"},
            "visibility": "private",
            "private": True,
            "default_branch": "main",
            "archived": False,
            "disabled": False,
        }, {}


class LocalFirstCliTests(unittest.TestCase):
    def make_root(self, directory: str) -> Path:
        root = Path(directory)
        registry_dir = root / "data" / "projects"
        registry_dir.mkdir(parents=True)
        shutil.copyfile(ROOT / "data" / "projects" / "registry.json", registry_dir / "registry.json")
        return root

    def test_init_creates_project_registry_and_validated_mapping(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self.make_root(directory)
            config, mapping_path = initialize_project(
                root=root,
                project_id="project-example-service",
                name="Example Service",
                objective="Reduce verified deployment failures.",
                repositories=["mojtaba-arvin/example-service"],
                client=FakeGitHubClient(),
            )
            registry = read_json(root / "data" / "projects" / "registry.json")
            mapping = read_json(mapping_path)
            self.assertTrue(config.is_file())
            self.assertEqual(mapping["owner"]["github_user_id"], 6056661)
            self.assertEqual(mapping["projects"][0]["repositories"], ["mojtaba-arvin/example-service"])
            self.assertEqual(validate_mapping(mapping)[0]["project_id"], "project-example-service")
            project = next(item for item in registry["projects"] if item["project_id"] == "project-example-service")
            self.assertEqual(project["objectives"][0]["statement"], "Reduce verified deployment failures.")
            self.assertEqual(project["context_snapshots"], [])
            self.assertIn("github:repository:99887766", {item["source_resource_id"] for item in registry["source_resources"]})
            self.assertTrue(any(item["project_id"] == "project-example-service" for item in registry["associations"]))

    def test_init_rejects_cross_owner_source_without_mutating_registry(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self.make_root(directory)
            registry_path = root / "data" / "projects" / "registry.json"
            before = registry_path.read_bytes()
            with self.assertRaisesRegex(ValueError, "source owner ID differs"):
                initialize_project(
                    root=root,
                    project_id="project-example-service",
                    name="Example Service",
                    objective="Reduce verified deployment failures.",
                    repositories=["someone-else/example-service"],
                    client=FakeGitHubClient(repository_owner_id=1234),
                )
            self.assertEqual(registry_path.read_bytes(), before)

    def test_init_rejects_duplicate_project_id(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self.make_root(directory)
            with self.assertRaisesRegex(ValueError, "already exists"):
                initialize_project(
                    root=root,
                    project_id="project-openstrategist-demo",
                    name="Duplicate",
                    objective="Do not overwrite existing project.",
                    repositories=["mojtaba-arvin/example-service"],
                    client=FakeGitHubClient(),
                )

    def test_validate_reports_missing_local_bundles_actionably(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, "run 'openstrategist collect' first"):
                validate_local(Path(directory), [])

    def test_validate_accepts_canonical_example_bundles(self):
        examples = sorted((ROOT / "examples" / "evidence-bundles").glob("*.json"))
        self.assertTrue(examples)
        self.assertEqual(validate_local(ROOT, examples), 0)

    def test_run_writes_projection_and_emits_decision_summary(self):
        projection = {
            "summary": {"bundle_count": 1, "evidence_count": 3},
            "pra_run": {
                "assessments": [{
                    "subject": {"project_id": "project-x"},
                    "dimensions": [{
                        "dimension": "delivery",
                        "support_label": "partially_evidenced",
                        "evidence_ids": ["evidence-1"],
                        "coverage_states": ["complete_for_declared_scope"],
                        "freshness_state": "fresh",
                        "confidence_rationale": "One bounded source observation.",
                    }],
                }]
            },
            "sbd_runs": [{
                "inputs": {"project_id": "project-x"},
                "candidates": [],
                "next_evidence_requests": [{}],
            }],
            "nba_proposals": [{
                "project_id": "project-x",
                "proposal_id": "proposal-1",
                "recommended_option_id": "no-action",
                "evidence_requests": [{}],
            }],
            "semantic_context": {
                "snapshots": [{
                    "snapshot_id": "semantic-context:sha256:" + "a" * 64,
                    "project_id": "project-x",
                    "objective_id": "objective-x",
                    "status": "partial",
                    "evidence": {
                        "completeness_state": "partial",
                        "freshness_state": "not_assessed",
                        "attribution_state": "project_specific",
                    },
                }],
                "evidence_requests": [{
                    "request_id": "semantic-context-evidence-request:sha256:" + "b" * 64,
                    "objective_id": "objective-x",
                    "question": "Confirm the objective-linked evidence freshness.",
                    "source_requirements": [{}, {}],
                }],
            },
        }
        with tempfile.TemporaryDirectory() as directory:
            output_stream = io.StringIO()
            with patch("scripts.cli.build_projection", return_value=projection), redirect_stdout(output_stream):
                output = run_local(Path(directory), "2026-12-16T00:00:00Z")
            self.assertTrue(output.is_file())
            saved = json.loads(output.read_text(encoding="utf-8"))
            printed = json.loads(output_stream.getvalue())
            self.assertEqual(saved["summary"]["bundle_count"], 1)
            self.assertEqual(printed["pra"][0]["project_id"], "project-x")
            self.assertEqual(printed["pra"][0]["dimensions"][0]["freshness_state"], "fresh")
            self.assertEqual(printed["sbd"][0]["candidate_count"], 0)
            self.assertEqual(printed["nba"][0]["recommended_option_id"], "no-action")
            self.assertEqual(printed["semantic_context"][0]["freshness_state"], "not_assessed")
            self.assertEqual(printed["semantic_context_evidence_requests"][0]["source_requirement_count"], 2)


if __name__ == "__main__":
    unittest.main()
