# Local-first installation and first run

OpenStrategist runs on the user's machine. The initial workflow is a bounded, read-only GitHub snapshot followed by local validation and deterministic PRA, SBD, and NBA processing. It does not require a hosted service, database, webhook, or source-repository write permission.

## Requirements

- Python 3.10 or newer.
- GitHub CLI (gh) authenticated to the account that owns the selected source repositories, or a short-lived least-privilege token in GH_TOKEN or GITHUB_TOKEN.
- Read access to the selected repositories. The local initializer currently requires the selected repositories to belong to the owner recorded in the project registry; cross-owner attribution requires a separately reviewed registry contract.

Do not put credentials in project configuration, shell history, source files, or committed examples. The CLI reads credentials from the environment or the existing gh auth token session and never prints them.

## Install from a clean checkout

~~~sh
git clone https://github.com/mojtaba-arvin/openstrategist.git
cd openstrategist
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .
openstrategist --help
~~~

The runtime dependency is pinned in pyproject.toml. Test dependencies and the complete regression suite are installed/run with:

~~~sh
python -m pip install -e ".[test]"
python -m unittest discover -s tests -v
~~~

## Authenticate without exposing a token

Preferred interactive setup:

~~~sh
gh auth login
gh auth status
~~~

Alternatively, provide a short-lived, read-only credential in GH_TOKEN or GITHUB_TOKEN. Never pass a token as a command-line argument. Use only read access to the selected repositories (contents, issues, pull requests, and Actions metadata as needed by the collector). The initializer checks the repository owner against the immutable owner ID already recorded in the registry.

## Create a Strategic Project

Choose a stable project ID, an explicit objective, and one or more repositories owned by the authenticated registry owner:

~~~sh
openstrategist init \
  --project-id project-example-service \
  --name "Example Service" \
  --objective "Reduce verified deployment failures without increasing release risk." \
  --repository owner/example-service
~~~

Repeat --repository owner/another-repository for each additional source. The initializer verifies each selected repository's immutable ID and owner ID through the GitHub API and matches that owner ID to the project registry. It does not call the user-profile endpoint or require write permissions; a read-only token for the selected repositories is sufficient. It then:

- adds the project and its human-supplied objective to data/projects/registry.json;
- adds explicitly selected source resources and project-specific associations;
- writes a local collector mapping and a readable project configuration under config/local/.

It refuses duplicate project IDs, owner mismatches, ambiguous source reassignment, and invalid registry state. It does not infer objectives or project membership from repository activity. Local configuration is ignored by Git; the project registry change is an explicit, reviewable project-context record.

## Collect, validate, and assess

~~~sh
openstrategist collect --project-id project-example-service --max-pages-per-endpoint 10
openstrategist validate
openstrategist run
~~~

Collection is read-only and bounded. The default output is data/ingestion/local/; bundle filenames include their immutable bundle IDs. If a source endpoint is unavailable or pagination reaches its configured limit, coverage remains unavailable or partial; the collector does not silently report completeness.

validate checks the canonical Evidence Bundle schema and the privacy audit. It rejects prohibited free-text payload fields and common credential patterns. run validates the accepted local bundles again, builds the evidence ledger, and runs PRA, SBD, and NBA using the registered projects/objectives and durable proposal history. The full machine-readable projection is written under data/runs/local/; the command prints a compact summary with coverage, uncertainty, SBD disposition, and evidence-request counts.

For deterministic replay, pin the assessment timestamp:

~~~sh
openstrategist run --assessment-at 2026-12-16T10:00:00Z
~~~

A replay with the same frozen inputs, timestamp, and protocol versions is reproducible. A new collection is a new source observation and may legitimately change the result.

## Inspect outputs and limitations

The projection includes the Evidence Ledger, PRA findings and coverage/freshness, SBD candidates or explicit no-defensible-hypothesis outcomes, NBA proposals and bounded evidence requests, proposal history, and decision-claim traceability. Inspect the JSON output path printed by openstrategist run.

- Missing, stale, contradictory, unattributed, or inaccessible evidence remains explicit; it is not converted into zero or a negative finding.
- Model inferences remain labeled and are not source observations.
- A fixture/demo run is not live project evidence.
- GitHub repository activity cannot establish customer value, product adoption, production reliability, maintainer wellbeing, or causal impact.
- A recommendation is not authorization. The local workflow never performs repository writes or executes an intervention.

## Common failures

| Symptom | Meaning and response |
|---|---|
| gh: command not found | Install GitHub CLI or supply a short-lived token through GH_TOKEN/GITHUB_TOKEN. |
| No credential / invalid token | Run gh auth login, check gh auth status, or refresh the environment token. Never paste it into a file. |
| HTTP 401 | Credential is invalid or expired; re-authenticate. |
| HTTP 403 / 429 | Permission or rate limit issue; reduce page bounds, wait for the provider limit to reset, or use a correctly scoped credential. |
| HTTP 404 | GitHub may mean not found or not authorized; verify the repository locator and access. |
| Owner mismatch | The source owner does not match the project registry owner; do not force attribution. |
| No bundles to validate | Run openstrategist collect for an initialized project first. |
| Invalid schema/privacy audit | Inspect the named bundle and field path; do not bypass the validator or echo sensitive values. |
| No defensible SBD hypothesis | The available evidence does not support a falsifiable hypothesis; inspect PRA gaps and collect the requested objective-linked evidence. This is a valid result, not a software crash. |
| Projection fails on registry/history | Validate the registry and durable proposal history; preserve their immutable identities and correct the source record rather than editing generated results. |

## Clean-environment acceptance

From a fresh checkout and a new virtual environment:

1. Install with python -m pip install -e . and verify openstrategist --help.
2. Run python -m unittest discover -s tests -v; this includes project initialization, owner/attribution rejection, schema/privacy fixtures, and local CLI projection tests.
3. Authenticate with read-only access and run the documented init → collect → validate → run sequence against a deliberately selected test repository.
4. Verify the generated bundle's repository ID, source timestamps, pagination coverage, and privacy audit.
5. Verify the projection's PRA/SBD/NBA outputs and their evidence references. A no_defensible_hypothesis result is accepted when the evidence is insufficient; fabricated findings are not.
6. Confirm that no token appears in files, stdout, stderr, or artifacts and that no write request was sent to a source repository.
