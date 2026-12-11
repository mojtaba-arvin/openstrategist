# Project registry and source attribution

## Identity boundary

A Strategic Project is independent of any repository. GitHub repositories and future external systems are Source Resources identified by provider plus immutable resource ID; owner/name and other slugs are mutable locators.

## Registry contract

`schemas/project-registry-v1.schema.json` defines versioned projects, objective records, dated context snapshots, source resources, and versioned associations. `schemas/collector-map-v1.schema.json` defines the bounded collector input, including owner identity and either repository locators or immutable repository IDs. `data/projects/registry.json` is the current self-owned public pilot registry. It contains the provisional `project-openstrategist-demo` record and its explicit project-specific association to the OpenStrategist repository. The project identity is supported by the prior accepted pilot decision record, the Gateway-dispatched collection request, and the declared project purpose in `docs/strategy/strategic-brief.md`. The project has no declared objectives or targets, so those remain empty. The other 26 public source resources remain unattributed.

## Attribution rules

- A project may have multiple project-specific source resources.
- A source may be explicitly shared by multiple projects, but shared evidence remains shared and is not promoted into project-specific claims.
- Disputed associations remain disputed and are excluded from project-specific assessment.
- A source with no active association is unattributed.
- Association changes append a new version; prior records are retained as superseded or revoked.
- Project objectives and context are only populated from explicit human declarations, source-declared records, or approved configuration. Missing values remain missing.
- Repository names, README content, commit activity, and contributor identity never create project identities or associations automatically. The production collector map is `data/projects/collector-map.json`; it binds project membership by immutable repository ID and verifies the configured owner identity before collection. The production collector map is `data/projects/collector-map.json`; it binds project membership by immutable repository ID and verifies the configured owner identity before collection.

## Deterministic projection

Run:

```sh
python3 -m scripts.project_registry --registry data/projects/registry.json --output /tmp/project-registry-projection.json
python3 -m unittest tests.test_project_registry -v
```

The projection is provider-independent and stable for identical registry input. It reports project-specific, shared, disputed, and unattributed resources separately. It does not duplicate shared source evidence into each project's evidence set.
