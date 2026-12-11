from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from scripts.evidence_ledger import build_ledger
from scripts.pra import run_pra
from scripts.sbd import SBD_SCHEMA, run_sbd

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = json.loads((ROOT / "data/projects/registry.json").read_text(encoding="utf-8"))
PORTFOLIO = json.loads((ROOT / "data/portfolio/manifest.json").read_text(encoding="utf-8"))
EXAMPLE = json.loads((ROOT / "examples/evidence-bundles/github-pull-request.json").read_text(encoding="utf-8"))
PROJECT_ID = "project-openstrategist-demo"
AS_OF = "2026-12-11T15:00:00Z"
WINDOW = {"start": "2026-12-11T00:00:00Z", "end": "2026-12-18T00:00:00Z"}


def registry_with_objective(*, scope="project_specific", include_objective=True):
    value = copy.deepcopy(REGISTRY)
    project = value["projects"][0]
    project["objectives"] = [{
        "objective_id": "objective-adoption",
        "statement": "Improve successful completion of the declared pilot workflow.",
        "target": "Target to be declared by the accountable owner.",
        "measurement_method": "Cohort-based task completion observation.",
        "status": "active",
    }] if include_objective else []
    value["associations"][0]["attribution_scope"] = scope
    return value


def signal_payload(**overrides):
    payload = {
        "author": "project-owner",
        "capture_method": "human_input",
        "objective_id": "objective-adoption",
        "dimension": "product",
        "symptom": "Pilot users report that the setup workflow cannot be completed without undocumented steps.",
        "proposed_constraint": "The setup workflow depends on undocumented prerequisites.",
        "causal_mechanism": "Undocumented prerequisites prevent users from reaching the core workflow, reducing successful task completion.",
        "alternative_explanations": [
            {"explanation": "The target segment does not need the workflow.", "distinguishing_evidence": "Interview target users independently of the current setup process."}
        ],
        "predicted_implication": "A documented guided setup path should improve setup completion if this mechanism is material.",
        "falsification_test": {
            "measure": "Successful setup completion rate",
            "cohort": "Pilot users attempting the declared workflow",
            "baseline": "Baseline not yet measured; establish before test.",
            "evaluation_horizon": "One predeclared pilot cohort",
            "weakens_if": "Setup completion does not improve after prerequisites are documented.",
            "strengthens_if": "Setup completion improves while the target cohort and task remain stable.",
            "owner": None,
        },
        "severity": {"level": "moderate", "rationale": "The symptom blocks the declared pilot workflow for the observed cohort."},
        "leverage": {"level": "moderate", "rationale": "A documented prerequisite path may remove the observed setup friction."},
        "reversibility": {"level": "easy_to_reverse", "rationale": "A limited documentation or guided-setup experiment can be rolled back."},
        "uncertainty": {"level": "moderate", "rationale": "The symptom is reported, but competing explanations remain."},
        "decision_implication": "Run a small falsification test before committing to a broad onboarding redesign.",
        "target_window": WINDOW,
        "assumptions_unknowns": ["The observed users represent the declared pilot cohort."],
    }
    payload.update(overrides)
    return payload


def make_bundle(registry, signals, *, evidence_class="human_reported"):
    bundle = copy.deepcopy(EXAMPLE)
    bundle["bundle_id"] = "github-bundle:sbd-test"
    bundle["project_id"] = PROJECT_ID
    resource = next(item for item in registry["source_resources"] if item["source_resource_id"] == registry["associations"][0]["source_resource_id"])
    evidence = []
    for index, signal in enumerate(signals, start=1):
        record = copy.deepcopy(EXAMPLE["evidence"][0])
        record["evidence_id"] = f"evidence-signal-{index}"
        record["source"]["resource_id"] = resource["immutable_id"]
        record["evidence_class"] = evidence_class
        record["observation_type"] = "bottleneck.signal"
        record["provenance"]["capture_method"] = "human_input" if evidence_class == "human_reported" else "model_generation"
        record["payload"] = signal
        evidence.append(record)
    bundle["evidence"] = evidence
    return bundle


def run_with_bundle(registry, bundle):
    with tempfile.TemporaryDirectory() as temporary:
        path = Path(temporary) / "bundle.json"
        path.write_text(json.dumps(bundle), encoding="utf-8")
        ledger = build_ledger([path], project_registry=registry)
    pra = run_pra(registry, ledger, PORTFOLIO, generated_at=AS_OF)
    return ledger, pra, run_sbd(registry, ledger, pra, PROJECT_ID)


