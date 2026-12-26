# OpenStrategist documentation

## Strategy
- [Implementation roadmap and evidence-gate workstreams](strategy/implementation-roadmap.md)
- [Product objective and pilot success criteria](strategy/product-objective-and-pilot-success.md)
- [Evidence-backed pilot assessment (2026-12-10)](reports/2026-12-10-openstrategist-pilot-assessment.md)
- [Gate 1 v1.2 public verdict — INCONCLUSIVE (2026-12-26)](reports/2026-12-26-gate1-verdict.md)
- [Strategic brief](strategy/strategic-brief.md)
- [Research evidence register](strategy/research-evidence-register.md)
- [Validation gates](strategy/validation-gates.md)
- [Gate 0 / Gate 1 pilot evaluation contract v1.1 (read-only; no manual owner data entry)](strategy/pilot-evaluation-contract-v1.md) (frozen protocol: [schema](../schemas/strategic-pilot-protocol-v1.schema.json) / [JSON](../examples/strategic-pilot/protocol-v1.json); per-project case: [schema](../schemas/strategic-pilot-case-v1.schema.json) / [example](../examples/strategic-pilot/case-template.json))

## Architecture
- [Architecture overview](architecture/overview.md)
- [Domain model](architecture/domain-model.md) (provisional source candidate schema: [source-candidate.schema.json](../schemas/source-candidate.schema.json))
- [Canonical Evidence Bundle contract](architecture/evidence-contract.md) (JSON Schema: [evidence-bundle.schema.json](../schemas/evidence-bundle.schema.json); [representative examples](../examples/evidence-bundles/))
- [Ingestion architecture](architecture/ingestion-architecture.md)
- [Durable Decision Proposal history](architecture/decision-proposal-history.md)
- [Evidence processing workflow](../.github/workflows/openstrategist-evidence-processing.yml)
- [Hybrid ingestion lifecycle and reconciliation](architecture/ingestion-lifecycle.md)
- [Security and data governance](architecture/security-and-data-governance.md)
- [Deployment models](architecture/deployment-models.md)
- [Unattended autonomy policy v1](../schemas/autonomy-policy-v1.schema.json) and [self-owned pilot policy example](../policies/autonomy/v1/self-owned-pilot.example.json)
- [Owner portfolio discovery and reconciliation](architecture/portfolio-discovery.md), [portfolio manifest schema](../schemas/portfolio-manifest-v1.schema.json), and [discovery observation schema](../schemas/portfolio-observation-v1.schema.json)

## Architecture decision records
- [ADR-0001: Strategic Project domain](architecture/decisions/ADR-0001-project-domain-model.md)
- [ADR-0002: Canonical Evidence Bundle](architecture/decisions/ADR-0002-evidence-contract.md)
- [ADR-0003: Hybrid ingestion](architecture/decisions/ADR-0003-hybrid-ingestion.md)
- [ADR-0004: Evidence provenance](architecture/decisions/ADR-0004-evidence-provenance.md)
- [ADR-0005: Multi-tenancy and privacy](architecture/decisions/ADR-0005-multi-tenancy-and-privacy.md)
- [ADR-0006: Deployment strategy](architecture/decisions/ADR-0006-deployment-strategy.md)
- [ADR-0007: Human authority boundaries](architecture/decisions/ADR-0007-human-authority-boundaries.md)
- [ADR-0008: Zero-touch GitHub App evidence intake](architecture/decisions/ADR-0008-zero-touch-github-app-intake.md)
- [ADR-0009: OpenStrategist owns downstream evidence processing](architecture/decisions/ADR-0009-openstrategist-processing-ownership.md)
- [ADR-0010: Bounded unattended self-owned pilot autonomy](architecture/decisions/ADR-0010-unattended-self-owned-pilot-autonomy.md)
- [ADR-0011: Pilot evidence-to-outcome repair](architecture/decisions/ADR-0011-pilot-evidence-decision-outcome-loop.md)

## Getting started
- [Local-first installation and first run](local-first.md)

## Collectors
- [OpenStrategist Collector App registration](integrations/openstrategist-collector-app.md) (manifest: [openstrategist-collector-app-manifest.json](integrations/openstrategist-collector-app-manifest.json))
- [GitHub evidence collector](collectors/github-evidence-collector.md)
- [GitHub evidence coverage matrix](architecture/evidence-coverage-matrix.md)

## Protocols
- [Semantic context extraction](protocols/semantic-context-extraction.md)
- [Decision output traceability audit](protocols/decision-output-audit.md)
- [Project Reality Assessment](protocols/project-reality-assessment.md)
- [Strategic Bottleneck Detection](protocols/strategic-bottleneck-detection.md)
- [Next Best Action and decision evaluation](protocols/next-best-action.md) (Decision Record schema: [decision-record.schema.json](../schemas/decision-record.schema.json); [examples](../examples/decision-records/))
- [Manual PRA → SBD → NBA run](protocols/manual-run.md) — bounded internal operator quick start, synthetic worked case, and operator checklist; no target-owner CLI or data entry.

## Implementation backlog
- [Issue #9 — Project domain model](https://github.com/mojtaba-arvin/openstrategist/issues/9)
- [Issue #10 — Evidence Bundle contract](https://github.com/mojtaba-arvin/openstrategist/issues/10)
- [Issue #11 — Hybrid ingestion architecture](https://github.com/mojtaba-arvin/openstrategist/issues/11)
- [Issue #12 — Local-first GitHub collector](https://github.com/mojtaba-arvin/openstrategist/issues/12)
- [Issue #29 — Zero-touch GitHub App evidence intake](https://github.com/mojtaba-arvin/openstrategist/issues/29)
- [Issue #32 — Automatic provisional source candidates](https://github.com/mojtaba-arvin/openstrategist/issues/32)
- [Issue #13 — Project Reality Assessment](https://github.com/mojtaba-arvin/openstrategist/issues/13)
- [Issue #14 — Strategic Bottleneck Detection](https://github.com/mojtaba-arvin/openstrategist/issues/14)
- [Issue #15 — Next Best Action and evaluation](https://github.com/mojtaba-arvin/openstrategist/issues/15)
