# Hybrid ingestion lifecycle and reconciliation

## Status and scope

This document specifies the target lifecycle and operational ownership for Issue #11 and the GitHub-native public-source ingestion path in ADR-0008. The local-first CLI remains supported. The central Gateway scheduled Collector App path is being implemented without requiring source-repository workflows or secrets. Hosted webhook ingress remains deferred.

**Decision:** hybrid is the long-term ingestion direction. It composes event capture, provider API reads, reconciliation, and offline collection; it is not a webhook-only architecture. Every path emits the same versioned Evidence Bundle defined in [the evidence contract](evidence-contract.md).

## 1. Five deployment/collection options

| Option | Freshness | Setup and operational burden | Failure characteristics | Cost and security profile | Intended role |
|---|---|---|---|---|---|
| Pull API + local CLI | On demand | Lowest; user runs a command and controls credentials/output | No capture while offline; next run can reconcile current state but cannot recover every transient event | No always-on hosting cost; token and output remain under user control | First-class local path and bootstrap |
| Repository-local GitHub Actions | Scheduled or manually triggered | Low to medium per repository; workflow permissions, quotas, artifact lifecycle | Workflow can be disabled, delayed, quota-limited, or unable to access other private repositories | GitHub-hosted runner and artifact cost/retention; repository-scoped token by default | Optional automation near source, not mandatory |
| Central product GitHub App + webhook endpoint | Near real time when delivery succeeds | High; App registration, public HTTPS endpoint, key/secret rotation, durable storage, workers, monitoring, incident response | Duplicate, delayed, reordered, and missed deliveries; endpoint outages require durable retry and reconciliation | Always-on compute/storage/network; centrally operated trust boundary and multi-tenant risk | Future hosted continuous capture |
| Customer-operated self-hosted App + endpoint | Near real time when customer operates it correctly | High for each operator; App configuration, DNS/TLS, secrets, database, backups, upgrades, monitoring | Same webhook failure modes plus operator-specific downtime and configuration drift | Customer controls residency and retention but owns operations and security | Future self-managed profile when demand warrants it |
| Hybrid composition | Near real time plus periodic state repair and offline replay | Highest conceptual complexity; responsibilities must be explicit | Reduces single-mechanism blind spots but still cannot reconstruct provider history that is no longer available | Cost is selectable by deployment profile; shared contract avoids separate product implementations | Target architecture |

### Decision and rejected alternatives

- **Pull-only** is the correct MVP because it has the smallest trust and operations surface. It is not sufficient for continuous freshness or transient-event capture.
- **Actions-only** makes collection depend on per-repository workflow configuration and GitHub Actions availability/quotas. It is an optional transport, not a required agent.
- **Webhook-only** is rejected because delivery is not a complete or durable source-of-truth history. It cannot by itself repair missed deliveries or provide a reliable initial baseline.
- **Self-hosted-only** is rejected as the initial product because it transfers substantial operational work to every adopter before the contract and protocols are validated.
- **Hybrid** is accepted as the target because each mechanism has a bounded responsibility and all transports converge on the same contract.

## 2. Lifecycle and data flow

### 2.1 Source registration and authorization

A Strategic Project explicitly references one or more sources. An App installation automatically registers a Source Resource keyed by immutable GitHub repository ID and creates a provisional project candidate with a deterministic candidate ID. The candidate is not a validated Strategic Project: attribution starts unknown/unattributed and lifecycle classification starts uncertain. Repository names and URLs are locators, not identities. Explicit mappings remain available when project attribution is known.

Authorization is established outside webhook payloads. In a future hosted service, tenant/workspace identity is derived from the authenticated connection and installation mapping, never trusted from an incoming event body. Local collection uses the user's existing GitHub CLI identity or an explicitly injected short-lived least-privilege token.

Installation creation, repository selection changes, permission changes, suspension, token expiry, and installation deletion are first-class lifecycle events. On revocation or permission downgrade, stop collection for the affected scope and mark coverage unavailable; do not silently reuse stale authorization or treat missing data as zero.

### 2.2 Initial snapshot

Before incremental event capture is considered useful, take a bounded API snapshot of the declared source scope. Record:
- collection start/end and observation timestamps;
- repositories and resource types actually requested;
- granted permissions and any inaccessible scope;
- page/cursor progress and configured bounds;
- API failures, truncation, and unavailable resources;
- collector and normalizer versions.

