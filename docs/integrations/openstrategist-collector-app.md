# Deferred: OpenStrategist Collector GitHub App

**Status: Required for Gate 1 third-party cohort intake; the dedicated OpenStrategist Collector App is not yet registered or deployed. Do not register a second App for the operator-owned repository portfolio.** Current collection of the operator's own repositories uses the existing Gateway GitHub App for both source reads and destination writes, with separately scoped installation tokens; see [ADR-0012](../architecture/decisions/ADR-0012-single-gateway-app-owner-portfolio.md). This separate read-only App is required to onboard independently owned public projects without manual owner data entry.

## One-time product-owner registration (required before Gate 1 cohort intake)

1. Open GitHub **Settings → Developer settings → GitHub Apps → New GitHub App**.
2. Use [the versioned manifest](openstrategist-collector-app-manifest.json) as the exact configuration source.
3. Set the App visibility to **Public**.
4. Configure no webhook URL and no webhook events. This initial transport is scheduled polling, not webhook delivery.
5. Keep OAuth disabled.
6. Confirm every requested permission is `read`; do not add any write permission.
7. Create the App and generate its private key.
8. Add the App ID as the Gateway Actions variable `OPENSTRATEGIST_COLLECTOR_APP_ID` and the private key as the Gateway Actions secret `OPENSTRATEGIST_COLLECTOR_APP_PRIVATE_KEY`.
9. Publish the App's public installation page.

The private key must exist only in the operator-controlled Gateway repository. Do not put it in OpenStrategist source files, a third-party repository, an Issue, an artifact, or a log.

## Target-owner experience (the only required owner action)

The maintainer opens the public App installation page, installs the App, and selects the repository or repositories to authorize. That is the entire source-side setup. No workflow, secret, Issue, collaborator invitation, CLI command, or code change is needed.

## Proposed permission rationale

| Permission | Why it is read |
|---|---|
| Metadata | Verify repository identity and selected installation scope |
| Contents | Read repository, commit, and release metadata |
| Issues | Read minimized Issue metadata; bodies/comments are not collected |
| Pull requests | Read minimized PR metadata; bodies/comments are not collected |
| Actions | Read workflow-run metadata only |

The Gateway creates a short-lived installation token scoped to one repository ID immediately before collection. Private, internal, and unknown-visibility repositories are excluded from the public destination.

## Proposed operational ownership

- OpenStrategist owns the Evidence Bundle and provisional source-candidate contracts.
- Gateway owns scheduled discovery, exact-source token creation, collection orchestration, destination PRs, and the machine-populated Issue Inbox.
- The existing Gateway operator App is used only for a separate, exact-destination writer token scoped to OpenStrategist.
- The Collector App never receives destination write permission.