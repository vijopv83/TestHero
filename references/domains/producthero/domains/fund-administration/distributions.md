# Distributions — FA-08

Specialist overlay of [Fund Administration](../fund-administration.md), not a universal fund policy.

## Discovery and roles
GP, fund manager, accountant, investor, reviewer. Confirm fund type/entity, fund/class/investor context, source of truth, authority, applicable documents and effective date.

## Workflow and rule model
Determine distributable amount → apply approved allocation/waterfall → review → notice/pay → reconcile. Confirm: Available cash, recallable/non-recallable treatment, waterfall, hurdles/carry, withholding, effective date, rounding. Specify actors, fields, guards, state, audit events, recovery and exact approved business rule. Block unresolved material rules.

## Screen archetypes and reuse
Distribution builder, waterfall breakdown, investor allocation. Operate / Ledger clarity or Controlled workflow. Reuse existing PH-108, PH-111 markup only where task-fit; adapt handlers and approved logic.

## Synthetic fixtures and acceptance
Exercise Insufficient cash, incorrect tier, rejected notice, payment mismatch. Use synthetic two-fund fixtures where applicable; confirm expected values with owner-approved examples. Verify authorized/denied transitions, data/context isolation, repeat/retry and applicable rounding/date boundaries. Trace actual browser behavior and do not claim accounting/compliance accuracy from mock data.

## Evidence and output
LPA, approved waterfall examples, tax/accounting owner. Verify source/version/effective date and authority at use time. Record rule decisions, scope, exceptions, test IDs and actual evidence. No live integration or real investor records.
