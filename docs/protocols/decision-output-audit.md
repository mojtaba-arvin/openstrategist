# Decision output traceability audit

The final projection is not accepted merely because PRA, SBD, and NBA each pass their component tests. The decision output audit checks the complete evidence-to-claim-to-hypothesis-to-option chain.

## Contract

The audit is emitted as decision_output_audit in the processing projection and validated against schemas/decision-output-audit-v1.schema.json.

- PRA dimensions: every referenced evidence ID must resolve in the same Evidence Ledger. A consequential claim without source evidence must carry an explicit assumption, model_inference, or unknown support label.
- Decision Claim Manifest: claim IDs are unique; evidence references resolve; blocked claims are not treated as supported; claims without evidence require an explicit non-evidence label.
- SBD candidates: each proposed hypothesis has supporting evidence; support and contradiction references resolve and preserve evidence class and project attribution; observed causal edges have evidence IDs; hypothesized/model-inferred edges remain explicitly labeled; competing explanations, uncertainty, and falsification criteria are present.
- NBA proposals: upstream and option evidence references resolve; target hypothesis IDs refer to candidates for the same project; recommended option IDs resolve; options retain rationale, expected mechanism/outcome, risks, and stop conditions.
- No-hypothesis behavior: a project with no SBD candidate must retain a no_action option. It may request discriminating evidence or defer, but it cannot expose an intervention, reversible experiment, or falsification test without a defensible hypothesis.
- Human boundary: a proposal is not an execution authorization. A non-null execution_authorization must contain an explicit authorization identity, author, timestamp, scope, and action.

The audit is deterministic and read-only. It does not repair missing evidence, infer attribution, convert blocked claims into assumptions, or authorize an action. Any unresolved reference or unlabeled consequential claim produces status failed with a path-specific issue code. A failed audit remains visible in the projection; it is not silently discarded.

## Interpretation

- passed: all inspected references resolve and all claims are evidence-backed or explicitly labeled.
- failed: at least one evidence reference, attribution, hypothesis link, option link, claim label, or no-action guard is invalid.

The summary reports the number of inspected PRA dimensions, decision claims, SBD candidates, NBA proposals, evidence references, unresolved references, unlabeled claims, and blocked claims. The full evidence payload is not copied into the audit report.
