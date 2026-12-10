import copy
import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker


ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "schemas" / "decision-record.schema.json"
EXAMPLES = ROOT / "examples" / "decision-records"
RECORDS = ROOT / "data" / "decision-records"


class DecisionRecordSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(cls.schema)
        cls.validator = Draft202012Validator(cls.schema, format_checker=FormatChecker())

    def load_example(self, name):
        return json.loads((EXAMPLES / name).read_text(encoding="utf-8"))

    def errors(self, record):
        return list(self.validator.iter_errors(record))

    def test_schema_is_valid_draft_2020_12(self):
        Draft202012Validator.check_schema(self.schema)

    def test_all_representative_decision_records_validate(self):
        for path in sorted(EXAMPLES.glob("*.json")):
            with self.subTest(example=path.name):
                record = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(self.errors(record), [])

    def test_pilot_decision_records_validate(self):
        for path in sorted(RECORDS.glob("*.json")):
            with self.subTest(record=path.name):
                record = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(self.errors(record), [])

    def test_acceptance_does_not_grant_execution_authorization(self):
        record = self.load_example("accepted.json")
        self.assertEqual(record["authorization_refs"], [])
        self.assertEqual(self.errors(record), [])

    def test_not_reviewed_requires_null_decision_time_and_reason(self):
        record = self.load_example("not-reviewed.json")
        invalid = copy.deepcopy(record)
        invalid["decision_at"] = "2026-12-07T05:30:00Z"
        self.assertTrue(self.errors(invalid))
        invalid = copy.deepcopy(record)
        invalid["not_reviewed_reason"] = None
        self.assertTrue(self.errors(invalid))

    def test_unassigned_owner_cannot_record_a_human_commitment(self):
        record = self.load_example("not-reviewed.json")
        record["owner_status"] = "unassigned"
        record["decision_owner"] = None
        record["disposition"] = "accepted"
        record["decision_at"] = "2026-12-07T05:30:00Z"
        record["not_reviewed_reason"] = None
        self.assertTrue(self.errors(record))

    def test_modified_disposition_requires_scope_change(self):
        record = self.load_example("modified.json")
        record["modification_summary"] = None
        self.assertTrue(self.errors(record))

    def test_deferred_disposition_requires_review_trigger(self):
        record = self.load_example("accepted.json")
        record["disposition"] = "deferred"
        record["selected_option_id"] = None
        record["review_trigger"] = None
        self.assertTrue(self.errors(record))

    def test_no_action_requires_rationale(self):
        record = self.load_example("no-action.json")
        record["rationale"] = ""
        self.assertTrue(self.errors(record))

    def test_unknown_fields_are_rejected(self):
        record = self.load_example("accepted.json")
        record["execution_authorized"] = True
        self.assertTrue(self.errors(record))


if __name__ == "__main__":
    unittest.main()
