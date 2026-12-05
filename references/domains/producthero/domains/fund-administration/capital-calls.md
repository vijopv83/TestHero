# Capital calls — FA-06

Specialist overlay of [Fund Administration](../fund-administration.md), not a universal fund policy.

## Discovery and roles
Fund manager, staff, reviewer, investor. Confirm fund type/entity, fund/class/investor context, source of truth, authority, applicable documents and effective date.

## Workflow and rule model
Draft → allocate → review → approve/schedule → notice → receipt → reconcile. Confirm: Purpose, allocation basis, GP/LP eligibility, exclusions, currency, due date, precision, funding status, default and notice rules. Specify actors, fields, guards, state, audit events, recovery and exact approved business rule. Block unresolved material rules.

## Screen archetypes and reuse
Call builder, allocation table, review, receipt status. Operate / Ledger clarity or Controlled workflow. Reuse existing PH-110, PH-111, PH-108 markup only where task-fit; adapt handlers and approved logic.

## Synthetic fixtures and acceptance
Exercise Duplicate notice, overcall, partial funding, past due, rejection. Use synthetic two-fund fixtures where applicable; confirm expected values with owner-approved examples. Verify authorized/denied transitions, data/context isolation, repeat/retry and applicable rounding/date boundaries. Trace actual browser behavior and do not claim accounting/compliance accuracy from mock data.

## Evidence and output
LPA, approved call policy, capital ledger and notice template. Verify source/version/effective date and authority at use time. Record rule decisions, scope, exceptions, test IDs and actual evidence. No live integration or real investor records.
