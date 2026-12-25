from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from scripts.evidence_ledger import build_ledger
from scripts.evidence_ledger_storage import load_evidence_ledger
from scripts.pra import DIMENSIONS, PRA_SCHEMA, run_pra

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = json.loads((ROOT / "data/projects/registry.json").read_text(encoding="utf-8"))
LEDGER = load_evidence_ledger(ROOT / "data/evidence-ledger/ledger.json")
PORTFOLIO = json.loads((ROOT / "data/portfolio/manifest.json").read_text(encoding="utf-8"))
EXAMPLE = json.loads((ROOT / "examples/evidence-bundles/github-pull-request.json").read_text(encoding="utf-8"))
AS_OF = "2026-12-11T15:00:00Z"


def project(project_id):
    return {"project_id": project_id, "name": project_id, "status": "active", "objectives": [], "context_snapshots": []}


def association(project_id, source_id, scope="project_specific", suffix="a"):
    return {
        "association_id": f"association-{project_id}-{suffix}", "version": 1,
        "project_id": project_id, "source_resource_id": source_id,
        "attribution_scope": scope, "state": "active",
        "effective_from": "2026-12-11T00:00:00Z", "effective_to": None,
        "rationale": "Explicit test mapping",
        "provenance": {"kind": "explicit_config", "reference": "tests/test_pra.py", "recorded_at": "2026-12-11T00:00:00Z"},
    }


def with_project(registry, project_ids, links):
    value = copy.deepcopy(registry)
    value["projects"] = [project(item) for item in project_ids]
    value["associations"] = links
    return value


