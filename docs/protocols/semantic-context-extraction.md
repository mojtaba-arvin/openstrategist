# Semantic-context snapshots and evidence requests v1

## Purpose and input boundary

This module turns an explicitly submitted, structured human observation into a minimized, source-located semantic-context snapshot. It does not collect or parse GitHub Issue/PR bodies, comments, review text, commit messages, patches, logs, artifacts, source code, profiles, or credentials. The GitHub collector remains metadata-only.

The only accepted input is the versioned observation contract in schemas/human-observation-v1.schema.json, stored under data/human-observations. The observation must identify a registered project and objective, an authorized evidence owner, an observation window, bounded symptom/effect statements, alternatives, a falsification test, and supporting/contradicting source locators.

## Extraction and provenance

The extractor validates the observation against the human-observation schema and project registry, then resolves each declared evidence ID and source locator against the canonical Evidence Ledger. A reference resource ID may be the canonical registry ID or its provider-immutable ID; the latter is mapped only when it uniquely matches a source declared by the observation. It keeps declared IDs distinct from exact-locator matches that were not declared by the owner. It does not silently promote a locator match into an owner-declared supporting or contradicting ID.

Each reference records its resolution method, status, project attribution, and freshness state. Ambiguous, unmatched, unattributed, stale, and not-assessed records remain explicit. A partial observation generates a versioned objective-specific evidence request; unchanged requests are not repeated as new evidence. Only a complete snapshot can produce a registry addition, and the snapshot remains a human-declared context record rather than a causal finding.

## Privacy

The output is minimized and versioned. Raw source text is never fetched or persisted by this module. Secret patterns reject the observation without echoing matched values. Email addresses, phone numbers, and IP addresses are redacted from the selected structured free-text fields before the snapshot is built. The output records only redacted-field names and counts, not the matched values.

The privacy audit enumerates every retained source field and the fields excluded from output; some excluded attestation/version fields are still validated before extraction. Included fields cover the project/objective and observation identity, capture window, author role (never actor ID), declared privacy purpose, registered source-resource IDs, dimension and bounded symptom/effect statements, hypothesis context and uncertainty levels, assumptions/limitations, alternatives, falsification criteria, and supporting/contradicting references and Evidence IDs. Excluded fields include author actor IDs, falsification-test owner identifiers, capture method and unused target window, raw Issue/PR bodies, comments and review text, commit messages, patches, logs, workflow artifacts, check annotations, source code, user profiles, credentials, and raw source payload/text. The test suite asserts that the included and excluded field sets remain disjoint. It retains only the project/objective context, bounded human-declared statements, alternatives, falsification criteria, source locators, evidence IDs, attribution, the immutable ledger freshness state, the derived freshness assessment and policy version, and a deterministic content digest. Derived freshness uses scripts.freshness.assess_record_freshness at the same assessment_at as PRA/SBD; it never rewrites the ledger record.

## Invocation and tests

The extraction function is scripts.semantic_context.extract_semantic_context(root, project_registry, evidence_ledger, assessment_at). It returns a report conforming to the semantic-context extraction, snapshot, and evidence-request schemas. It does not append to the Evidence Ledger, persist changes to the source project registry, infer a bottleneck, authorize an action, or persist the report automatically. A complete snapshot may add its minimal summary only to the in-memory registry copy used by that projection; partial snapshots are never added.

Run the complete contract tests with:

    python3 -m unittest discover -s tests -v

The current OpenStrategist owner observation is accepted and complete: all four source locators are scoped to repository `1484734686`, match the owner-declared Evidence IDs, and resolve as project-specific/current at the projection assessment time. The generated semantic-context snapshot emits no evidence request. This resolves the prior unmatched locator using the explicit owner-declared Evidence IDs and exact source locators; no ambiguous source is auto-selected. Stale or unassessed records still generate refresh requests.
