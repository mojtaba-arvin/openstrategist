from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator

from scripts.project_registry import ProjectRegistryError, build_projection, resolve_source_attribution, validate_registry

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "schemas/project-registry-v1.schema.json").read_text(encoding="utf-8"))
REGISTRY = json.loads((ROOT / "data/projects/registry.json").read_text(encoding="utf-8"))


def fixture_registry():
    value = copy.deepcopy(REGISTRY)
    value["projects"] = [
        {"project_id": "project-alpha", "name": "Alpha", "status": "active", "objectives": [], "context_snapshots": []},
        {"project_id": "project-beta", "name": "Beta", "status": "provisional", "objectives": [], "context_snapshots": []},
        {"project_id": "project-empty", "name": "No sources yet", "status": "provisional", "objectives": [], "context_snapshots": []},
    ]
    value["associations"] = []
    value["source_resources"] = value["source_resources"][:3]
    for i, resource in enumerate(value["source_resources"]):
        resource["source_resource_id"] = f"github:repository:{100+i}"
        resource["immutable_id"] = str(100+i)
        resource["locator"] = f"mojtaba-arvin/repo-{i}"
    return value


def association(association_id, project_id, source_id, scope="project_specific", version=1, state="active"):
    return {
        "association_id": association_id, "version": version, "project_id": project_id,
        "source_resource_id": source_id, "attribution_scope": scope, "state": state,
        "effective_from": "2026-12-11T00:00:00Z", "effective_to": None,
        "rationale": "Explicitly declared mapping",
        "provenance": {"kind": "explicit_config", "reference": "tests/fixture", "recorded_at": "2026-12-11T00:00:00Z"},
    }


