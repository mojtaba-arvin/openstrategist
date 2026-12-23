# Executable Next Best Action and Decision Proposal

The NBA proposal runner is `scripts/nba.py`; its output contract is `schemas/decision-proposal-v1.schema.json`.

## Execution

```sh
python3 -m scripts.nba --registry data/projects/registry.json --ledger data/evidence-ledger/ledger.json --pra-run /path/to/pra-run.json --sbd-run /path/to/sbd-run.json --project-id project-openstrategist-demo --output /tmp/decision-proposal.json
python3 -m unittest tests.test_nba -v
```

The evidence-processing projection generates one immutable Decision Proposal per declared project after PRA and SBD.

## Eligibility and option policy

- If no objective exists, recommend clarification of the objective and measurement plan.
- If an objective exists but SBD has no defensible hypothesis, recommend bounded evidence gathering rather than an intervention.
- If SBD has a proposed hypothesis, recommend its falsification test, not a direct product/repository change.
- If multiple hypotheses cannot be compared, leave the recommendation unset and preserve evidence-gathering, defer, and no-action options.
- A no-action option is always present.
- Costs, baselines, owners, targets, horizons, and risks remain explicitly unknown when not declared.
- No weighted score is calculated.

## Separate states and human boundary

The proposal is immutable and read-only. Its `decision_record` and `execution_authorization` fields are null. An internal OpenStrategist reviewer may record acceptance, modification, rejection, deferral, or no-action disposition separately. This does not require target-owner data entry, does not count as the Gate 1 maintainer-approved change, and does not grant execution authorization. Gate 1 observes normal maintainer-approved GitHub events linked to P3. Acceptance is not execution authorization. The initial OpenStrategist product does not execute repository or product writes.

## Combined manual run

For the bounded end-to-end operator flow, frozen worked case, and human-review checklist, see [Manual PRA → SBD → NBA run](manual-run.md).
