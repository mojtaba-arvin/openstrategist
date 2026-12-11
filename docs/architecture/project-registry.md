# Project registry and source attribution

## Identity boundary

A Strategic Project is independent of any repository. GitHub repositories and future external systems are Source Resources identified by provider plus immutable resource ID; owner/name and other slugs are mutable locators.

## Registry contract

`schemas/project-registry-v1.schema.json` defines versioned projects, objective records, dated context snapshots, source resources, and versioned associations. `data/projects/registry.json` is the current self-owned public pilot registry. It records discovered resources from the verified portfolio manifest without inventing project names, objectives, or repository-to-project relationships.

## Attribution rules

- A project may have multiple project-specific source resources.
- A source may be explicitly shared by multiple projects, but shared evidence remains shared and is not promoted into project-specific claims.
- Disputed associations remain disputed and are excluded from project-specific assessment.
- A source with no active association is unattributed.
- Association changes append a new version; prior records are retained as superseded or revoked.
- Project objectives and context are only populated from explicit human declarations, source-declared records, or approved configuration. Missing values remain missing.
- Repository names, README content, commit activity, and contributor identity never create project identities or associations automatically.

## Deterministic projection

Run:

```sh
python3 -m scripts.project_registry --registry data/projects/registry.json --output /tmp/project-registry-projection.json
python3 -m unittest tests.test_project_registry -v
```

The projection is provider-independent and stable for identical registry input. It reports project-specific, shared, disputed, and unattributed resources separately. It does not duplicate shared source evidence into each project's evidence set.
