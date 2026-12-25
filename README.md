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

Protected default branch: [main](https://github.com/mojtaba-arvin/openstrategist/tree/main) (live branch reference; intentionally not pinned to a self-referential commit SHA). Status reviewed 2026-12-26. PR [#331](https://github.com/mojtaba-arvin/openstrategist/pull/331) reconciled the Gateway telemetry and branch-lifecycle status; its working branch was deleted after merge. PR [#329](https://github.com/mojtaba-arvin/openstrategist/pull/329) merged the collector telemetry best-effort fix and Outcome Observer direct-script import fix. The self-owned pilot's end-to-end execution-to-outcome gate remains open.

### Evidence and processing

- Owner-owned portfolio ingestion was verified by Gateway run [#49968572629](https://github.com/mojtaba-arvin/github-agent-gateway/actions/runs/49968572629): 20/20 repositories succeeded, with 14,001 Evidence records. Destination PR [#236](https://github.com/mojtaba-arvin/openstrategist/pull/236) merged at `b8e0ac3c63f82fb6b7d714c8f4868aff1b89c5bb`. This is the self-owned path, not third-party Collector App acceptance.
- The canonical Evidence Ledger on current `main` summarizes 258 bundles and 55,102 records: 2,846 project-specific, 51,662 unattributed, and 594 unknown. Unattributed/unknown records remain explicitly classified. Ledger digest: `a8f36e5868d0c009ff834f09f974c439dff6de8a4f70f3c594530f1cb8241891`.
- Full-corpus processing run [#50520159473](https://github.com/mojtaba-arvin/openstrategist/actions/runs/50520159473) processed 301 bundles / 61,431 evidence records and passed 328 regression tests. Its report read-back preserved the quarantine: 1,448 ledger records reference the unavailable source bundle, and 1,415 distinct DecisionClaim evidence IDs remain blocked. Issue [#297](https://github.com/mojtaba-arvin/openstrategist/issues/297) is closed after that verification. The processing-run input totals and canonical accepted-ledger totals are different measures; neither is a customer-value result.

### Gate 1 owner-portfolio intake — 2026-12-26

- The frozen cohort remains 12 distinct Strategic Projects across three lifecycle strata (four per stratum); the self-owned OpenStrategist pilot and unattributed repositories remain excluded.
- Gateway read-only ingestion run [#51862298339](https://github.com/mojtaba-arvin/github-agent-gateway/actions/runs/51862298339) completed successfully for the first five allowlisted source repository IDs. Exact validated bundle bytes were persisted through PR [#417](https://github.com/mojtaba-arvin/openstrategist/pull/417), merged at `725c3f80849c440cac7a6084352fb2139865fca0`.
- Full-corpus processing run [#51864882274](https://github.com/mojtaba-arvin/openstrategist/actions/runs/51864882274) is queued. The canonical ledger totals above are the last verified projection and are not yet refreshed to include this batch; do not infer new counts until processing and artifact read-back complete.
- Seven allowlisted source IDs remain in two serialized batches (five plus two). The collector enforces its 60-minute spacing and per-run budget; Issue [#414](https://github.com/mojtaba-arvin/openstrategist/issues/414) records the current run timestamp and next eligible time.
- This intake is source evidence only. It does not establish 12 completed project cases, a P3 execution, an outcome, or a Gate 1 pass. No source repository was written and no raw issue/PR text was persisted.

### Decision and authorization

- Last v1.1 proposal: `decision-proposal:sha256:f9b1e9c1ea8c0ded2bef48ae7676ae0262603c9f7f7d5f610e3e449219129b3f`. It had no recommended option. Its matching Decision Record, `decision:openstrategist-gather-distinguishing-evidence-2026-12-19`, is historical and is not reused as authorization for v1.2 execution.
- The owner-portfolio Gate 1 cohort now follows the v1.2 standing delegation documented in [Issue #354](https://github.com/mojtaba-arvin/openstrategist/issues/354) and [validation-gates.md](docs/strategy/validation-gates.md): `owner-instruction:2026-12-25-complete-remaining-repository-work`, policy `openstrategist-owner-portfolio-gate1`. It permits only bounded Gateway-mediated P3 repository actions after each project has a Measurement Contract registered after baseline extraction and before action, plus a Decision Record bound to the exact proposal, project, selected option, repository scope, action class, and contract.
- The prior v1.1 Measurement Contract window ended at `2026-12-19T12:17:00Z` and is not reused. The v1.2 delegation does not bypass per-project baselines, counterfactuals, exact-SHA Gateway preflight, append-only Execution Ledger recording, or post-action Outcome Observer verification. No project has a verified v1.2 P3 execution or attributable outcome yet; no per-action human review is claimed.

### Execution and outcome

The append-only Execution Ledger contains three immutable `not_executed` records:
- [Preflight #50229924423](https://github.com/mojtaba-arvin/openstrategist/actions/runs/50229924423): `measurement_contract_not_registered`.
- [Preflight #50439791617](https://github.com/mojtaba-arvin/openstrategist/actions/runs/50439791617): `measurement_contract_window_invalid`.
- [Preflight #50468692205](https://github.com/mojtaba-arvin/openstrategist/actions/runs/50468692205): `human_decision_record_does_not_match_current_proposal` at that historical source SHA, before the matching accepted record was available to that preflight.

Execution Ledger digest: `3a233eb07aa966d84fb03c6bcbff949a2714800dde37c3d77fa8aba64e67fdd8`. There is no `executed` record, merge SHA, post-action observation, or outcome. Issues [#70](https://github.com/mojtaba-arvin/openstrategist/issues/70) and [#227](https://github.com/mojtaba-arvin/openstrategist/issues/227) remain open for execution-linked observation and the Gateway execution-record round trip.

### Integrations and remaining work

- OpenStrategist [#309](https://github.com/mojtaba-arvin/openstrategist/issues/309) remains open for sanitized per-repository API-usage telemetry. The collector implementation merged in [PR #313](https://github.com/mojtaba-arvin/openstrategist/pull/313) at `13ce41432c60bb15a1a7170b7fa38fa6ed2c6b44`; Gateway [PR #9988](https://github.com/mojtaba-arvin/github-agent-gateway/pull/9988) advanced its immutable source pin to that exact SHA. OpenStrategist [PR #329](https://github.com/mojtaba-arvin/openstrategist/pull/329) merged best-effort telemetry failure handling at `0f7dcc57080ef16f27b55b4753cdf7cb36f3212e`. Gateway [PR #10368](https://github.com/mojtaba-arvin/github-agent-gateway/pull/10368) merged at `973ac211b538dc59dfc02bef512ff55b9f04e667`, enforcing Gateway-only, exact-allowlist, one-page, read-only collection and removing scheduled/batch collection and destination persistence. Gateway import-path repair [PR #10003](https://github.com/mojtaba-arvin/github-agent-gateway/pull/10003) merged at `418e14104b3b0f1fd57b072500313693b55a386f`; bounded run [#50524287831](https://github.com/mojtaba-arvin/github-agent-gateway/actions/runs/50524287831) collected 778 Evidence records and destination [PR #314](https://github.com/mojtaba-arvin/openstrategist/pull/314) merged at `9799279b3c28b89d97b7105549804625ac1d208f`. This does not prove that the sanitized per-repository `api-usage.json` artifact was uploaded and read back. The previous Measurement Contract window expired at `2026-12-19T12:17:00Z`; a fresh owner-approved window and exact-SHA Gateway preflight are required before any new live collection.
- The exact-source-bundle implementation is merged in [PR #325](https://github.com/mojtaba-arvin/openstrategist/pull/325). Issue #312 remains open for live opt-in acceptance, but the current Decision Record forbids persistence; a separate owner-approved decision and fresh Gateway preflight are required first.
- The public Collector App lane remains open under [#29](https://github.com/mojtaba-arvin/openstrategist/issues/29) only for App registration/publication and installation by an independent external maintainer. The self-owned Gateway ingestion path does not prove third-party installation.
- PRs [#320](https://github.com/mojtaba-arvin/openstrategist/pull/320), [#325](https://github.com/mojtaba-arvin/openstrategist/pull/325), and [#329](https://github.com/mojtaba-arvin/openstrategist/pull/329) preserve their implementation changes on `main`. The two superseded telemetry refs `fix/issue-309-telemetry-accounting` and `fix/issue-309-telemetry-best-effort` were retired by Gateway GH-005 requests [#10765](https://github.com/mojtaba-arvin/github-agent-gateway/issues/10765) and [#10766](https://github.com/mojtaba-arvin/github-agent-gateway/issues/10766); each returned DELETE 204 and immediate ref read-back 404, with both changed paths preserved on `main` and no unique content discarded. The later archived Issue #63 observation ref and superseded Issue #344 work ref were retired by Gateway requests [#13168](https://github.com/mojtaba-arvin/github-agent-gateway/issues/13168) and [#13172](https://github.com/mojtaba-arvin/github-agent-gateway/issues/13172), also with DELETE 204 and immediate 404 read-back. The Issue #63 observation is preserved by its verified annotated archive tag; all eight Issue #344 branch-specific changed paths are preserved on `main`. The machine-maintained pending-work index [#160](https://github.com/mojtaba-arvin/openstrategist/issues/160) is the source of truth for live branch-to-Issue/PR relationships, active claims, and unlinked refs. It is refreshed from GitHub state; check it before starting or retiring work, and do not infer completion from an old README snapshot.

The coordinating pilot roadmap is [Issue #71](https://github.com/mojtaba-arvin/openstrategist/issues/71). Remaining Gate 1 acceptance is the complete 12-project evidence intake and processing; per-project baseline, Measurement Contract, counterfactual, P1/P2/P3, review, and scoring; at least three distinct-project owner-delegated material P3 executions with exact-SHA Gateway preflight and append-only execution records; and verified post-action observations/outcomes. The first five source bundles are not a completed cohort. The public Collector App installation remains a separate third-party acceptance. No action, causal bottleneck, customer value, or outcome is inferred from repository activity or CI success.

The production policy remains fail-closed: no direct default-branch writes, force-pushes, governance bypass, CI weakening, secrets, releases, deployments, external writes, or unguarded branch deletion. Branch retirement requires explicit owner authorization, exact-SHA Gateway preflight, and post-delete absence verification. A green CI run or merged pull request is engineering evidence, not proof of project success. Hosted multi-tenancy and external product-value claims are not represented as implemented.

Contribution and agent requirements are defined in [AGENTS.md](AGENTS.md) and [branch/commit governance](docs/governance/branch-and-commit-policy.md).
