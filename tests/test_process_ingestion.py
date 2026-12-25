from __future__ import annotations
import json, shutil, subprocess, sys, tempfile, unittest
from unittest.mock import patch
from pathlib import Path
from scripts.process_ingestion import build_projection, collect_decision_claim_bundle_paths
from scripts.decision_claims import build_decision_claim_manifest
from scripts.evidence_ledger import build_analysis_ledger, build_ledger
from scripts.evidence_ledger_storage import write_evidence_ledger_storage
from scripts.source_candidates import build_github_repository_candidate

def sample_bundle() -> dict:
    timestamp = "2026-12-10T00:00:00Z"
    return {
        "schema_version": "1.0", "bundle_id": "github-bundle:test-1",
        "project_id": "github-repository-123", "created_at": timestamp,
        "collector": {"name": "test", "version": "1", "capture_method": "github_actions"},
        "coverage": [{"source_ref": "github:repository:123", "scope": "repository", "status": "complete_for_declared_scope"}],
        "evidence": [{
            "evidence_id": "github:sha256:test-evidence",
            "source": {"provider": "github", "connection_id": None, "resource_type": "repository", "resource_id": "123", "object_type": "repository", "object_id": "123"},
            "evidence_class": "source_observed", "observation_type": "github.repository.snapshot",
            "occurred_at": None, "observed_at": timestamp, "recorded_at": timestamp,
            "provenance": {"capture_method": "github_actions", "delivery_id": None, "signature_status": "not_applicable", "payload_digest": "sha256:" + "a" * 64, "collector_version": "1", "normalizer_version": "1"},
            "coverage": {"scope": "repository", "status": "complete_for_declared_scope", "reason": None},
            "payload": {"name": "sample"}, "supersedes": None,
        }],
    }