The snapshot is a baseline of state observable through the API at collection time. It is not a reconstruction of every historical transition. A successful snapshot means complete only for its declared scope, API method, and time window.

### 2.3 Event capture and durable receipt (future hosted/self-hosted)

The webhook ingress path must:
1. Read the raw request body and validate the provider HMAC against the configured secret before trusting or parsing event fields.
2. Reject invalid signatures; never enqueue or process unverified payloads as source evidence.
3. Validate required delivery/event headers and resolve the installation to an already-authorized source connection.
4. Persist the delivery in a durable inbox with a uniqueness constraint on the provider connection/installation and delivery ID.
5. Commit the inbox record before acknowledging successful receipt.
6. Return a 2XX response within 10 seconds after the inbox commit; normalization, enrichment, and projection happen asynchronously. Do not wait for a worker or provider API call before acknowledging receipt.

The inbox stores the minimum delivery envelope and the payload or a protected payload reference needed for processing. Apply encryption, access controls, retention, and redaction policy to retained webhook content. Do not put secrets or unnecessary free text in logs.

A verified HMAC establishes that the body matches the shared secret for that endpoint. It does not establish semantic truth, completeness, public non-repudiation, or that the event is the latest state.

### 2.4 Idempotency, duplicates, and ordering

Use two distinct identities:
- **Delivery identity:** provider delivery ID, scoped to the connection/installation. It prevents the same delivery from being processed twice.
- **Evidence identity:** canonical identity of the normalized observation, scoped to provider resource/object and normalizer semantics.

A duplicate delivery is acknowledged after confirming the inbox already contains it; it does not create duplicate processing. GitHub's `X-GitHub-Delivery` value is reused when a delivery is explicitly redelivered, so it is the delivery-level idempotency key. Different deliveries may describe the same logical object or state and must not be deduplicated solely by delivery ID.

Do not assume webhook arrival order equals source-event order or current-state order. Preserve the received event as an observation with its delivery ID and source timestamp where available. For current-state projections, enrich from the provider API and guard against stale responses using provider update timestamps/ETags or equivalent version signals. An older delivery may be retained as evidence without rolling a newer projection backwards.

### 2.5 Enrichment and normalization

A worker loads a durably received delivery, checks that the connection is still authorized, and fetches the provider resource and any explicitly required related metadata through read-only API calls. It then normalizes the observation into the canonical Evidence Bundle envelope.

The normalizer must:
- preserve immutable provider IDs and source references;
- set `occurred_at` only from a source-reported time (otherwise null);
- set `observed_at` when the collector read/received the source and `recorded_at` when it durably recorded the evidence;
- identify capture method, collector version, normalizer version, payload digest, and signature status;
- declare scope coverage and limitations;
- minimize payload fields to the declared protocol need;
- retain source-observed, deterministic-derived, human-reported, external-observed, and model-inferred classes as distinct.

Provider API enrichment is a separate observation from the webhook delivery. A current API response must not be rewritten as though it were the original event body. If the source resource has disappeared or is no longer accessible, record the result and coverage limitation without inventing a historical explanation.

### 2.6 Evidence ledger and projections

Persist accepted evidence append-only. A correction or later snapshot is a new observation with an explicit `supersedes` relationship when appropriate; do not silently rewrite an earlier observation. Enforce idempotency at persistence boundaries.

Deterministic projections are rebuildable views over retained evidence. Each projection records its method/version and input evidence references. A projection is not itself provider evidence. The strategic protocols consume bundles/projections, not webhook delivery objects or provider API response shapes.

### 2.7 Strategic analysis and evaluation boundary

A protocol run pins the Evidence Bundle IDs, schema/normalizer versions, protocol version, and any model/provider/prompt versions used. Assessments and bottleneck hypotheses cite evidence records; inferred causes remain hypotheses with alternatives and falsification tests.

A Decision Proposal is not a human decision, execution authorization, or completed action. The human decision owner records accepted, rejected, modified, deferred, or not-reviewed disposition and rationale. Any later execution observation and outcome is collected as new evidence. The evaluation protocol compares the planned mechanism and indicators with observed outcomes while preserving counterfactual and attribution limits. It evaluates decision quality as well as project outcomes; a positive outcome is not automatically attributed to OpenStrategist. The initial system remains read-only and does not commit strategy or execute repository/product changes.

