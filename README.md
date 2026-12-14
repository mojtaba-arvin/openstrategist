# OpenStrategist

OpenStrategist is an evidence-driven strategic reasoning framework for software projects. It connects project context with traceable evidence, evaluates falsifiable bottleneck hypotheses, and helps accountable humans make and learn from strategic decisions.

It is not a repository activity dashboard or a universal project-health score. A Strategic Project may span multiple repositories and non-repository evidence sources.

## Documentation

Start with the [documentation index](docs/README.md), especially:

- [Product objective and pilot success criteria](docs/strategy/product-objective-and-pilot-success.md)
- [Strategic brief](docs/strategy/strategic-brief.md)
- [Architecture overview](docs/architecture/overview.md)
- [Evidence Bundle contract](docs/architecture/evidence-contract.md)
- [Ingestion architecture](docs/architecture/ingestion-architecture.md)
- [Architecture decision records](docs/architecture/decisions/)
- [Strategic protocols](docs/protocols/)

## Initial direction

- Provider-independent strategic core; GitHub is the first connector.
- Local-first, portable Evidence Bundles with provenance, coverage, and explicit uncertainty.
- Deterministic evidence processing and versioned PRA, SBD, and NBA protocols.
- Recommendations, policy decisions, execution, and outcome evaluation remain distinct records.
- Hybrid ingestion is the target direction; hosted continuous ingestion is deferred until validated.

## Project status

The repository includes local-first collection, a replayable evidence ledger, executable strategic protocols, bounded self-owned pilot policy evaluation, and a post-action observer. The active pilot objective now has a registered measurement contract whose baseline and threshold evidence resolve in the canonical Evidence Ledger. The live-action/outcome loop remains gated on a fresh current-state decision proposal, exact-SHA execution preflight, and an execution-linked post-action observation. A successful observer run with an empty Execution Ledger is not evidence of a live action or outcome.

The current self-owned pilot policy is bounded: it permits `pull_request.merge` only after the registered evidence contract passes exact-SHA preflight, verified branch protection, all required checks, resolved review threads, and non-admin merge requirements. It continues to deny direct default-branch writes, force-pushes, governance bypass, CI weakening, secrets, releases, deployments, external writes, and branch deletion. A green CI run or merged pull request is not proof of customer or strategic success. Hosted multi-tenancy and external product-value claims are not represented as implemented.

Contribution and agent requirements are defined in [AGENTS.md](AGENTS.md) and [branch/commit governance](docs/governance/branch-and-commit-policy.md).