class SBDTests(unittest.TestCase):
    def test_empty_ledger_and_missing_objective_produce_no_bottleneck(self):
        registry = registry_with_objective(include_objective=False)
        ledger = json.loads((ROOT / "data/evidence-ledger/ledger.json").read_text(encoding="utf-8"))
        pra = run_pra(registry, ledger, PORTFOLIO, generated_at=AS_OF)
        report = run_sbd(registry, ledger, pra, PROJECT_ID)
        Draft202012Validator(json.loads(SBD_SCHEMA.read_text(encoding="utf-8")), format_checker=FormatChecker()).validate(report)
        self.assertEqual(report["candidates"], [])
        self.assertEqual(report["comparison"]["result"], "no_defensible_hypothesis")
        self.assertTrue(any(item["request_id"] == "declare-project-objective" for item in report["next_evidence_requests"]))

    def test_human_reported_project_specific_signal_creates_falsifiable_hypothesis(self):
        registry = registry_with_objective()
        ledger, pra, report = run_with_bundle(registry, make_bundle(registry, [signal_payload()]))
        self.assertEqual(len(report["candidates"]), 1)
        candidate = report["candidates"][0]
        self.assertEqual(candidate["status"], "proposed")
        self.assertEqual(candidate["supporting_evidence"][0]["evidence_id"], "evidence-signal-1")
        self.assertEqual(candidate["comparison"]["result"] if "comparison" in candidate else report["comparison"]["result"], "single_candidate_not_ranked")
        self.assertEqual(candidate["falsification_test"]["authorization_required"], True)
        self.assertEqual(candidate["causal_map"][1]["edge_type"], "hypothesized")
        self.assertNotIn("score", candidate)

    def test_model_inferred_signal_is_only_a_hint_not_supporting_evidence(self):
        registry = registry_with_objective()
        model_payload = {
            "model_provider": "fixture", "model_name": "fixture-model", "model_version": "1",
            "prompt_version": "1", "input_evidence_ids": [], "uncertainty": "high",
            "falsification_test": "require independent source observation",
        }
        _, _, report = run_with_bundle(registry, make_bundle(registry, [model_payload], evidence_class="model_inferred"))
        self.assertEqual(report["candidates"], [])
        self.assertEqual(report["model_inference_hints"][0]["evidence_id"], "evidence-signal-1")

    def test_shared_source_signal_is_rejected_for_project_specific_hypothesis(self):
        registry = registry_with_objective(scope="shared")
        _, _, report = run_with_bundle(registry, make_bundle(registry, [signal_payload()]))
        self.assertEqual(report["candidates"], [])
        self.assertIn("not explicitly attributed", report["rejected_signals"][0]["reason"])

    def test_two_comparable_candidates_use_partial_order_without_aggregate_score(self):
        registry = registry_with_objective()
        first = signal_payload()
        second = signal_payload(
            symptom="A second cohort cannot complete setup.",
            proposed_constraint="A second prerequisite is not documented.",
            severity={"level": "low", "rationale": "The symptom affects a smaller declared cohort."},
            leverage={"level": "low", "rationale": "The proposed change has limited scope."},
            reversibility={"level": "costly_to_reverse", "rationale": "The change requires a coordinated rollout."},
            uncertainty={"level": "high", "rationale": "The second cohort is poorly observed."},
        )
        _, _, report = run_with_bundle(registry, make_bundle(registry, [first, second]))
        self.assertEqual(len(report["candidates"]), 2)
        self.assertEqual(report["comparison"]["result"], "partial_order")
        self.assertEqual(len(report["comparison"]["dominance_edges"]), 1)
        self.assertTrue(all("score" not in candidate for candidate in report["candidates"]))

    def test_incomplete_signal_is_rejected_and_does_not_become_a_candidate(self):
        registry = registry_with_objective()
        payload = signal_payload()
        del payload["falsification_test"]
        _, _, report = run_with_bundle(registry, make_bundle(registry, [payload]))
        self.assertEqual(report["candidates"], [])
        self.assertIn("missing required signal fields", report["rejected_signals"][0]["reason"])

    def test_activity_without_explicit_bottleneck_signal_never_generates_candidate(self):
        registry = registry_with_objective()
        bundle = copy.deepcopy(EXAMPLE)
        bundle["project_id"] = PROJECT_ID
        resource = next(item for item in registry["source_resources"] if item["source_resource_id"] == registry["associations"][0]["source_resource_id"])
        bundle["evidence"][0]["source"]["resource_id"] = resource["immutable_id"]
        ledger, pra, report = run_with_bundle(registry, bundle)
        self.assertEqual(report["candidates"], [])
        self.assertEqual(report["comparison"]["result"], "no_defensible_hypothesis")


if __name__ == "__main__":
    unittest.main()
