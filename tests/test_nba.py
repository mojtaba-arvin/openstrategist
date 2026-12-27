from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from scripts.evidence_ledger import build_ledger
from scripts.nba import NBAError, PROPOSAL_SCHEMA, _load_prior_proposals, _validate, run_nba
from scripts.pra import run_pra
from scripts.sbd import run_sbd

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = json.loads((ROOT / "data/projects/registry.json").read_text(encoding="utf-8"))
# Unit tests exercise NBA decision logic with a small deterministic ledger.
# The evidence-processing workflow validates the production corpus once; tests
# that need evidence construct focused bundles instead of reprocessing every
# persisted source for each test case.
LEDGER = build_ledger([], project_registry=REGISTRY)
PORTFOLIO = json.loads((ROOT / "data/portfolio/manifest.json").read_text(encoding="utf-8"))
EXAMPLE = json.loads((ROOT / "examples/evidence-bundles/github-pull-request.json").read_text(encoding="utf-8"))
COHORT = json.loads((ROOT / "data/projects/gate1-cohort-v1.json").read_text(encoding="utf-8"))
PROJECT_ID = "project-openstrategist-demo"
AS_OF = "2026-12-11T15:00:00Z"


def registry_with_objective(project_id: str = PROJECT_ID):
    value = copy.deepcopy(REGISTRY)
    next(item for item in value["projects"] if item["project_id"] == project_id)["objectives"] = [{
        "objective_id": "objective-adoption", "statement": "Improve successful completion of the pilot workflow.",
        "target": "Target to be declared by the owner.", "measurement_method": "Cohort-based task completion.",
        "status": "active",
    }]
    return value


def cohort_context_for(project_id: str):
    project = next(item for item in COHORT["projects"] if item["project_id"] == project_id)
    return {
        "owner": COHORT["owner"],
        "delegation": COHORT["delegation"],
        "project": project,
    }


def proposal_inputs(registry, ledger):
    pra = run_pra(registry, ledger, PORTFOLIO, generated_at=AS_OF)
    sbd = run_sbd(registry, ledger, pra, PROJECT_ID)
    return pra, sbd


def signal_bundle(registry):
    bundle = copy.deepcopy(EXAMPLE)
    bundle["bundle_id"] = "github-bundle:nba-test"
    bundle["project_id"] = PROJECT_ID
    resource = next(item for item in registry["source_resources"] if item["source_resource_id"] == next(item for item in registry["associations"] if item["source_resource_id"] == "github:repository:1484734686")["source_resource_id"])
    record = copy.deepcopy(bundle["evidence"][0])
    record["evidence_id"] = "evidence-nba-signal"
    record["source"]["resource_id"] = resource["immutable_id"]
    record["evidence_class"] = "human_reported"
    record["observation_type"] = "bottleneck.signal"
    record["provenance"]["capture_method"] = "human_input"
    record["payload"] = {
        "author": "project-owner", "capture_method": "human_input",
        "objective_id": "objective-adoption", "dimension": "product",
        "symptom": "Pilot users cannot complete setup.",
        "proposed_constraint": "Setup prerequisites are undocumented.",
        "causal_mechanism": "Undocumented prerequisites block users before the core task.",
        "alternative_explanations": [{"explanation": "The workflow is not relevant to the target cohort.", "distinguishing_evidence": "Interview target users independently of the current UI."}],
        "predicted_implication": "A guided setup should improve completion if the hypothesis is material.",
        "falsification_test": {
            "measure": "Successful setup completion", "cohort": "Declared pilot cohort",
            "baseline": "Not yet measured", "evaluation_horizon": "One predeclared cohort",
            "weakens_if": "Completion does not improve after prerequisites are documented.",
            "strengthens_if": "Completion improves with stable cohort and task.", "owner": None,
        },
        "severity": {"level": "moderate", "rationale": "The symptom blocks the pilot task."},
        "leverage": {"level": "moderate", "rationale": "Documenting prerequisites may remove the observed friction."},
        "reversibility": {"level": "easy_to_reverse", "rationale": "A limited guided setup test can be rolled back."},
        "uncertainty": {"level": "moderate", "rationale": "Alternative explanations remain."},
        "decision_implication": "Test the mechanism before broad implementation.",
        "target_window": {"start": "2026-12-11T00:00:00Z", "end": "2026-12-18T00:00:00Z"},
    }
    bundle["evidence"] = [record]
    return bundle