def prepare_isolated_root(root: Path, project_id: str = "project-openstrategist-demo") -> Path:
    root.mkdir(parents=True, exist_ok=True)
    repository_root = Path(__file__).resolve().parents[1]
    for relative in ("data/projects", "data/portfolio", "policies"):
        source = repository_root / relative
        target = root / relative
        shutil.copytree(source, target)
    # Keep this deterministic processing test focused on the self-pilot. The
    # production registry contains the 12 Gate 1 projects as well; those are
    # covered by the cohort and registry tests rather than multiplying this
    # end-to-end fixture's runtime by the portfolio size.
    registry_path = root / "data" / "projects" / "registry.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    registry["projects"] = [
        item for item in registry["projects"]
        if item["project_id"] == project_id
    ]
    registry["associations"] = [
        item for item in registry["associations"]
        if item["project_id"] == project_id
    ]
    assert len(registry["projects"]) == 1
    assert len(registry["associations"]) == 1
    registry_path.write_text(
        json.dumps(registry, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    ledger_path = root / "data" / "evidence-ledger" / "ledger.json"
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    ledger_path.write_text(json.dumps(build_ledger([]), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return root

class IngestionProcessingTests(unittest.TestCase):
    def test_analysis_ledger_excludes_quarantined_bundles_without_mutating_canonical_ledger(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            first = sample_bundle()
            second = sample_bundle()
            second["bundle_id"] = "github-bundle:test-2"
            second["evidence"][0]["evidence_id"] = "github:sha256:test-evidence-2"
            first_path = root / "first.json"
            second_path = root / "second.json"
            first_path.write_text(json.dumps(first), encoding="utf-8")
            second_path.write_text(json.dumps(second), encoding="utf-8")

            canonical = build_ledger([first_path, second_path])
            analysis = build_analysis_ledger(canonical, ["github-bundle:test-1"])

            self.assertEqual(canonical["summary"]["bundle_count"], 2)
            self.assertEqual(canonical["summary"]["record_count"], 2)
            self.assertEqual(analysis["summary"]["bundle_count"], 1)
            self.assertEqual(analysis["summary"]["record_count"], 1)
            self.assertEqual([item["bundle_id"] for item in analysis["bundles"]], ["github-bundle:test-2"])
            self.assertEqual([item["evidence_id"] for item in analysis["records"]], ["github:sha256:test-evidence-2"])
            self.assertNotEqual(analysis["ledger_digest"], canonical["ledger_digest"])

    def test_projection_excludes_quarantined_bundle_from_decision_analysis(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = prepare_isolated_root(Path(temporary) / "repository")
            cohort_path = root / "data" / "projects" / "gate1-cohort-v1.json"
            cohort_path.write_text(
                json.dumps({"projects": [], "excluded_project_ids": ["project-openstrategist-demo"]}),
                encoding="utf-8",
            )
            evidence_dir = Path(temporary) / "evidence"
            candidate_dir = Path(temporary) / "candidates"
            evidence_dir.mkdir()
            candidate_dir.mkdir()
            (evidence_dir / "bundle.json").write_text(json.dumps(sample_bundle()), encoding="utf-8")
            resolution = {
                "schema_version": "1.0",
                "resolution_digest": "f" * 64,
                "quarantined_bundle_ids": ["github-bundle:test-1"],
                "quarantined_evidence_ids": ["github:sha256:test-evidence"],
                "summary": {"bundle_count": 1, "record_count": 1},
            }
            with patch("scripts.process_ingestion.load_provenance_resolutions", return_value=resolution):
                projection = build_projection(
                    evidence_dir, candidate_dir, root=root, assessment_at="2026-12-11T00:00:00Z"
                )

            self.assertEqual(projection["summary"]["ledger_record_count"], 1)
            self.assertEqual(projection["summary"]["analysis_ledger_record_count"], 0)
            self.assertEqual(projection["summary"]["quarantined_bundle_excluded_count"], 1)
            self.assertEqual(projection["summary"]["quarantined_record_excluded_count"], 1)
            self.assertEqual(projection["summary"]["gate1_cohort_project_count"], 0)
            self.assertEqual(projection["summary"]["nba_policy_blocked_request_count"], 1)
            self.assertEqual(projection["summary"]["nba_insufficient_evidence_proposal_count"], 1)
            self.assertEqual(projection["analysis_evidence_ledger"]["excluded_quarantined_bundle_ids"], ["github-bundle:test-1"])
            self.assertEqual(projection["decision_claims"]["summary"]["blocked_claim_count"], 0)
            self.assertEqual(projection["decision_output_audit"]["status"], "passed")
            self_pilot_proposal = next(
                item for item in projection["nba_proposals"]
                if item["project_id"] == "project-openstrategist-demo"
            )
            self.assertEqual(self_pilot_proposal["comparison_result"], "insufficient_evidence_to_recommend")
            self.assertIsNone(self_pilot_proposal["recommended_option_id"])
            self.assertEqual(self_pilot_proposal["evidence_requests"][0]["disposition"], "blocked_by_policy")
            self.assertEqual(
                self_pilot_proposal["evidence_requests"][0]["source_requirements"][0]["access_mode"],
                "not_available_under_current_policy",
            )

    def test_gate1_cohort_uses_gateway_read_only_collection_without_manual_owner_input(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            project_id = "project-ai-service-marketplace"
            root = prepare_isolated_root(Path(temporary) / "repository", project_id=project_id)
            cohort_path = root / "data" / "projects" / "gate1-cohort-v1.json"
            cohort_manifest = json.loads(
                cohort_path.read_text(encoding="utf-8")
            )
            cohort_manifest["projects"] = [
                item for item in cohort_manifest["projects"] if item["project_id"] == project_id
            ]
            cohort_manifest["excluded_project_ids"] = ["project-openstrategist-demo"]
            cohort_path.write_text(json.dumps(cohort_manifest), encoding="utf-8")
            evidence_dir = Path(temporary) / "evidence"
            candidate_dir = Path(temporary) / "candidates"
            evidence_dir.mkdir()
            candidate_dir.mkdir()
            (evidence_dir / "bundle.json").write_text(json.dumps(sample_bundle()), encoding="utf-8")
            resolution = {
                "schema_version": "1.0",
                "resolution_digest": "f" * 64,
                "quarantined_bundle_ids": ["github-bundle:test-1"],
                "quarantined_evidence_ids": ["github:sha256:test-evidence"],
                "summary": {"bundle_count": 1, "record_count": 1},
            }
            with patch("scripts.process_ingestion.load_provenance_resolutions", return_value=resolution):
                projection = build_projection(
                    evidence_dir, candidate_dir, root=root, assessment_at="2026-12-11T00:00:00Z"
                )

            self.assertEqual(projection["summary"]["gate1_cohort_project_count"], 1)
            self.assertEqual(projection["summary"]["nba_policy_blocked_request_count"], 0)
            self.assertEqual(projection["summary"]["nba_insufficient_evidence_proposal_count"], 0)
            proposal = next(item for item in projection["nba_proposals"] if item["project_id"] == project_id)
            self.assertEqual(proposal["comparison_result"], "recommended_evidence_gathering")
            self.assertEqual(proposal["recommended_option_id"], "gather-objective-linked-evidence")
            request = proposal["evidence_requests"][0]
            self.assertEqual(request["disposition"], "new")
            source = request["source_requirements"][0]
            self.assertEqual(source["provider"], "github")
            self.assertEqual(source["resource_type"], "repository_metadata_snapshot")
            self.assertEqual(source["access_mode"], "gateway_app_read_only")
            self.assertIn("github:repository:1463819374", request["project_scope"]["source_resource_ids"])
            self.assertEqual(proposal["decision_owner"], "mojtaba-arvin")
            self.assertEqual(proposal["evaluation_plan"]["evidence_owner"], "mojtaba-arvin")
            self.assertNotIn("Accountable project owner must be identified.", proposal["dependencies"])
            self.assertTrue(any("Measurement Contract" in item for item in proposal["dependencies"]))
            self.assertTrue(any("Decision Record" in item and "Execution Record" in item for item in proposal["dependencies"]))

    def test_projection_is_deterministic_for_same_inputs(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = prepare_isolated_root(Path(temporary) / "repository")
            evidence_dir = Path(temporary) / "evidence"; candidate_dir = Path(temporary) / "candidates"
            evidence_dir.mkdir(); candidate_dir.mkdir()
            (evidence_dir / "bundle.json").write_text(json.dumps(sample_bundle()), encoding="utf-8")
            candidate = build_github_repository_candidate(
                {"id": 123, "full_name": "example/project", "private": False, "visibility": "public"},
                observed_at="2026-12-10T00:00:00Z", installation_id=456,
            )
            (candidate_dir / "123.json").write_text(json.dumps(candidate), encoding="utf-8")
            first = build_projection(evidence_dir, candidate_dir, root=root, assessment_at="2026-12-11T00:00:00Z")
            self.assertEqual(first, build_projection(evidence_dir, candidate_dir, root=root, assessment_at="2026-12-11T00:00:00Z"))
            self.assertEqual(first["summary"]["bundle_count"], 1)
            self.assertEqual(first["summary"]["evidence_count"], 1)
            self.assertEqual(first["summary"]["candidate_count"], 1)
            self.assertEqual(first["summary"]["ledger_bundle_count"], 1)
            self.assertEqual(first["summary"]["ledger_record_count"], 1)
            self.assertEqual(first["summary"]["pra_assessment_count"], len(json.loads((root / "data" / "projects" / "registry.json").read_text(encoding="utf-8"))["source_resources"]))
            self.assertEqual(len(first["pra_run"]["assessments"]), len(json.loads((root / "data" / "projects" / "registry.json").read_text(encoding="utf-8"))["source_resources"]))
            self.assertTrue(first["summary"]["pra_run_id"].startswith("pra:sha256:"))
            self.assertEqual(first["summary"]["sbd_run_count"], 1)
            self.assertEqual(first["summary"]["sbd_candidate_count"], 0)
            self.assertEqual(first["sbd_runs"][0]["comparison"]["result"], "no_defensible_hypothesis")
            self.assertEqual(first["summary"]["nba_proposal_count"], 1)
            self.assertEqual(len(first["proposal_history"]["proposals"]), 1)
            self.assertEqual(first["nba_proposals"][0]["comparison_result"], "insufficient_evidence_to_recommend")
            history_path = root / "data" / "decision-proposals" / "history.json"
            history_path.parent.mkdir(parents=True, exist_ok=True)
            history_path.write_text(json.dumps(first["proposal_history"]), encoding="utf-8")
            second = build_projection(evidence_dir, candidate_dir, root=root, assessment_at="2026-12-11T00:00:00Z")
            self.assertEqual(second["nba_proposals"][0]["comparison_result"], "insufficient_evidence_to_recommend")
            self.assertEqual(len(second["proposal_history"]["proposals"]), 1)
            history_path.write_text(json.dumps(second["proposal_history"]), encoding="utf-8")
            third = build_projection(evidence_dir, candidate_dir, root=root, assessment_at="2026-12-11T00:00:00Z")
            self.assertEqual(third["nba_proposals"][0]["comparison_result"], "insufficient_evidence_to_recommend")
            self.assertEqual(len(third["proposal_history"]["proposals"]), 1)
            self.assertIn("decision_claims", first)
            self.assertEqual(first["summary"]["decision_claim_count"], first["decision_claims"]["summary"]["claim_count"])
            self.assertEqual(first["semantic_context"]["summary"]["partial_snapshot_count"], 0)
            self.assertEqual(first["semantic_context"]["summary"]["evidence_request_count"], 0)
            self.assertFalse(first["semantic_context"]["summary"]["raw_source_text_persisted"])
            self.assertEqual(first["summary"]["semantic_context_snapshot_count"], 0)
            self.assertIsNone(first["nba_proposals"][0]["recommended_option_id"])
            self.assertIn("no-action", [item["option_id"] for item in first["nba_proposals"][0]["options"]])
            self.assertFalse(any(item["option_type"] == "intervention" for item in first["nba_proposals"][0]["options"]))
            self.assertIsNone(second["nba_proposals"][0]["recommended_option_id"])
            self.assertIn("no-action", [item["option_id"] for item in second["nba_proposals"][0]["options"]])
            self.assertIsNone(third["nba_proposals"][0]["recommended_option_id"])
            self.assertEqual(first["evidence_ledger"], build_projection(evidence_dir, candidate_dir, root=root, assessment_at="2026-12-11T00:00:00Z")["evidence_ledger"])

    def test_projection_reads_integrity_checked_compressed_existing_ledger(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = prepare_isolated_root(Path(temporary) / "repository")
            ledger_path = root / "data" / "evidence-ledger" / "ledger.json"
            ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
            write_evidence_ledger_storage(
                ledger,
                ledger_path,
                ledger_path.with_name("ledger.json.gz"),
            )
            evidence_dir = Path(temporary) / "evidence"
            candidate_dir = Path(temporary) / "candidates"
            evidence_dir.mkdir()
            candidate_dir.mkdir()

            projection = build_projection(
                evidence_dir,
                candidate_dir,
                root=root,
                assessment_at="2026-12-11T00:00:00Z",
            )

            self.assertEqual(projection["summary"]["ledger_record_count"], 0)
            self.assertEqual(projection["summary"]["provenance_quarantined_bundle_count"], 0)
            self.assertEqual(projection["summary"]["provenance_quarantined_record_count"], 0)
            self.assertEqual(projection["provenance_resolution"]["quarantined_bundle_ids"], [])

    def test_projection_rejects_prohibited_free_text(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); evidence_dir = root / "evidence"; candidate_dir = root / "candidates"
            evidence_dir.mkdir(); candidate_dir.mkdir()
            bundle = sample_bundle(); bundle["evidence"][0]["payload"]["body"] = "not allowed"
            (evidence_dir / "bundle.json").write_text(json.dumps(bundle), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "privacy audit failed"):
                build_projection(evidence_dir, candidate_dir)

    def test_cli_entrypoint_runs_without_package_import_path(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = prepare_isolated_root(Path(temporary) / "repository")
            result = Path(temporary) / "report.json"
            completed = subprocess.run(
                [sys.executable, str(Path(__file__).resolve().parents[1] / "scripts" / "process_ingestion.py"),
                 "--evidence-dir", str(root / "empty-evidence"), "--candidate-dir", str(root / "empty-candidates"),
                 "--output", str(result), "--root", str(root)],
                cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True, check=False,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertEqual(json.loads(result.read_text(encoding="utf-8"))["summary"]["bundle_count"], 0)
            self.assertEqual(json.loads(result.read_text(encoding="utf-8"))["summary"]["ledger_record_count"], 0)
            self.assertEqual(json.loads(result.read_text(encoding="utf-8"))["summary"]["pra_assessment_count"], len(json.loads((root / "data" / "projects" / "registry.json").read_text(encoding="utf-8"))["source_resources"]))
            self.assertEqual(json.loads(result.read_text(encoding="utf-8"))["summary"]["sbd_candidate_count"], 0)
            self.assertEqual(json.loads(result.read_text(encoding="utf-8"))["summary"]["nba_proposal_count"], 1)
            self.assertEqual(json.loads(result.read_text(encoding="utf-8"))["summary"]["decision_claim_count"], 0)
            self.assertIsNone(json.loads(result.read_text(encoding="utf-8"))["summary"]["decision_claim_traceability_ratio"])

    def test_artifact_processing_resolves_claims_against_historical_canonical_bundles(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "repository"
            canonical_dir = root / "data" / "ingestion" / "github"
            canonical_dir.mkdir(parents=True)
            existing = sample_bundle()
            existing["bundle_id"] = "github-bundle:historical"
            existing["evidence"][0]["evidence_id"] = "github:sha256:historical-evidence"
            existing_path = canonical_dir / "historical.json"
            existing_path.write_text(json.dumps(existing), encoding="utf-8")

            imported_dir = Path(temporary) / "imported"
            imported_dir.mkdir()
            imported = sample_bundle()
            imported["bundle_id"] = "github-bundle:imported"
            imported["evidence"][0]["evidence_id"] = "github:sha256:imported-evidence"
            imported_path = imported_dir / "imported.json"
            imported_path.write_text(json.dumps(imported), encoding="utf-8")

            ledger = build_ledger([existing_path, imported_path])
            decision_bundle_paths = collect_decision_claim_bundle_paths(root, [imported_path])
            pra_run = {
                "schema_version": "1.0",
                "protocol": "project-reality-assessment",
                "protocol_version": "1.0",
                "run_id": "pra:sha256:" + "b" * 64,
                "generated_at": "2026-12-11T00:00:00Z",
                "inputs": {},
                "assessments": [{
                    "subject": {
                        "type": "source_candidate",
                        "subject_id": "github:repository:123",
                        "project_id": None,
                        "source_resource_id": "github:repository:123",
                    },
                    "dimensions": [{
                        "dimension": "product",
                        "claim": "Historical source evidence remains resolvable after an artifact import.",
                        "support_label": "partially_evidenced",
                        "evidence_ids": ["github:sha256:historical-evidence"],
                        "limitations": [],
                    }],
                }],
            }
            manifest = build_decision_claim_manifest(
                pra_run, ledger, decision_bundle_paths,
                build_sha="c" * 40,
                generated_at="2026-12-11T00:00:00Z",
            )
            claim = manifest["claims"][0]
            self.assertEqual({path.name for path in decision_bundle_paths}, {"historical.json", "imported.json"})
            self.assertEqual(claim["evidence_refs"][0]["evidence_id"], "github:sha256:historical-evidence")
            self.assertEqual(
                claim["evidence_refs"][0]["bundle_refs"][0]["bundle_id"],
                "github-bundle:historical",
            )

if __name__ == "__main__":
    unittest.main()
