# ADR-0007: Separate recommendation, commitment, authorization, execution, and outcome

- Status: Accepted for initial product behavior.
- Date: 2026-12-07

## Context

Analysis, recommendation, human decision, permission to act, executed change, and observed outcome are distinct events with different risk and accountability. An agent must not infer authority from its ability to recommend or from a human accepting a proposal.

## Options

1. Let the model decide and execute.
2. Require human approval for every analytical step.
3. Automate evidence/analysis while retaining explicit human commitment and separate scoped execution authorization.

## Decision

Initial behavior is read-only. The engine may collect, normalize, calculate deterministic metrics, generate hypotheses, and propose actions. A proposal does not commit strategy or authorize execution. Consequential and low-reversibility decisions remain with the accountable human. Any later execution requires explicit scoped authorization, audit, and a separate execution record.

The protocol keeps five objects separate:
1. Decision Proposal — immutable, versioned recommendation.
2. Decision Record — accountable human disposition, including accepted, modified, rejected, deferred, no-action, and not-reviewed.
3. Execution Authorization — explicit, scoped, time-bounded, revocable permission; acceptance alone is insufficient.
4. Execution Record — what actually happened, including partial/failed/rolled-back results.
5. Outcome Record — observed results, attribution limits, and evaluation classification.

## Rationale

Routine evidence processing remains efficient while consequential authority stays accountable. Oversight must be meaningful, not a nominal veto after irreversible action. Recording no-action, override, dissent, rejection, deferral, and missed review prevents the system from treating non-response as consent or success.

## Consequences

- Decision owner, rationale, rejected alternatives, dissent/override, and review trigger are recorded.
- A modified recommendation creates a new proposal version; the original is preserved.
- A not-reviewed proposal has no human decision and no execution authorization.
- A human decision to take no action is explicit and distinct from not reviewing.
- Baselines/counterfactuals do not alone prove causality; outcome evaluation uses evidence-supported contribution unless stronger identification is justified.
- Missed evaluation review is missing evidence, not success.
- Initial product needs no repository write permission.

The machine-readable [Decision Record schema](../../schemas/decision-record.schema.json) and representative [decision fixtures](../../examples/decision-records/) define the human disposition contract.

## Rejected alternatives

Autonomous strategic commitment exceeds the initial trust boundary. Human approval of every deterministic fact/metric adds friction without improving verification. Treating accepted proposals as execution permission would conflate accountability and technical authorization.

## Validation

Issue #15 defines the state model, record schema, outcome classifications, and worked examples. Any future write adapter requires separate security review, least-privilege design, explicit authorization, audit, and rollback/compensation planning where feasible.