class NBATests(unittest.TestCase):
    def test_missing_objective_recommends_clarification_and_keeps_no_action(self):
        registry = copy.deepcopy(REGISTRY)
        next(item for item in registry["projects"] if item["project_id"] == "project-openstrategist-demo")["objectives"] = []
        pra, sbd = proposal_inputs(registry, LEDGER)
        proposal = run_nba(registry, LEDGER, pra, sbd, PROJECT_ID)
        Draft202012Validator(json.loads(PROPOSAL_SCHEMA.read_text(encoding="utf-8")), format_checker=FormatChecker()).validate(proposal)
        self.assertEqual(proposal["comparison_result"], "objective_clarification_required")
        self.assertEqual(proposal["recommended_option_id"], "clarify-project-objective")
        self.assertIn("no-action", [item["option_id"] for item in proposal["options"]])
        self.assertIsNone(proposal["decision_owner"])
        self.assertIsNone(proposal["decision_record"])
        self.assertIsNone(proposal["execution_authorization"])
        self.assertIsNone(proposal["baseline"]["value"])
        self.assertFalse(any(item["option_type"] == "intervention" for item in proposal["options"]))

    def test_quarantined_project_bundle_withholds_recommendation(self):
        registry = registry_with_objective()
        bundle = signal_bundle(registry)
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "bundle.json"
            path.write_text(json.dumps(bundle), encoding="utf-8")
            ledger = build_ledger([path], project_registry=registry)
        pra, sbd = proposal_inputs(registry, ledger)
        resolution_digest = "d" * 64
        proposal = run_nba(
            registry, ledger, pra, sbd, PROJECT_ID,
            provenance_resolution={
                "resolution_digest": resolution_digest,
                "quarantined_bundle_ids": [bundle["bundle_id"]],
            },
        )

        Draft202012Validator(
            json.loads(PROPOSAL_SCHEMA.read_text(encoding="utf-8")),
            format_checker=FormatChecker(),
        ).validate(proposal)
        self.assertIsNone(proposal["recommended_option_id"])
        self.assertEqual(proposal["comparison_result"], "insufficient_evidence_to_recommend")
        self.assertEqual(proposal["upstream"]["provenance_resolution_digest"], resolution_digest)
        self.assertEqual(proposal["upstream"]["quarantined_bundle_ids"], [bundle["bundle_id"]])
        self.assertTrue(any("Restore and verify the exact original bytes" in item for item in proposal["dependencies"]))

    def test_multiple_objectives_require_decision_specific_selection(self):
        registry = registry_with_objective()
        next(item for item in registry["projects"] if item["project_id"] == "project-openstrategist-demo")["objectives"].append({
            "objective_id": "objective-security", "statement": "Maintain security posture.",
            "target": None, "measurement_method": None, "status": "active",
        })
        pra, sbd = proposal_inputs(registry, LEDGER)
        proposal = run_nba(registry, LEDGER, pra, sbd, PROJECT_ID)
        self.assertEqual(proposal["comparison_result"], "objective_clarification_required")
        self.assertIsNone(proposal["context"]["objective_id"])
        self.assertEqual(proposal["recommended_option_id"], "clarify-project-objective")

    def test_declared_objective_without_bottleneck_recommends_evidence_gathering(self):
        registry = registry_with_objective()
        pra, sbd = proposal_inputs(registry, LEDGER)
        proposal = run_nba(registry, LEDGER, pra, sbd, PROJECT_ID)
        self.assertEqual(proposal["comparison_result"], "recommended_evidence_gathering")
        self.assertEqual(proposal["recommended_option_id"], "gather-objective-linked-evidence")
        self.assertEqual([item["request_id"] for item in proposal["evidence_requests"]], [item["request_id"] for item in sbd["next_evidence_requests"]])
        self.assertEqual(proposal["evidence_requests"][0]["disposition"], "new")
        self.assertEqual(proposal["evidence_requests"][0]["attempt_count"], 1)
        request = proposal["evidence_requests"][0]
        self.assertIn("decision_question", request)
        self.assertTrue(request["source_requirements"][0]["required_fields"])
        gather = next(item for item in proposal["options"] if item["option_id"] == "gather-objective-linked-evidence")
        self.assertIn(request["request_id"], gather["expected_outcome"])
        self.assertTrue(any(item["option_type"] == "no_action" for item in proposal["options"]))
        self.assertIsNone(proposal["decision_owner"])
        self.assertIsNone(proposal["evaluation_plan"]["evidence_owner"])
        self.assertEqual(proposal["evidence_requests"][0]["source_requirements"][0]["actor"], "Accountable project maintainer must be declared before collection.")
        self.assertIn("Accountable project owner must be identified.", proposal["dependencies"])

    def test_no_manual_owner_input_policy_blocks_evidence_gathering_recommendation(self):
        registry = registry_with_objective()
        pra = run_pra(registry, LEDGER, PORTFOLIO, generated_at=AS_OF)
        sbd = run_sbd(registry, LEDGER, pra, PROJECT_ID, manual_owner_input_allowed=False)
        proposal = run_nba(registry, LEDGER, pra, sbd, PROJECT_ID)
        Draft202012Validator(
            json.loads(PROPOSAL_SCHEMA.read_text(encoding="utf-8")),
            format_checker=FormatChecker(),
        ).validate(proposal)
        self.assertEqual(proposal["comparison_result"], "insufficient_evidence_to_recommend")
        self.assertIsNone(proposal["recommended_option_id"])
        self.assertEqual(proposal["evidence_requests"][0]["disposition"], "blocked_by_policy")
        self.assertEqual(
            proposal["evidence_requests"][0]["source_requirements"][0]["access_mode"],
            "not_available_under_current_policy",
        )
        self.assertNotIn(
            "gather-objective-linked-evidence",
            [item["option_id"] for item in proposal["options"]],
        )
        self.assertIn("no manual owner request", proposal["problem_statement"].lower())

    def test_gateway_read_only_collection_allows_evidence_gathering_without_manual_input(self):
        project_id = "project-ai-service-marketplace"
        registry = registry_with_objective(project_id)
        pra = run_pra(registry, LEDGER, PORTFOLIO, generated_at=AS_OF)
        sbd = run_sbd(
            registry,
            LEDGER,
            pra,
            project_id,
            manual_owner_input_allowed=False,
            gateway_app_read_only_allowed=True,
        )
        proposal = run_nba(registry, LEDGER, pra, sbd, project_id)
        Draft202012Validator(
            json.loads(PROPOSAL_SCHEMA.read_text(encoding="utf-8")),
            format_checker=FormatChecker(),
        ).validate(proposal)
        self.assertEqual(proposal["comparison_result"], "recommended_evidence_gathering")
        self.assertEqual(proposal["recommended_option_id"], "gather-objective-linked-evidence")
        request = proposal["evidence_requests"][0]
        self.assertEqual(request["disposition"], "new")
        self.assertEqual(request["source_requirements"][0]["provider"], "github")
        self.assertEqual(request["source_requirements"][0]["access_mode"], "gateway_app_read_only")
        self.assertIn("github:repository:1463819374", request["project_scope"]["source_resource_ids"])

    def test_frozen_cohort_delegation_resolves_owner_without_manual_approval(self):
        project_id = "project-ai-service-marketplace"
        registry = registry_with_objective(project_id)
        pra = run_pra(registry, LEDGER, PORTFOLIO, generated_at=AS_OF)
        sbd = run_sbd(
            registry, LEDGER, pra, project_id,
            manual_owner_input_allowed=False,
            gateway_app_read_only_allowed=True,
        )
        proposal = run_nba(
            registry, LEDGER, pra, sbd, project_id,
            cohort_context=cohort_context_for(project_id),
        )
        self.assertEqual(proposal["decision_owner"], "mojtaba-arvin")
        self.assertEqual(proposal["evaluation_plan"]["evidence_owner"], "mojtaba-arvin")
        self.assertNotIn("Accountable project owner must be identified.", proposal["dependencies"])
        self.assertTrue(any("Measurement Contract" in item for item in proposal["dependencies"]))
        self.assertTrue(any("Decision Record" in item and "Execution Record" in item for item in proposal["dependencies"]))
        self.assertIsNone(proposal["decision_record"])
        self.assertIsNone(proposal["execution_authorization"])
        self.assertIn("frozen Gate 1 cohort", proposal["human_boundary"])
        option_dependencies = [item for option in proposal["options"] for item in option["dependencies"]]
        self.assertNotIn("An accountable human must own the decision.", option_dependencies)
        self.assertNotIn("Any consequential test requires separate explicit authorization.", option_dependencies)

    def test_cohort_owner_resolution_fails_closed_on_repository_mapping_mismatch(self):
        project_id = "project-ai-service-marketplace"
        registry = registry_with_objective(project_id)
        pra = run_pra(registry, LEDGER, PORTFOLIO, generated_at=AS_OF)
        sbd = run_sbd(
            registry, LEDGER, pra, project_id,
            manual_owner_input_allowed=False,
            gateway_app_read_only_allowed=True,
        )
        context = cohort_context_for(project_id)
        context["project"] = copy.deepcopy(context["project"])
        context["project"]["source_resource_id"] = "github:repository:1459775151"
        proposal = run_nba(registry, LEDGER, pra, sbd, project_id, cohort_context=context)
        self.assertIsNone(proposal["decision_owner"])
        self.assertIsNone(proposal["evaluation_plan"]["evidence_owner"])
        self.assertIn("Accountable project owner must be identified.", proposal["dependencies"])

    def test_registered_measurement_contract_owners_are_propagated(self):
        registry = copy.deepcopy(REGISTRY)
        pra, sbd = proposal_inputs(registry, LEDGER)
        proposal = run_nba(registry, LEDGER, pra, sbd, PROJECT_ID)
        self.assertEqual(proposal["decision_owner"], "mojtaba-arvin")
        self.assertEqual(proposal["evaluation_plan"]["evidence_owner"], "mojtaba-arvin")
        self.assertEqual(proposal["evidence_requests"][0]["source_requirements"][0]["actor"], "mojtaba-arvin")
        self.assertNotIn("Accountable project owner must be identified.", proposal["dependencies"])
        self.assertIn("Any consequential action requires separate scoped authorization.", proposal["dependencies"])
        self.assertIsNone(proposal["decision_record"])
        self.assertIsNone(proposal["execution_authorization"])


    def test_decision_owner_must_assign_missing_evidence_owner(self):
        registry = copy.deepcopy(REGISTRY)
        objective = next(item for item in registry["projects"] if item["project_id"] == "project-openstrategist-demo")["objectives"][0]
        conflicting = copy.deepcopy(objective["measurement_contracts"][0])
        conflicting["indicator_id"] = "policy-gate-success-rate-secondary"
        conflicting["evidence_owner"] = "another-evidence-owner"
        objective["measurement_contracts"].append(conflicting)
        pra, sbd = proposal_inputs(registry, LEDGER)
        proposal = run_nba(registry, LEDGER, pra, sbd, PROJECT_ID)
        self.assertEqual(proposal["decision_owner"], "mojtaba-arvin")
        self.assertIsNone(proposal["evaluation_plan"]["evidence_owner"])
        self.assertEqual(
            proposal["evidence_requests"][0]["source_requirements"][0]["actor"],
            "Decision owner mojtaba-arvin must assign an evidence owner before collection.",
        )

    def test_conflicting_measurement_contract_owners_remain_unassigned(self):
        registry = copy.deepcopy(REGISTRY)
        objective = next(item for item in registry["projects"] if item["project_id"] == "project-openstrategist-demo")["objectives"][0]
        conflicting = copy.deepcopy(objective["measurement_contracts"][0])
        conflicting["indicator_id"] = "policy-gate-success-rate-secondary"
        conflicting["decision_owner"] = "another-decision-owner"
        conflicting["evidence_owner"] = "another-evidence-owner"
        objective["measurement_contracts"].append(conflicting)
        pra, sbd = proposal_inputs(registry, LEDGER)
        proposal = run_nba(registry, LEDGER, pra, sbd, PROJECT_ID)
        self.assertIsNone(proposal["decision_owner"])
        self.assertIsNone(proposal["evaluation_plan"]["evidence_owner"])
        self.assertIn("Accountable project owner must be identified.", proposal["dependencies"])
        self.assertIsNone(proposal["decision_record"])
        self.assertIsNone(proposal["execution_authorization"])

    def test_proposed_hypothesis_only_yields_falsification_test_not_intervention(self):
        registry = registry_with_objective()
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "bundle.json"
            path.write_text(json.dumps(signal_bundle(registry)), encoding="utf-8")
            ledger = build_ledger([path], project_registry=registry)
        pra = run_pra(registry, ledger, PORTFOLIO, generated_at=AS_OF)
        sbd = run_sbd(registry, ledger, pra, PROJECT_ID)
        proposal = run_nba(registry, ledger, pra, sbd, PROJECT_ID)
        self.assertEqual(proposal["comparison_result"], "recommended_falsification_test")
        recommended = next(item for item in proposal["options"] if item["option_id"] == proposal["recommended_option_id"])
        self.assertEqual(recommended["option_type"], "falsification_test")
        self.assertEqual(recommended["target_hypothesis_ids"], [sbd["candidates"][0]["hypothesis_id"]])
        self.assertFalse(any(item["option_type"] == "intervention" for item in proposal["options"]))
        self.assertIsNone(proposal["execution_authorization"])

    def test_end_to_end_contradicted_outcome_keeps_no_action_without_intervention(self):
        registry = registry_with_objective()
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "bundle.json"
            path.write_text(json.dumps(signal_bundle(registry)), encoding="utf-8")
            ledger = build_ledger([path], project_registry=registry)
        pra = run_pra(registry, ledger, PORTFOLIO, generated_at=AS_OF)
        sbd = run_sbd(registry, ledger, pra, PROJECT_ID)
        contradicted_outcome = {
            "outcome_id": "outcome:sha256:" + "f" * 64,
            "execution_id": "execution:sha256:" + "e" * 64,
            "classification": "contradicted",
            "evidence_ids": ["evidence-falsification"],
            "limitations": ["The predeclared measure moved opposite to the expected direction."],
        }

        proposal = run_nba(
            registry, ledger, pra, sbd, PROJECT_ID,
            prior_outcomes=[contradicted_outcome],
        )
        Draft202012Validator(
            json.loads(PROPOSAL_SCHEMA.read_text(encoding="utf-8")),
            format_checker=FormatChecker(),
        ).validate(proposal)

        self.assertEqual(len(sbd["candidates"]), 1)
        self.assertEqual(proposal["comparison_result"], "recommended_falsification_test")
        self.assertEqual(proposal["prior_outcomes"], [contradicted_outcome])
        self.assertEqual(proposal["upstream"]["outcome_ids"], [contradicted_outcome["outcome_id"]])
        self.assertIn("no-action", [item["option_id"] for item in proposal["options"]])
        self.assertFalse(any(item["option_type"] == "intervention" for item in proposal["options"]))
        self.assertIsNone(proposal["decision_record"])
        self.assertIsNone(proposal["execution_authorization"])

    def test_proposal_id_is_stable_for_identical_inputs(self):
        registry = copy.deepcopy(REGISTRY)
        pra, sbd = proposal_inputs(registry, LEDGER)
        first = run_nba(registry, LEDGER, pra, sbd, PROJECT_ID)
        second = run_nba(copy.deepcopy(registry), copy.deepcopy(LEDGER), copy.deepcopy(pra), copy.deepcopy(sbd), PROJECT_ID)
        self.assertEqual(first["proposal_id"], second["proposal_id"])
        self.assertEqual(first["options"], second["options"])

    def test_prior_outcomes_are_linked_to_the_proposal_and_upstream(self):
        registry = copy.deepcopy(REGISTRY)
        pra, sbd = proposal_inputs(registry, LEDGER)
        prior = [{
            "outcome_id": "outcome:sha256:" + "a" * 64,
            "execution_id": "execution:sha256:" + "b" * 64,
            "classification": "inconclusive", "evidence_ids": ["evidence-prior"],
            "limitations": ["No attributable measurement was available."],
        }]
        proposal = run_nba(registry, LEDGER, pra, sbd, PROJECT_ID, prior_outcomes=prior)
        self.assertEqual(proposal["prior_outcomes"], prior)
        self.assertEqual(proposal["upstream"]["outcome_ids"], [prior[0]["outcome_id"]])

    def test_mismatched_upstream_run_is_rejected(self):
        registry = copy.deepcopy(REGISTRY)
        pra, sbd = proposal_inputs(registry, LEDGER)
        sbd["inputs"]["pra_run_id"] = "pra:sha256:" + "0" * 64
        with self.assertRaisesRegex(ValueError, "different PRA run"):
            run_nba(registry, LEDGER, pra, sbd, PROJECT_ID)



    def test_incomparable_conflicting_hypotheses_do_not_select_an_intervention(self):
        registry = registry_with_objective()
        bundle = signal_bundle(registry)
        second = copy.deepcopy(bundle["evidence"][0])
        second["evidence_id"] = "evidence-nba-conflict"
        second["payload"] = copy.deepcopy(second["payload"])
        second["payload"]["symptom"] = "A separate pilot cohort encounters a different setup failure."
        second["payload"]["proposed_constraint"] = "A different prerequisite blocks the workflow."
        second["payload"]["causal_mechanism"] = "The second prerequisite may independently block task completion."
        second["payload"]["predicted_implication"] = "A separate guided path may improve completion if this mechanism is material."
        second["payload"]["decision_implication"] = "Test this separate mechanism before considering an intervention."
        second["payload"]["falsification_test"]["weakens_if"] = "The second cohort completes the workflow without the prerequisite."
        second["payload"]["falsification_test"]["strengthens_if"] = "The second cohort remains blocked until the prerequisite is supplied."
        bundle["evidence"].append(second)

        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "bundle.json"
            path.write_text(json.dumps(bundle), encoding="utf-8")
            ledger = build_ledger([path], project_registry=registry)
        pra = run_pra(registry, ledger, PORTFOLIO, generated_at=AS_OF)
        sbd = run_sbd(registry, ledger, pra, PROJECT_ID)
        proposal = run_nba(registry, ledger, pra, sbd, PROJECT_ID)

        self.assertEqual(len(sbd["candidates"]), 2)
        self.assertEqual(sbd["comparison"]["result"], "insufficient_evidence_to_rank")
        self.assertEqual(proposal["comparison_result"], "insufficient_evidence_to_recommend")
        self.assertIsNone(proposal["recommended_option_id"])
        self.assertTrue(any(item["option_type"] == "gather_evidence" for item in proposal["options"]))
        self.assertTrue(any(item["option_type"] == "no_action" for item in proposal["options"]))
        self.assertFalse(any(item["option_type"] == "intervention" for item in proposal["options"]))
        self.assertIsNone(proposal["decision_record"])
        self.assertIsNone(proposal["execution_authorization"])


    def test_prior_proposal_history_loader_accepts_json_array(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "prior-proposals.json"
            path.write_text(json.dumps([{"project_id": PROJECT_ID, "evidence_requests": []}]), encoding="utf-8")
            self.assertEqual(_load_prior_proposals(path)[0]["project_id"], PROJECT_ID)

    def test_repeated_evidence_request_terminates_without_new_qualifying_signal(self):
        registry = registry_with_objective()
        pra, sbd = proposal_inputs(registry, LEDGER)
        first = run_nba(registry, LEDGER, pra, sbd, PROJECT_ID)
        second = run_nba(registry, LEDGER, pra, sbd, PROJECT_ID, prior_proposals=[first])

        self.assertEqual(first["evidence_requests"][0]["disposition"], "new")
        self.assertEqual(second["evidence_requests"][0]["disposition"], "terminal_no_new_qualifying_evidence")
        self.assertEqual(second["evidence_requests"][0]["attempt_count"], 2)
        self.assertEqual(second["comparison_result"], "terminal_repeated_evidence_request")
        self.assertIsNone(second["recommended_option_id"])
        self.assertFalse(any(item["option_id"] == "gather-objective-linked-evidence" for item in second["options"]))
        self.assertTrue(any(item["option_id"] == "no-action" for item in second["options"]))
        self.assertEqual(second["upstream"]["ledger_digest"], first["upstream"]["ledger_digest"])

    def test_rejected_signal_does_not_reset_repeated_evidence_request(self):
        registry = registry_with_objective()
        bundle = signal_bundle(registry)
        del bundle["evidence"][0]["payload"]["falsification_test"]
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "bundle.json"
            path.write_text(json.dumps(bundle), encoding="utf-8")
            ledger = build_ledger([path], project_registry=registry)
        pra = run_pra(registry, ledger, PORTFOLIO, generated_at=AS_OF)
        sbd = run_sbd(registry, ledger, pra, PROJECT_ID)
        first = run_nba(registry, ledger, pra, sbd, PROJECT_ID)
        second = run_nba(registry, ledger, pra, sbd, PROJECT_ID, prior_proposals=[first])

        self.assertEqual(sbd["candidates"], [])
        self.assertEqual(first["upstream"]["bottleneck_signal_evidence_ids"], [])
        self.assertEqual(second["evidence_requests"][0]["disposition"], "terminal_no_new_qualifying_evidence")
        self.assertEqual(second["comparison_result"], "terminal_repeated_evidence_request")

    def test_independent_source_support_does_not_promote_a_proposed_hypothesis(self):
        registry = registry_with_objective()
        associated_source_ids = {
            association["source_resource_id"]
            for association in registry["associations"]
            if association["state"] == "active"
        }
        independent = next(
            item for item in registry["source_resources"]
            if item["source_resource_id"] not in associated_source_ids
        )
        association = copy.deepcopy(next(item for item in registry["associations"] if item["source_resource_id"] == "github:repository:1484734686"))
        association["association_id"] = "association-nba-independent-source-fixture"
        association["source_resource_id"] = independent["source_resource_id"]
        association["effective_from"] = "2026-12-01T00:00:00Z"
        association["provenance"]["reference"] = "test-fixture:independent-source"
        association["provenance"]["recorded_at"] = "2026-12-01T00:00:00Z"
        registry["associations"].append(association)

        bundle = signal_bundle(registry)
        signal = bundle["evidence"][0]
        signal["payload"]["supporting_evidence_ids"] = ["evidence-nba-independent"]
        signal["payload"]["supporting_evidence_claims"] = {
            "evidence-nba-independent": "An independent source observation records a completed setup-related change."
        }
        second = copy.deepcopy(signal)
        second["evidence_id"] = "evidence-nba-independent"
        second["source"]["resource_id"] = independent["immutable_id"]
        second["source"]["object_id"] = "679"
        second["evidence_class"] = "source_observed"
        second["observation_type"] = "pull_request.merged"
        second["provenance"]["capture_method"] = "api_snapshot"
        second["payload"] = {
            "state": "merged", "number": 679, "base_branch": "main",
            "merged_at": "2026-12-10T10:00:00Z",
            "title": "Document pilot setup prerequisites",
        }
        bundle["evidence"].append(second)

        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "bundle.json"
            path.write_text(json.dumps(bundle), encoding="utf-8")
            ledger = build_ledger([path], project_registry=registry)
        pra = run_pra(registry, ledger, PORTFOLIO, generated_at=AS_OF)
        sbd = run_sbd(registry, ledger, pra, PROJECT_ID)
        proposal = run_nba(registry, ledger, pra, sbd, PROJECT_ID)

        candidate = sbd["candidates"][0]
        self.assertEqual(candidate["status"], "proposed")
        self.assertEqual(
            {item["evidence_id"] for item in candidate["supporting_evidence"]},
            {"evidence-nba-signal", "evidence-nba-independent"},
        )
        self.assertEqual(
            {item["source_resource_id"] for item in candidate["supporting_evidence"]},
            {next(item for item in registry["associations"] if item["source_resource_id"] == "github:repository:1484734686")["source_resource_id"], independent["source_resource_id"]},
        )
        self.assertEqual(proposal["comparison_result"], "recommended_falsification_test")
        self.assertFalse(any(item["option_type"] == "intervention" for item in proposal["options"]))
        self.assertIsNone(proposal["execution_authorization"])

    def test_model_inferred_only_evidence_remains_a_retrieval_hint(self):
        registry = registry_with_objective()
        bundle = signal_bundle(registry)
        record = bundle["evidence"][0]
        record["evidence_class"] = "model_inferred"
        record["provenance"]["capture_method"] = "model_generation"
        record["payload"] = {
            "model_provider": "fixture", "model_name": "fixture-model", "model_version": "1",
            "prompt_version": "1", "input_evidence_ids": [], "uncertainty": "high",
            "falsification_test": "require independent source observation",
        }

        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "bundle.json"
            path.write_text(json.dumps(bundle), encoding="utf-8")
            ledger = build_ledger([path], project_registry=registry)
        pra = run_pra(registry, ledger, PORTFOLIO, generated_at=AS_OF)
        sbd = run_sbd(registry, ledger, pra, PROJECT_ID)
        proposal = run_nba(registry, ledger, pra, sbd, PROJECT_ID)

        self.assertEqual(sbd["candidates"], [])
        self.assertEqual(sbd["model_inference_hints"][0]["evidence_id"], "evidence-nba-signal")
        self.assertEqual(proposal["comparison_result"], "recommended_evidence_gathering")
        self.assertEqual(proposal["recommended_option_id"], "gather-objective-linked-evidence")
        self.assertFalse(any(item["option_type"] == "intervention" for item in proposal["options"]))
        self.assertIsNone(proposal["execution_authorization"])



class SchemaDiagnosticTests(unittest.TestCase):
    def test_validation_error_includes_instance_and_schema_paths(self):
        with tempfile.TemporaryDirectory() as temporary:
            schema_path = Path(temporary) / "schema.json"
            schema_path.write_text(json.dumps({
                "type": "object",
                "additionalProperties": False,
                "properties": {"allowed": {"type": "string"}},
            }), encoding="utf-8")
            with self.assertRaisesRegex(NBAError, r"at \$ \(schema additionalProperties\)"):
                _validate({"unexpected": "value"}, schema_path, "Decision Proposal")


class CompletedDecisionFeedbackTests(unittest.TestCase):
    def test_completed_no_action_falsification_decision_is_not_recommended_again(self):
        registry = registry_with_objective()
        bundle = signal_bundle(registry)
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "bundle.json"
            path.write_text(json.dumps(bundle), encoding="utf-8")
            ledger = build_ledger([path], project_registry=registry)
        pra = run_pra(registry, ledger, PORTFOLIO, generated_at=AS_OF)
        sbd = run_sbd(registry, ledger, pra, PROJECT_ID)
        self.assertEqual(len(sbd["candidates"]), 1)
        hypothesis_id = sbd["candidates"][0]["hypothesis_id"]

        proposal = run_nba(
            registry, ledger, pra, sbd, PROJECT_ID,
            prior_decisions=[{
                "decision_id": "decision:completed-falsification-test",
                "project_id": PROJECT_ID,
                "disposition": "no_action",
                "override_of": "decision:accepted-falsification-test",
                "completed_hypothesis_ids": [hypothesis_id],
            }],
        )

        self.assertEqual(proposal["comparison_result"], "terminal_completed_falsification_test")
        self.assertIsNone(proposal["recommended_option_id"])
        self.assertEqual(proposal["upstream"]["prior_decision_ids"], ["decision:completed-falsification-test"])
        self.assertFalse(any(item["option_type"] == "falsification_test" for item in proposal["options"]))
        self.assertFalse(any(item["option_type"] == "intervention" for item in proposal["options"]))
        self.assertTrue(any(item["option_id"] == "no-action" for item in proposal["options"]))

if __name__ == "__main__":
    unittest.main()
