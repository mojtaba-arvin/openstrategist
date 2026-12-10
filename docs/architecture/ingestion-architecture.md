# Evidence ingestion architecture

**Decision record:** [ADR-0008 — Zero-touch GitHub App evidence intake](decisions/ADR-0008-zero-touch-github-app-intake.md) defines the accepted target for unattended collection from repositories outside the operator's ownership.

**Detailed lifecycle:** see [Hybrid ingestion lifecycle and reconciliation](ingestion-lifecycle.md) for snapshots, source identity, event semantics, idempotency, enrichment, reconciliation, failure ownership, and security boundaries.

## Decision summary

Keep the existing local CLI and canonical Evidence Bundle contract. Add a GitHub-native automated path in which an external repository maintainer performs only one action: installs the public OpenStrategist Collector GitHub App with read-only permissions and selects repositories.

Gateway is the control plane. A protected scheduled Gateway workflow discovers Collector App installations and selected repositories, collects bounded API observations, validates Evidence Bundles, and persists them using a separate destination-writer identity. Routine collection does not require a human-created Issue.

The current implementation is still local-first. The accepted target is zero-touch scheduled GitHub App ingestion; it is not yet implemented. The current public OpenStrategist repository may receive public-source evidence only.

## Collection options

| Option | Role | Decision |
|---|---|---|
| Pull API + local CLI | User-controlled bootstrap, offline replay, diagnostics | Keep supported |
| Repository-local GitHub Actions | Optional source-adjacent automation | Never required |
| Read-only Collector App + scheduled Gateway Actions | Zero-touch onboarding and automated public-source collection | Accepted implementation target |
| App webhook + durable ingress | Lower-latency event signals | Deferred; Actions is not an inbound HTTP receiver |
| Hosted/self-hosted service | Private evidence, managed persistence, stronger service guarantees | Deferred pending separate security and operations approval |

## Target flow

```text
External maintainer installs the read-only Collector App
  -> selects repositories in the installation
  -> Gateway scheduled workflow discovers installations/repositories
  -> verify installation, repository membership, visibility and permissions
  -> mint exact-source, read-only installation token
  -> collect bounded GitHub API observations and reconcile
  -> normalize and validate canonical Evidence Bundle
  -> mint/use separate destination-writer identity
  -> persist only to the fixed OpenStrategist evidence destination
  -> update checkpoint only after verified persistence
  -> publish sanitized run status for operator audit
```

The Gateway Issue Inbox is the machine-populated queue/audit for collection batches, retries, exceptions, and sanitized results. Trusted workflows create/update its records; no human-created Issue or workflow dispatch is required for routine ingestion or recovery.

## Credential and visibility boundaries

- The Collector App is a dedicated source-reader identity with read-only permissions. Do not reuse the Gateway operator App as the source-reader identity.
- Collector App private key material exists only in Gateway-controlled Actions secrets. Short-lived tokens are scoped to the exact installation/repository and read permissions.
- Destination writes use a separate writer identity and are hard-bound to the OpenStrategist destination and approved evidence paths. A source-reader token cannot write.
- No source repository receives a workflow, secret, token, private key, or code change.
- Because this repository is public, the initial destination accepts public-source evidence only. Private sources are rejected before payload collection/persistence until a private destination and access/retention model are approved.

## Polling is not webhook delivery

GitHub Actions provides scheduled and dispatched workflow execution, not a public inbound HTTP endpoint. A GitHub App webhook cannot directly start an Actions workflow without a reachable receiver. Therefore the first automated path uses scheduled installation discovery, bounded API polling, and periodic reconciliation.

Scheduled runs are best-effort and may be delayed by GitHub Actions availability, load, quotas, or API rate limits. The system must expose last successful observation and coverage rather than promise a real-time SLA. API snapshots are observations of currently available state, not a complete record of every historical transition.

If a future webhook path is approved, it must verify HMAC over the raw body, durably persist deliveries before acknowledging, deduplicate delivery IDs, process asynchronously, and retain reconciliation as the independent repair mechanism. It must not be introduced by silently adding an external service.

## Evidence semantics

Keep distinct:
- **Source Event:** an event that occurred at the provider.
- **Received Delivery:** a webhook delivery actually received and retained.
- **API Observation:** a resource state read from GitHub during collection.
- **Reconstructed State:** a state inferred from snapshots or reconciliation.

A polled API observation must never be represented as a received webhook event. All collection paths converge on the versioned Evidence Bundle contract and preserve provenance, timestamps, immutable repository IDs, source references/SHAs, collector/schema versions, coverage, permission gaps, and digests.

## Reliability

Use bounded pages, resources, concurrency, retries, and per-run API budgets. Make installation/repository/resource observations idempotent. Persist checkpoints only after the covered evidence has been durably written and verified. Distinguish unchanged, empty, partial, unavailable, inaccessible, deleted, and revoked states. Never convert missing evidence into zero.

