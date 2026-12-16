# Structured human observation intake v1

## Purpose and boundary

Issue [#170](https://github.com/mojtaba-arvin/openstrategist/issues/170) needs current, objective-linked symptom evidence that the metadata-only GitHub collector cannot provide. This contract accepts a bounded, structured human report without expanding GitHub collection to raw Issue/PR bodies, comments, commits, patches, logs, artifacts, or user profiles.

A valid report is **human-reported evidence**, not independent corroboration, causal proof, a bottleneck signal, a decision, or execution authorization. It must not be promoted automatically into the Evidence Ledger or used to authorize an intervention. The report is reviewed, its source references are resolved and checked, and only then may a separately versioned Evidence Bundle be created.

## Required content

The JSON Schema is `schemas/human-observation-v1.schema.json`. Validate with:

```sh
python3 -m scripts.human_observation path/to/observation.json
python3 -m scripts.human_observation --registry data/projects/registry.json path/to/observation.json
python3 -m scripts.human_observation --registry data/projects/registry.json --sbd-payload path/to/observation.json
python3 -m unittest discover -s tests -p 'test_human_observation.py' -v
```

A report identifies the project and objective, immutable source-resource IDs, registered author/role, capture time and observation window, a short symptom statement and observed effect, supporting and contradicting source locators, at least one alternative explanation, a falsification test with a disconfirming result, and explicit limitations.

Each source reference is locator metadata only: provider, resource type, the canonical registry `source_resource_id` (provider:type:immutable-ID), provider object type/ID, observation time, and relationship. The optional `--registry` preflight verifies that the project/objective exists, the author matches the single unambiguous registered evidence owner declared on the objective and its measurement contracts, every source is registered and exclusively attributed to the project, and each locator's provider/type/immutable ID matches the registry. It does not resolve the provider-side object or corroborate its contents. A reference does not contain a URL query, source excerpt, raw issue/PR body, comment, commit message, attachment, or customer record. The report must include at least one supporting reference; contradictions may be empty only when none are known, and that absence must be explained in limitations.

## Privacy and minimization

- Keep symptom/effect, alternatives, falsification text, and limitations short and decision-specific (schema-bounded).
- Do not include names of customers or employees, email addresses, phone numbers, account identifiers, credentials, tokens, private keys, authorization headers, raw source text, screenshots, attachments, or copied source payloads.
- Use stable source IDs and object IDs, not copied source content.
- Set all three privacy attestations to false. These are submitter attestations, not a substitute for review or secret scanning.
- Reject any report with undeclared fields; the schema uses `additionalProperties: false` throughout.
- Keep access limited to the project evidence owner and authorized maintainers. Do not publish reports in a public Issue or PR.
- Retention, correction, and deletion follow the Evidence Ledger's append-only correction/supersession rules and repository policy; a correction creates a new observation and never silently rewrites a prior report.

The validator's `--sbd-payload` mode maps a valid report to the existing SBD signal-payload contract. This is a serialization aid only: it does not create an Evidence Bundle, append to the ledger, or bypass source verification. The resulting payload must be placed in a separately reviewed `human_reported` Evidence Bundle with its own immutable evidence ID, source attribution, provenance, coverage, and digest. SBD must then resolve all supporting/contradicting Evidence Ledger IDs to existing project-specific records.

## Admission sequence

1. Confirm the report author matches the registered evidence owner or a separately recorded authorized delegate.
2. Confirm project/objective IDs are current and the source-resource IDs are explicitly associated with that project.
3. Resolve each source locator against the provider using read-only access; record whether it exists and is accessible. Do not fetch raw text.
4. Verify supporting and contradicting references, timestamps, and observation-window alignment.
5. Check alternatives and the falsification test for a result that could disconfirm the reported symptom.
6. Review privacy attestations and reject personal data, secrets, copied source text, or undeclared fields.
7. Only after review, transform the accepted report into a `human_reported` Evidence Bundle with explicit provenance and a digest. Preserve the report's limitations and source references.
8. Re-run PRA/SBD/NBA. If no eligible hypothesis emerges, preserve `no_defensible_hypothesis` and no-action/defer options.

## Example policy

A report such as "a named handoff repeatedly delays a declared workflow" is useful only when it includes the affected objective/window, supporting source locators, a plausible competing explanation, and a test that could falsify the symptom. A broad statement such as "the project is slow" is insufficient.

This contract does not fabricate a pilot symptom or fill the live evidence gap. A real report must come from the registered owner and be independently checked before it can affect the decision pipeline.
