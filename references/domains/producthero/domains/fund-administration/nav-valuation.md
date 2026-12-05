# NAV & valuation — FA-11

Specialist overlay of [Fund Administration](../fund-administration.md), not a universal fund policy.

## Discovery and roles
Valuation analyst, fund accountant, NAV reviewer. Confirm fund type/entity, fund/class/investor context, source of truth, authority, applicable documents and effective date.

## Workflow and rule model
Collect prices → apply approved valuation → calculate/reconcile NAV → review → publish/restatement. Confirm: Valuation date, source hierarchy, fund/class/series, FX, accruals, price overrides, sign-off and restatement. Specify actors, fields, guards, state, audit events, recovery and exact approved business rule. Block unresolved material rules.

## Screen archetypes and reuse
NAV close workbench, valuation exceptions, lineage. Operate / Ledger clarity or Controlled workflow. Reuse existing PH-103, PH-104, PH-111 markup only where task-fit; adapt handlers and approved logic.

## Synthetic fixtures and acceptance
Exercise Stale price, missing position, unapproved override, restated NAV. Use synthetic two-fund fixtures where applicable; confirm expected values with owner-approved examples. Verify authorized/denied transitions, data/context isolation, repeat/retry and applicable rounding/date boundaries. Trace actual browser behavior and do not claim accounting/compliance accuracy from mock data.

## Evidence and output
Valuation policy, price source and approved NAV methodology. Verify source/version/effective date and authority at use time. Record rule decisions, scope, exceptions, test IDs and actual evidence. No live integration or real investor records.