### 2.8 Sequence diagrams

#### Webhook receipt, duplicate handling, and asynchronous enrichment

```mermaid
sequenceDiagram
    participant GH as GitHub
    participant Ingress as Webhook ingress
    participant Inbox as Durable inbox
    participant Worker as Async worker
    participant API as GitHub API
    participant Ledger as Evidence ledger
    participant View as Projection

    GH->>Ingress: POST raw delivery
    Ingress->>Ingress: Verify HMAC before parsing
    alt Invalid signature
        Ingress-->>GH: 401/403; do not enqueue
    else Valid signature
        Ingress->>Inbox: Insert delivery ID + protected payload
        alt Inbox write fails
            Inbox-->>Ingress: Commit failed
            Ingress-->>GH: Non-2xx; no automatic redelivery; schedule explicit recovery
        else Inbox write succeeds
            Inbox-->>Ingress: Durable commit
            Ingress-->>GH: 2xx acknowledgement
            Worker->>Inbox: Claim committed delivery
            Worker->>API: Re-check authorization and enrich resource
            alt 401/403 revoked or permission lost
                API-->>Worker: Authorization failure
                Worker->>Inbox: Stop retry; mark scope unavailable
            else 429/5xx/network failure
                API-->>Worker: Retryable failure
                Worker->>Inbox: Schedule bounded retry
            else Resource read succeeds
                API-->>Worker: Current resource state
                Worker->>Ledger: Append normalized event and API observation
                Ledger-->>Worker: Durable evidence commit
                Worker->>View: Refresh deterministic projection
            end
        end
    end
```

#### Reconciliation after missed delivery or service outage

```mermaid
sequenceDiagram
    participant Scheduler as Reconciliation scheduler
    participant Checkpoint as Resource checkpoint
    participant API as GitHub API
    participant Normalizer
    participant Ledger as Evidence ledger
    participant View as Projection

    Scheduler->>Checkpoint: Load connection/resource cursor
    Scheduler->>API: Fetch bounded overlapping window
    loop Each page within configured budget
        API-->>Scheduler: Page + next cursor
        Scheduler->>Normalizer: Normalize source snapshot
        Normalizer->>Ledger: Append idempotently
    end
    alt All pages persisted
        Scheduler->>Checkpoint: Advance cursor after durable writes
        Scheduler->>View: Rebuild/refresh projection
    else API failure or page budget exhausted
        Scheduler->>Ledger: Record partial/unavailable coverage
        Note over Scheduler,Checkpoint: Do not advance beyond failed segment
    end
```

#### Offline/local collection and replay

```mermaid
sequenceDiagram
    participant User
    participant CLI as Local collector
    participant API as GitHub API
    participant File as Local Evidence Bundle
    participant Validator
    participant Protocol

    User->>CLI: Run with explicit project mapping
    CLI->>API: Read bounded repository/resource pages
    API-->>CLI: Data, pagination, or API errors
    CLI->>File: Normalize + write bundle with coverage
    File->>Validator: Validate schema and privacy audit
    Validator-->>User: Pass/fail without uploading
    User->>Protocol: Replay validated bundle
    Protocol-->>User: Traceable assessment/proposal
```

## 3. Reconciliation and bounded backfill

Webhook capture improves freshness; reconciliation repairs gaps and discovers current state not represented by received events.

A future reconciliation worker:
1. Loads a connection/resource checkpoint and current authorization state.
2. Selects a bounded time/resource scope, with overlap where the API supports a time filter.
3. Fetches all pages within explicit rate, page, and time budgets.
4. Normalizes API observations through the same provider adapter and Evidence Bundle contract.
5. Compares immutable source identities and source update/version markers with the retained ledger/projection.
6. Appends new observations or correction/tombstone evidence; never fabricates missing event history.
7. Advances the checkpoint only after all work in the covered segment is durably persisted.
8. Records partial/unavailable coverage and leaves the checkpoint behind any failed segment so it can be retried.

Use overlapping windows to tolerate boundary races and delayed visibility. Reconciliation is idempotent, so re-reading an overlap is safe. A cursor is scoped to a connection, resource type, API query, and normalizer version; it must not be reused after incompatible query/normalizer changes without a controlled reset.

