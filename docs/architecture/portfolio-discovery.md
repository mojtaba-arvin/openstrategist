# Owner portfolio discovery and reconciliation

Issue: [#63](https://github.com/mojtaba-arvin/openstrategist/issues/63)

## Boundary

The owner portfolio is a registry of GitHub repository resources, not a list of strategic projects. Repository IDs are the stable identity; owner/name locators can change. A repository does not become a Strategic Project merely because it is owned by the operator.

The public OpenStrategist destination stores only explicitly public repositories whose owner ID and login match the configured personal account. Private/internal repository identifiers and metadata are never persisted by this public-manifest engine, even if a future policy changes its private-source flag. Archived and disabled public repositories may remain in the inventory but are not eligible for collection under the default policy.

## Discovery source

The expected provider input is a sanitized inventory produced by the existing GitHub Agent Gateway App installation. It contains:

- Verified owner identity (numeric GitHub user ID and login).
- Non-secret App installation ID/connection identity.
- A UTC observation timestamp.
- Pagination count, explicit completion state, and pagination-exhausted proof.
- Repository records with immutable ID, canonical full name, owner identity, explicit visibility, default branch, archived state, and disabled state.

The existing Gateway App is the source of truth for the operator-owned portfolio. Its installation-wide public-owner inventory operation (GH-023) is live and was verified for this owner on 2026-12-25 through Gateway Issue #15072: 29 public repositories, one page, pagination exhausted, owner ID/login matched, installation `189590100`. This inventory is distinct from the separate third-party Collector App path in ADR-0008; ADR-0012 explicitly reuses the existing Gateway App for owner-owned repository discovery and exact per-repository read-only collection. Do not register a second Collector App for this owner portfolio.

## Manifest and idempotency

The canonical state format is `schemas/portfolio-manifest-v1.schema.json`. Reconciliation is implemented by `scripts/portfolio.py`.

- The manifest is sorted by immutable repository ID.
- First-seen and last-changed timestamps are retained in the stable manifest. Each run also emits an append-only observation record with the last observation timestamp, source connection identity, pagination completeness, public repository IDs, and manifest digest.
- An unchanged complete inventory produces byte-equivalent manifest data even when the observation timestamp changes.
- A partial or truncated inventory can add/update observed eligible records, but it never marks missing records as absent.
- A complete inventory that no longer contains a previously public repository changes it to `not_observed`; it does not guess whether the cause was deletion, deselection, access revocation, or visibility change.
- A same-ID owner change is recorded as `transferred`, while the newly observed owner and locator are not persisted.
- A same-ID name change appends the previous public locator to `previous_names`.
- A public repository becoming private/internal is removed from collection eligibility and its new locator/visibility is not persisted.
- Archived and disabled state is explicit and prevents collection unless the policy allows archived sources.
- Unknown visibility, owner identity, or access proof never enters the collection queue.
- Duplicate repository IDs, invalid source identity, or owner mismatch fail closed.

The current public destination cannot safely preserve new private-repository identifiers or metadata. Therefore private repositories are not part of this manifest. Deletion versus access revocation remains `not_observed` unless a future trusted provider contract supplies distinct, independently verified lifecycle evidence.

## Execution

The CLI accepts a Gateway-produced snapshot, the versioned autonomy policy, an optional existing manifest, and an output path:

`python3 -m scripts.portfolio --snapshot SNAPSHOT.json --policy policies/autonomy/v1/self-owned-pilot.example.json --existing-manifest CURRENT.json --output NEXT.json --observation-output OBSERVATION.json`

The observation record contains only verified public owner-owned repository IDs; it never includes private/internal identifiers or metadata. The manifest remains unchanged for an identical inventory, while the separate observation record captures every run. This reconciliation module is deterministic and does not call GitHub. The scheduled Gateway adapter, destination PR/read-back, and live installation acceptance remain pending Gateway #1288. Discovery does not modify source repositories and does not authorize collection by itself; the autonomy policy must separately permit the repository and action. The live GH-023 inventory reconciles to the current manifest's 29 eligible public repositories. The current autonomy policy is owner-owned, public-only, non-archived, and requires verified ownership. The downstream Gateway ingestion workflow currently adds a second exact-ID check against `data/projects/collector-map.json`; that map presently contains only the OpenStrategist repository. The next integration change must let policy-eligible owner repositories enter collection as provisional source candidates without assigning them to `project-openstrategist-demo` or treating repository IDs as project IDs.
