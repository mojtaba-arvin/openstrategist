from __future__ import annotations

import unittest

from scripts.freshness import (
    FRESHNESS_POLICY_VERSION,
    aggregate_freshness,
    assess_record_freshness,
    threshold_days,
)


class FreshnessPolicyTests(unittest.TestCase):
    def record(self, *, evidence_class="source_observed", observation_type="github.issue.snapshot", occurred_at="2026-12-01T00:00:00Z"):
        return {
            "evidence_class": evidence_class,
            "observation_type": observation_type,
            "occurred_at": occurred_at,
        }

    def test_policy_version_and_source_specific_thresholds(self):
        self.assertEqual(FRESHNESS_POLICY_VERSION, "2")
        self.assertEqual(threshold_days(self.record(evidence_class="human_reported")), 30)
        self.assertEqual(threshold_days(self.record(observation_type="github.issue.snapshot")), 30)
        self.assertEqual(threshold_days(self.record(observation_type="github.pull_request.snapshot")), 30)
        self.assertEqual(threshold_days(self.record(observation_type="pull_request.merged")), 30)
        self.assertEqual(threshold_days(self.record(observation_type="issue.opened")), 30)
        self.assertEqual(threshold_days(self.record(observation_type="github.workflow_run.snapshot")), 14)
        self.assertEqual(threshold_days(self.record(observation_type="bottleneck.signal")), 14)
        self.assertEqual(threshold_days(self.record(observation_type="github.commit.snapshot")), 30)
        self.assertEqual(threshold_days(self.record(observation_type="github.release.snapshot")), 90)

    def test_boundary_is_inclusive_and_stale_after_threshold(self):
        record = self.record(occurred_at="2026-11-01T00:00:00Z")
        self.assertEqual(assess_record_freshness(record, "2026-12-01T00:00:00Z")["state"], "current")
        self.assertEqual(assess_record_freshness(record, "2026-12-01T00:00:01Z")["state"], "stale")

    def test_bottleneck_signal_uses_inclusive_fourteen_day_source_timestamp_window(self):
        record = self.record(observation_type="bottleneck.signal", occurred_at="2026-11-17T00:00:00Z")
        self.assertEqual(assess_record_freshness(record, "2026-12-01T00:00:00Z")["state"], "current")
        self.assertEqual(assess_record_freshness(record, "2026-12-01T00:00:01Z")["state"], "stale")

    def test_human_report_uses_explicit_capture_time_when_occurrence_time_is_absent(self):
        record = self.record(evidence_class="human_reported", observation_type="bottleneck.signal", occurred_at=None)
        record["observed_at"] = "2026-12-01T00:00:00Z"
        result = assess_record_freshness(record, "2026-12-02T00:00:00Z")
        self.assertEqual(result["state"], "current")
        self.assertEqual(result["timestamp_basis"], "observed_at")

    def test_unknown_type_missing_time_and_future_time_are_not_assessed(self):
        self.assertEqual(assess_record_freshness(self.record(observation_type="github.repository.snapshot"), "2026-12-02T00:00:00Z")["state"], "not_assessed")
        self.assertEqual(assess_record_freshness(self.record(occurred_at=None), "2026-12-02T00:00:00Z")["state"], "not_assessed")
        self.assertEqual(assess_record_freshness(self.record(occurred_at="2026-12-03T00:00:00Z"), "2026-12-02T00:00:00Z")["state"], "not_assessed")

    def test_assessment_is_deterministic_and_does_not_mutate_source_record(self):
        record = self.record()
        first = assess_record_freshness(record, "2026-12-02T00:00:00Z")
        second = assess_record_freshness(record, "2026-12-02T00:00:00Z")
        self.assertEqual(first, second)
        self.assertNotIn("freshness_state", record)

    def test_aggregate_preserves_mixed_state(self):
        self.assertEqual(aggregate_freshness([]), "not_assessed")
        self.assertEqual(aggregate_freshness(["stale", "stale"]), "stale")
        self.assertEqual(aggregate_freshness(["current", "stale"]), "mixed")
        self.assertEqual(aggregate_freshness(["current", "not_assessed"]), "mixed")


if __name__ == "__main__":
    unittest.main()
