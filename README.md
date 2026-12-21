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

Current protected `main`: `0f7dcc57080ef16f27b55b4753cdf7cb36f3212e` (2026-12-21). PR [#329](https://github.com/mojtaba-arvin/openstrategist/pull/329) merged the collector telemetry best-effort fix and Outcome Observer direct-script import fix. The self-owned pilot's end-to-end execution-to-outcome gate remains open.

### Evidence and processing

- Owner-owned portfolio ingestion was verified by Gateway run [#49968572629](https://github.com/mojtaba-arvin/github-agent-gateway/actions/runs/49968572629): 20/20 repositories succeeded, with 14,001 Evidence records. Destination PR [#236](https://github.com/mojtaba-arvin/openstrategist/pull/236) merged at `b8e0ac3c63f82fb6b7d714c8f4868aff1b89c5bb`. This is the self-owned path, not third-party Collector App acceptance.
- The canonical Evidence Ledger on current `main` summarizes 258 bundles and 55,102 records: 2,846 project-specific, 51,662 unattributed, and 594 unknown. Unattributed/unknown records remain explicitly classified. Ledger digest: `a8f36e5868d0c009ff834f09f974c439dff6de8a4f70f3c594530f1cb8241891`.
- Full-corpus processing run [#50520159473](https://github.com/mojtaba-arvin/openstrategist/actions/runs/50520159473) processed 301 bundles / 61,431 evidence records and passed 328 regression tests. Its report read-back preserved the quarantine: 1,448 ledger records reference the unavailable source bundle, and 1,415 distinct DecisionClaim evidence IDs remain blocked. Issue [#297](https://github.com/mojtaba-arvin/openstrategist/issues/297) is closed after that verification. The processing-run input totals and canonical accepted-ledger totals are different measures; neither is a customer-value result.

### Decision and authorization

- Latest persisted proposal: `decision-proposal:sha256:f9b1e9c1ea8c0ded2bef48ae7676ae0262603c9f7f7d5f610e3e449219129b3f`. It has no recommended option.
- Matching accepted Decision Record: `decision:openstrategist-gather-distinguishing-evidence-2026-12-19`, selecting only `gather-distinguishing-evidence`. It permits the exact allowlisted, bounded, read-only evidence collector with persistence disabled; it does not select a hypothesis for falsification or authorize a product/repository intervention.
- The registered Measurement Contract window ended at `2026-12-19T12:17:00Z`. No extension or new window is registered. The accepted Decision Record therefore does not authorize a new collection dispatch now.

### Execution and outcome

The append-only Execution Ledger contains three immutable `not_executed` records:
- [Preflight #50229924423](https://github.com/mojtaba-arvin/openstrategist/actions/runs/50229924423): `measurement_contract_not_registered`.
- [Preflight #50439791617](https://github.com/mojtaba-arvin/openstrategist/actions/runs/50439791617): `measurement_contract_window_invalid`.
- [Preflight #50468692205](https://github.com/mojtaba-arvin/openstrategist/actions/runs/50468692205): `human_decision_record_does_not_match_current_proposal` at that historical source SHA, before the matching accepted record was available to that preflight.

Execution Ledger digest: `3a233eb07aa966d84fb03c6bcbff949a2714800dde37c3d77fa8aba64e67fdd8`. There is no `executed` record, merge SHA, post-action observation, or outcome. Issues [#70](https://github.com/mojtaba-arvin/openstrategist/issues/70) and [#227](https://github.com/mojtaba-arvin/openstrategist/issues/227) remain open for execution-linked observation and the Gateway execution-record round trip.

### Integrations and remaining work

- OpenStrategist [#309](https://github.com/mojtaba-arvin/openstrategist/issues/309) remains open for sanitized per-repository API-usage telemetry. Its collector implementation and failure-isolation regression tests are merged, including [PR #329](https://github.com/mojtaba-arvin/openstrategist/pull/329) at `0f7dcc57080ef16f27b55b4753cdf7cb36f3212e`. Gateway [PR #10368](https://github.com/mojtaba-arvin/github-agent-gateway/pull/10368) is still under policy validation; it removes scheduled/batch ingestion, requires exact collector-map scope and one-page limits, keeps the destination read-only, and removes destination persistence/automatic merge. The Gateway source pin and live sanitized artifact read-back remain unverified.
- The exact-source-bundle implementation is merged in [PR #325](https://github.com/mojtaba-arvin/openstrategist/pull/325). Issue #312 remains open for live opt-in acceptance, but the current Decision Record forbids persistence; a separate owner-approved decision and fresh Gateway preflight are required first.
- The public Collector App lane remains open under [#29](https://github.com/mojtaba-arvin/openstrategist/issues/29) only for App registration/publication and installation by an independent external maintainer. The self-owned Gateway ingestion path does not prove third-party installation.
- PRs [#320](https://github.com/mojtaba-arvin/openstrategist/pull/320), [#325](https://github.com/mojtaba-arvin/openstrategist/pull/325), and [#329](https://github.com/mojtaba-arvin/openstrategist/pull/329) preserve their implementation changes on `main`. The two superseded telemetry refs `fix/issue-309-telemetry-accounting` (`b2cbee804ab09a948667277bc0d601c73a10513d`) and `fix/issue-309-telemetry-best-effort` (`4b52256b0af48a283ec19bbde8763cfa806d29b5`) have no unique changed-file content: both changed-file blob SHAs exactly match current `main`. Their GH-005 retirement is pending the configured Gateway qualification request [#10671](https://github.com/mojtaba-arvin/github-agent-gateway/issues/10671); its preview was admitted, but the durable Apply queue has not yet returned a terminal result. The delay is tracked in Gateway queue-recovery issue [#10538](https://github.com/mojtaba-arvin/github-agent-gateway/issues/10538). The pending-work index [#160](https://github.com/mojtaba-arvin/openstrategist/issues/160) has not yet reflected this merge/cleanup state.

The coordinating pilot roadmap is [Issue #71](https://github.com/mojtaba-arvin/openstrategist/issues/71). Remaining acceptance is a fresh owner-approved measurement window and exact-SHA Gateway preflight, safe read-only collection and artifact read-back, append-only execution-record verification, and an execution-linked Outcome Observer result. The public Collector App installation is a separate external acceptance. No action, causal bottleneck, customer value, or outcome is inferred from repository activity or CI success.

The production policy remains fail-closed: no direct default-branch writes, force-pushes, governance bypass, CI weakening, secrets, releases, deployments, external writes, or autonomous branch deletion. A green CI run or merged pull request is engineering evidence, not proof of project success. Hosted multi-tenancy and external product-value claims are not represented as implemented.

Contribution and agent requirements are defined in [AGENTS.md](AGENTS.md) and [branch/commit governance](docs/governance/branch-and-commit-policy.md).
