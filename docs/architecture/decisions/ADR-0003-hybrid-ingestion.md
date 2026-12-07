# ADR-0003: Adopt staged hybrid evidence ingestion

- Status: Accepted as target direction; local-first implementation precedes hosted ingestion.
- Date: 2026-12-07

## Context

Pull APIs, GitHub Actions, webhooks, and self-hosted endpoints solve different parts of collection. Webhooks can be missed, duplicated, reordered, and delayed; GitHub does not automatically redeliver failed webhook deliveries, so recovery requires explicit redelivery and API reconciliation. They are not a complete historical ledger. Continuous ingestion adds a public ingress boundary, secret lifecycle, durable storage, asynchronous processing, reconciliation, tenant isolation, and on-call responsibility.

The product must validate its canonical evidence contract and strategic protocols before assuming those operational costs. The repository automation GitHub App is a separate identity from a future product GitHub App.

## Options considered

1. **Pull API + local CLI:** smallest operational surface and user-controlled data; no continuous capture and no recovery of every transient event.
2. **Repository-local GitHub Actions:** useful scheduled/on-demand automation close to source; per-repository workflow upkeep, quotas, artifact lifecycle, and default token scope limit its role.
3. **Central product GitHub App + webhook endpoint:** near-real-time capture across installed repositories; requires publicly reachable HTTPS ingress, HMAC verification, durable inbox, worker, secret/key lifecycle, API reconciliation, tenant isolation, monitoring, and incident response.
4. **Customer-operated self-hosted App + endpoint:** customer controls data plane/residency; transfers App setup, endpoint reachability, database, backups, upgrades, key rotation, and monitoring to each operator.
5. **Hybrid composition:** combines event freshness, API state reconstruction, and local/offline collection under one portable contract; highest conceptual complexity but avoids treating any single transport as complete.

## Decision

Adopt hybrid as the long-term direction:
- Local CLI is the first-class MVP/bootstrap path.
- GitHub Actions is an optional collector, not a mandatory agent in every repository.
- Future webhook capture provides freshness, not completeness.
- Provider API enrichment and periodic reconciliation reconstruct observable current state and repair gaps.
- Local CLI, Actions, webhook ingress, and future external sources converge on the same versioned Evidence Bundle.
- A future hosted/self-hosted service begins as a modular monolith with PostgreSQL durable inbox/outbox, workers, reconciliation checkpoints, evidence ledger, and projections.

No hosted ingestion service, product GitHub App, webhook endpoint, queue, or multi-tenant database is authorized by this ADR.

## Core invariants

- A provider delivery, source event, API observation, and reconstructed projection are different records/claims.
- Verify webhook HMAC over the raw body before trusting payload fields; persist the delivery before acknowledging it and respond within GitHub's 10-second delivery window.
- Do not assume automatic webhook retries: GitHub requires explicit failed-delivery redelivery (documented for the preceding three days) and reconciliation remains the independent repair path. GitHub App delivery APIs require an App JWT generated from the App ID/private key; the repository-scoped `GITHUB_TOKEN` is not sufficient.
- Delivery ID deduplicates a delivery; evidence identity identifies a normalized observation.
- Do not assume delivery order is source order. Enrich current state and prevent stale projections from overwriting newer state.
- Reconcile periodically with bounded overlapping windows and durable per-resource checkpoints.
- Advance a checkpoint only after all records in its covered segment are durably persisted.
- Keep corrections append-only with explicit supersession; preserve unavailable/partial/unknown coverage.
- API snapshots cannot reconstruct transient historical states no longer available from the provider.
- Revoke collection on installation/permission loss; never reuse stale credentials.
- No missing evidence is converted to zero or treated as negative evidence.

## Consequences

The future server has distinct ownership boundaries for ingress, inbox, workers, API enrichment, reconciliation scheduler, dead-letter handling, evidence ledger, and deterministic projections. Provider retry is not a substitute for internal retry or reconciliation. A durable PostgreSQL inbox/outbox is sufficient for the initial scale hypothesis; Kafka/microservices are deferred until measured throughput, ownership, or fault-isolation needs justify them.

Local export stays on the user's machine unless they explicitly run an upload workflow. GitHub Actions artifacts are explicit temporary uploads to GitHub with configured retention. Self-hosted and hosted profiles carry different operational and residency responsibilities; both must preserve the same Evidence Bundle semantics.

## Rejected alternatives

- Webhook-only assumes delivery completeness and cannot repair missed events or establish an initial baseline.
- Pull-only cannot provide continuous freshness or guarantee capture of transient transitions.
- Mandatory Actions introduces per-repository setup and quota coupling.
- Self-hosted-only imposes server operations before product value and demand are validated.

## Validation and follow-up

Issue #11's detailed [hybrid ingestion lifecycle](../ingestion-lifecycle.md) defines failure paths, ownership, retries, cost/security comparisons, stage gates, and scenario walkthroughs. Issue #12 validates the local collector and leaves a real-repository Actions smoke test as an explicit Gate 1 acceptance item.

Gate 2 may be considered only when evidence demonstrates that local/Actions collection cannot satisfy a material freshness/collaboration need and the threat model, tenant model, retention/residency, measured volume, and operating cost are understood.
