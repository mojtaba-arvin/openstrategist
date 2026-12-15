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
- [Durable Decision Proposal history](docs/architecture/decision-proposal-history.md)
- [Architecture decision records](docs/architecture/decisions/)
- [Strategic protocols](docs/protocols/)

## Decision loop

1. Collect source observations into versioned Evidence Bundles.
2. Validate provenance, attribution, coverage, and privacy boundaries before appending to the Evidence Ledger.
3. Run Project Reality Assessment (PRA) to expose dimension-specific evidence coverage and gaps.
4. Run Strategic Bottleneck Detection (SBD) to produce only falsifiable, evidence-backed hypotheses.
5. Run Next Best Action (NBA) to create a traceable Decision Proposal and bounded evidence requests.
6. Persist proposal history so repeated requests can be compared with prior attempts and new qualifying evidence.
7. Keep human decision, policy authorization, exact-SHA execution, post-action observation, and outcome evaluation as separate records.

A recommendation is not authorization. A permitted action is not proof of an outcome.

## Initial direction

- Provider-independent strategic core; GitHub is the first connector.
- Local-first, portable Evidence Bundles with provenance, coverage, and explicit uncertainty.
- Deterministic evidence processing and versioned PRA, SBD, and NBA protocols.
- Recommendations, policy decisions, execution, and outcome evaluation remain distinct records.
- Hybrid ingestion is the target direction; hosted continuous ingestion is deferred until validated.

## Project status

As of 2026-12-15, the latest full-corpus replay [#49493718412](https://github.com/mojtaba-arvin/openstrategist/actions/runs/49493718412) processed 67 accepted bundles, 20,226 source-observed records, and 20 repository candidates. Of those records, 717 were attributed project-specific and 19,509 remained unattributed. The assessment window ended at `2026-12-14T14:42:28Z`; the replay reprocessed the accepted corpus and did not collect new observations.

SBD produced **zero eligible bottleneck hypotheses**. NBA emitted one evidence-gathering proposal with two bounded requests; it did not recommend an intervention. The next required evidence is a current, structured human observation linked to the registered objective, with source references, alternative explanations, and a falsification test. Repository activity alone must not be promoted into a causal bottleneck claim. See [Issue #170](https://github.com/mojtaba-arvin/openstrategist/issues/170).

The previously registered policy-gate-success-rate measurement contract is a historical process-integrity measure. Its evaluation window ended on 2026-12-14; it is not a current baseline, proof of customer value, or outcome measure. The live-action/outcome loop remains gated on fresh decision evidence, exact-SHA execution preflight, and an execution-linked post-action observation. A successful observer run with an empty Execution Ledger is not evidence of a live action or outcome.

The processing path now supports schema-validated, SHA-256-digested Decision Proposal history and terminal handling for repeated evidence requests without new qualifying evidence. See [the proposal-history design](docs/architecture/decision-proposal-history.md). The history-persistence workflow uses a normal branch and pull request; it does not write directly to `main`.

The current self-owned pilot policy is bounded: it permits `pull_request.merge` only after the registered evidence contract passes exact-SHA preflight, verified branch protection, all required checks, resolved review threads, and non-admin merge requirements. It continues to deny direct default-branch writes, force-pushes, governance bypass, CI weakening, secrets, releases, deployments, external writes, and autonomous branch deletion. Operator-authorized branch lifecycle cleanup is a separate Gateway control-plane operation and does not expand the pilot's autonomous permissions. A green CI run or merged pull request is not proof of customer or strategic success. Hosted multi-tenancy and external product-value claims are not represented as implemented.

Contribution and agent requirements are defined in [AGENTS.md](AGENTS.md) and [branch/commit governance](docs/governance/branch-and-commit-policy.md).
