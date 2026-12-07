# ADR-0002: Use a canonical, versioned Evidence Bundle

- Status: Accepted for initial contract; schema implementation tracked separately.
- Date: 2026-12-07

## Context
Collectors differ (CLI, Actions, future webhook/API and external intake). The engine must not depend on provider payloads. Evidence must be portable, replayable, and inspectable.

## Options
1. Provider-specific engine inputs.
2. Canonical versioned Evidence Bundle.
3. Raw events only; derive context at analysis time.

## Decision
Adopt provider-neutral, versioned Evidence Bundles with typed evidence classes, provenance, coverage, timestamps, stable identities, and normalization versions. Preserve source references and permitted raw payload/digest as policy allows.

## Rationale
Decouples collection from reasoning and enables deterministic replay across deployment modes.

## Consequences
Schema evolution is explicit; every record identifies evidence class/source; model inferences are separate; unknown/incomplete coverage is first-class; derived metrics reference inputs and calculation method.

## Rejected alternatives
Provider-specific inputs create lock-in. Raw-only storage makes replay dependent on mutable APIs.

## Validation
Issue #10 defines schema, compatibility tests, and examples. This ADR does not claim implementation exists.
