# OpenStrategist

OpenStrategist is an evidence-driven strategic reasoning framework for software projects. It connects project context with traceable evidence, evaluates falsifiable bottleneck hypotheses, and helps accountable humans make and learn from strategic decisions.

It is not a repository activity dashboard or a universal project-health score. A Strategic Project may span multiple repositories and non-repository evidence sources.

## Documentation

- [Local-first installation and first run](docs/local-first.md)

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

As of 2026-12-17, protected `main` includes the execution-preflight implementation merged in [PR #241](https://github.com/mojtaba-arvin/openstrategist/pull/241) at `252cab72f413acf68af1ace2b7bf803bdee94aef` and the documentation refresh merged in [PR #243](https://github.com/mojtaba-arvin/openstrategist/pull/243) at `6a68170e4a7634501a5e30db05dc22bb5f4ad5fc`; use the live [main branch](https://github.com/mojtaba-arvin/openstrategist/tree/main) for its current head. The latest completed full-corpus replay before the subsequent execution-preflight merge was [run #49992107376](https://github.com/mojtaba-arvin/openstrategist/actions/runs/49992107376) on `882c94f63584dc02ef2959293d8a3ca2ccef2298`. It processed 168 accepted bundles and 38,907 evidence records across 20 active repository candidates; the complete 290-test regression suite passed. This replay is ingestion and deterministic-processing evidence, not proof of a live action or outcome.

The exact-SHA Gateway execution-preflight path is now merged in [PR #241](https://github.com/mojtaba-arvin/openstrategist/pull/241) at the current main SHA. Its exact PR head passed `branch-name`, `commit-messages`, `policy-tests` (299 tests), and the required `policy-gate`. The Gateway-only workflow verifies the owner-authored request, immutable Gateway/repository identity, protected-main SHA, exact source PR/checks, current Decision Proposal and accepted Decision Record, and measurement-contract binding. It publishes a 90-day immutable plan artifact; only an authorized plan can include a digest-bound Gateway request. The workflow itself is read-only and cannot dispatch downstream actions or write the Execution Ledger.

The Gateway artifact consumer and duplicate/replay guard are merged in Gateway [PR #7966](https://github.com/mojtaba-arvin/github-agent-gateway/pull/7966) and [PR #8157](https://github.com/mojtaba-arvin/github-agent-gateway/pull/8157). [Gateway Issue #7666](https://github.com/mojtaba-arvin/github-agent-gateway/issues/7666) remains open for live end-to-end acceptance: a valid allowed-plan artifact, exact digest-bound downstream dispatch, terminal-result read-back, and append-only Execution Record persistence through a normal PR. The exact PR-head status Evidence gap is resolved for OpenStrategist PR #226: Gateway [PR #7824](https://github.com/mojtaba-arvin/github-agent-gateway/pull/7824) repaired exact check-run retrieval, [PR #7859](https://github.com/mojtaba-arvin/github-agent-gateway/pull/7859) added an explicit empty `statusCheckRollup` Evidence snapshot, and [PR #7876](https://github.com/mojtaba-arvin/github-agent-gateway/pull/7876) corrected Issue/PR identity matching by shared GitHub `node_id`. Gateway ingestion [run #50012431065](https://github.com/mojtaba-arvin/github-agent-gateway/actions/runs/50012431065) collected 7 Evidence records with complete coverage; destination [PR #245](https://github.com/mojtaba-arvin/openstrategist/pull/245) merged at `eebdefce199764a7a28722dd83eb5dd9b819ccb6`. The exact `policy-gate` check-run and the `statusCheckRollup` result (`SUCCESS`, five total contexts, zero legacy StatusContext nodes) are persisted and read back from protected `main` in bundle `github-bundle:sha256:94b2573a1ec151c7d61503f1ed0f14376eea3f03c23c562c8de40c03ae810c1e`; the exact evidence issue [Gateway #7652](https://github.com/mojtaba-arvin/github-agent-gateway/issues/7652) and OpenStrategist [#229](https://github.com/mojtaba-arvin/openstrategist/issues/229) are closed. OpenStrategist [#227](https://github.com/mojtaba-arvin/openstrategist/issues/227) remains open for the separate Gateway execution-ledger round trip.

The self-owned pilot is not complete. Issue [#69](https://github.com/mojtaba-arvin/openstrategist/issues/69) is closed for the policy-driven execution implementation; this is not evidence that a live action occurred. Issue [#70](https://github.com/mojtaba-arvin/openstrategist/issues/70) remains open for execution-linked observation and outcome evaluation, and [#227](https://github.com/mojtaba-arvin/openstrategist/issues/227) remains open for the Gateway execution-record round trip. The Execution Ledger now contains one immutable `not_executed` record for denied preflight run [#50229924423](https://github.com/mojtaba-arvin/openstrategist/actions/runs/50229924423); no downstream action, merge, post-action observation, or outcome is established. The latest proposal has no recommended option or matching accepted Decision Record, so the system must remain fail-closed. Repository activity and CI success must not be promoted into customer value or a causal bottleneck claim.

The production policy remains fail-closed: no direct default-branch writes, force-pushes, governance bypass, CI weakening, secrets, releases, deployments, external writes, or autonomous branch deletion. A green CI run or merged pull request is engineering evidence, not proof of project success. Hosted multi-tenancy and external product-value claims are not represented as implemented.

Contribution and agent requirements are defined in [AGENTS.md](AGENTS.md) and [branch/commit governance](docs/governance/branch-and-commit-policy.md).
