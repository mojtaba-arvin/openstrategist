# Evidence ingestion architecture

**Decision records:** [ADR-0008 — Zero-touch GitHub App evidence intake](decisions/ADR-0008-zero-touch-github-app-intake.md) defines source authorization and secure intake. [ADR-0009 — OpenStrategist owns downstream evidence processing](decisions/ADR-0009-openstrategist-processing-ownership.md) defines execution ownership after evidence acceptance.

**Detailed lifecycle:** see [Hybrid ingestion lifecycle and reconciliation](ingestion-lifecycle.md) for snapshots, source identity, event semantics, idempotency, enrichment, reconciliation, failure ownership, and security boundaries.

## Decision summary

Keep the existing local CLI and canonical Evidence Bundle contract. External maintainers install the public OpenStrategist Collector GitHub App with read-only permissions and select repositories.

Gateway is the trusted GitHub intake plane: it holds the Collector App private key, discovers installations, enforces source eligibility, mints exact-repository read-only tokens, performs bounded source API reads, and delivers accepted bundles through a verified destination PR. It does not own strategic/product processing.

OpenStrategist is the product processing plane: it owns full-corpus validation, privacy and consistency checks, deterministic projections, protocol execution, assessments, hypotheses, evaluation records, and product reports. Its processing workflows run in the OpenStrategist repository after accepted evidence reaches `main`.

The public OpenStrategist repository accepts public-source evidence only. Private-source ingestion requires a separate private destination and security decision.

## Collection and processing options

| Option | Role | Decision |
|---|---|---|
| Pull API + local CLI | User-controlled bootstrap, offline replay, diagnostics | Keep supported |
| Repository-local GitHub Actions | Optional source-adjacent automation | Never required |
| Gateway scheduled Actions | Credential boundary, installation discovery, bounded source reads, verified evidence delivery | Accepted intake implementation |
| OpenStrategist processing Actions | Full-corpus validation, deterministic projections, protocol and product workloads | Accepted processing implementation |
| App webhook + durable ingress | Lower-latency event signals | Deferred; Actions is not an inbound HTTP receiver |
| Hosted credential broker | Secure cross-repository token brokering for OpenStrategist workers | Deferred; requires a separate authenticated service and security decision |

## Target flow

```text
External maintainer installs the read-only Collector App
  -> selects repositories
  -> Gateway discovers installation and selected public repositories
  -> Gateway checks visibility, 14-day activity, archive/fork state and permissions
  -> Gateway mints exact-source read-only installation tokens
  -> Gateway performs bounded GitHub API reads and intake normalization
  -> Gateway validates intake payloads and delivers them through a destination PR
  -> Gateway verifies merged destination blobs and records sanitized operational status
  -> OpenStrategist processing workflow starts from accepted main-branch evidence
  -> OpenStrategist validates the full corpus and builds deterministic projections
  -> OpenStrategist runs available strategic protocols and publishes reproducible outputs
```

The Gateway Issue Inbox is the operational queue/audit for intake batches, retries, exceptions, and delivery results. It is not the product's evidence ledger or strategic processing queue. No human-created Issue or workflow dispatch is required for routine intake.

## Execution and credential boundary

- Collector App private key and installation-token minting remain in Gateway-controlled Actions secrets/workflows.
- Source tokens are exact-repository scoped and read-only. They must never be passed through OpenStrategist workflow inputs, Issues, artifacts, or logs.
- Gateway continues to perform bounded source API reads because no secure token broker currently exists. This is source intake, not downstream product processing.
- OpenStrategist processing workflows use only the repository-scoped read-only `GITHUB_TOKEN` and accepted public evidence already present in the repository.
- Full-corpus schema validation, privacy audits, cross-bundle consistency, deterministic projections, strategic protocol runs, and report generation belong to OpenStrategist.
- A future token broker is a separate decision requiring authenticated caller identity, server-side source authorization, replay protection, least-privilege token issuance, and audit. Do not silently introduce a hosted service.
- Generated projections and reports are derived artifacts, not canonical source evidence. They pin input bundle/candidate IDs and method versions and must be reproducible.

## Polling is not webhook delivery

GitHub Actions provides scheduled and dispatched workflow execution, not a public inbound HTTP endpoint. A GitHub App webhook cannot directly start an Actions workflow without a reachable receiver. Therefore the first automated path uses scheduled installation discovery, bounded API polling, and periodic reconciliation.

Scheduled runs are best-effort, not a real-time SLA. The system must expose last successful observation and coverage rather than promise real-time freshness. API snapshots are observations of currently available state, not a complete record of every historical transition.

## Evidence semantics

Keep distinct:
- **Source Event:** an event that occurred at the provider.
- **Received Delivery:** a webhook delivery actually received and retained.
- **API Observation:** a resource state read from GitHub during collection.
- **Reconstructed State:** a state inferred from snapshots or reconciliation.

A polled API observation must never be represented as a received webhook event. All collection paths converge on the versioned Evidence Bundle contract and preserve provenance, timestamps, immutable repository IDs, source references/SHAs, collector/schema versions, coverage, permission gaps, and digests.

## Reliability

Use bounded pages, resources, concurrency, retries, and per-run API budgets. Make installation/repository/resource observations idempotent. Persist checkpoints only after the covered evidence has been durably written and verified. Distinguish unchanged, empty, partial, unavailable, inaccessible, deleted, and revoked states. Never convert missing evidence into zero.
