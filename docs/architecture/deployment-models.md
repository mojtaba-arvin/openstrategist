# Deployment models

## Shared core
Local-first, self-hosted, and hosted modes share domain model, Evidence Bundle contract, protocol definitions, and deterministic projection semantics. They are deployment profiles, not separate products.

## Local-first (first)
CLI/SDK collector and protocol runner; local Evidence Bundle files and optional local index; user-controlled credentials and explicit source selection; no always-on service or implicit upload. This is the initial validation target.

## Self-hosted (deferred)
Operator-managed service, database, worker, and object storage. Customer-configured product GitHub App and webhook URL, or CLI/Actions collection. Requires upgrade, backup/restore, key rotation, observability, and secure defaults. Docker Compose alone does not solve App registration, webhook reachability, key provisioning, or lifecycle.

## Hosted (deferred)
Centrally operated service with workspace/tenant isolation, product-owned GitHub App, webhook ingress, durable inbox, API enrichment/reconciliation, and tenant-scoped evidence storage. Requires retention, access controls, incident response, residency, SLOs, and support operations before private evidence is accepted.

## Expansion criteria
Expand beyond local-first only when there is demonstrated demand for continuous freshness, collaboration, or managed operations; local/Actions demonstrably fails the use case; and operating cost, security, retention, and support obligations are understood.

All modes consume/emit the same versioned Evidence Bundle. Hosted results should be reproducible from declared bundle and protocol/model versions to the extent the method permits.
