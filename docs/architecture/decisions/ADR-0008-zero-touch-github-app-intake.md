# ADR-0008: Zero-touch GitHub App evidence intake

- Status: Accepted as a Gate 1 cohort-intake prerequisite for independent third-party sources; not yet registered or deployed. The operator-owned portfolio remains on ADR-0012.
- Date: 2026-12-10
- Owners: OpenStrategist architecture; Gateway control plane

> Scope note: this ADR describes a future public-source integration for repositories owned by independent third parties. No dedicated OpenStrategist Collector App is currently registered or installed. The operator-owned portfolio uses the existing Gateway App under [ADR-0012](ADR-0012-single-gateway-app-owner-portfolio.md); this ADR does not require a second App for that path.

## Context

OpenStrategist must collect evidence from repositories that the operator does not own, including independently maintained public open-source projects. The source maintainer must not be asked to create an Issue, register a URL, add a workflow, configure a secret, run a CLI, or repeat a manual collection action.

The only source-repository action allowed is a one-time installation of a public GitHub App with read-only permissions and selection of the repository. After installation, discovery, collection, transfer, validation, and persistence are automatic.

The current OpenStrategist repository is public. Evidence collected into it is therefore public. Private source repositories and private payloads must not be written to this repository. Private ingestion requires a separately secured private destination and an explicit later decision.

GitHub Actions is a workflow runner, not an inbound HTTP server. A GitHub App webhook cannot directly invoke a workflow without a reachable webhook receiver. A pure GitHub-native design that does not introduce a hosted/self-hosted ingress therefore cannot promise real-time webhook delivery.

## Decision

Adopt a GitHub-native, installation-only, scheduled ingestion architecture:

1. **Source authorization — OpenStrategist Collector App**
   - Publish a dedicated GitHub App for OpenStrategist source collection.
   - External maintainers install it and select repositories.
   - Request only read permissions required by the declared evidence scope (repository metadata, contents/commits, issues, pull requests, releases, and Actions metadata as needed).
   - Never request write permissions on source repositories.
   - Do not install code, Actions workflows, secrets, or configuration into source repositories.
   - Installation and selected-repository scope are the authorization boundary. A repository not selected by the installation is not collectable.

2. **Control plane — GitHub Agent Gateway**
   - Gateway owns orchestration policy, trusted workflow execution, bounded scheduling, request correlation, and operational audit.
   - The Gateway Issue Inbox is a machine-populated durable queue/audit for collection batches, retries, exceptions, and results. Trusted workflows create/update machine records under a dedicated machine-actor policy; no human creates Issues or dispatches routine collection.
   - Routine collection is started by a protected scheduled Gateway workflow. It discovers installations and selected repositories through the Collector App API, then processes eligible sources automatically.
   - The existing Gateway operator App is not reused as the read-only source identity.

3. **Credential separation**
   - The Collector App private key is held only in Gateway-controlled Actions secrets. Its short-lived installation tokens are read-only and scoped to the exact source installation/repository.
   - Destination persistence uses a separate writer identity. The existing Gateway operator App may serve as this writer only when its installation and token are scoped to the exact OpenStrategist destination and the minimum write permission required.
   - A source-reader token must never be accepted by destination-write code. Destination code must hard-bind the destination repository and approved evidence paths; caller-provided arbitrary destinations are rejected.
   - No App private key, JWT, or installation token is copied to any source repository, Issue, artifact, or log.

4. **Transport and freshness**
   - Initial implementation uses scheduled discovery, API snapshots, incremental polling, and periodic reconciliation.
   - Polling cadence is best-effort: GitHub Actions scheduling can be delayed and is not a real-time SLA.
   - The system must not label a polled API observation as a received webhook event.
   - Event-driven/webhook ingestion is deferred unless a separately approved GitHub-native ingress can receive and durably persist deliveries without silently introducing an external service.
   - Webhooks, if later added, supplement rather than replace snapshots and reconciliation.