Backfill is bounded by provider API retention, permissions, rate limits, pagination, and resource availability. A current-state API snapshot cannot recover transient intermediate states that are no longer exposed. Mark those historical gaps unknown rather than claiming completeness.

## 4. Failure handling and ownership

| Failure | Immediate behavior | Retry/repair owner | Evidence/coverage outcome |
|---|---|---|---|
| Invalid webhook signature | Reject before parsing/trusting payload; do not enqueue | No retry as trusted evidence; alert/rate-limit abuse as appropriate | No source evidence; security event may be recorded separately |
| Duplicate delivery ID | Acknowledge after idempotency check; no duplicate work | Inbox uniqueness constraint | One delivery record; no duplicate evidence |
| Webhook endpoint unavailable before durable receipt | GitHub does not automatically redeliver failed deliveries; do not claim receipt | Explicit redelivery operation/job (when still available) plus periodic API reconciliation | Gap remains unknown until reconciliation |
| Worker crashes after inbox commit | Delivery remains durable and unacknowledged work is discoverable | Internal worker retry | Inbox record retained; no loss from process crash |
| API 429 / secondary rate limit | Respect Retry-After/reset information; pause affected connection/resource | API enrichment worker or reconciliation scheduler | Partial coverage until successful retry |
| API 5xx/network timeout | Bounded exponential backoff with jitter | Worker | Partial coverage; checkpoint does not advance over failed segment |
| API 401/403 or installation revoked | Stop hot-loop retries; re-check connection lifecycle/permissions | Connection lifecycle handler/operator | Unavailable coverage with reason; no stale-token reuse |
| API 404 | Preserve ambiguity where provider semantics permit not-found vs not-authorized | Enrichment/reconciliation | Unavailable/unknown coverage; do not infer deletion without a verified deletion signal |
| Out-of-order event | Retain received observation; fetch current state before changing projection | Enrichment worker | Historical event retained; projection cannot regress to stale state |
| Poison/malformed event | Quarantine minimum safe envelope and failure code; do not loop forever | Dead-letter operator/redrive after fix | Coverage partial/unavailable until repaired |
| Pagination/page-budget exhausted | Stop at configured bound | Collector/reconciliation | `partial` coverage with cursor and reason |
| Permission removed during pagination | Stop affected reads and record exact scope gap | Connection lifecycle handler | `unavailable` or `partial`, never zero |
| Local CLI offline | No remote collection; keep prior bundle intact | User reruns later | Existing bundle remains replayable; freshness is explicit |
| Actions quota/workflow disabled | No successful collection claim | User/operator or later scheduled attempt | No new evidence; coverage remains stale/unknown |

### Retry policy

- **GitHub webhook redelivery is not automatic.** A failed delivery must be explicitly redelivered through the UI/API or an operator-controlled redelivery job. GitHub documents a three-day redelivery window; delivery history outside that window may no longer be recoverable through redelivery. API reconciliation remains necessary even when redelivery is available.
- **Internal processing retry** begins only after durable inbox commit. Use bounded exponential backoff with jitter; respect `Retry-After`, `X-RateLimit-Reset`, and `X-RateLimit-Remaining`. For secondary limits without a retry header or exhausted primary quota, pause according to GitHub's guidance and stop after a bounded number of attempts. Do not continue hammering a rate-limited API.
- **Dead-letter handling** is for exhausted, malformed, or repeatedly failing work. Store failure classification and a protected reference, not a copy of sensitive payload in logs. Redrive is an explicit operator action after the cause is fixed.
- **Reconciliation retry** is independent of webhook redelivery and uses durable resource checkpoints. A successful webhook must not suppress periodic reconciliation.

## 5. Component ownership

| Component | Owns | Must not own |
|---|---|---|
| Local CLI collector | User-triggered auth, repository mapping, bounded API reads, local pagination state for the run, normalization, local bundle export | Hosted tenant storage, permanent background retries, repo writes |
| GitHub Actions collector | Explicit workflow invocation, repository-scoped token, bounded run, temporary artifact upload | Arbitrary private cross-repo access, permanent ledger, secret provisioning for product App |
| Webhook ingress (future) | Raw-body signature verification, connection resolution, delivery deduplication, durable inbox write, fast acknowledgement | Long-running enrichment, strategic decisions, projection updates before durable receipt |
| Async worker (future) | Internal retries, API enrichment, normalization, dead-letter routing | Owning provider installation lifecycle or advancing reconciliation checkpoints |
| Reconciliation scheduler (future) | Resource scopes, watermarks/cursors, overlap windows, bounded backfill, checkpoint advancement | Claiming complete historical event reconstruction |
| Evidence ledger (future) | Append-only evidence identity, provenance, coverage, corrections/supersession | Strategic scores or mutable source-of-truth payload rewrites |
| Projection/protocol runner | Deterministic materialized views and versioned protocol runs | Provider authentication, webhook validation, repository writes |
| Operator | Secret rotation, connection repair, DLQ redrive, retention/residency policy, backup/restore | Bypassing tenant authorization or silently altering evidence |

