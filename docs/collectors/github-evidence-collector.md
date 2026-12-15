# GitHub evidence collector

## Scope

The first collector is a read-only Python command-line tool. It uses only the Python standard library at runtime and GitHub REST API v3. It produces one canonical Evidence Bundle per explicitly mapped Strategic Project or per automatically discovered provisional source candidate. The existing explicit mapping mode remains supported for local users.

It is not a webhook service, hosted database, background daemon, or automatic repository writer. It does not create labels, issues, pull requests, branches, or comments.

## Authentication

Local use prefers the user's existing GitHub CLI session:

```sh
gh auth login
gh auth status
```

The collector reads `GH_TOKEN` or `GITHUB_TOKEN` from the process environment when supplied; otherwise it runs `gh auth token`. Never pass a token as a command-line argument, put it in the mapping file, commit it, or print it. Use a short-lived credential with read-only access to the selected repositories.

The manual GitHub Actions workflow uses its own `GITHUB_TOKEN` with only `contents: read`, `issues: read`, `pull-requests: read`, and `actions: read`. That token is scoped to the repository running the workflow. It can read public repositories through the public API, but it does not automatically grant access to other private repositories. For private cross-repository collection, run locally with a GitHub CLI identity that already has access, or provide a short-lived least-privilege token through a trusted runtime. The product GitHub App private key is not stored in this repository and no PAT/App private-key Actions secret is required by default.

## Explicit project mapping

Create a JSON mapping file. A project may map to multiple repositories; each repository is explicitly assigned to the project. The same repository may appear under multiple projects only when the owner intentionally declares that relationship. The collector does not infer project identity from repository names, topics, or organization membership.

Example: [project-map.example.json](../../examples/collector/project-map.example.json)

```json
{
  "projects": [
    {
      "project_id": "project-alpha",
      "repositories": [
        "owner/api",
        "owner/web"
      ]
    }
  ]
}
```

Each project requires a non-empty unique `project_id` and at least one unique `owner/repository` name. The collector emits one bundle per project.

## Automatic installed-repository mode

The central Gateway workflow invokes the same collector with one repository selected by the read-only OpenStrategist Collector App. It supplies the immutable GitHub repository ID and deterministic provisional candidate ID; no project-map file is needed:

```sh
GH_TOKEN="$SHORT_LIVED_EXACT_REPOSITORY_TOKEN" \
python3 scripts/github_collector.py \
  --repository public-owner/project \
  --repository-id 123456789 \
  --installation-id 987654321 \
  --project-id github-repository-123456789 \
  --candidate-output ./evidence-output/source-candidate.json \
  --output-dir ./evidence-output
```

The mode rechecks the repository ID and explicitly public visibility immediately before collection. It emits a provisional candidate manifest with unknown attribution and uncertain lifecycle classification; it does not claim that a repository equals a validated strategic project. Candidate identity survives repository rename/transfer because it is derived from the immutable repository ID. The source App installation ID is retained as connection provenance, never as the repository identity. Private, internal, and unknown-visibility sources are rejected.

The candidate manifest is validated against [source-candidate.schema.json](../../schemas/source-candidate.schema.json). Bundle filenames include the bundle ID so repeated snapshots do not overwrite earlier local exports.

## Local usage

Python 3.10+ is recommended. No runtime package installation is required.

```sh
python3 scripts/github_collector.py \
  --mapping examples/collector/project-map.example.json \
  --output-dir ./evidence-output \
  --max-pages-per-endpoint 10
```

The default page size is 100 and the default maximum is 10 pages per endpoint. Increase the bound deliberately when needed. If another page exists after the configured limit, coverage is marked `partial`; the collector never claims completeness after truncation.

The collector writes JSON files locally using atomic temporary-file replacement. Bundle filenames include their bundle IDs. It prints only project IDs, evidence counts, coverage counts, and output paths; it does not print private issue/PR payloads or credentials. Local collection never uploads data.

## GitHub Actions usage

Open **Actions → Collect GitHub evidence → Run workflow** and provide a repository-relative mapping file path and page limit. The workflow:
- runs only on explicit `workflow_dispatch`;
- uses a read-only, repository-scoped `GITHUB_TOKEN`;
- does not receive repository secrets or an App private key;
- validates every exported bundle against the canonical JSON Schema before upload;
- audits payloads for excluded free-text fields and common credential patterns without echoing matched values;
- uploads the resulting bundle files as a GitHub Actions artifact with a one-day retention period.

Artifact upload is an explicit consequence of manually running this workflow. Treat artifacts as potentially sensitive repository data and restrict repository access accordingly. Use local mode when the output must remain on the user's machine.

## Collected resource types

For each selected repository, the collector attempts:
- repository metadata;
- issues (excluding pull requests returned by the Issues API);
- pull requests;
- releases;
- commits;
- GitHub Actions workflow-run metadata.

It does not collect issue/PR bodies or comments, commit messages or patches, source code, workflow logs, artifacts, check annotations, user profiles, or secrets. Payloads are intentionally minimized; the collector records operational metadata and timestamps rather than free-text content.

See the [GitHub evidence coverage matrix](../architecture/evidence-coverage-matrix.md) for the exact normalized fields, potential PRA relevance, attribution/freshness limits, and decision-use boundaries.

## Coverage, pagination, and errors

Coverage is recorded per repository and endpoint:
- `complete_for_declared_scope` when all pages available under the declared endpoint scope were read;
- `partial` when the configured page bound truncates pagination;
- `unavailable` when the endpoint cannot be read, including missing permissions, disabled Actions, not-found/not-authorized responses, or rate limits.

The API's 404 response can mean either not found or not authorized; the collector preserves that ambiguity instead of guessing. A failed endpoint does not erase successful evidence from other endpoints. A repository whose metadata cannot be read receives unavailable coverage for its declared resource scopes.

Evidence IDs are deterministic for the same repository object, normalized payload, and normalizer version. Payload digests use SHA-256 over canonicalized minimized JSON. A changed snapshot receives a different evidence ID. Duplicate evidence IDs in one bundle are invalid under the Evidence Bundle validator.

## Validation and replay

Install the pinned test-only dependency and validate the examples or exported bundles:

```sh
python3 -m pip install --requirement requirements-test.txt
python3 -m scripts.evidence_contract examples/evidence-bundles/*.json
python3 -m scripts.evidence_contract ./evidence-output/*.json
python3 -m scripts.audit_evidence_bundle ./evidence-output/*.json
python3 -m unittest discover -s tests -v
```

The collector itself has no third-party runtime dependency. CI validates fixtures and tests mapping, minimized normalization, stable identity, partial coverage, and local export behavior.

## Known limitations

- The collector takes bounded snapshots; it is not a continuous event stream.
- API pagination and rate limits bound what can be observed. Unknown or unavailable evidence is not zero.
- The default Actions token cannot read arbitrary private repositories in the account.
- The current normalizer is version `1`; schema and normalizer migrations must be explicit.
- The canonical collector remains a bounded snapshot exporter; durable checkpoints and reconciliation are owned by the Gateway ingestion workflow. Repeated snapshots are append-only at the destination and are not represented as a complete event history.
