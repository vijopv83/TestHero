# Integration — FA-19

Specialist overlay of [Fund Administration](../fund-administration.md), not a universal fund policy.

## Discovery and roles
Integration operator, administrator, accountant, reviewer. Confirm fund type/entity, fund/class/investor context, source of truth, authority, applicable documents and effective date.

## Workflow and rule model
Map source → import synthetic fixture → validate → reconcile → retry/review. Confirm: System of record by fund, report vs transaction granularity, field mappings, effective dates, idempotency, errors; no real credentials or vendor capability claim. Specify actors, fields, guards, state, audit events, recovery and exact approved business rule. Block unresolved material rules.

## Screen archetypes and reuse
Source mapping, import queue, reconciliation, error log. Operate / Ledger clarity or Controlled workflow. Reuse existing PH-104, PH-107, PH-111 markup only where task-fit; adapt handlers and approved logic.

## Synthetic fixtures and acceptance
Exercise Missing transaction dataset, stale report, schema drift, duplicate import. Use synthetic two-fund fixtures where applicable; confirm expected values with owner-approved examples. Verify authorized/denied transitions, data/context isolation, repeat/retry and applicable rounding/date boundaries. Trace actual browser behavior and do not claim accounting/compliance accuracy from mock data.

## Evidence and output
Authorized API/report specifications, accounting owner; verify FundCount/Investran capability at use time. Verify source/version/effective date and authority at use time. Record rule decisions, scope, exceptions, test IDs and actual evidence. No live integration or real investor records.
