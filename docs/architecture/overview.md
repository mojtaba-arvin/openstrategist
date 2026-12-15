# Architecture overview

## Intent
OpenStrategist is a provider-independent strategic evidence framework with a reference engine. Its core consumes versioned Evidence Bundles and produces traceable assessments, hypotheses, Decision Proposals, and evaluation records. Strategic reasoning code does not call provider APIs.

## Logical components
1. Identity/access boundary.
2. Project registry: portfolios, Strategic Projects, objectives, constraints, source relationships.
3. Source connectors: GitHub first, plus structured external/human intake.
4. Collectors/ingestion adapters: local CLI first; optional Actions; future webhook/API server path.
5. Evidence contract/ledger: provenance, coverage, corrections, replay.
6. Projection layer: deterministic metrics/snapshots with declared methods and input references.
7. Strategic engine: versioned protocols; deterministic checks plus model-assisted hypothesis generation.
8. Decision/evaluation records: proposal, durable proposal history, human commitment, authorization, execution observations, outcomes.

## Data flow
```text
Provider APIs       Human intake       Future external sources
     |                   |                       |
     +-------------------+-----------------------+
                         |
                 Collector adapters
                         |
                Canonical Evidence Bundle
                         |
            Validation / provenance / coverage
                         |
                   Evidence ledger
                         |
              Deterministic projections
                         |
                Versioned protocol run
                         |
       Findings / hypotheses / Decision Proposal
                         |
          Validated, digest-pinned proposal history
                         |
               Human decision record
                         |
       Policy authorization / exact-SHA execution
                         |
                Post-action observations
                         |
                Outcome/evaluation evidence
```

## Execution ownership
Gateway owns the GitHub credential boundary and bounded source intake. OpenStrategist owns evidence validation, deterministic projections, strategic protocols, and product outputs after evidence is accepted into this repository. See [ADR-0009](decisions/ADR-0009-openstrategist-processing-ownership.md).

## Initial implementation shape
Local-first collector and protocol runner remain supported. Accepted Gateway evidence is processed by an OpenStrategist-owned GitHub Actions workflow using repository-scoped read-only credentials. The processing workflow validates prior Decision Proposal history; when persistence is enabled, it proposes the updated history through a normal pull request rather than writing directly to `main`. A future server starts as a modular monolith with PostgreSQL, durable inbox/outbox, and asynchronous workers. This is a direction, not a commitment to deploy a server in the first milestone.

## Boundaries
- Provider adapters produce evidence, not strategic judgments.
- Provenance validation does not establish semantic truth.
- Metrics are deterministic and versioned.
- Models produce hypotheses with references; they do not certify themselves.
- Missing data is never silently converted into a score.
- Repeated evidence requests become terminal when no new qualifying signal exists; history does not authorize another collection or an action.
- Recommendation, decision, authorization, and execution are distinct.
- Repository automation credentials and product connector credentials are separate.

## Deferred
Central product GitHub App, webhook receiver, queue, hosted multi-tenancy, tenant-scoped storage, external analytics connectors, and automatic write/execution capabilities.
