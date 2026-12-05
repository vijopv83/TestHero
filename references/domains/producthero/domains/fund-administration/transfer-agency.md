# Transfer agency — FA-04

Specialist overlay of [Fund Administration](../fund-administration.md), not a universal fund policy.

## Discovery and roles
Transfer agent, investor, accountant, reviewer. Confirm fund type/entity, fund/class/investor context, source of truth, authority, applicable documents and effective date.

## Workflow and rule model
Record holding → transfer request → validate → approve → register/reconcile. Confirm: Class, units or ownership, effective date, transfer restrictions, transferor/transferee identity and source ledger. Specify actors, fields, guards, state, audit events, recovery and exact approved business rule. Block unresolved material rules.

## Screen archetypes and reuse
Investor register, holding detail, transfer review. Operate / Ledger clarity or Controlled workflow. Reuse existing PH-104, PH-108, PH-111 markup only where task-fit; adapt handlers and approved logic.

## Synthetic fixtures and acceptance
Exercise Insufficient holdings, invalid transfer date, duplicate posting. Use synthetic two-fund fixtures where applicable; confirm expected values with owner-approved examples. Verify authorized/denied transitions, data/context isolation, repeat/retry and applicable rounding/date boundaries. Trace actual browser behavior and do not claim accounting/compliance accuracy from mock data.

## Evidence and output
Fund documents, transfer agency policy, register/accounting source. Verify source/version/effective date and authority at use time. Record rule decisions, scope, exceptions, test IDs and actual evidence. No live integration or real investor records.
