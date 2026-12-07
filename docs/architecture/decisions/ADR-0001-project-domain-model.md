# ADR-0001: Model Strategic Projects independently from repositories

- Status: Accepted for initial domain model; validate through pilot.
- Date: 2026-12-07

## Context
A product may span multiple repositories, share a repository, or have no repository. Important evidence also comes from users, analytics, operations, finance, and maintainers. A repository-as-project model constrains strategy to engineering activity.

## Options
1. Repository is the project identity.
2. Strategic Project is a domain entity linked to source resources.
3. Introduce a broad enterprise product/project/portfolio ontology immediately.

## Decision
Use Strategic Project as the unit of assessment. Repositories and external systems are Source Resources connected through explicit relationships. A project may exist with no connected source.

## Rationale
Preserves provider independence and permits explicit evidence attribution without premature ontology complexity.

## Consequences
Project identity/objectives/hypotheses/constraints/lifecycle differ from source identity. Shared repository evidence needs attribution rules. Collector output needs project mapping or remains unassigned. Gate 1 strata are classified before outcomes.

## Rejected alternatives
Repository-as-project is too narrow; broad enterprise ontology is premature.

## Validation
Test one project/multiple repositories; multiple projects/shared repository; project without repository; project with external evidence only. Physical schema is deferred.
