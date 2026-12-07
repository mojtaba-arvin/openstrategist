# Protocol 1: Project Reality Assessment

## Purpose
Produce a traceable, uncertainty-aware description of what is known about a Strategic Project across the five dimensions defined by the strategy. This is not a universal health score or automated verdict.

## Inputs
Strategic Project identity, objectives, constraints, lifecycle stage; versioned Evidence Bundle and collection window; source connections, coverage, freshness, provenance; human context and labeled assumptions; protocol version/configuration.

## Procedure
1. Establish project boundary, linked resources, assessment window, and decision context.
2. For each dimension record available, partial, unavailable, not-collected, and not-applicable evidence.
3. Separate source-observed, external-observed, deterministic-derived, human-reported, and model-inferred material.
4. Summarize supported observations, contradictions, assumptions, and unknowns without collapsing them into one score.
5. Check freshness, attribution, shared resources, permissions, and mapping uncertainty.
6. Generate findings; each references evidence IDs or is labeled assumption/hypothesis.
7. Identify additional evidence that could materially change the assessment.
8. Record collection gaps, selection effects, and claims the data cannot support.

## Evidence support labels
Evidence-backed; Partially evidenced; External assumption; Unknown; Contradicted. These describe support, not project health or severity. Coverage and freshness are separate.

## Outputs
Per-dimension evidence table; findings with references/support labels; contradictions/alternatives; coverage/freshness report; explicit unknowns and evidence requests; reproducibility metadata (bundle ID, protocol version, config, run time).

## Safeguards
No evidence is not a negative finding. Repository activity alone cannot establish adoption, value, production reliability, or sustainability. Model text is not source evidence. Conflicts remain visible. No strategic commitment or execution occurs.

## Falsification and limitations
A finding is weakened/rejected if evidence is invalid, misattributed, outside the time window, contradicted by stronger evidence, or fails its test. Assessment quality depends on source coverage and project mapping; the protocol cannot recover uncollected information.

## Worked cases required
Implementation must include an early-stage project, an active project, and sparse external evidence. Missing adoption data remains Unknown/Evidence Gap, not a negative score.
