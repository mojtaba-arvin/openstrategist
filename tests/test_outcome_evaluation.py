from __future__ import annotations

import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.evidence_ledger import build_ledger
from scripts.outcome_evaluation import run_outcome_evaluation

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_BASE = json.loads((ROOT / "data/projects/registry.json").read_text(encoding="utf-8"))
EXAMPLE = json.loads((ROOT / "examples/evidence-bundles/github-pull-request.json").read_text(encoding="utf-8"))
PROJECT_ID = "project-openstrategist-demo"
EXECUTED_AT = "2026-12-11T00:00:00Z"
GENERATED_AT = "2026-12-13T12:00:00Z"
SOURCE_ID = "github:repository:1484734686"


def contract():
    return {
        "indicator_id": "setup-completion", "indicator_type": "leading",
        "metric": "successful setup completion rate", "unit": "percent",
        "source_resource_id": SOURCE_ID, "cohort": "pilot cohort",
        "decision_owner": "mojtaba-arvin", "evidence_owner": "mojtaba-arvin",
        "baseline": {"value": 20.0, "window": "2026-12-01/2026-12-07", "evidence_ids": ["baseline-1"], "sample_size": 10},
        "target": {"operator": "gte", "value": 40.0, "threshold_source": "human-declared target", "evidence_ids": []},
        "evaluation_window": {"start": "2026-12-12T00:00:00Z", "end": "2026-12-15T00:00:00Z"},
        "minimum_sample_size": 10, "expected_direction": "increase",
        "confounders_to_track": ["cohort changes"],
        "stop_conditions": ["Stop if cohort definition changes."],
    }


def registry_with_contract():
    registry = copy.deepcopy(REGISTRY_BASE)
    next(item for item in registry["projects"] if item["project_id"] == "project-openstrategist-demo")["objectives"] = [{
        "objective_id": "objective-adoption", "statement": "Improve successful setup completion.",
        "target": "At least 40 percent.", "measurement_method": "Cohort-based task completion.",
        "status": "active", "measurement_contracts": [contract()],
    }]
    return registry


def measurement_record(evidence_id, phase, value, *, recorded_at, sample_size, confounders=None, execution_id=None, window=None):
    record = copy.deepcopy(EXAMPLE["evidence"][0])
    record.update({
        "evidence_id": evidence_id, "evidence_class": "human_reported",
        "observation_type": "outcome.measurement", "recorded_at": recorded_at,
        "observed_at": recorded_at,
    })
    record["source"]["resource_id"] = "1484734686"
    record["provenance"]["capture_method"] = "human_input"
    window = window or (
        {"start": "2026-12-01T00:00:00Z", "end": "2026-12-07T23:59:59Z"}
        if phase == "baseline"
        else {"start": "2026-12-12T00:00:00Z", "end": "2026-12-14T23:59:59Z"}
    )
    record["payload"] = {
        "author": "project-owner", "capture_method": "human_input",
        "indicator_id": "setup-completion", "measurement_phase": phase,
        "value": value, "unit": "percent", "cohort": "pilot cohort",
        "sample_size": sample_size, "window": window,
        "confounders": confounders or [],
        **({"execution_id": execution_id} if execution_id is not None else {}),
    }
    return record