### Checkpoints and dead letters

- Local CLI: checkpoint is run-local unless a future explicit local state store is introduced. Exported bundles remain portable and replayable.
- GitHub Actions: workflow run ID and artifact identify a run; Actions artifacts are temporary transport/output, not the canonical long-term evidence ledger.
- Future server: durable checkpoints belong to the reconciliation subsystem and are scoped by tenant, connection, resource, query, and normalizer version.
- Future server: inbox/outbox and dead-letter records belong to the ingestion subsystem. A worker cannot mark a delivery complete before its evidence writes are committed.

## 6. Deployment, privacy, and cost boundaries

### Local-first

No always-on external server is required. The user runs the CLI on a machine with GitHub access; output stays in the selected local directory. Offline replay needs no provider API call. Optional GitHub Actions runs on GitHub infrastructure and stores its explicitly uploaded artifact on GitHub for the configured retention period; that is an explicit transfer, not local-only collection.

### Self-hosted future profile

The customer operates the reachable HTTPS webhook endpoint, App configuration, database, worker, scheduler, encryption/keys, backups, monitoring, upgrades, retention, and incident response. Customer control of data residency does not remove these operational responsibilities. A private endpoint that GitHub cannot reach cannot receive webhooks; CLI/Actions pull remains an alternative.

### Hosted future profile

OpenStrategist operates the product App, webhook ingress, worker/reconciliation fleet, tenant-scoped persistence, backups, observability, incident response, and deletion/retention controls. Before accepting private repository data, enforce tenant ownership at API, job, database, and object-storage boundaries; test cross-tenant access and confused-deputy cases. Data residency and retention promises must match actual storage, logs, backups, and subprocessors.

### Cost model (qualitative)

- Local CLI: user compute and API quota; negligible product infrastructure.
- Actions: runner minutes, artifact storage/egress and repository Actions quotas; cost grows with workflow frequency and number of repositories.
- Hosted: always-on ingress, database I/O/storage, worker compute, scheduler/API usage, monitoring, backups, support and incident response; cost grows with tenants, sources, event volume, retention and freshness targets.
- Self-hosted: customer infrastructure and operator time; OpenStrategist still bears documentation, compatibility, security updates, and support burden.

Do not promise a numeric cost until usage assumptions (repositories, events, frequency, retention, payload size, region, and service level) are measured.

## 7. Future server architecture (only after Gate 2)

If continuous hosted ingestion is justified, begin with a **modular monolith** and PostgreSQL:
- source connections and installation lifecycle;
- webhook ingress and durable inbox;
- transactional outbox for internal work scheduling;
- worker process for enrichment/normalization;
- evidence ledger and deterministic projections;
- reconciliation scheduler and durable checkpoints;
- dead-letter records and controlled redrive;
- tenant-scoped authorization and audit.

A separate worker process may scale independently while remaining in the same codebase and data model. Introduce Kafka or microservices only when measured throughput, independent team ownership, or fault-isolation requirements justify the additional operational surface. Do not add a queue merely because webhooks exist; a durable database inbox/outbox is sufficient for the initial scale hypothesis.

## 8. Stage gates and deferred capabilities

