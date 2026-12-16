# Bounded semantic-context privacy contract

Status: Proposed for review under Issue #170.

## Purpose

Add decision-relevant context to repository evidence without turning the collector into a store of source conversations. The first implementation must remain read-only, deterministic, locally testable, and disabled for any source field that has not been explicitly approved here.

This contract covers issue and pull-request context only. It does not authorize collection of commit messages or patches, source code, workflow logs, artifacts, check annotations, user profiles, secrets, or private repository content outside the caller's existing read authorization.

## Data classes and default handling

| Source field or value | Default handling | May enter a persisted Evidence Bundle? |
| --- | --- | --- |
| Immutable repository ID, immutable issue/PR ID and number, source URL, timestamps, state, labels, draft/merged flags | Normalize and retain as source-observed metadata | Yes, under the existing Evidence Bundle allowlist |
| Issue/PR title, body, comments, review text, author identity, assignee identity | Do not fetch in the default collector; if a separately approved local-only processor receives them, treat them as transient sensitive input | No |
| Derived categorical feature from transient text | Emit only if its extractor, vocabulary, confidence/abstention rule, source span locator, and version are registered and tested | Yes, as deterministic-derived evidence, never as source-observed text |
| Model-generated interpretation | Keep outside the canonical source evidence path; label as model-inferred with model/version, prompt version, input evidence IDs, uncertainty, alternatives, and falsification test | Only under the existing model-inferred contract; never relabel as source-observed |
| Credentials, tokens, private keys, authorization headers, secrets, or personal profile fields | Reject; do not log matched values | Never |

The collector remains metadata-only until an implementation PR explicitly opts into one approved field and passes the privacy gate. Merely adding a normalizer allowlist is not approval to fetch a new endpoint or field.

## Processing boundary

1. **Default deny.** Source free text is not requested by the collector. No new endpoint, permission, or source field is enabled by this document.
2. **Local-only first.** Any future semantic processor receives an explicitly supplied, bounded input file or in-memory value. It must not upload content to a hosted model, external service, Gateway Issue, Actions log, artifact, or telemetry sink.
3. **Ephemeral input.** Raw text must not be written to disk, cache, workflow output, exception text, debug logs, or test snapshots. The processor must not retain it after producing the minimized result.
4. **Deterministic extraction first.** The first approved extractor should use a versioned, deterministic vocabulary/rule set. A model may not manufacture a source observation or silently convert an inference into a fact.
5. **No content echo.** Output, diagnostics, and errors contain only approved categorical values, stable source locators, and bounded numeric metadata. They must never contain source text or excerpts.
6. **No automatic causal promotion.** A derived category is a signal candidate, not a causal finding. SBD must still require objective linkage, supporting and contradicting evidence, alternative explanations, freshness, uncertainty, and a falsification test.
7. **No inference from missing data.** Missing, inaccessible, redacted, ambiguous, or rejected context remains unknown/unavailable; it is not a negative signal.

## Required record shape for a future approved extractor

A deterministic-derived record must conform to the existing Evidence Bundle contract and include:

- immutable source repository and issue/PR resource IDs;
- exact source locator and source-observed timestamp;
- evidence class deterministic_derived;
- stable method ID and method version;
- input evidence IDs referencing the retained source-observed metadata record;
- a closed, versioned categorical output vocabulary;
- an explicit extraction disposition (matched, no_match, ambiguous, or rejected);
- a source-span locator expressed as offsets into the transient input, not a retained excerpt;
- a digest of the canonical minimized output, not a digest presented as proof of semantic truth;
- project/objective attribution validated against the registry before the record can affect PRA or SBD.

The schema and validator must reject unknown output categories, unregistered extractor versions, missing immutable source IDs, dangling input evidence IDs, invalid source locators, and any free-text output property.

## Redaction and rejection requirements

Before any approved input is processed, the implementation must:

- enforce a strict byte and character limit;
- normalize Unicode without changing source identity;
- reject binary, malformed, or unexpected input shapes;
- detect and reject likely credentials and secret material without echoing the match;
- reject email addresses, phone numbers, access tokens, private-key blocks, and other direct identifiers unless a separate reviewed purpose explicitly requires them;
- avoid retaining usernames, display names, avatars, or profile URLs;
- ensure redaction is applied before extraction and that the extractor cannot access the unredacted value after the redaction boundary;
- record only a bounded rejection code and source locator.

A redaction failure is a rejection, not permission to pass the original input through.

## Retention, access, and audit

- Raw source text has zero persistence and zero artifact retention in the first version.
- Minimized derived records follow the canonical Evidence Ledger retention and append-only correction rules.
- Source access remains read-only and uses the caller's existing authorization; no new token, credential, permission, or cross-repository writer is introduced.
- Audit records identify the extractor version, source locator, input evidence IDs, redaction policy version, disposition, and output digest. They do not contain raw text or redacted excerpts.
- Deletion or revocation of a source must not be hidden by a derived record; preserve the source's availability/revocation state and mark dependent derivations unusable where policy requires.
- Any future persistent raw-text mode, hosted processing, external model call, or private-source semantic collection requires a separate ADR and explicit security/privacy review.

## Acceptance gate before enabling any new source field

- [ ] A separate implementation PR declares the exact source endpoint and field allowlist.
- [ ] A privacy review records data purpose, sensitivity, source visibility, access scope, and abuse cases.
- [ ] Unit and adversarial tests prove raw text never appears in bundle JSON, logs, exceptions, artifacts, snapshots, or audit records.
- [ ] Tests cover secrets/PII rejection, Unicode, oversized input, malformed payloads, redaction failure, ambiguous matches, and unknown categories.
- [ ] Provenance, immutable IDs, source locators, timestamps, project attribution, and evidence references validate against the canonical contracts.
- [ ] Stale, contradictory, incomplete, unavailable, and missing evidence remain distinct.
- [ ] Deterministic replay produces identical minimized output for identical frozen input and extractor version.
- [ ] Exact-head full tests, privacy audit, and full-corpus replay pass before the source field is enabled.
- [ ] Documentation clearly distinguishes source-observed metadata, deterministic-derived categories, and model inference.

## Explicit non-goals

This contract does not authorize collecting or persisting raw issue/PR bodies, comments, review text, commit messages, patches, logs, artifacts, source code, user profiles, secrets, customer analytics, or production telemetry. It does not authorize a live pilot action or establish customer value, adoption, revenue, reliability, or causal impact.
