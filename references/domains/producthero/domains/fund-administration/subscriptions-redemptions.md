# Subscriptions & redemptions — FA-09

Specialist overlay of [Fund Administration](../fund-administration.md), not a universal fund policy.

## Discovery and roles
Investor, transfer agent, fund accountant, reviewer. Confirm fund type/entity, fund/class/investor context, source of truth, authority, applicable documents and effective date.

## Workflow and rule model
Dealing request → eligibility/cutoff → valuation/allocation → approve → settle/reconcile. Confirm: Class/series, dealing calendar, cutoff timezone, units, price source, gates, lockups and fees. Specify actors, fields, guards, state, audit events, recovery and exact approved business rule. Block unresolved material rules.

## Screen archetypes and reuse
Dealing queue, subscription/redemption detail, settlement. Operate / Ledger clarity or Controlled workflow. Reuse existing PH-104, PH-108, PH-111 markup only where task-fit; adapt handlers and approved logic.

## Synthetic fixtures and acceptance
Exercise Late request, partial redemption, stale NAV, rejected eligibility. Use synthetic two-fund fixtures where applicable; confirm expected values with owner-approved examples. Verify authorized/denied transitions, data/context isolation, repeat/retry and applicable rounding/date boundaries. Trace actual browser behavior and do not claim accounting/compliance accuracy from mock data.

## Evidence and output
Offering documents, dealing policy, NAV source. Verify source/version/effective date and authority at use time. Record rule decisions, scope, exceptions, test IDs and actual evidence. No live integration or real investor records.
