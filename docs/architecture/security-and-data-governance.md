# Security and data governance

## Trust boundaries
User/workspace identity; provider authorization/source connection; collector runtime/local filesystem; imported Evidence Bundle; future webhook ingress/workers; strategic reasoning/model provider; human decision owner and future execution adapter. Data crossing a boundary is untrusted until validated. Structural/provenance checks do not establish semantic truth.

## Credential separation
The GitHub App described in `AGENTS.md` and `.github/agent-capabilities.md` supports repository automation. It is not automatically the product GitHub App customers use to connect repositories. A product connector needs its own identity, registration/installation model, permission manifest, webhook secret lifecycle, callback endpoint, privacy policy, and revocation behavior. Do not reuse the automation App by assumption or expose its private key to product workloads.

For local collection, prefer user-controlled supported authentication and read-only least privilege. Never commit tokens, private keys, or authorization headers. Do not log secrets or private repository payloads by default.

## Least privilege
Request only permissions needed by declared evidence types; scope installations to selected repositories; separate read from future write permissions; re-check authorization on lifecycle transitions. Revocation/downgrade stops collection and marks coverage unavailable rather than silently reusing stale credentials.

## Tenant isolation (future server)
Before hosted private evidence, every project, connection, bundle, assessment, and export must have explicit workspace ownership. Enforce authorization at service and storage boundaries, not only UI filtering. Background jobs carry tenant context; object storage and signed URLs cannot cross tenants. Test cross-tenant read/write and confused-deputy cases. These are future requirements, not claims that isolation currently exists.

## Minimization, privacy, retention
Collect only fields needed by a declared protocol. Private repository content, issue text, identities, customer data, and operational payloads may be sensitive. Default to metadata/bounded excerpts; avoid source code or secrets absent a justified use case and policy. Define purpose/consent, visibility, retention/deletion, export, redaction/correction, backup deletion propagation, residency, and subprocessors. Local export is explicit and never uploads implicitly.

## Webhook integrity
Validate HMAC-SHA256 against the raw request body and configured secret before parsing/trusting fields. Compare safely, reject invalid requests, rotate secrets through a documented lifecycle. Delivery IDs support idempotency. HMAC is shared-secret integrity/authentication, not public-key non-repudiation or semantic validation.

## Model/provider boundary
Send minimum evidence needed. Record model/provider/version and policy/prompt version where available. Model output remains inferred content with evidence references and uncertainty; it cannot overwrite source evidence or approve its own claims. Make provider retention/training settings explicit before sending private evidence.

## Future execution safety
Initial product is read-only. Future write/action adapters require scoped resource allowlists, human authorization for consequential/low-reversibility actions, idempotency/audit, preview/dry-run, rollback/compensation where feasible, revocation and budgets, and no use of automation credentials to bypass repository governance.
