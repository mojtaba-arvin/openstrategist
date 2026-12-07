# Protocol 3: Next Best Action and Decision Evaluation

## Purpose
Turn sufficiently supported bottleneck hypotheses into bounded Decision Proposals and evaluate what happened. A recommendation is not a decision, authorization, or execution record.

## Inputs
Project Reality Assessment; bottleneck hypotheses with evidence and falsification tests; objectives/constraints/decision owner/history; Evidence Bundle and protocol version.

## Candidate action design
For each action record target bottleneck and expected mechanism; intended outcome and indicators; alternatives including no action; cost/effort/dependencies/risks/reversibility; preconditions/evidence gaps; benefits/adverse effects; decision owner and authorization level. Compare options transparently; do not hide value judgments in a composite score.

## Decision Proposal
Include problem and evidence references; hypothesis and expected mechanism; recommended action and rejected alternatives; expected outcome/indicators/baseline; counterfactual/comparison plan and limits; predeclared evaluation horizon; cost/risk/reversibility/dependencies/owner; conditions that invalidate or change proposal.

## Separate states
1. **Recommendation** — generated proposal; no authority implied.
2. **Decision** — accountable human accepts, modifies, rejects, or defers; no execution implied.
3. **Authorization** — explicit scoped permission; may be absent.
4. **Execution** — observed action and audit evidence; may fail or be partial.
5. **Outcome** — result evidence, including null/negative/ambiguous.

Initial OpenStrategist is read-only: it proposes and records human decisions, not strategic commitments or repository writes.

## Evaluation
Capture baseline and comparison plan before action. Record evaluation horizon/review trigger. Collect outcome evidence under same provenance rules. Classify supported contribution, unsupported, contradicted, inconclusive, or not attributable. Evaluate decision-process quality separately from project outcome. Preserve no-action, overridden, modified, rejected, deferred, and unreviewed cases. Missed review is missing evidence, not success.

Baseline/counterfactual do not alone establish causality. Say "evidence-supported contribution" unless stronger identification is justified. Consider matched comparisons, multiple baselines, or contribution analysis where appropriate.

## Outputs
Decision Proposal; human Decision Record; Authorization if applicable; Execution observation if applicable; Outcome/evaluation record with attribution limits; protocol learning record including failures/rejections.

## Safeguards
Consequential or low-reversibility actions require explicit human commitment. Future execution requires separate authorization/security design, preview, audit, idempotency, and rollback/compensation where feasible. Positive project outcome is not automatically attributed to OpenStrategist.
