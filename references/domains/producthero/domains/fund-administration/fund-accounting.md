# Fund accounting — FA-10

Specialist overlay of [Fund Administration](../fund-administration.md), not a universal fund policy.

## Discovery and roles
Fund accountant, controller, reviewer. Confirm fund type/entity, fund/class/investor context, source of truth, authority, applicable documents and effective date.

## Workflow and rule model
Source transaction → validate → journal → reconcile → period close/reversal. Confirm: Chart of accounts, ledger/entity/currency, period, balanced postings, source of truth, reversals, approval and precision. Specify actors, fields, guards, state, audit events, recovery and exact approved business rule. Block unresolved material rules.

## Screen archetypes and reuse
Journal register, trial balance, posting exceptions. Operate / Ledger clarity or Controlled workflow. Reuse existing PH-108, PH-111 markup only where task-fit; adapt handlers and approved logic.

## Synthetic fixtures and acceptance
Exercise Unbalanced journal, duplicate transaction, locked period, missing source. Use synthetic two-fund fixtures where applicable; confirm expected values with owner-approved examples. Verify authorized/denied transitions, data/context isolation, repeat/retry and applicable rounding/date boundaries. Trace actual browser behavior and do not claim accounting/compliance accuracy from mock data.

## Evidence and output
Accounting policy and system-of-record contract. Verify source/version/effective date and authority at use time. Record rule decisions, scope, exceptions, test IDs and actual evidence. No live integration or real investor records.
