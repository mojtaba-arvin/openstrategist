"""Decision-history loading tests for the evidence-processing pipeline."""
from __future__ import annotations

import unittest
from pathlib import Path

from scripts.process_ingestion import load_prior_decisions

ROOT = Path(__file__).resolve().parents[1]


class PriorDecisionLoadingTests(unittest.TestCase):
    def test_completed_no_action_record_overrides_the_accepted_falsification_test(self):
        decisions = load_prior_decisions(ROOT, "project-openstrategist-demo")
        self.assertEqual(len(decisions), 1)
        self.assertEqual(decisions[0]["decision_id"], "decision:openstrategist-falsification-no-action-2026-12-27")
        self.assertEqual(
            decisions[0]["completed_hypothesis_ids"],
            ["sbd-hypothesis:sha256:f9cb8069bc635e8fb5d509816d1b7705a699bc853c0b6ffa165301e4b5bc874e"],
        )

    def test_decisions_are_project_scoped(self):
        self.assertEqual(load_prior_decisions(ROOT, "project-agent-native"), [])


if __name__ == "__main__":
    unittest.main()
