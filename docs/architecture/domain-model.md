# Domain model

## Core entities
- **Workspace**: ownership/access boundary for users and portfolios.
- **Portfolio**: collection of Strategic Projects and portfolio constraints.
- **Strategic Project**: primary unit of strategic intent and assessment; exists without a repository.
- **Project Objective**, **Hypothesis**, **Constraint**: desired outcomes, falsifiable beliefs, and limitations.
- **Source Resource**: repository, analytics property, incident system, survey, finance export, or other evidence source.
- **Source Connection**: authorized provider/resource relationship, including permissions and lifecycle.
- **Evidence Item**: provenance-bearing observation, derivation, or report.
- **Assessment Run**: protocol execution against a fixed bundle and version.
- **Finding/Bottleneck Hypothesis**: claim with evidence and uncertainty.
- **Decision Proposal**, **Decision Record**, **Execution Record**, **Outcome Record**: separate recommendation, human disposition, action observation, and result evidence.

## Relationships
Workspace 1..N Portfolios; Portfolio 1..N Projects; Project 0..N Source Resources. A source may be associated with multiple projects only through explicit association and attribution rules. Connections are permission-scoped. Assessment runs reference immutable bundle identity, protocol version, and configuration. Findings reference evidence and assumptions. A proposal may have zero or one decision record; execution and outcome records may be absent.

## Pilot lifecycle strata
Classify before outcomes are known:
1. **Exploration / Validation** — problem, user, market, or solution assumptions are being tested; repeatable adoption may not exist.
2. **Active Development / Growth** — active product/service development with explicit effort to grow usage, capability, or operational reach.
3. **Maintenance / Transition** — emphasis on reliability, sustainability, reduced change, handover, migration, sunset, or deliberate transition.

Record classification evidence. Allow mixed/uncertain where criteria do not support assignment; do not force a stratum to meet quotas.

## Independent evidence dimensions
- Coverage: complete for declared scope, partial, unavailable, not collected, not applicable.
- Support: evidence-backed, partially evidenced, external assumption, unknown, contradicted.
- Freshness: current under declared policy, stale, unknown.
- Integrity/provenance: verified under stated mechanism, unverified, invalid.

These are not project-health grades.

## Shared resources
A shared repository must not cause all evidence to be attributed to every linked project. Record relevance scope; if attribution is unknown, retain it as shared/unattributed and prevent unqualified project-specific conclusions.

This is a conceptual model; physical tables, APIs, and tenant enforcement are deferred.