def build_inputs(*, post_value=50.0, post_sample=15, confounders=None, include_baseline=True, disposition="executed", include_contract=True, concurrent=False, scope="project_specific"):
    registry = registry_with_contract()
    next(item for item in registry["associations"] if item["source_resource_id"] == "github:repository:1484734686")["attribution_scope"] = scope
    if scope == "shared":
        # A shared source cannot be declared as an objective measurement contract.
        # Keep the execution snapshot's historical contract to prove the evaluator
        # refuses to attribute later observations from a now-shared source.
        next(item for item in registry["projects"] if item["project_id"] == "project-openstrategist-demo")["objectives"][0]["measurement_contracts"] = []
    bundle = copy.deepcopy(EXAMPLE)
    bundle["bundle_id"] = "github-bundle:outcome-fixture"
    bundle["project_id"] = PROJECT_ID
    bundle["created_at"] = GENERATED_AT
    bundle["evidence"] = []
    if include_baseline:
        bundle["evidence"].append(measurement_record("baseline-1", "baseline", 20.0, recorded_at="2026-12-10T00:00:00Z", sample_size=10))
    bundle["evidence"].append(measurement_record(
        "post-1", "post", post_value, recorded_at="2026-12-13T00:00:00Z",
        sample_size=post_sample, confounders=confounders,
        execution_id="execution:sha256:" + "1" * 64,
    ))
    with tempfile.TemporaryDirectory() as temporary:
        path = Path(temporary) / "bundle.json"
        path.write_text(json.dumps(bundle), encoding="utf-8")
        evidence_ledger = build_ledger([path], project_registry=registry)
    execution = {
        "schema_version": "1.1", "execution_id": "execution:sha256:" + "1" * 64,
        "proposal_id": "decision-proposal:sha256:" + "2" * 64, "decision_id": None, "project_id": PROJECT_ID,
        "policy_id": "openstrategist-self-owned-public-pilot", "policy_version": "1.2",
        "actor": {"id": 6056661, "login": "mojtaba-arvin"}, "repository_id": 1484734686,
        "action": "pull_request.merge", "request_id": None, "gateway_request_id": None,
        "idempotency_key": "outcome-execution-001", "input_evidence_ids": ["baseline-1"] if include_baseline else [],
        "source_sha": "a" * 40, "base_sha": "b" * 40, "head_sha": "c" * 40, "merge_sha": "d" * 40,
        "changed_paths": ["scripts/example.py"], "checks": [{"name": "tests", "conclusion": "success"}],
        "timestamp": EXECUTED_AT, "result": {"status": "success"}, "disposition": disposition,
        "stop_or_rollback_status": "none",
        "measurement_contracts": [contract()] if include_contract else [],
        "hypothesis_ids": ["sbd-hypothesis:sha256:" + "3" * 64],
    }
    records = [execution]
    if concurrent:
        records.append({
            **execution, "execution_id": "execution:sha256:" + "4" * 64,
            "proposal_id": "decision-proposal:sha256:" + "5" * 64,
            "idempotency_key": "outcome-execution-002", "timestamp": "2026-12-12T00:00:00Z",
            "measurement_contracts": [], "hypothesis_ids": [],
        })
    body = {"schema_version": "1.0", "ledger_id": "openstrategist-execution-ledger", "records": records}
    body["ledger_digest"] = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    return registry, evidence_ledger, body


