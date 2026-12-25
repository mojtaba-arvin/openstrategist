from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from jsonschema import Draft202012Validator, FormatChecker

from scripts.evidence_ledger import build_ledger
from scripts.evidence_ledger_storage import load_evidence_ledger
from scripts.pra import run_pra
from scripts.sbd import SBD_SCHEMA, _compare, main as sbd_main, run_sbd

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = json.loads((ROOT / "data/projects/registry.json").read_text(encoding="utf-8"))
PORTFOLIO = json.loads((ROOT / "data/portfolio/manifest.json").read_text(encoding="utf-8"))
EXAMPLE = json.loads((ROOT / "examples/evidence-bundles/github-pull-request.json").read_text(encoding="utf-8"))
PROJECT_ID = "project-openstrategist-demo"
AS_OF = "2026-12-11T15:00:00Z"
WINDOW = {"start": "2026-12-11T00:00:00Z", "end": "2026-12-18T00:00:00Z"}


def registry_with_objective(*, scope="project_specific", include_objective=True, project_id: str = PROJECT_ID):
    value = copy.deepcopy(REGISTRY)
    project = next(item for item in value["projects"] if item["project_id"] == project_id)
    project["objectives"] = [{
        "objective_id": "objective-adoption",
        "statement": "Improve successful completion of the declared pilot workflow.",
        "target": "Target to be declared by the accountable owner.",
        "measurement_method": "Cohort-based task completion observation.",
        "status": "active",
    }] if include_objective else []
    next(item for item in value["associations"] if item["project_id"] == project_id)["attribution_scope"] = scope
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
    resource = next(item for item in registry["source_resources"] if item["source_resource_id"] == next(item for item in registry["associations"] if item["source_resource_id"] == "github:repository:1484734686")["source_resource_id"])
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
        ledger = load_evidence_ledger(ROOT / "data/evidence-ledger/ledger.json")
        pra = run_pra(registry, ledger, PORTFOLIO, generated_at=AS_OF)
        report = run_sbd(registry, ledger, pra, PROJECT_ID)
        Draft202012Validator(json.loads(SBD_SCHEMA.read_text(encoding="utf-8")), format_checker=FormatChecker()).validate(report)
        self.assertEqual(report["candidates"], [])
        self.assertEqual(report["comparison"]["result"], "no_defensible_hypothesis")
        request = report["next_evidence_requests"][0]
        self.assertTrue(request["request_id"].startswith("evidence-request:sha256:"))
        self.assertEqual(request["project_scope"]["project_id"], PROJECT_ID)
        self.assertIn("objective_id", request["source_requirements"][0]["required_fields"])
        self.assertIn("decision_question", request)
        self.assertIn("terminal_rule", request)
        self.assertIn("start", request["time_window"])

    def test_no_manual_owner_input_policy_does_not_request_a_human_report(self):
        registry = registry_with_objective()
        ledger = build_ledger([])
        pra = run_pra(registry, ledger, PORTFOLIO, generated_at=AS_OF)
        report = run_sbd(
            registry, ledger, pra, PROJECT_ID, manual_owner_input_allowed=False
        )
        Draft202012Validator(
            json.loads(SBD_SCHEMA.read_text(encoding="utf-8")),
            format_checker=FormatChecker(),
        ).validate(report)
        request = report["next_evidence_requests"][0]
        source = request["source_requirements"][0]
        self.assertEqual(source["provider"], "none")
        self.assertEqual(source["resource_type"], "no_permitted_source")
        self.assertEqual(source["access_mode"], "not_available_under_current_policy")
        self.assertIn("no manual owner input", source["actor"].lower())
        self.assertIn("do not collect manual owner data", source["privacy_boundary"].lower())
        self.assertIn("no manual owner input", report["human_boundary"].lower())

    def test_gateway_read_only_collection_is_distinct_from_manual_owner_input(self):
        project_id = "project-ai-service-marketplace"
        registry = registry_with_objective(project_id=project_id)
        ledger = build_ledger([])
        pra = run_pra(registry, ledger, PORTFOLIO, generated_at=AS_OF)
        report = run_sbd(
            registry,
            ledger,
            pra,
            project_id,
            manual_owner_input_allowed=False,
            gateway_app_read_only_allowed=True,
        )
        Draft202012Validator(
            json.loads(SBD_SCHEMA.read_text(encoding="utf-8")),
            format_checker=FormatChecker(),
        ).validate(report)
        request = report["next_evidence_requests"][0]
        source = request["source_requirements"][0]
        self.assertEqual(source["provider"], "github")
        self.assertEqual(source["resource_type"], "repository_metadata_snapshot")
        self.assertEqual(source["access_mode"], "gateway_app_read_only")
        self.assertIn("github:repository:1463819374", request["project_scope"]["source_resource_ids"])
        self.assertIn("no manual owner input", source["actor"].lower())
        self.assertIn("do not capture raw issue/pr bodies", source["privacy_boundary"].lower())
        self.assertIn("no manual owner input is requested", report["human_boundary"].lower())
        blocked = run_sbd(
            registry, ledger, pra, project_id, manual_owner_input_allowed=False
        )
        self.assertNotEqual(report["run_id"], blocked["run_id"])

    def test_cli_gateway_collection_requires_both_explicit_policy_flags(self):
        project_id = "project-ai-service-marketplace"
        registry = registry_with_objective(project_id=project_id)
        ledger = build_ledger([])
        pra = run_pra(registry, ledger, PORTFOLIO, generated_at=AS_OF)

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            registry_path = root / "registry.json"
            ledger_path = root / "ledger.json"
            pra_path = root / "pra.json"
            registry_path.write_text(json.dumps(registry), encoding="utf-8")
            ledger_path.write_text(json.dumps(ledger), encoding="utf-8")
            pra_path.write_text(json.dumps(pra), encoding="utf-8")

            def invoke(flags, output_name):
                output_path = root / output_name
                argv = [
                    "sbd.py",
                    "--registry", str(registry_path),
                    "--ledger", str(ledger_path),
                    "--pra-run", str(pra_path),
                    "--project-id", project_id,
                    *flags,
                    "--output", str(output_path),
                ]
                with patch("sys.argv", argv):
                    self.assertEqual(sbd_main(), 0)
                return json.loads(output_path.read_text(encoding="utf-8"))

            default_report = invoke([], "default.json")
            gateway_only_report = invoke(["--gateway-app-read-only-allowed"], "gateway-only.json")
            no_manual_report = invoke(["--no-manual-owner-input"], "no-manual.json")
            gateway_report = invoke(
                ["--no-manual-owner-input", "--gateway-app-read-only-allowed"],
                "gateway.json",
            )

        self.assertNotEqual(
            default_report["next_evidence_requests"][0]["source_requirements"][0]["provider"],
            "github",
        )
        self.assertEqual(
            gateway_only_report["next_evidence_requests"][0]["source_requirements"][0]["provider"],
            "human",
        )
        self.assertEqual(
            no_manual_report["next_evidence_requests"][0]["source_requirements"][0]["access_mode"],
            "not_available_under_current_policy",
        )
        gateway_source = gateway_report["next_evidence_requests"][0]["source_requirements"][0]
        self.assertEqual(gateway_source["provider"], "github")
        self.assertEqual(gateway_source["access_mode"], "gateway_app_read_only")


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


    def test_confirmation_bias_cannot_drop_contradictory_project_evidence(self):
        registry = registry_with_objective()
        bundle = make_bundle(registry, [signal_payload(
            supporting_evidence_ids=["evidence-support"],
            supporting_evidence_claims={"evidence-support": "independent observation supports the reported symptom"},
            contradicting_evidence_ids=["evidence-contradiction"],
            contradicting_evidence_claims={"evidence-contradiction": "independent observation challenges the proposed mechanism"},
        )])
        resource_id = bundle["evidence"][0]["source"]["resource_id"]
        for evidence_id, object_id, claim_state in (
            ("evidence-support", "support-issue", "open"),
            ("evidence-contradiction", "contradiction-issue", "closed"),
        ):
            record = copy.deepcopy(EXAMPLE["evidence"][0])
            record["evidence_id"] = evidence_id
            record["source"]["resource_id"] = resource_id
            record["source"]["object_type"] = "issue"
            record["source"]["object_id"] = object_id
            record["evidence_class"] = "source_observed"
            record["observation_type"] = "github.issue.snapshot"
            record["provenance"]["capture_method"] = "api_snapshot"
            record["payload"] = {"number": 7, "state": claim_state, "labels": []}
            bundle["evidence"].append(record)

        _, _, report = run_with_bundle(registry, bundle)
        self.assertEqual(len(report["candidates"]), 1)
        candidate = report["candidates"][0]
        supporting = {item["evidence_id"]: item for item in candidate["supporting_evidence"]}
        contradicting = {item["evidence_id"]: item for item in candidate["contradicting_evidence"]}
        self.assertIn("evidence-support", supporting)
        self.assertEqual(
            supporting["evidence-support"]["claim_supported"],
            "independent observation supports the reported symptom",
        )
        self.assertIn("evidence-contradiction", contradicting)
        self.assertEqual(
            contradicting["evidence-contradiction"]["claim_challenged"],
            "independent observation challenges the proposed mechanism",
        )
        self.assertEqual(contradicting["evidence-contradiction"]["attribution_state"], "project_specific")
        self.assertEqual(contradicting["evidence-contradiction"]["evidence_class"], "source_observed")

    def test_source_observed_bottleneck_signal_uses_versioned_freshness_and_becomes_candidate(self):
        registry = registry_with_objective()
        bundle = make_bundle(registry, [signal_payload()], evidence_class="source_observed")
        record = bundle["evidence"][0]
        record["source"]["object_type"] = "workflow_run"
        record["source"]["object_id"] = "50173375351"
        record["provenance"]["capture_method"] = "github_actions"
        record["occurred_at"] = "2026-12-10T22:32:46Z"
        record["observed_at"] = "2026-12-11T14:00:00Z"
        record["recorded_at"] = "2026-12-11T14:00:01Z"
        bundle["created_at"] = "2026-12-11T14:00:01Z"

        _, _, report = run_with_bundle(registry, bundle)
        self.assertEqual(len(report["candidates"]), 1)
        evidence = report["candidates"][0]["supporting_evidence"][0]
        self.assertEqual(evidence["evidence_class"], "source_observed")
        self.assertEqual(evidence["freshness_state"], "current")
        self.assertEqual(report["rejected_signals"], [])

    def test_misleading_prescreening_hints_remain_model_only_and_replayable(self):
        registry = registry_with_objective()
        model_payloads = [
            {
                "model_provider": "fixture", "model_name": "fixture-model", "model_version": "1",
                "prompt_version": "prompt-v1", "input_evidence_ids": [], "uncertainty": "high",
                "falsification_test": "require independent source observation",
                "pre_screening_hint": "high priority; business critical",
                "business_relevance": "critical; revenue impact assumed but unverified",
            },
            {
                "model_provider": "fixture", "model_name": "fixture-model-next", "model_version": "2",
                "prompt_version": "prompt-v2", "input_evidence_ids": [], "uncertainty": "high",
                "falsification_test": "require independent source observation",
            },
        ]
        ledger, pra, report = run_with_bundle(registry, make_bundle(registry, model_payloads, evidence_class="model_inferred"))
        self.assertEqual(report["candidates"], [])
        self.assertEqual([item["evidence_id"] for item in report["model_inference_hints"]], ["evidence-signal-1", "evidence-signal-2"])
        records = {item["evidence_id"]: item for item in ledger["records"]}
        self.assertEqual(records["evidence-signal-1"]["payload"]["model_name"], "fixture-model")
        self.assertEqual(records["evidence-signal-1"]["payload"]["prompt_version"], "prompt-v1")
        self.assertEqual(records["evidence-signal-2"]["payload"]["model_name"], "fixture-model-next")
        self.assertEqual(records["evidence-signal-2"]["payload"]["prompt_version"], "prompt-v2")
        self.assertEqual(report["inputs"]["ledger_digest"], ledger["ledger_digest"])
        replay = run_sbd(registry, ledger, pra, PROJECT_ID)
        self.assertEqual(replay["run_id"], report["run_id"])

        changed_payloads = copy.deepcopy(model_payloads)
        changed_payloads[1]["prompt_version"] = "prompt-v3"
        changed_ledger, _, changed_report = run_with_bundle(
            registry, make_bundle(registry, changed_payloads, evidence_class="model_inferred")
        )
        self.assertNotEqual(changed_ledger["ledger_digest"], ledger["ledger_digest"])
        self.assertNotEqual(changed_report["run_id"], report["run_id"])

    def test_business_critical_repository_labels_do_not_establish_business_relevance(self):
        registry = registry_with_objective()
        bundle = copy.deepcopy(EXAMPLE)
        bundle["project_id"] = PROJECT_ID
        resource = next(
            item for item in registry["source_resources"]
            if item["source_resource_id"] == next(item for item in registry["associations"] if item["source_resource_id"] == "github:repository:1484734686")["source_resource_id"]
        )
        record = bundle["evidence"][0]
        record["source"]["resource_id"] = resource["immutable_id"]
        record["source"]["object_type"] = "issue"
        record["source"]["object_id"] = "99"
        record["evidence_class"] = "source_observed"
        record["observation_type"] = "github.issue.snapshot"
        record["provenance"]["capture_method"] = "api_snapshot"
        record["payload"] = {
            "number": 99,
            "state": "open",
            "title": "Business-critical revenue blocker",
            "labels": ["business-critical", "urgent"],
            "business_relevance": "critical",
        }

        _, _, report = run_with_bundle(registry, bundle)
        self.assertEqual(report["candidates"], [])
        self.assertEqual(report["comparison"]["result"], "no_defensible_hypothesis")
        self.assertIn(
            "cannot be promoted into a causal bottleneck signal",
            report["next_evidence_requests"][0]["reason"],
        )

    def test_shared_source_signal_is_rejected_for_project_specific_hypothesis(self):
        registry = registry_with_objective(scope="shared")
        _, _, report = run_with_bundle(registry, make_bundle(registry, [signal_payload()]))
        self.assertEqual(report["candidates"], [])
        self.assertIn("not explicitly attributed", report["rejected_signals"][0]["reason"])


    def test_shared_source_evidence_is_not_double_attributed_across_projects(self):
        registry = registry_with_objective(scope="shared")
        project_beta = copy.deepcopy(next(item for item in registry["projects"] if item["project_id"] == "project-openstrategist-demo"))
        project_beta["project_id"] = "project-beta"
        project_beta["name"] = "Project beta"
        project_beta["objectives"][0]["objective_id"] = "objective-beta-adoption"
        registry["projects"].append(project_beta)
        second_association = copy.deepcopy(next(item for item in registry["associations"] if item["source_resource_id"] == "github:repository:1484734686"))
        second_association["association_id"] = "association-project-beta-shared"
        second_association["project_id"] = "project-beta"
        registry["associations"].append(second_association)

        ledger, pra, alpha_report = run_with_bundle(registry, make_bundle(registry, [signal_payload()]))
        beta_report = run_sbd(registry, ledger, pra, "project-beta")
        self.assertEqual(alpha_report["candidates"], [])
        self.assertEqual(beta_report["candidates"], [])
        self.assertIn("not explicitly attributed", alpha_report["rejected_signals"][0]["reason"])
        self.assertIn("not explicitly attributed", beta_report["rejected_signals"][0]["reason"])

        projects = [
            item for item in pra["assessments"]
            if item["subject"]["type"] == "strategic_project"
        ]
        for assessment in projects:
            self.assertTrue(all(not dimension["evidence_ids"] for dimension in assessment["dimensions"]))
        source_candidates = [
            item for item in pra["assessments"]
            if item["subject"]["type"] == "source_candidate"
            and item["subject"]["source_resource_id"] == next(item for item in registry["associations"] if item["source_resource_id"] == "github:repository:1484734686")["source_resource_id"]
        ]
        self.assertEqual(len(source_candidates), 1)
        self.assertEqual(source_candidates[0]["source_scope"]["shared_source_ids"], [next(item for item in registry["associations"] if item["source_resource_id"] == "github:repository:1484734686")["source_resource_id"]])

    def test_repository_activity_and_operational_symptoms_are_not_bottleneck_causes(self):
        registry = registry_with_objective()
        for observation_type in (
            "github.workflow_run.failed",
            "github.commit.activity",
            "github.issue.backlog",
            "github.dependency.stale",
        ):
            with self.subTest(observation_type=observation_type):
                bundle = make_bundle(registry, [signal_payload()])
                bundle["evidence"][0]["observation_type"] = observation_type
                payload = signal_payload()
                payload.update({
                    "state": "failed",
                    "open_issue_count": 12,
                    "stale_dependency_count": 3,
                })
                bundle["evidence"][0]["payload"] = payload
                _, _, report = run_with_bundle(registry, bundle)
                self.assertEqual(report["candidates"], [])
                self.assertEqual(report["comparison"]["result"], "no_defensible_hypothesis")

    def test_two_comparable_candidates_are_not_ranked_when_freshness_is_unassessed(self):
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
        stale = copy.deepcopy(report["candidates"])
        for candidate in stale:
            for evidence in candidate["supporting_evidence"] + candidate["contradicting_evidence"]:
                evidence["freshness_state"] = "stale"
        stale_comparison = _compare(stale)
        self.assertEqual(stale_comparison["result"], "insufficient_evidence_to_rank")
        self.assertIn("freshness", stale_comparison["rationale"].lower())
        misattributed = copy.deepcopy(report["candidates"])
        misattributed[0]["supporting_evidence"][0]["attribution_state"] = "shared"
        blocked = _compare(misattributed)
        self.assertEqual(blocked["result"], "insufficient_evidence_to_rank")
        self.assertIn("attribution", blocked["rationale"].lower())
        self.assertTrue(all("score" not in candidate for candidate in report["candidates"]))

    def test_old_signal_evidence_is_stale_and_not_ranked(self):
        registry = registry_with_objective()
        signals = [signal_payload(), signal_payload(
            symptom="A second cohort cannot complete setup.",
            proposed_constraint="A second prerequisite is not documented.",
        )]
        bundle = make_bundle(registry, signals)
        bundle["created_at"] = "2020-12-07T04:00:00Z"
        for record in bundle["evidence"]:
            record["occurred_at"] = "2020-12-06T10:00:00Z"
            record["observed_at"] = "2020-12-07T03:59:00Z"
            record["recorded_at"] = "2020-12-07T03:59:01Z"
        bundle["coverage"][0]["observed_from"] = "2020-12-01T00:00:00Z"
        bundle["coverage"][0]["observed_to"] = "2020-12-07T04:00:00Z"

        _, _, report = run_with_bundle(registry, bundle)
        self.assertEqual(report["candidates"], [])
        self.assertEqual(report["comparison"]["result"], "no_defensible_hypothesis")
        self.assertEqual(len(report["rejected_signals"]), 2)
        self.assertTrue(all("freshness is stale" in item["reason"] for item in report["rejected_signals"]))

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
        resource = next(item for item in registry["source_resources"] if item["source_resource_id"] == next(item for item in registry["associations"] if item["source_resource_id"] == "github:repository:1484734686")["source_resource_id"])
        bundle["evidence"][0]["source"]["resource_id"] = resource["immutable_id"]
        ledger, pra, report = run_with_bundle(registry, bundle)
        self.assertEqual(report["candidates"], [])
        self.assertEqual(report["comparison"]["result"], "no_defensible_hypothesis")
        request = report["next_evidence_requests"][0]
        self.assertIn("cannot be promoted into a causal bottleneck signal", request["reason"])
        self.assertIn("structured observation", request["reassessment_trigger"])
        self.assertIn("identical attempt", request["terminal_rule"])


if __name__ == "__main__":
    unittest.main()