| Stage | Allowed capability | Exit evidence |
|---|---|---|
| Gate 0 — protocol and evidence readiness | Local CLI, canonical bundles, fixture tests, optional manual Actions artifact | Reproducible exports, schema/privacy checks, real-repository smoke test, known coverage/error behavior, and replayable protocol inputs |
| Gate 1 — pilot feasibility and decision usefulness | Run the defined pilot across at least 12 projects in three lifecycle states and observe at least three decisions that change after evidence review; these are feasibility criteria, not statistical proof | Freeze lifecycle rubric, inclusion/exclusion and recruitment rules, baseline evidence availability/missingness, material-decision definition and per-experiment horizons; report selection effects, null/contradictory cases and attribution limits |
| Gate 2 — continuous-ingestion justification | Only if a measured freshness/automation need cannot reasonably be met by local collection | Expected event volume/repository count; permission/privacy model; webhook loss/reordering/duplicate and reconciliation requirements; cost/failure ownership; tested threat model and retention/deletion policy |
| Gate 3 — deployment expansion | Hosted or self-hosted service, worker/scheduler, SLOs and support | Backup/restore, key rotation, revocation, DLQ operations, tenant-isolation tests, incident and deletion procedures, residency and cost model |

The repository is completing Gate 0; the real-repository Actions smoke test remains outstanding. Gate 1 is pilot feasibility and decision usefulness, not a local-ingestion milestone. Gate 2 is a decision gate, not an automatic roadmap date. Do not deploy hosted infrastructure or create a product GitHub App as part of this issue.

## 9. Required scenario walkthroughs

1. **Missed webhook while service is down:** no inbox record exists; periodic reconciliation later discovers current state; the missing historical delivery remains a gap.
2. **Duplicate delivery:** the second receipt hits the delivery uniqueness constraint; it is acknowledged without a second processing job.
3. **Out-of-order delivery:** retain both received observations; fetch current resource state; stale event cannot regress the projection.
4. **Revoked installation:** connection lifecycle state blocks further API reads; affected scopes become unavailable; no retry loop uses stale credentials.
5. **Long-offline CLI:** local bundle remains replayable; next run takes a new snapshot/overlap; freshness gap is explicit.
6. **API backfill finds a state absent from received events:** emit a new API-snapshot observation with API capture provenance; do not label it as a received webhook event.
7. **Partial pagination:** retain collected records, cursor and page-bound reason; do not advance a future durable checkpoint beyond the uncollected segment.

## 10. Verification invariants

- Every collection path produces the same Evidence Bundle schema.
- A delivery receipt, source event, API observation, and reconstructed projection remain distinguishable.
- A webhook is acknowledged only after durable inbox commit.
- Delivery deduplication and evidence identity are separate.
- Current-state projections cannot regress due to stale/out-of-order events.
- Checkpoints advance only after all records in the covered segment are durably persisted.
- API failure, permission gap, pagination truncation, and offline operation never become zero or complete coverage.
- A bundle can be validated and replayed without live provider access.
- No hosted infrastructure, new App, repository write permission, or strategic execution capability is introduced by this design.


## 11. Provider documentation and operational references

The GitHub-specific behavior above is grounded in the following provider documentation; re-check these pages when implementing the future App/webhook service because provider behavior and API requirements can evolve:

- [Handling failed webhook deliveries](https://docs.github.com/en/webhooks/using-webhooks/handling-failed-webhook-deliveries): GitHub does not automatically redeliver failed deliveries; recovery is manual or implemented by an explicit script/job.
- [Redelivering webhooks](https://docs.github.com/en/webhooks/testing-and-troubleshooting-webhooks/redelivering-webhooks): deliveries from the past three days can be redelivered; the original delivery identifier is retained.
- [Automatically redelivering failed GitHub App webhook deliveries](https://docs.github.com/en/webhooks/using-webhooks/automatically-redelivering-failed-deliveries-for-a-github-app-webhook): the App delivery endpoints require an App JWT derived from the App ID and private key; the repository-scoped `GITHUB_TOKEN` is not a substitute.
- [Best practices for using webhooks](https://docs.github.com/en/webhooks/using-webhooks/best-practices-for-using-webhooks): use a webhook secret, respond within 10 seconds, check event/action, use `X-GitHub-Delivery`, and redeliver missed deliveries.
- [REST API rate limits](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api): use response headers, honor `Retry-After` and `X-RateLimit-Reset`, and apply bounded exponential backoff for secondary limits.
- [REST API best practices](https://docs.github.com/en/rest/using-the-rest-api/best-practices-for-using-the-rest-api): prefer authenticated conditional requests, request only needed data, and avoid excessive concurrency.
- [REST API troubleshooting](https://docs.github.com/en/rest/using-the-rest-api/troubleshooting-the-rest-api): a 404 for a private resource can intentionally conceal whether the resource exists.
