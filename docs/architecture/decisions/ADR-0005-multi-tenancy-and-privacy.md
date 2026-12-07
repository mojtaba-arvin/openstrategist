# ADR-0005: Defer hosted multi-tenancy; require tenant-safe design before launch

- Status: Accepted.
- Date: 2026-12-07

## Context
Private repository evidence and human/product context can be sensitive. Hosted multi-tenancy requires authorization and isolation across storage, jobs, exports, and connectors. Initial validation does not require that platform.

## Options
1. Build hosted multi-tenancy immediately.
2. Start local-first with explicit ownership/privacy contracts; implement tenant isolation before hosted private-data ingestion.
3. Offer hosted mode without formal isolation.

## Decision
Start local-first with explicit project/source ownership, minimization, and no implicit upload. Defer hosted multi-tenancy. Before hosted private evidence, enforce and test tenant-scoped authorization across API, database, workers, object storage, exports, logs, and backups.

## Rationale
Avoids platform cost before protocol validation while making privacy constraints architectural.

## Consequences
Local data remains user-controlled by default. Self-hosted mode requires customer-managed credentials/operations. Hosted launch is blocked on isolation, retention/deletion, residency, and threat-model evidence. Revocation/downgrade affects collection state.

## Rejected alternatives
Immediate SaaS complexity is premature; hosted without enforceable isolation is unacceptable.

## Validation
Later deployment work must supply cross-tenant tests, backup/deletion behavior, and security review. This ADR does not claim tenant isolation exists today.
