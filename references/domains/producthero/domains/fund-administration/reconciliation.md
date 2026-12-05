# Reconciliation — FA-15

Specialist overlay of [Fund Administration](../fund-administration.md), not a universal fund policy.

## Discovery and roles
Operations analyst, accountant, reviewer. Confirm fund type/entity, fund/class/investor context, source of truth, authority, applicable documents and effective date.

## Workflow and rule model
Import approved fixtures → match → investigate differences → resolve/approve → reconcile. Confirm: Sources, keys, period, currency, tolerance, breaks, adjustment authority and audit trail. Specify actors, fields, guards, state, audit events, recovery and exact approved business rule. Block unresolved material rules.

## Screen archetypes and reuse
Variance table, matching detail, break queue. Operate / Ledger clarity or Controlled workflow. Reuse existing PH-104, PH-108, PH-111 markup only where task-fit; adapt handlers and approved logic.

## Synthetic fixtures and acceptance
Exercise Unmatched item, duplicate key, stale dataset, unapproved adjustment. Use synthetic two-fund fixtures where applicable; confirm expected values with owner-approved examples. Verify authorized/denied transitions, data/context isolation, repeat/retry and applicable rounding/date boundaries. Trace actual browser behavior and do not claim accounting/compliance accuracy from mock data.

## Evidence and output
Source datasets, reconciliation procedure and tolerance policy. Verify source/version/effective date and authority at use time. Record rule decisions, scope, exceptions, test IDs and actual evidence. No live integration or real investor records.
