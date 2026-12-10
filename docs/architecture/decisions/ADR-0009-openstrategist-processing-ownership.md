# ADR-0009: OpenStrategist owns downstream evidence processing

- Status: Accepted
- Date: 2026-12-10
- Supersedes: ADR-0008 execution-placement decision only; source authorization and secure intake decisions remain in force.
- Owners: OpenStrategist product architecture; GitHub Agent Gateway security boundary

## Context

ADR-0008 correctly places the Collector App private key, installation discovery, and exact-scope token minting inside Gateway-controlled workflows. It also placed collection, validation, destination persistence, and operational reporting in one Gateway workflow. That was a practical first implementation, but it couples product processing and future strategic workloads to the security control plane.

OpenStrategist is the product and must own its evidence lifecycle after accepted observations reach its repository. Gateway is a shared GitHub operations/security component and must not become the host for OpenStrategist's strategic engine, projections, or product-specific batch processing.

There is an important GitHub-native constraint: GitHub Actions cannot securely return a short-lived installation token to another public repository workflow through workflow inputs, Issues, or artifacts. The Collector App private key must not be copied to OpenStrategist. A token broker would require a separately designed authenticated service/API and is not introduced by this decision.

## Decision

Separate responsibilities at the accepted-evidence boundary.

### GitHub Agent Gateway — trusted GitHub control plane

Gateway owns only the capabilities that require its central GitHub identity and source authorization:

- Keep the Collector App private key in Gateway-controlled Actions secrets.
- Discover installations and selected repositories; enforce the public-source and 14-day activity policy.
- Mint exact-repository, read-only installation tokens and revalidate source identity/eligibility.
- Perform bounded GitHub API reads needed to produce source observations. This source collection remains in Gateway for now because the private key and token minting are deliberately not transferred.
- Run the minimum source-side normalization/privacy guard needed before any public evidence is handed off.
- Deliver accepted Evidence Bundles, source candidates, and checkpoints to the fixed OpenStrategist destination through a normal reviewed PR.
- Verify destination blob identities after merge and publish sanitized operational status to the Gateway Issue Inbox.

Gateway must not run OpenStrategist strategic protocols, project assessments, hypothesis generation, portfolio analysis, product projections beyond intake validation, or other downstream product computation.

### OpenStrategist — product and processing plane

OpenStrategist owns:

- The canonical Evidence Bundle and source-candidate contracts and schemas.
- Full-corpus structural validation, privacy validation, and cross-bundle consistency checks.
- Deterministic, versioned projections and derived inventory/indexes.
- Protocol execution, strategic assessments, hypotheses, Decision Proposals, and evaluation records as their implementations become available.
- Product-facing reports and replay from immutable accepted evidence.

OpenStrategist processing runs in its own repository-controlled GitHub Actions workflows, triggered by accepted evidence changes on `main`, with a manual replay path. These workflows receive only the repository's read-only `GITHUB_TOKEN`; they do not receive Collector App credentials or source installation tokens.

Generated processing reports are derived artifacts, not canonical source evidence. They must declare projection/method version and immutable input bundle/candidate identities. Reprocessing must be deterministic for the same inputs and version. Do not write generated output back into source evidence or silently overwrite prior assessments.

### Future credential brokering

Moving source API collection itself into OpenStrategist is deferred until a secure broker is separately approved. Any future broker must authenticate the calling OpenStrategist workflow, authorize repository scope server-side, mint least-privilege short-lived tokens, prevent replay/confused-deputy access, and keep the App private key outside OpenStrategist. Workflow inputs, Issue bodies, artifacts, and logs are not acceptable credential transport.

## Target flow

```text
Collector App installation / selected public repositories
                |
                v
GitHub Agent Gateway (trusted intake)
  - installation discovery and 14-day eligibility
  - exact-source read-only tokens
  - bounded GitHub API observations
  - intake normalization and privacy guard
  - destination PR + merge/read-back verification
                |
                v
OpenStrategist main (accepted immutable evidence)
                |
                v
OpenStrategist processing workflow
  - full-corpus schema/privacy validation
  - cross-bundle consistency and deterministic projections
  - protocol/assessment/evaluation workloads
  - reproducible reports and artifacts
```

## Security invariants

- Collector App private key remains only in Gateway-controlled Actions secrets.
- Source tokens are exact-repository scoped and read-only; they never cross into OpenStrategist workflow inputs, Issues, artifacts, or logs.
- The destination writer remains separate from the source reader and restricted to OpenStrategist.
- OpenStrategist processing workflows are read-only against the repository and cannot modify source repositories.
- Gateway remains the only component authorized to perform the source collection API reads under this App.
- Accepted evidence is immutable/append-only; derived outputs are reproducible and versioned.
- Private/internal sources remain excluded from the public OpenStrategist destination.

## Consequences

- Gateway remains more than a generic proxy: it is the trusted GitHub control plane and bounded source-intake worker.
- OpenStrategist becomes the owner of downstream product processing and analysis workloads.
- Heavy product-specific computation scales and evolves with OpenStrategist, independently of Gateway's credential boundary.
- The initial OpenStrategist processing workflow produces a deterministic ingestion inventory projection and runs regression tests. It does not claim that all strategic protocols are already automated.
- A secure token broker is a separate future architecture decision, not an implicit side effect of moving a workflow file.

## Validation

- OpenStrategist Issue #38 tracks the product-side processing workflow.
- Gateway Issue #1050 tracks the Gateway responsibility boundary and documentation.
- The processing workflow must run on accepted evidence changes and manual replay, validate schemas/privacy, and publish a deterministic projection artifact.
- Exact-head CI must pass before merge; Gateway's existing intake remains active until the new processing path is accepted.
