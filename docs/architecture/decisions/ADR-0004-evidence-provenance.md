# ADR-0004: Separate provenance, integrity, and truth

- Status: Accepted.
- Date: 2026-12-07

## Context
An observation can originate from a trusted provider yet be incomplete, stale, misattributed, or semantically insufficient. Webhook HMAC and payload hashes are often overstated as proof.

## Options
1. Treat provider origin/signature as proof of truth.
2. Track provenance/integrity while separately evaluating semantic support and coverage.
3. Build a cryptographic append-only ledger and external anchoring immediately.

## Decision
Track acquisition method, source identity, integrity mechanism, timestamps, coverage, and normalizer version. Assess semantic support separately. Verified shared-secret HMAC means payload integrity relative to the configured secret; it is not public non-repudiation or proof of project truth. Use digests for change detection. Defer externally anchored checkpoints until a threat model requires them.

## Consequences
Provenance and evidence quality are separate. Reconstructed state is not a received event. A local hash chain is not claimed to resist privileged database rewriting. Unknown/incomplete coverage remains visible.

## Rejected alternatives
Provider-origin-as-truth conflates authenticity and semantics. Immediate anchoring adds complexity without a demonstrated threat model.

## Validation
Issue #10 defines the contract; Issue #11 defines ingestion provenance/reconciliation. Revisit if tamper-evidence becomes a product guarantee.
