# OpenStrategist

OpenStrategist is an evidence-driven strategic reasoning framework for software projects. It connects project context with traceable evidence, evaluates falsifiable bottleneck hypotheses, and helps accountable humans make and learn from strategic decisions.

It is not a repository activity dashboard or a universal project-health score. A Strategic Project may span multiple repositories and non-repository evidence sources.

## Documentation

Start with the [documentation index](docs/README.md), especially:

- [Strategic brief](docs/strategy/strategic-brief.md)
- [Architecture overview](docs/architecture/overview.md)
- [Evidence Bundle contract](docs/architecture/evidence-contract.md)
- [Ingestion architecture](docs/architecture/ingestion-architecture.md)
- [Architecture decision records](docs/architecture/decisions/)
- [Strategic protocols](docs/protocols/)

## Initial direction

- Provider-independent strategic core; GitHub is the first connector.
- Local-first, read-only evidence collection and protocol validation.
- Canonical, versioned Evidence Bundles with provenance and explicit coverage.
- Hybrid ingestion is the target direction; hosted continuous ingestion is deferred until validated.
- Recommendations are distinct from human decisions, authorization, and execution.

## Project status

The repository is establishing its strategic and architecture baseline. The documented future capabilities are decisions/directions, not claims that hosted ingestion, multi-tenancy, or automated execution are implemented.

Contribution and agent requirements are defined in [AGENTS.md](AGENTS.md) and [branch/commit governance](docs/governance/branch-and-commit-policy.md).
