# ADR-0007: Separate recommendation, commitment, authorization, and execution

- Status: Accepted for initial product behavior.
- Date: 2026-12-07

## Context
Analysis, recommendation, human decision, permission to act, and executed change are distinct events with different risk/accountability. An agent must not infer authority from its ability to recommend.

## Options
1. Let model decide and execute.
2. Require human approval for every analytical step.
3. Automate evidence/analysis while retaining explicit human commitment and scoped execution authorization.

## Decision
Initial behavior is read-only. The engine may collect, normalize, calculate deterministic metrics, generate hypotheses, and propose actions. A proposal does not commit strategy or authorize execution. Consequential and low-reversibility decisions remain with the accountable human. Any later execution requires explicit scoped authorization and audit.

## Rationale
Routine evidence processing remains efficient while consequential authority stays accountable. Oversight must be meaningful, not a nominal veto after irreversible action.

## Consequences
Proposal, Decision, Authorization, Execution, and Outcome are separate records. Preserve accepted, modified, rejected, deferred, and no-action dispositions. Record owner, rationale, rejected alternatives, and review trigger. Initial product needs no repository write permission.

## Rejected alternatives
Autonomous strategic commitment exceeds the initial trust boundary. Human approval of every deterministic fact/metric adds friction without improving verification.

## Validation
Issue #15 defines state model and examples. Any future write adapter requires separate security review and explicit authorization.
