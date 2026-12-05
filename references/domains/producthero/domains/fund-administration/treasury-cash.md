# Treasury & cash — FA-13

Specialist overlay of [Fund Administration](../fund-administration.md), not a universal fund policy.

## Discovery and roles
Treasury, operations, accountant, approver. Confirm fund type/entity, fund/class/investor context, source of truth, authority, applicable documents and effective date.

## Workflow and rule model
Cash position → payment proposal → approval → settlement → bank reconciliation. Confirm: Currency/value date, cash availability, payment authority, beneficiary verification, cutoff, settlement status. Specify actors, fields, guards, state, audit events, recovery and exact approved business rule. Block unresolved material rules.

## Screen archetypes and reuse
Cash position, payment review, bank reconciliation. Operate / Ledger clarity or Controlled workflow. Reuse existing PH-103, PH-108, PH-111 markup only where task-fit; adapt handlers and approved logic.

## Synthetic fixtures and acceptance
Exercise Insufficient cash, failed payment, duplicate settlement, unmatched bank item. Use synthetic two-fund fixtures where applicable; confirm expected values with owner-approved examples. Verify authorized/denied transitions, data/context isolation, repeat/retry and applicable rounding/date boundaries. Trace actual browser behavior and do not claim accounting/compliance accuracy from mock data.

## Evidence and output
Bank/treasury policy, payment contract and cash ledger. Verify source/version/effective date and authority at use time. Record rule decisions, scope, exceptions, test IDs and actual evidence. No live integration or real investor records.
