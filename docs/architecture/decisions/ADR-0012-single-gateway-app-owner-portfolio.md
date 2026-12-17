# ADR-0012: Reuse the existing Gateway App for the operator-owned repository portfolio

- Status: Accepted
- Date: 2026-12-17
- Owners: OpenStrategist architecture; GitHub Agent Gateway

## Context

The operator's repositories already use one GitHub App: the existing Gateway App. The evidence-ingestion implementation had introduced separate `OPENSTRATEGIST_COLLECTOR_APP_ID` and `OPENSTRATEGIST_COLLECTOR_APP_PRIVATE_KEY` configuration, pointing to a different App ID with no matching source installations. That split caused source discovery to find zero repositories even though the Gateway App was already installed on the intended repositories.

The operator-owned portfolio does not require an additional public Collector App or a second installation identity.

## Decision

Use the existing Gateway App identity for both source discovery/read and destination persistence:

- Read `GATEWAY_APP_ID` and `GATEWAY_APP_PRIVATE_KEY` from the Gateway repository's existing protected configuration.
- Use the App JWT only to enumerate installations and selected repositories belonging to that same App.
- Mint a distinct installation token for each source repository with only read permissions, including Checks read.
- Recheck exact repository ID, public visibility, archive/fork state, and activity eligibility before collection.
- Mint a separate destination token for `mojtaba-arvin/openstrategist`, scoped only to that repository and the required write permissions.
- Keep the Gateway Inbox token separate and scoped only to the Gateway repository.
- Never pass App private keys, JWTs, or installation tokens into collector subprocesses, Evidence Bundles, Issues, artifacts, or logs.

There is no `OPENSTRATEGIST_COLLECTOR_APP_ID` or `OPENSTRATEGIST_COLLECTOR_APP_PRIVATE_KEY` dependency in the operator-owned collection path. Do not create or install a second App to satisfy it.

## Security model

The App registration and installation grant the union of permissions needed by the supported operations. Individual installation tokens narrow those grants:

| Token | Repository scope | Permissions |
|---|---|---|
| Source reader | Exactly one source repository | Read-only, including Checks |
| Destination writer | Exactly OpenStrategist | Only required destination write permissions |
| Gateway Inbox | Exactly GitHub Agent Gateway | Only required Issue/Actions permissions |

The App identity may hold write permissions at the registration/installation level, but source tokens are minted with a read-only permission subset and exact single-repository scope. Source code is not executed, and the destination writer token is not used for source reads.

## Consequences

- The operator-owned portfolio uses the existing App and existing installation coverage; no second App registration, private key, installation, or secret rotation is needed.
- Source discovery and destination persistence share an App identity but not tokens, repository scope, or permission sets.
- The current ingestion workflow can discover only repositories selected in installations of the existing Gateway App.
- Future ingestion from independently owned third-party repositories remains a separate product decision. The proposed public OpenStrategist Collector App in ADR-0008 is deferred and is not part of this deployment.
- If the Gateway App installation lacks a required permission, update that same App/installation; do not introduce a second App.

## Validation

- Gateway source-discovery and evidence-ingestion workflows use only `GATEWAY_APP_ID` and `GATEWAY_APP_PRIVATE_KEY`.
- Source-token tests assert the permission map is read-only and includes Checks read.
- A live ingestion run must confirm that the selected repository inventory and all existing eligible candidates reconcile without a false unavailable transition.