class ProjectRegistryTests(unittest.TestCase):

    def test_measurement_contract_requires_project_specific_source_and_baseline_evidence(self):
        registry = fixture_registry()
        source_id = registry["source_resources"][0]["source_resource_id"]
        registry["associations"] = [association("a1", "project-alpha", source_id)]
        registry["projects"][0]["objectives"] = [{
            "objective_id": "objective-alpha", "statement": "Improve setup completion.", "status": "active",
        }]
        registry["projects"][0]["objectives"][0]["measurement_contracts"] = [{
            "indicator_id": "setup-completion", "indicator_type": "leading",
            "metric": "successful setup completion rate", "unit": "percent",
            "source_resource_id": source_id, "cohort": "pilot cohort",
            "decision_owner": "owner-alpha", "evidence_owner": "owner-alpha",
            "baseline": {"value": 20.0, "window": "2026-12-01/2026-12-07", "evidence_ids": ["baseline-1"], "sample_size": 10},
            "target": {"operator": "gte", "value": 40.0, "threshold_source": "human-declared target", "evidence_ids": []},
            "evaluation_window": {"start": "2026-12-08T00:00:00Z", "end": "2026-12-15T00:00:00Z"},
            "minimum_sample_size": 10, "expected_direction": "increase",
            "confounders_to_track": ["cohort changes"],
            "stop_conditions": ["Stop if cohort definition changes."],
        }]
        validate_registry(registry)
        registry["associations"][0]["attribution_scope"] = "shared"
        with self.assertRaisesRegex(ProjectRegistryError, "not explicitly project-specific"):
            validate_registry(registry)

    def test_current_registry_uses_recorded_pilot_mapping_and_preserves_missing_objectives(self):
        Draft202012Validator.check_schema(SCHEMA)
        validate_registry(REGISTRY)
        self.assertEqual([item["project_id"] for item in REGISTRY["projects"]], ["project-openstrategist-demo"])
        self.assertEqual([item["objective_id"] for item in REGISTRY["projects"][0]["objectives"]], ["objective-evidence-grounded-decision-support-pilot"])
        self.assertEqual(len(REGISTRY["associations"]), 1)
        self.assertEqual(REGISTRY["associations"][0]["source_resource_id"], "github:repository:1484734686")
        projection = build_projection(REGISTRY)
        self.assertEqual(projection["summary"]["project_count"], 1)
        self.assertEqual(projection["summary"]["source_resource_count"], len(REGISTRY["source_resources"]))
        self.assertEqual(projection["summary"]["unattributed_source_count"], sum(1 for item in REGISTRY["source_resources"] if not any(link["source_resource_id"] == item["source_resource_id"] for link in REGISTRY["associations"])))

    def test_one_project_can_have_multiple_repositories(self):
        value = fixture_registry()
        value["associations"] = [
            association("a1", "project-alpha", "github:repository:100"),
            association("a2", "project-alpha", "github:repository:101"),
        ]
        result = build_projection(value)
        alpha = next(item for item in result["projects"] if item["project_id"] == "project-alpha")
        self.assertEqual(alpha["project_specific_sources"], ["github:repository:100", "github:repository:101"])

    def test_one_repository_can_be_shared_by_multiple_projects_without_project_specific_leakage(self):
        value = fixture_registry()
        value["associations"] = [
            association("a1", "project-alpha", "github:repository:100", "shared"),
            association("a2", "project-beta", "github:repository:100", "shared"),
        ]
        result = build_projection(value)
        attribution = next(item for item in result["source_attribution"] if item["source_resource_id"] == "github:repository:100")
        self.assertEqual(attribution["state"], "shared")
        self.assertEqual(attribution["project_ids"], ["project-alpha", "project-beta"])
        self.assertEqual(resolve_source_attribution(value, "github:repository:100")["state"], "shared")
        for project in result["projects"]:
            self.assertNotIn("github:repository:100", project["project_specific_sources"])

    def test_ambiguous_and_disputed_sources_are_not_assigned_as_project_specific(self):
        value = fixture_registry()
        value["associations"] = [association("a1", "project-alpha", "github:repository:100", "disputed")]
        result = build_projection(value)
        self.assertEqual(result["source_attribution"][0]["state"], "disputed")
        self.assertEqual(result["projects"][0]["disputed_sources"], ["github:repository:100"])

    def test_unassociated_source_remains_unattributed_and_project_without_source_is_preserved(self):
        value = fixture_registry()
        result = build_projection(value)
        self.assertEqual(result["summary"]["unattributed_source_count"], 3)
        empty = next(item for item in result["projects"] if item["project_id"] == "project-empty")
        self.assertEqual(empty["project_specific_sources"], [])

    def test_multiple_project_links_require_explicit_shared_scope(self):
        value = fixture_registry()
        value["associations"] = [
            association("a1", "project-alpha", "github:repository:100"),
            association("a2", "project-beta", "github:repository:100"),
        ]
        with self.assertRaisesRegex(ProjectRegistryError, "multiple project associations"):
            build_projection(value)

    def test_duplicate_provider_ids_and_unknown_references_fail_closed(self):
        value = fixture_registry()
        value["source_resources"][1]["immutable_id"] = value["source_resources"][0]["immutable_id"]
        with self.assertRaisesRegex(ProjectRegistryError, "duplicate provider immutable_id"):
            validate_registry(value)
        value = fixture_registry()
        value["associations"] = [association("a1", "project-alpha", "github:repository:999")]
        with self.assertRaisesRegex(ProjectRegistryError, "unknown source"):
            validate_registry(value)

    def test_association_history_is_versioned_and_active_version_is_unique(self):
        value = fixture_registry()
        value["associations"] = [
            association("a1", "project-alpha", "github:repository:100", version=1, state="superseded"),
            association("a1", "project-alpha", "github:repository:100", version=2, state="active"),
        ]
        self.assertEqual(build_projection(value)["summary"]["association_count"], 1)

    def test_repository_rename_preserves_immutable_source_and_project_identity(self):
        value = fixture_registry()
        value["associations"] = [association("a1", "project-alpha", "github:repository:100")]
        before = build_projection(value)
        value["source_resources"][0]["locator"] = "mojtaba-arvin/renamed-repo"
        after = build_projection(value)
        self.assertEqual(value["source_resources"][0]["source_resource_id"], "github:repository:100")
        self.assertEqual(value["source_resources"][0]["immutable_id"], "100")
        self.assertEqual(after, before)

    def test_transferred_source_is_preserved_but_removed_from_active_attribution(self):
        value = fixture_registry()
        source_id = "github:repository:100"
        value["source_resources"][0]["owner"] = {"provider_id": 999, "login": "new-owner"}
        value["source_resources"][0]["lifecycle_state"] = "transferred"
        historical = association("a1", "project-alpha", source_id, state="revoked")
        historical["effective_to"] = "2026-12-12T00:00:00Z"
        value["associations"] = [historical]
        result = build_projection(value)
        attribution = next(item for item in result["source_attribution"] if item["source_resource_id"] == source_id)
        self.assertEqual(attribution["state"], "unattributed")
        alpha = next(item for item in result["projects"] if item["project_id"] == "project-alpha")
        self.assertNotIn(source_id, alpha["project_specific_sources"])

        active = copy.deepcopy(value)
        active["associations"][0]["state"] = "active"
        active["associations"][0]["effective_to"] = None
        with self.assertRaisesRegex(ProjectRegistryError, "transferred source cannot have an active project association"):
            build_projection(active)

    def test_projection_is_byte_stable_for_identical_input(self):
        value = fixture_registry()
        value["associations"] = [association("a1", "project-alpha", "github:repository:100")]
        self.assertEqual(build_projection(value), build_projection(copy.deepcopy(value)))


if __name__ == "__main__":
    unittest.main()
