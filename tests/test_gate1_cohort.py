from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = json.loads((ROOT / "data/projects/registry.json").read_text(encoding="utf-8"))
COHORT = json.loads((ROOT / "data/projects/gate1-cohort-v1.json").read_text(encoding="utf-8"))


class Gate1CohortTests(unittest.TestCase):
    def test_cohort_is_frozen_at_twelve_distinct_projects_four_per_stratum(self):
        self.assertEqual(COHORT["contract_version"], "1.2")
        self.assertEqual(COHORT["status"], "pre_registered")
        self.assertEqual(COHORT["sample_size"], 12)
        self.assertEqual(COHORT["per_stratum"], 4)
        self.assertEqual(COHORT["material_change_threshold_projects"], 3)
        projects = COHORT["projects"]
        project_ids = [item["project_id"] for item in projects]
        self.assertEqual(len(project_ids), 12)
        self.assertEqual(len(set(project_ids)), 12)
        self.assertEqual(len(COHORT["strata"]["Exploration / Validation"]), 4)
        self.assertEqual(len(COHORT["strata"]["Active Development / Growth"]), 4)
        self.assertEqual(len(COHORT["strata"]["Maintenance / Transition"]), 4)
        flattened = [
            project_id
            for values in COHORT["strata"].values()
            for project_id in values
        ]
        self.assertEqual(len(flattened), 12)
        self.assertEqual(set(flattened), set(project_ids))
        self.assertNotIn("project-openstrategist-demo", project_ids)
        self.assertIn("project-openstrategist-demo", COHORT["excluded_project_ids"])

    def test_every_cohort_project_has_owner_authored_source_context_and_active_mapping(self):
        registry_projects = {item["project_id"]: item for item in REGISTRY["projects"]}
        source_ids = {item["source_resource_id"] for item in REGISTRY["source_resources"]}
        associations = {
            (item["project_id"], item["source_resource_id"]): item
            for item in REGISTRY["associations"]
            if item.get("state") == "active"
        }
        for item in COHORT["projects"]:
            project_id = item["project_id"]
            source_id = item["source_resource_id"]
            self.assertIn(project_id, registry_projects)
            self.assertIn(source_id, source_ids)
            self.assertEqual(item["readme_author"], COHORT["owner"]["login"])
            self.assertIn(item["readme_commit_sha"], item["readme_url"])
            self.assertIn((project_id, source_id), associations)
            self.assertEqual(associations[(project_id, source_id)]["provenance"]["kind"], "human_declared")
            self.assertEqual(associations[(project_id, source_id)]["provenance"]["reference"], "owner-instruction:2026-12-25")
            project = registry_projects[project_id]
            self.assertTrue(project["objectives"])
            self.assertTrue(project["context_snapshots"])
            self.assertEqual(
                project["context_snapshots"][-1]["lifecycle_stage"],
                item["lifecycle_stage"],
            )
            self.assertEqual(
                project["context_snapshots"][-1]["provenance"]["kind"],
                "source_declared",
            )

    def test_delegation_requires_bound_decision_record_and_keeps_scope_bounded(self):
        delegation = COHORT["delegation"]
        self.assertEqual(delegation["contract_version"], "1.2")
        self.assertTrue(delegation["decision_record_required"])
        self.assertIn("proposal_id", delegation["decision_record_binding"])
        self.assertIn("measurement_contract", delegation["decision_record_binding"])
        self.assertFalse(delegation["per_action_human_review_claimed"])
        self.assertIn("security weakening", delegation["prohibited"])
        self.assertIn("policy bypass", delegation["prohibited"])


if __name__ == "__main__":
    unittest.main()