class OutcomeEvaluationTests(unittest.TestCase):
    def evaluate(self, **kwargs):
        registry, evidence, execution = build_inputs(**kwargs)
        return run_outcome_evaluation(registry, evidence, execution, PROJECT_ID, GENERATED_AT)

    def test_target_met_with_baseline_and_post_evidence_is_supported_contribution(self):
        report = self.evaluate()
        outcome = report["outcomes"][0]
        self.assertEqual(outcome["classification"], "supported_contribution")
        self.assertEqual(outcome["indicator_results"][0]["baseline_value"], 20.0)
        self.assertEqual(outcome["indicator_results"][0]["post_value"], 50.0)
        self.assertIn("post-1", outcome["supported_evidence_ids"])
        self.assertTrue(report["hypothesis_feedback"][0]["requires_human_review"])

    def test_post_measurements_are_scoped_to_the_exact_execution(self):
        registry = registry_with_contract()
        bundle = copy.deepcopy(EXAMPLE)
        bundle["bundle_id"] = "github-bundle:multi-execution-outcome-fixture"
        bundle["project_id"] = PROJECT_ID
        bundle["created_at"] = GENERATED_AT
        first_id = "execution:sha256:" + "1" * 64
        second_id = "execution:sha256:" + "4" * 64
        bundle["evidence"] = [
            measurement_record("baseline-1", "baseline", 20.0, recorded_at="2026-12-10T00:00:00Z", sample_size=10),
            measurement_record(
                "post-1", "post", 50.0, recorded_at="2026-12-12T00:00:00Z",
                sample_size=15, execution_id=first_id,
                window={"start": "2026-12-12T00:00:00Z", "end": "2026-12-12T23:59:59Z"},
            ),
            measurement_record(
                "post-2", "post", 60.0, recorded_at="2026-12-13T01:00:00Z",
                sample_size=15, execution_id=second_id,
                window={"start": "2026-12-13T00:30:00Z", "end": "2026-12-13T01:00:00Z"},
            ),
        ]
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "bundle.json"
            path.write_text(json.dumps(bundle), encoding="utf-8")
            evidence_ledger = build_ledger([path], project_registry=registry)
        registry, _, execution_ledger = build_inputs()
        first = execution_ledger["records"][0]
        first["execution_id"] = first_id
        second = copy.deepcopy(first)
        second["execution_id"] = second_id
        second["proposal_id"] = "decision-proposal:sha256:" + "5" * 64
        second["idempotency_key"] = "outcome-execution-002"
        second["timestamp"] = "2026-12-13T00:30:00Z"
        execution_ledger["records"] = [first, second]
        execution_ledger.pop("ledger_digest")
        execution_ledger["ledger_digest"] = hashlib.sha256(
            json.dumps(execution_ledger, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        ).hexdigest()
        report = run_outcome_evaluation(registry, evidence_ledger, execution_ledger, PROJECT_ID, GENERATED_AT)
        outcomes = {item["execution_id"]: item for item in report["outcomes"]}
        self.assertEqual(outcomes[first_id]["indicator_results"][0]["post_evidence_ids"], ["post-1"])
        self.assertEqual(outcomes[second_id]["indicator_results"][0]["post_evidence_ids"], ["post-2"])
        self.assertEqual(outcomes[first_id]["classification"], "supported_contribution")
        self.assertEqual(outcomes[second_id]["classification"], "supported_contribution")

    def test_green_ci_without_measurement_contract_is_inconclusive(self):
        report = self.evaluate(include_contract=False)
        self.assertEqual(report["outcomes"][0]["classification"], "inconclusive")
        self.assertEqual(report["outcomes"][0]["indicator_results"], [])

    def test_missing_baseline_is_not_attributable(self):
        report = self.evaluate(include_baseline=False)
        self.assertEqual(report["outcomes"][0]["classification"], "not_attributable")

    def test_underpowered_sample_is_inconclusive(self):
        report = self.evaluate(post_sample=3)
        self.assertEqual(report["outcomes"][0]["classification"], "inconclusive")

    def test_confounders_prevent_attribution(self):
        report = self.evaluate(confounders=["cohort definition changed"])
        self.assertEqual(report["outcomes"][0]["classification"], "not_attributable")

    def test_opposite_direction_is_contradicted(self):
        report = self.evaluate(post_value=10.0)
        outcome = report["outcomes"][0]
        self.assertEqual(outcome["classification"], "contradicted")
        self.assertIn("post-1", outcome["contradicting_evidence_ids"])
        self.assertEqual(report["hypothesis_feedback"], [{
            "hypothesis_id": "sbd-hypothesis:sha256:" + "3" * 64,
            "suggested_status": "weakened",
            "reason": "Outcome classification: contradicted. Historical hypothesis status is not rewritten.",
            "requires_human_review": True,
        }])

    def test_rolled_back_or_failed_execution_is_not_attributable(self):
        report = self.evaluate(disposition="rolled_back")
        self.assertEqual(report["outcomes"][0]["classification"], "not_attributable")

    def test_shared_source_measurements_are_not_attributable(self):
        report = self.evaluate(scope="shared")
        self.assertEqual(report["outcomes"][0]["classification"], "not_attributable")

    def test_concurrent_repository_execution_prevents_attribution(self):
        report = self.evaluate(concurrent=True)
        self.assertEqual(report["outcomes"][0]["classification"], "not_attributable")

    def test_no_execution_records_produce_no_outcome_claim(self):
        registry, evidence, execution = build_inputs()
        execution["records"] = []
        body = {key: value for key, value in execution.items() if key != "ledger_digest"}
        execution["ledger_digest"] = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
        report = run_outcome_evaluation(registry, evidence, execution, PROJECT_ID, GENERATED_AT)
        self.assertEqual(report["outcomes"], [])
        self.assertEqual(report["execution_records_evaluated"], 0)
        self.assertTrue(any("No execution records" in item for item in report["limitations"]))


if __name__ == "__main__":
    unittest.main()
