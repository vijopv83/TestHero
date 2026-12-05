# Reporting — FA-17

Specialist overlay of [Fund Administration](../fund-administration.md), not a universal fund policy.

## Discovery and roles
Fund accountant, reporting analyst, manager, investor. Confirm fund type/entity, fund/class/investor context, source of truth, authority, applicable documents and effective date.

## Workflow and rule model
Select period/source → reconcile → generate → review → publish. Confirm: Fund/class, audience, currency, period, data lineage, report version, publication permissions. Specify actors, fields, guards, state, audit events, recovery and exact approved business rule. Block unresolved material rules.

## Screen archetypes and reuse
Report library, period filter, reconciliation and approval. Operate / Ledger clarity or Controlled workflow. Reuse existing PH-103, PH-104, PH-111 markup only where task-fit; adapt handlers and approved logic.

## Synthetic fixtures and acceptance
Exercise Stale source, inconsistent total, restricted report, restatement. Use synthetic two-fund fixtures where applicable; confirm expected values with owner-approved examples. Verify authorized/denied transitions, data/context isolation, repeat/retry and applicable rounding/date boundaries. Trace actual browser behavior and do not claim accounting/compliance accuracy from mock data.

## Evidence and output
Approved statements, report specification and accounting owner. Verify source/version/effective date and authority at use time. Record rule decisions, scope, exceptions, test IDs and actual evidence. No live integration or real investor records.
