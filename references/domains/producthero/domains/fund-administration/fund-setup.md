# Fund setup — FA-01

Specialist overlay of [Fund Administration](../fund-administration.md), not a universal fund policy.

## Discovery and roles
Fund house administrator, fund manager, reviewer. Confirm fund type/entity, fund/class/investor context, source of truth, authority, applicable documents and effective date.

## Workflow and rule model
Fund house → entity/fund → class/series → configuration → approve. Confirm: Domicile, legal structure, fund currency, effective dates, accounting system, class attributes and approval authority. Specify actors, fields, guards, state, audit events, recovery and exact approved business rule. Block unresolved material rules.

## Screen archetypes and reuse
Fund hierarchy, configuration wizard, effective-dated review. Operate / Ledger clarity or Controlled workflow. Reuse existing PH-105, PH-108 markup only where task-fit; adapt handlers and approved logic.

## Synthetic fixtures and acceptance
Exercise Duplicate fund code, invalid class relationship, unauthorized activation. Use synthetic two-fund fixtures where applicable; confirm expected values with owner-approved examples. Verify authorized/denied transitions, data/context isolation, repeat/retry and applicable rounding/date boundaries. Trace actual browser behavior and do not claim accounting/compliance accuracy from mock data.

## Evidence and output
Approved fund documents, setup policy and administrator. Verify source/version/effective date and authority at use time. Record rule decisions, scope, exceptions, test IDs and actual evidence. No live integration or real investor records.
