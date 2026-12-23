from __future__ import annotations

import hashlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from jsonschema import Draft202012Validator, FormatChecker

from scripts.nba import PROPOSAL_SCHEMA
from scripts.pra import PRA_SCHEMA
from scripts.evidence_ledger import build_ledger, canonical_json
from scripts.run_manual_protocols import main, run_manual_protocols
from scripts.sbd import SBD_SCHEMA


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "examples" / "manual-protocol-run"
REGISTRY = json.loads((FIXTURE / "project-registry.json").read_text(encoding="utf-8"))
PORTFOLIO = json.loads((FIXTURE / "portfolio-manifest.json").read_text(encoding="utf-8"))
BUNDLE_PATH = FIXTURE / "evidence-bundle.json"
PROJECT_ID = "example-strategic-project"
GENERATED_AT = "2026-12-07T10:00:00Z"
EVIDENCE_ID = "evidence-manual-signal-001"


class ManualProtocolRunTests(unittest.TestCase):
    def test_frozen_fixtures_conform_to_their_contracts(self):
        for path, schema_path in (
            (FIXTURE / "project-registry.json", ROOT / "schemas/project-registry-v1.schema.json"),
            (FIXTURE / "portfolio-manifest.json", ROOT / "schemas/portfolio-manifest-v1.schema.json"),
            (BUNDLE_PATH, ROOT / "schemas/evidence-bundle.schema.json"),
        ):
            schema = json.loads(schema_path.read_text(encoding="utf-8"))
            value = json.loads(path.read_text(encoding="utf-8"))
            Draft202012Validator.check_schema(schema)
            Draft202012Validator(schema, format_checker=FormatChecker()).validate(value)
        bundle = json.loads(BUNDLE_PATH.read_text(encoding="utf-8"))
        payload = bundle["evidence"][0]["payload"]
        expected_digest = "sha256:" + hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()
        self.assertEqual(bundle["evidence"][0]["provenance"]["payload_digest"], expected_digest)

    def test_cli_writes_auditable_reports_only_to_the_requested_directory(self):
        with tempfile.TemporaryDirectory() as output_dir:
            argv = [
                "run_manual_protocols.py",
                "--registry", str(FIXTURE / "project-registry.json"),
                "--portfolio-manifest", str(FIXTURE / "portfolio-manifest.json"),
                "--bundle", str(BUNDLE_PATH),
                "--project-id", PROJECT_ID,
                "--generated-at", GENERATED_AT,
                "--output-dir", output_dir,
            ]
            stdout = io.StringIO()
            with patch("sys.argv", argv), redirect_stdout(stdout):
                self.assertEqual(main(), 0)

            expected = {
                "evidence-ledger.json", "pra-run.json",
                "sbd-run.json", "decision-proposal.json",
            }
            self.assertEqual({path.name for path in Path(output_dir).iterdir()}, expected)
            summary = json.loads(stdout.getvalue())
            self.assertEqual(summary["status"], "completed")
            self.assertFalse(summary["decision_record_created"])
            self.assertFalse(summary["execution_authorization_created"])

    def test_cli_accepts_an_existing_ledger_without_bundle_arguments(self):
        ledger = build_ledger([BUNDLE_PATH], project_registry=REGISTRY)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            ledger_path = root / "input-ledger.json"
            ledger_path.write_text(json.dumps(ledger, indent=2), encoding="utf-8")
            output_dir = root / "reports"
            argv = [
                "run_manual_protocols.py",
                "--registry", str(FIXTURE / "project-registry.json"),
                "--portfolio-manifest", str(FIXTURE / "portfolio-manifest.json"),
                "--ledger", str(ledger_path),
                "--project-id", PROJECT_ID,
                "--generated-at", GENERATED_AT,
                "--output-dir", str(output_dir),
            ]
            stdout = io.StringIO()
            with patch("sys.argv", argv), redirect_stdout(stdout):
                self.assertEqual(main(), 0)
            self.assertTrue((output_dir / "pra-run.json").is_file())
            self.assertEqual(json.loads(stdout.getvalue())["status"], "completed")

    def test_end_to_end_case_is_reproducible_and_evidence_linked(self):
        first = run_manual_protocols(
            REGISTRY, PORTFOLIO, PROJECT_ID, GENERATED_AT, bundle_paths=[BUNDLE_PATH]
        )
        second = run_manual_protocols(
            REGISTRY, PORTFOLIO, PROJECT_ID, GENERATED_AT, bundle_paths=[BUNDLE_PATH]
        )

        for report, schema_path in (
            (first["pra"], PRA_SCHEMA),
            (first["sbd"], SBD_SCHEMA),
            (first["proposal"], PROPOSAL_SCHEMA),
        ):
            schema = json.loads(schema_path.read_text(encoding="utf-8"))
            Draft202012Validator(schema, format_checker=FormatChecker()).validate(report)

        self.assertEqual(first["pra"]["run_id"], second["pra"]["run_id"])
        self.assertEqual(first["sbd"]["run_id"], second["sbd"]["run_id"])
        self.assertEqual(first["proposal"]["proposal_id"], second["proposal"]["proposal_id"])
        self.assertEqual(first["ledger"]["ledger_digest"], second["ledger"]["ledger_digest"])

        project_assessment = next(
            item for item in first["pra"]["assessments"]
            if item["subject"]["type"] == "strategic_project"
            and item["subject"]["project_id"] == PROJECT_ID
        )
        self.assertEqual(len(project_assessment["dimensions"]), 5)

        self.assertEqual(len(first["sbd"]["candidates"]), 1)
        candidate = first["sbd"]["candidates"][0]
        self.assertEqual(candidate["status"], "proposed")
        self.assertIn(EVIDENCE_ID, {item["evidence_id"] for item in candidate["supporting_evidence"]})
        self.assertEqual(first["sbd"]["comparison"]["result"], "single_candidate_not_ranked")

        proposal = first["proposal"]
        self.assertEqual(proposal["comparison_result"], "recommended_falsification_test")
        self.assertIn("no-action", {item["option_id"] for item in proposal["options"]})
        self.assertFalse(any(item["option_type"] == "intervention" for item in proposal["options"]))
        self.assertIsNone(proposal["decision_record"])
        self.assertIsNone(proposal["execution_authorization"])
        self.assertEqual(proposal["upstream"]["pra_run_id"], first["pra"]["run_id"])
        self.assertEqual(proposal["upstream"]["sbd_run_id"], first["sbd"]["run_id"])


if __name__ == "__main__":
    unittest.main()
