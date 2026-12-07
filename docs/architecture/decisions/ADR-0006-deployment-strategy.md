# ADR-0006: Use one core across local-first, self-hosted, and hosted profiles

- Status: Accepted as product direction; deployment implementation deferred.
- Date: 2026-12-07

## Context
Users may require local privacy, organization-controlled infrastructure, or managed operations. Separate engines/contracts would create divergent behavior and duplicate maintenance.

## Options
1. Local-only product.
2. Separate codebases for local, self-hosted, hosted.
3. Shared core/contract with progressively enabled deployment profiles.

## Decision
Use shared domain model, Evidence Bundle contract, and protocol engine. Validate local-first first; consider self-hosted/hosted only after evidence gates and security requirements are met.

## Rationale
Shared semantics preserve reproducibility and avoid three implementations; staged rollout controls operational scope.

## Consequences
Local bundle replay is baseline. Self-hosted needs operator-managed App configuration, endpoint, secrets, storage, upgrades, backup, monitoring. Hosted needs tenant isolation, central product App, governance, SLOs, and support. Docker Compose alone does not solve App registration or webhook reachability.

## Rejected alternatives
Local-only may constrain validated demand; separate codebases create semantic drift; building all modes now is premature.

## Validation
Gate 2 and Gate 3 govern expansion. No deployment mode is claimed implemented by this ADR.