class PRATests(unittest.TestCase):
    def test_empty_ledger_assesses_all_unassigned_sources_without_inventing_projects(self):
        registry_without_objective = copy.deepcopy(REGISTRY)
        registry_without_objective["projects"][0]["objectives"] = []
        empty_ledger = build_ledger([], project_registry=registry_without_objective)
        report = run_pra(registry_without_objective, empty_ledger, PORTFOLIO, generated_at=AS_OF)
        Draft202012Validator(json.loads(PRA_SCHEMA.read_text(encoding="utf-8")), format_checker=FormatChecker()).validate(report)
        project_assessments = [item for item in report["assessments"] if item["subject"]["type"] == "strategic_project"]
        candidate_assessments = [item for item in report["assessments"] if item["subject"]["type"] == "source_candidate"]
        expected_unassigned = len(registry_without_objective["source_resources"]) - len(registry_without_objective["associations"])
        self.assertEqual(len(project_assessments), len(registry_without_objective["projects"]))
        self.assertEqual(len(candidate_assessments), expected_unassigned)
        self.assertEqual(len(report["assessments"]), len(project_assessments) + expected_unassigned)
        for assessment in report["assessments"]:
            self.assertEqual(len(assessment["dimensions"]), 5)
            self.assertEqual({item["support_label"] for item in assessment["dimensions"]}, {"unknown"})
            self.assertTrue(all(item["evidence_ids"] == [] for item in assessment["dimensions"]))
        objective_gap = next(item for item in project_assessments if item["subject"]["project_id"] == registry_without_objective["projects"][0]["project_id"])
        self.assertTrue(objective_gap["context"]["objective_gap"])
        self.assertFalse(any("health_score" in item for item in report["assessments"]))

    def test_declared_project_uses_only_project_specific_evidence_and_keeps_objective_gap(self):
        source = REGISTRY["source_resources"][0]
        registry = with_project(REGISTRY, ["project-alpha"], [
            association("project-alpha", source["source_resource_id"])
        ])
        bundle = copy.deepcopy(EXAMPLE)
        bundle["project_id"] = "project-alpha"
        bundle["evidence"][0]["source"]["resource_id"] = source["immutable_id"]
        bundle["evidence"][0]["observation_type"] = "github.pull_request.snapshot"
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "bundle.json"
            path.write_text(json.dumps(bundle), encoding="utf-8")
            ledger = build_ledger([path], project_registry=registry)
        report = run_pra(registry, ledger, PORTFOLIO, generated_at=AS_OF)
        assessment = next(item for item in report["assessments"] if item["subject"]["type"] == "strategic_project")
        self.assertTrue(assessment["context"]["objective_gap"])
        self.assertEqual(assessment["context"]["objectives"], [])
        dimensions = {item["dimension"]: item for item in assessment["dimensions"]}
        self.assertEqual(dimensions["value"]["support_label"], "unknown")
        self.assertEqual(dimensions["engineering"]["support_label"], "partially_evidenced")
        self.assertEqual(dimensions["engineering"]["evidence_ids"], ["evidence-example-001"])

    def test_shared_source_evidence_is_not_leaked_into_either_project_assessment(self):
        source = REGISTRY["source_resources"][0]
        registry = with_project(REGISTRY, ["project-alpha", "project-beta"], [
            association("project-alpha", source["source_resource_id"], "shared", "alpha"),
            association("project-beta", source["source_resource_id"], "shared", "beta"),
        ])
        bundle = copy.deepcopy(EXAMPLE)
        bundle["project_id"] = "project-alpha"
        bundle["evidence"][0]["source"]["resource_id"] = source["immutable_id"]
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "bundle.json"
            path.write_text(json.dumps(bundle), encoding="utf-8")
            ledger = build_ledger([path], project_registry=registry)
        report = run_pra(registry, ledger, PORTFOLIO, generated_at=AS_OF)
        projects = [item for item in report["assessments"] if item["subject"]["type"] == "strategic_project"]
        self.assertEqual(len(projects), 2)
        for assessment in projects:
            product = next(item for item in assessment["dimensions"] if item["dimension"] == "product")
            self.assertEqual(product["evidence_ids"], [])
        source_assessment = next(item for item in report["assessments"] if item["subject"]["type"] == "source_candidate" and item["subject"]["source_resource_id"] == source["source_resource_id"])
        self.assertEqual(source_assessment["source_scope"]["shared_source_ids"], [source["source_resource_id"]])


    def test_model_inference_is_separate_and_contradictions_are_retained(self):
        source = REGISTRY["source_resources"][0]
        registry = with_project(REGISTRY, ["project-alpha"], [
            association("project-alpha", source["source_resource_id"])
        ])
        bundle = copy.deepcopy(EXAMPLE)
        bundle["project_id"] = "project-alpha"
        bundle["evidence"][0]["source"]["resource_id"] = source["immutable_id"]
        contradictory = copy.deepcopy(bundle["evidence"][0])
        contradictory["evidence_id"] = "evidence-example-002"
        contradictory["payload"] = {"state": "open", "contradicts_evidence_ids": ["evidence-example-001"]}
        inferred = copy.deepcopy(bundle["evidence"][0])
        inferred["evidence_id"] = "evidence-model-inferred-001"
        inferred["evidence_class"] = "model_inferred"
        inferred["provenance"]["capture_method"] = "model_generation"
        inferred["payload"] = {
            "model_provider": "fixture", "model_name": "fixture-model", "model_version": "1",
            "prompt_version": "1", "input_evidence_ids": ["evidence-example-001"],
            "uncertainty": "high", "falsification_test": "compare with source record",
        }
        bundle["evidence"].extend([contradictory, inferred])
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "bundle.json"
            path.write_text(json.dumps(bundle), encoding="utf-8")
            ledger = build_ledger([path], project_registry=registry)
        report = run_pra(registry, ledger, PORTFOLIO, generated_at=AS_OF)
        assessment = next(item for item in report["assessments"] if item["subject"]["type"] == "strategic_project")
        engineering = next(item for item in assessment["dimensions"] if item["dimension"] == "engineering")
        self.assertEqual(engineering["support_label"], "contradicted")
        self.assertEqual(engineering["contradicting_evidence_ids"], ["evidence-example-001"])
        self.assertEqual(engineering["model_inferred_evidence_ids"], ["evidence-model-inferred-001"])
        self.assertNotIn("evidence-model-inferred-001", engineering["evidence_ids"])


    def test_disputed_bundle_claim_remains_visible_without_project_evidence_leakage(self):
        registry = copy.deepcopy(REGISTRY)
        original_project_id = registry["projects"][0]["project_id"]
        other_project = copy.deepcopy(registry["projects"][0])
        other_project["project_id"] = "project-other"
        other_project["name"] = "Other project"
        registry["projects"].append(other_project)
        source_id = registry["associations"][0]["source_resource_id"]
        resource = next(item for item in registry["source_resources"] if item["source_resource_id"] == source_id)
        registry["associations"][0]["attribution_scope"] = "disputed"
        for project in registry["projects"]:
            for objective in project["objectives"]:
                objective["measurement_contracts"] = []

        bundle = copy.deepcopy(EXAMPLE)
        bundle["project_id"] = original_project_id
        bundle["evidence"][0]["source"]["resource_id"] = resource["immutable_id"]
        bundle["evidence"][0]["observation_type"] = "github.pull_request.snapshot"
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "misattributed.json"
            path.write_text(json.dumps(bundle), encoding="utf-8")
            ledger = build_ledger([path], project_registry=registry)

        self.assertEqual(ledger["records"][0]["attribution"]["state"], "disputed")
        report = run_pra(registry, ledger, PORTFOLIO, generated_at=AS_OF)
        project_assessment = next(
            item for item in report["assessments"]
            if item["subject"]["type"] == "strategic_project" and item["subject"]["project_id"] == "project-other"
        )
        self.assertTrue(all("evidence-example-001" not in dimension["evidence_ids"] for dimension in project_assessment["dimensions"]))

        source_assessment = next(
            item for item in report["assessments"]
            if item["subject"]["type"] == "source_candidate" and item["subject"]["source_resource_id"] == source_id
        )
        engineering = next(item for item in source_assessment["dimensions"] if item["dimension"] == "engineering")
        self.assertEqual(engineering["evidence_ids"], ["evidence-example-001"])
        self.assertEqual(engineering["attribution_state"], "disputed")

    def test_old_evidence_is_stale_in_pra_under_versioned_policy(self):
        source = REGISTRY["source_resources"][0]
        registry = with_project(REGISTRY, ["project-alpha"], [
            association("project-alpha", source["source_resource_id"])
        ])
        bundle = copy.deepcopy(EXAMPLE)
        bundle["project_id"] = "project-alpha"
        bundle["evidence"][0]["source"]["resource_id"] = source["immutable_id"]
        bundle["evidence"][0]["observation_type"] = "github.pull_request.snapshot"
        bundle["created_at"] = "2020-12-07T04:00:00Z"
        bundle["coverage"][0]["observed_from"] = "2020-12-01T00:00:00Z"
        bundle["coverage"][0]["observed_to"] = "2020-12-07T04:00:00Z"
        bundle["evidence"][0]["occurred_at"] = "2020-12-06T10:00:00Z"
        bundle["evidence"][0]["observed_at"] = "2020-12-07T03:59:00Z"
        bundle["evidence"][0]["recorded_at"] = "2020-12-07T03:59:01Z"
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "old.json"
            path.write_text(json.dumps(bundle), encoding="utf-8")
            ledger = build_ledger([path], project_registry=registry)

        report = run_pra(registry, ledger, PORTFOLIO, generated_at=AS_OF)
        assessment = next(item for item in report["assessments"] if item["subject"]["type"] == "strategic_project")
        engineering = next(item for item in assessment["dimensions"] if item["dimension"] == "engineering")
        self.assertEqual(engineering["evidence_ids"], ["evidence-example-001"])
        self.assertEqual(engineering["freshness_state"], "stale")
        self.assertEqual(report["inputs"]["assessment_at"], AS_OF)
        self.assertEqual(report["inputs"]["freshness_policy_version"], "2")



    def test_mixed_source_evidence_is_attributed_to_each_project_without_cross_leakage(self):
        resources = REGISTRY["source_resources"][:3]
        registry = with_project(REGISTRY, ["project-alpha", "project-beta"], [
            association("project-alpha", resources[0]["source_resource_id"], suffix="alpha-a"),
            association("project-alpha", resources[1]["source_resource_id"], suffix="alpha-b"),
            association("project-beta", resources[2]["source_resource_id"], suffix="beta-a"),
        ])

        def bundle_for(project_id, bundle_id, selected_resources, evidence_prefix):
            bundle = copy.deepcopy(EXAMPLE)
            bundle["bundle_id"] = bundle_id
            bundle["project_id"] = project_id
            records = []
            for index, resource in enumerate(selected_resources, start=1):
                record = copy.deepcopy(EXAMPLE["evidence"][0])
                record["evidence_id"] = f"{evidence_prefix}-{index}"
                record["source"]["resource_id"] = resource["immutable_id"]
                record["observation_type"] = "github.pull_request.snapshot"
                record["payload"]["number"] = 700 + index
                records.append(record)
            bundle["evidence"] = records
            return bundle

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            alpha_path = root / "alpha.json"
            beta_path = root / "beta.json"
            alpha_path.write_text(json.dumps(bundle_for(
                "project-alpha", "bundle-alpha", resources[:2], "evidence-alpha"
            )), encoding="utf-8")
            beta_path.write_text(json.dumps(bundle_for(
                "project-beta", "bundle-beta", resources[2:], "evidence-beta"
            )), encoding="utf-8")
            ledger = build_ledger([alpha_path, beta_path], project_registry=registry)

        report = run_pra(registry, ledger, PORTFOLIO, generated_at=AS_OF)
        alpha = next(item for item in report["assessments"] if item["subject"]["type"] == "strategic_project" and item["subject"]["project_id"] == "project-alpha")
        beta = next(item for item in report["assessments"] if item["subject"]["type"] == "strategic_project" and item["subject"]["project_id"] == "project-beta")
        alpha_engineering = next(item for item in alpha["dimensions"] if item["dimension"] == "engineering")
        beta_engineering = next(item for item in beta["dimensions"] if item["dimension"] == "engineering")

        self.assertEqual(alpha_engineering["evidence_ids"], ["evidence-alpha-1", "evidence-alpha-2"])
        self.assertEqual(beta_engineering["evidence_ids"], ["evidence-beta-1"])
        self.assertTrue(set(alpha_engineering["evidence_ids"]).isdisjoint(beta_engineering["evidence_ids"]))


    def test_identical_inputs_and_generated_time_produce_stable_run_id(self):
        first = run_pra(REGISTRY, LEDGER, PORTFOLIO, generated_at=AS_OF)
        second = run_pra(copy.deepcopy(REGISTRY), copy.deepcopy(LEDGER), copy.deepcopy(PORTFOLIO), generated_at=AS_OF)
        self.assertEqual(first["run_id"], second["run_id"])
        self.assertEqual(first["assessments"], second["assessments"])

    def test_every_dimension_is_independent_and_no_aggregate_score_exists(self):
        report = run_pra(REGISTRY, LEDGER, PORTFOLIO, generated_at=AS_OF)
        for assessment in report["assessments"]:
            self.assertEqual({item["dimension"] for item in assessment["dimensions"]}, set(DIMENSIONS))
            self.assertNotIn("score", assessment)
            self.assertNotIn("health", assessment)



    def test_partial_coverage_is_visible_without_claiming_completeness(self):
        source = REGISTRY["source_resources"][0]
        registry = with_project(REGISTRY, ["project-alpha"], [
            association("project-alpha", source["source_resource_id"])
        ])
        bundle = copy.deepcopy(EXAMPLE)
        bundle["project_id"] = "project-alpha"
        bundle["evidence"][0]["source"]["resource_id"] = source["immutable_id"]
        bundle["evidence"][0]["observation_type"] = "github.pull_request.snapshot"
        bundle["evidence"][0]["coverage"]["status"] = "partial"
        bundle["evidence"][0]["coverage"]["reason"] = "permissions_limited"
        bundle["coverage"][0]["status"] = "partial"
        bundle["coverage"][0]["reason"] = "permissions_limited"
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "bundle.json"
            path.write_text(json.dumps(bundle), encoding="utf-8")
            ledger = build_ledger([path], project_registry=registry)
        report = run_pra(registry, ledger, PORTFOLIO, generated_at=AS_OF)
        assessment = next(item for item in report["assessments"] if item["subject"]["type"] == "strategic_project")
        engineering = next(item for item in assessment["dimensions"] if item["dimension"] == "engineering")

        self.assertEqual(engineering["support_label"], "partially_evidenced")
        self.assertEqual(engineering["coverage_states"], ["partial"])
        self.assertIn("One or more evidence records have partial", " ".join(engineering["limitations"]))
        self.assertEqual(engineering["evidence_ids"], ["evidence-example-001"])

if __name__ == "__main__":
    unittest.main()
