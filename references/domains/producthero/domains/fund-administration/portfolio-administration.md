# Portfolio administration — FA-14

Specialist overlay of [Fund Administration](../fund-administration.md), not a universal fund policy.

## Discovery and roles
Portfolio operations, investment manager, accountant, reviewer. Confirm fund type/entity, fund/class/investor context, source of truth, authority, applicable documents and effective date.

## Workflow and rule model
Investment/transaction capture → validate → reconcile position → valuation/report. Confirm: Instrument identity, quantity, currency, dates, source transactions, corporate actions and valuation basis. Specify actors, fields, guards, state, audit events, recovery and exact approved business rule. Block unresolved material rules.

## Screen archetypes and reuse
Portfolio register, position detail, transaction reconciliation. Operate / Ledger clarity or Controlled workflow. Reuse existing PH-103, PH-104, PH-111 markup only where task-fit; adapt handlers and approved logic.

## Synthetic fixtures and acceptance
Exercise Missing transaction, stale valuation, position mismatch, duplicate trade. Use synthetic two-fund fixtures where applicable; confirm expected values with owner-approved examples. Verify authorized/denied transitions, data/context isolation, repeat/retry and applicable rounding/date boundaries. Trace actual browser behavior and do not claim accounting/compliance accuracy from mock data.

## Evidence and output
Investment records, accounting and valuation policy. Verify source/version/effective date and authority at use time. Record rule decisions, scope, exceptions, test IDs and actual evidence. No live integration or real investor records.
