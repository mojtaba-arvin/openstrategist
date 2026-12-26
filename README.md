# OpenStrategist

OpenStrategist is an evidence-driven strategic reasoning framework for software projects. It connects project context with traceable evidence, evaluates falsifiable bottleneck hypotheses, and helps accountable humans make and learn from strategic decisions.

It is not a repository activity dashboard or a universal project-health score. A Strategic Project may span multiple repositories and non-repository evidence sources.

## Documentation

- [Local-first installation and first run](docs/local-first.md)

Start with the [documentation index](docs/README.md), especially:

- [Product objective and pilot success criteria](docs/strategy/product-objective-and-pilot-success.md)
- [Gate 1 v1.2 public verdict (2026-12-26)](docs/reports/2026-12-26-gate1-verdict.md)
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
- The canonical Evidence Ledger on current `main` contains **393 bundles / 74,510 records**: 17,733 project-specific, 56,183 unattributed, and 594 unknown. Unattributed/unknown records remain explicitly classified. Ledger digest: `2aae5e96cdbd357460c718c36efd035c90b204f1fd2aff0247e4aa704ae24aa6`.
- Canonical compressed payload: `data/evidence-ledger/ledger.json.gz`, 50,557,169 bytes; payload SHA-256 `598800081182aa4219c6c555bd4ecb0aa54533689111fef1d9b9ca5a0ef5669f`. The analysis view excludes one quarantined bundle (1,448 records): 392 bundles / 73,062 records, digest `3edc6bcf443eae4a49d9f44f0ed1fd44643802b08fcd9ea6442399485eefed11`.
- Canonical Decision Proposal history contains 20 schema-valid proposals; digest `dfa49e4f83b720d82b6ee2e92cada8782c9f0e0051b9eebd642b6cc0bd226ac1`. Both canonical artifacts were persisted and read back from `main` through [PR #438](https://github.com/mojtaba-arvin/openstrategist/pull/438) at `003d75b28b4a1be2b81b7db676798df30017c483`.
- Full-corpus processing run [#50520159473](https://github.com/mojtaba-arvin/openstrategist/actions/runs/50520159473) processed 301 bundles / 61,431 evidence records and passed 328 regression tests. Its report read-back preserved the quarantine: 1,448 ledger records reference the unavailable source bundle, and 1,415 distinct DecisionClaim evidence IDs remain blocked. Issue [#297](https://github.com/mojtaba-arvin/openstrategist/issues/297) is closed after that verification. The processing-run input totals and canonical accepted-ledger totals are different measures; neither is a customer-value result.

### Gate 1 verdict — 2026-12-26

- The frozen cohort contains 12 distinct Strategic Projects, four in each of the three predeclared lifecycle strata. The OpenStrategist self-pilot and 149 unassociated public repository sources remain excluded.
- Three read-only Gateway batches collected all 12 exact allowlisted source repository IDs: 2,087 + 2,259 + 844 = **5,190 source evidence records**. The original bundle bytes were persisted through PRs [#417](https://github.com/mojtaba-arvin/openstrategist/pull/417), [#426](https://github.com/mojtaba-arvin/openstrategist/pull/426), and [#433](https://github.com/mojtaba-arvin/openstrategist/pull/433).
- Final post-Batch-03 projection [run #51936429571](https://github.com/mojtaba-arvin/openstrategist/actions/runs/51936429571) passed **407 regression tests**. Its artifact reports 393 full-ledger bundles / 74,510 records and 392 analysis bundles / 73,062 records after excluding one quarantined bundle (1,448 records). Decision-output audit passed with zero issues, zero unresolved references, zero blocked claims, and traceability 1.0.
- Across all 12 cohort projects, baselines remain unknown; SBD returned `no_defensible_hypothesis`; NBA recommended evidence gathering; no project-specific Measurement Contracts, Decision Records, P3 executions, or attributable post-action observations exist.
- **Gate 1 verdict: INCONCLUSIVE**, not pass or fail. The complete baseline/counterfactual/action/outcome protocol was not reached. The three-project material-P3 threshold is unchanged; repository activity, collection success, traceability, and green CI are not strategic outcomes.
- Read the [versioned public Gate 1 v1.2 verdict](docs/reports/2026-12-26-gate1-verdict.md). The validated projection is reproducible from the frozen cohort, protocol, and exact source references. The full ledger and 20-entry proposal history were persisted through Gateway request [#17295](https://github.com/mojtaba-arvin/github-agent-gateway/issues/17295), target run [#51939342533](https://github.com/mojtaba-arvin/openstrategist/actions/runs/51939342533), and [PR #438](https://github.com/mojtaba-arvin/openstrategist/pull/438). Exact main read-back confirmed all three Git blobs, the 393/74,510 ledger summary, and the 20-proposal history digest.
- No source repository was written. Coverage remains bounded/partial where collector page and PR-check limits apply; the 149 unassociated sources are not treated as Strategic Projects.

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

- OpenStrategist [#309](https://github.com/mojtaba-arvin/openstrategist/issues/309) is closed after the sanitized per-repository API-usage implementation and Gateway integration were merged ([PR #313](https://github.com/mojtaba-arvin/openstrategist/pull/313), [PR #329](https://github.com/mojtaba-arvin/openstrategist/pull/329), Gateway [PR #10368](https://github.com/mojtaba-arvin/github-agent-gateway/pull/10368), and Gateway [PR #10003](https://github.com/mojtaba-arvin/github-agent-gateway/pull/10003)). The earlier bounded run [#50524287831](https://github.com/mojtaba-arvin/github-agent-gateway/actions/runs/50524287831) collected 778 Evidence records and destination [PR #314](https://github.com/mojtaba-arvin/openstrategist/pull/314) merged at `9799279b3c28b89d97b7105549804625ac1d208f`. This implementation history does not prove that a new sanitized per-repository `api-usage.json` artifact has been uploaded and read back, and it is not a Gate 1 project outcome. The expired v1.1 Measurement Contract window is historical; the current owner-portfolio cohort follows the v1.2 controls described above.
- The exact-source-bundle persistence implementation is complete and [Issue #312](https://github.com/mojtaba-arvin/openstrategist/issues/312) is closed after [PR #325](https://github.com/mojtaba-arvin/openstrategist/pull/325). Current owner-portfolio batch persistence is tracked separately in [Issue #414](https://github.com/mojtaba-arvin/openstrategist/issues/414) and uses the exact-byte Gateway-to-PR path; it does not authorize unrelated telemetry persistence or source-repository writes.
- The public Collector App lane remains open under [#29](https://github.com/mojtaba-arvin/openstrategist/issues/29) only for App registration/publication and installation by an independent external maintainer. The self-owned Gateway ingestion path does not prove third-party installation.
- PRs [#320](https://github.com/mojtaba-arvin/openstrategist/pull/320), [#325](https://github.com/mojtaba-arvin/openstrategist/pull/325), and [#329](https://github.com/mojtaba-arvin/openstrategist/pull/329) preserve their implementation changes on `main`. The two superseded telemetry refs `fix/issue-309-telemetry-accounting` and `fix/issue-309-telemetry-best-effort` were retired by Gateway GH-005 requests [#10765](https://github.com/mojtaba-arvin/github-agent-gateway/issues/10765) and [#10766](https://github.com/mojtaba-arvin/github-agent-gateway/issues/10766); each returned DELETE 204 and immediate ref read-back 404, with both changed paths preserved on `main` and no unique content discarded. The later archived Issue #63 observation ref and superseded Issue #344 work ref were retired by Gateway requests [#13168](https://github.com/mojtaba-arvin/github-agent-gateway/issues/13168) and [#13172](https://github.com/mojtaba-arvin/github-agent-gateway/issues/13172), also with DELETE 204 and immediate 404 read-back. The Issue #63 observation is preserved by its verified annotated archive tag; all eight Issue #344 branch-specific changed paths are preserved on `main`. The machine-maintained pending-work index [#160](https://github.com/mojtaba-arvin/openstrategist/issues/160) is the source of truth for live branch-to-Issue/PR relationships, active claims, and unlinked refs. It is refreshed from GitHub state; check it before starting or retiring work, and do not infer completion from an old README snapshot.

The coordinating pilot roadmap is [Issue #71](https://github.com/mojtaba-arvin/openstrategist/issues/71). Remaining Gate 1 acceptance is the complete 12-project evidence intake and processing; per-project baseline, Measurement Contract, counterfactual, P1/P2/P3, review, and scoring; at least three distinct-project owner-delegated material P3 executions with exact-SHA Gateway preflight and append-only execution records; and verified post-action observations/outcomes. The first five source bundles are not a completed cohort. The public Collector App installation remains a separate third-party acceptance. No action, causal bottleneck, customer value, or outcome is inferred from repository activity or CI success.

The production policy remains fail-closed: no direct default-branch writes, force-pushes, governance bypass, CI weakening, secrets, releases, deployments, external writes, or unguarded branch deletion. Branch retirement requires explicit owner authorization, exact-SHA Gateway preflight, and post-delete absence verification. A green CI run or merged pull request is engineering evidence, not proof of project success. Hosted multi-tenancy and external product-value claims are not represented as implemented.

Contribution and agent requirements are defined in [AGENTS.md](AGENTS.md) and [branch/commit governance](docs/governance/branch-and-commit-policy.md).
