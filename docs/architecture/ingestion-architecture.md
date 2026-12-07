# Evidence ingestion architecture

**Detailed design:** see [Hybrid ingestion lifecycle and reconciliation](ingestion-lifecycle.md) for all five options, source registration, snapshots, webhook receipt, idempotency, enrichment, reconciliation, failure ownership, cost/security boundaries, stage gates, and scenario walkthroughs.\n\n## Decision summary
Use a staged hybrid strategy. The long-term architecture combines event capture, provider API enrichment, reconciliation, and portable Evidence Bundles. The first implementation is local-first; continuous hosted ingestion is deferred until evidence demonstrates a freshness/automation need that local collection cannot satisfy.

## Options
| Option | Strengths | Limitations / cost | Role |
|---|---|---|---|
| Pull API + local CLI | Simple, user-controlled, on demand, no always-on server | No continuous capture; rate limits and credential setup | First collector/bootstrap |
| Repository GitHub Actions | Runs near source; can upload artifacts/call endpoint | Per-repo workflow upkeep, quotas, fork/secret risks | Optional collector |
| Central GitHub App + Webhook | Multi-repo install, near-real-time events, scoped permissions | Public endpoint, key/secret lifecycle, queue, tenant isolation, event loss/reordering | Future hosted capture |
| Self-hosted App + endpoint | Customer controls data plane and retention | Operator configures App, URL, TLS, keys, storage, upgrades, monitoring | Future self-managed mode |
| Hybrid | Each mechanism used for its strength; reconciliation and offline replay | More lifecycle state and operational ownership | Target direction |

## Target flow
```text
Source registration -> initial API snapshot
                         |
             +-----------+-----------+
             |                       |
        Webhook capture          CLI / Actions
             |                       |
      signature verification     provider API reads
             |                       |
       durable inbox (future)    bounded local staging
             |                       |
       dedup / async work          normalization
             +-----------+-----------+
                         |
               API enrichment / reconciliation
                         |
              Canonical Evidence Bundle
                         |
             validation / provenance / coverage
                         |
                  evidence ledger
                         |
             deterministic projections
                         |
                 protocol execution
```

## Webhooks are signals, not complete history
Delivery can be duplicated, delayed, reordered, or missed while receiver is unavailable. HMAC authenticates integrity relative to configured shared secret; it does not prove semantic truth or history completeness. Delivery IDs support deduplication. Durable inbox is required before acknowledging accepted work. Provider APIs and reconciliation reconstruct current state and identify gaps.

Keep distinct:
- **Source Event**: event at provider.
- **Received Evidence**: delivery/observation actually received and retained.
- **Reconstructed State**: state later inferred from API snapshot/backfill.
Reconstructed state must not be presented as a received historical event.

## Snapshot and reconciliation
Initial snapshot establishes a bounded baseline and records time window/permissions. Incremental capture improves freshness but cannot guarantee completeness. Reconciliation compares provider state with local state using explicit cursors/windows and overlap. Backfill is bounded by API availability, permissions, rate limits, and provider retention. Unrecoverable gaps remain gaps. Corrections, deletions, and inaccessible objects are explicit states.

## Future server shape
If justified, start as a modular monolith: webhook ingress/signature validation; durable PostgreSQL inbox/outbox; async normalization/enrichment workers; evidence ledger/projections; bounded retry/dead-letter handling; periodic reconciliation scheduler. Do not introduce Kafka/microservices until measured throughput, team ownership, or fault isolation justify them.

## Security and stage boundary
Product GitHub App is separate from repository automation App. Request least read permissions for selected repositories. Treat installation removal, permission downgrade, token expiry, and secret rotation as lifecycle events. Define retention/deletion/residency before hosted private-repository ingestion.

Now: local CLI and canonical bundle; optional Actions collector. Later after Gate 2: central App/webhook, inbox, enrichment, reconciliation, tenant-scoped storage. After Gate 3: hosted/self-hosted SLOs, backup/restore, residency, and operational support.