5. **Evidence destination**
   - All sources converge on the existing versioned Evidence Bundle contract.
   - Bundles preserve immutable repository IDs, source references and commit SHAs, collection/observation timestamps, collector and schema versions, coverage, permission gaps, and content digests.
   - Persistence is append-only and idempotent. Corrections and newer observations are new records with explicit supersession; prior evidence is not silently rewritten.
   - The first public destination accepts public-source evidence only. Private sources are rejected before collection or persistence until a private destination, tenant boundary, retention, deletion, and access-control model are approved.

6. **No manual source-side work**
   - The source maintainer's only action is App installation and repository selection.
   - No source-side Issue, workflow, secret, CLI, URL form, or recurring approval is part of the ingestion path.
   - App uninstall, suspension, repository deselection, or permission downgrade automatically stops future collection and marks coverage unavailable.

## GitHub-native flow

```text
External repository owner
  └─ installs OpenStrategist Collector App (read-only; selects repositories)
       ↓
GitHub App installation and repository scope
       ↓
Gateway scheduled workflow
  ├─ discovers installations and selected repositories
  ├─ checks visibility and granted permissions
  ├─ mints source-scoped read-only installation tokens
  ├─ collects / reconciles through GitHub API
  └─ validates canonical Evidence Bundles
       ↓
Separate destination-writer identity
  └─ writes only to the OpenStrategist evidence destination
       ↓
Evidence ledger → deterministic projections → strategic protocols

Gateway Issue Inbox:
  automatically populated machine queue / audit for batches, retries, exceptions, and results
  (no human-created request or workflow dispatch)
```

## Consequences

- Third-party public repositories can participate without ownership transfer, collaborator access, or source-side automation.
- The operator must register and maintain the Collector GitHub App and protect its private key in Gateway Actions secrets.
- The Gateway workflow needs explicit App-installation discovery and destination-write capabilities; existing Issue Inbox functionality alone does not provide unattended source discovery.
- Scheduled collection has bounded freshness and depends on GitHub Actions availability, quota, and API rate limits.
- A public OpenStrategist destination cannot accept private evidence. Private ingestion remains out of scope until a private destination is deployed and verified.
- A single App identity cannot be treated as both read-only source access and destination write access. Credential roles remain separate even if a future implementation changes the concrete App registrations.

## Security and reliability invariants

- Verify installation identity and repository membership from GitHub's authenticated App APIs; never trust installation or repository IDs supplied by an Issue or workflow input alone.
- Recheck installation status and permissions before collection and before persistence.
- Request exact repository scope for every installation token; never broaden permissions after denial.
- Enforce public visibility before reading source payloads for the public destination.
- Use installation ID + repository ID + resource identity + source version for idempotency; retain collection run IDs separately.
- Bound pages, resources, concurrency, retries, and per-run API budgets.
- Persist checkpoints only after the corresponding evidence is durably written and verified.
- Distinguish unavailable, inaccessible, deleted, unchanged, partial, and empty states. Missing evidence is never converted to zero.
- Keep raw payloads and private metadata out of public Issues, workflow logs, and artifacts.
- Treat external repository metadata and all Issue/PR text as untrusted data; do not execute source-controlled code.

## Rejected alternatives

- **Manual Issue/URL intake:** violates the zero-touch requirement and creates an ongoing human queue.
- **Repository-local Actions:** requires per-repository workflow upkeep and may require permissions/secrets; rejected as a required path.
- **One App with source read and destination write grants:** violates the read-only source trust boundary.
- **Webhook-only:** cannot be implemented by Actions alone as an inbound receiver and cannot repair missed deliveries.
- **External hosted API/database now:** adds an external service and operational dependency not required for the first GitHub-native stage.

## Delivery stages

1. Architecture, permission manifest, source/destination identity contracts, and security tests.
2. Gateway scheduled installation discovery and public-repository eligibility checks.
3. Automated bounded collection using the existing collector and canonical bundle schema.
4. Destination-only append-only persistence, checkpoints, deduplication, and reconciliation.
5. Live acceptance using a separately authorized public test repository; verify installation, no source changes, no manual actions, bundle provenance, and revocation behavior.

## Validation

- OpenStrategist Issue #29 tracks product-side implementation.
- Gateway Issue #981 tracks Gateway orchestration and App-backed discovery.
- Existing local collection remains supported; Issue #12's manual smoke-test criterion is not evidence that this automatic App path is implemented.
