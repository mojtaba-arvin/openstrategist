"""End-to-end decision-output traceability audit tests."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator
from scripts.decision_output_audit import audit_decision_outputs

ROOT = Path(__file__).resolve().parents[1]


def fixture():
    evidence = {
        "evidence_id": "evidence-1",
        "evidence_class": "source_observed",
        "attribution": {"state": "project_specific", "project_ids": ["project-a"]},
    }
    candidate = {
        "hypothesis_id": "hypothesis-1",
        "project_id": "project-a",
        "supporting_evidence": [{
            "evidence_id": "evidence-1",
            "evidence_class": "source_observed",
            "attribution_state": "project_specific",
        }],
        "contradicting_evidence": [],
        "causal_map": [
            {"edge_type": "observed", "from": "signal", "to": "symptom", "evidence_ids": ["evidence-1"]},
            {"edge_type": "hypothesized", "from": "constraint", "to": "symptom", "evidence_ids": []},
        ],
        "alternatives": [{
            "explanation": "A competing explanation.",
            "distinguishing_evidence": "Measure the alternate condition.",
        }],
        "falsification_test": {
            "measure": "deployment failure rate",
            "baseline": "prior 30-day rate",
            "cohort": "the same service and release class",
            "evaluation_horizon": "14 days",
            "owner": "project owner",
            "strengthens_if": "the predeclared rate falls below baseline",
            "weakens_if": "the rate remains unchanged",
            "authorization_required": True,
        },
        "uncertainty": {"level": "medium", "rationale": "One bounded source observation."},
    }
    option = {
        "option_id": "test-option",
        "option_type": "falsification_test",
        "target_hypothesis_ids": ["hypothesis-1"],
        "evidence_basis": ["evidence-1"],
        "rationale": "Test the proposed mechanism before an intervention.",
        "expected_mechanism": "Measure the proposed causal path.",
        "expected_outcome": "Strengthen, weaken, reject, or leave the hypothesis unresolved.",
        "risks": ["The result may be inconclusive."],
        "stop_change_conditions": ["Stop if the cohort or measure changes."],
    }
    no_action = {
        "option_id": "no-action",
        "option_type": "no_action",
        "target_hypothesis_ids": [],
        "evidence_basis": [],
        "rationale": "Preserve the status quo.",
        "expected_mechanism": "No intervention occurs.",
        "expected_outcome": "No change is attributed to the proposal.",
        "risks": ["The current uncertainty remains."],
        "stop_change_conditions": ["Reassess when new evidence arrives."],
    }
    return {
        "pra_run": {
            "assessments": [{
                "subject": {"project_id": "project-a"},
                "dimensions": [{
                    "dimension": "delivery",
                    "claim": "A source-observed delivery symptom exists.",
                    "support_label": "partially_evidenced",
                    "evidence_ids": ["evidence-1"],
                    "model_inferred_evidence_ids": [],
                }],
            }]
        },
        "sbd_runs": [{
            "inputs": {"project_id": "project-a"},
            "candidates": [candidate],
        }],
        "nba_proposals": [{
            "project_id": "project-a",
            "proposal_id": "proposal-1",
            "problem_statement": "Test the proposed delivery mechanism.",
            "upstream": {"evidence_ids": ["evidence-1"], "bottleneck_signal_evidence_ids": ["evidence-1"]},
            "options": [option, no_action],
            "recommended_option_id": "test-option",
            "human_boundary": "A recommendation is not execution authorization.",
            "execution_authorization": None,
        }],
        "evidence_ledger": {"records": [evidence]},
        "decision_claims": {
            "summary": {"traceability_ratio": 1.0, "blocked_claim_count": 0},
            "claims": [{
                "claim_id": "claim-1",
                "traceability_status": "reconstructed",
                "support_label": "partially_evidenced",
                "evidence_ids": ["evidence-1"],
            }],
        },
    }


class DecisionOutputAuditTests(unittest.TestCase):
    def audit(self, data):
        return audit_decision_outputs(
            data["pra_run"], data["sbd_runs"], data["nba_proposals"],
            data["evidence_ledger"], data["decision_claims"],
        )

    def test_complete_evidence_to_hypothesis_to_option_chain_passes(self):
        result = self.audit(fixture())
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["issues"], [])
        self.assertEqual(result["summary"]["sbd_candidate_count"], 1)
        self.assertGreater(result["summary"]["evidence_reference_count"], 0)

    def test_audit_output_matches_versioned_schema(self):
        result = self.audit(fixture())
        schema = json.loads((ROOT / "schemas" / "decision-output-audit-v1.schema.json").read_text(encoding="utf-8"))
        Draft202012Validator(schema).validate(result)

    def test_no_hypothesis_allows_evidence_gathering_but_requires_no_action(self):
        data = fixture()
        data["sbd_runs"][0]["candidates"] = []
        proposal = data["nba_proposals"][0]
        proposal["options"] = [
            {
                "option_id": "gather-evidence",
                "option_type": "gather_evidence",
                "target_hypothesis_ids": [],
                "evidence_basis": ["evidence-1"],
                "rationale": "Resolve the objective-linked evidence gap.",
                "expected_mechanism": "Collect a discriminating observation.",
                "expected_outcome": "Determine whether a hypothesis is supportable.",
                "risks": ["The evidence may remain inconclusive."],
                "stop_change_conditions": ["Stop if the source cannot be attributed."],
            },
            {
                "option_id": "defer",
                "option_type": "defer",
                "target_hypothesis_ids": [],
                "evidence_basis": [],
                "rationale": "Wait for valid evidence.",
                "expected_mechanism": "Avoid premature commitment.",
                "expected_outcome": "Reassess after new evidence.",
                "risks": ["The current uncertainty remains."],
                "stop_change_conditions": ["Reassess when new evidence arrives."],
            },
            {
                "option_id": "no-action",
                "option_type": "no_action",
                "target_hypothesis_ids": [],
                "evidence_basis": [],
                "rationale": "Preserve the status quo.",
                "expected_mechanism": "No intervention occurs.",
                "expected_outcome": "No change is attributed to the proposal.",
                "risks": ["The current uncertainty remains."],
                "stop_change_conditions": ["Reassess when new evidence arrives."],
            },
        ]
        proposal["recommended_option_id"] = "gather-evidence"
        result = self.audit(data)
        self.assertEqual(result["status"], "passed", result["issues"])

    def test_missing_pra_and_sbd_evidence_references_fail(self):
        data = fixture()
        data["pra_run"]["assessments"][0]["dimensions"][0]["evidence_ids"] = ["missing-evidence"]
        data["sbd_runs"][0]["candidates"][0]["supporting_evidence"][0]["evidence_id"] = "missing-evidence"
        result = self.audit(data)
        codes = {item["code"] for item in result["issues"]}
        self.assertEqual(result["status"], "failed")
        self.assertIn("unresolved_evidence_reference", codes)

    def test_unlabeled_claim_without_evidence_fails(self):
        data = fixture()
        dimension = data["pra_run"]["assessments"][0]["dimensions"][0]
        dimension["evidence_ids"] = []
        result = self.audit(data)
        self.assertIn(
            "pra_claim_without_evidence_or_explicit_label",
            {item["code"] for item in result["issues"]},
        )

    def test_observed_causal_edge_requires_resolved_evidence(self):
        data = fixture()
        data["sbd_runs"][0]["candidates"][0]["causal_map"][0]["evidence_ids"] = []
        result = self.audit(data)
        self.assertIn(
            "observed_causal_edge_without_evidence",
            {item["code"] for item in result["issues"]},
        )

    def test_option_hypothesis_and_recommendation_must_resolve(self):
        data = fixture()
        data["nba_proposals"][0]["options"][0]["target_hypothesis_ids"] = ["missing-hypothesis"]
        data["nba_proposals"][0]["recommended_option_id"] = "missing-option"
        result = self.audit(data)
        codes = {item["code"] for item in result["issues"]}
        self.assertIn("unresolved_option_hypothesis", codes)
        self.assertIn("unresolved_recommended_option", codes)

    def test_no_hypothesis_requires_no_action_and_forbids_action_options(self):
        data = fixture()
        data["sbd_runs"][0]["candidates"] = []
        data["nba_proposals"][0]["options"] = [{
            "option_id": "intervention",
            "option_type": "intervention",
            "target_hypothesis_ids": ["missing-hypothesis"],
            "evidence_basis": ["evidence-1"],
            "rationale": "Unsafe without a hypothesis.",
            "expected_mechanism": "Unknown.",
            "expected_outcome": "Unknown.",
            "risks": ["Unbounded risk."],
            "stop_change_conditions": ["Stop."],
        }]
        data["nba_proposals"][0]["recommended_option_id"] = "intervention"
        result = self.audit(data)
        codes = {item["code"] for item in result["issues"]}
        self.assertIn("no_action_option_missing_without_hypothesis", codes)
        self.assertIn("action_option_present_without_hypothesis", codes)

    def test_blocked_decision_claim_is_not_counted_as_traceable(self):
        data = fixture()
        claim = data["decision_claims"]["claims"][0]
        claim["traceability_status"] = "blocked"
        result = self.audit(data)
        self.assertIn("decision_claim_blocked", {item["code"] for item in result["issues"]})


if __name__ == "__main__":
    unittest.main()
