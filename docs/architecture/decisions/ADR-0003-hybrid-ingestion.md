# ADR-0003: Adopt staged hybrid evidence ingestion

- Status: Accepted as target direction; local-first implementation precedes hosted ingestion.
- Date: 2026-12-07

## Context
Pull APIs, Actions, webhooks, and self-hosted endpoints solve different parts of collection. Webhooks can be missed, duplicated, reordered, and are not a complete historical ledger. Continuous ingestion has security and operational cost.

## Options
Pull-only; Actions-only; central App/webhook-only; self-hosted-only; hybrid composition.

## Decision
Use hybrid as target: webhook capture for freshness, provider APIs for enrichment/reconciliation, CLI/Actions for bootstrap, offline, and alternative collection. Begin with local-first CLI; do not build central ingestion until Gate 2 evidence supports it.

## Rationale
No single mechanism provides both convenient continuous capture and complete replayable state. A common contract allows modes to coexist.

## Consequences
Future server needs durable inbox, idempotency, async workers, reconciliation, and explicit coverage. Initial snapshot differs from incremental capture. Received events differ from reconstructed state. Product App differs from repository automation App. Actions remains optional.

## Rejected alternatives
Webhook-only assumes completeness; poll-only can miss transient events and waste requests; mandatory Actions creates per-repository setup and secret risks.

## Validation
Issue #11 documents failure paths; Issue #12 validates local collection. Hosted infrastructure remains deferred.
