# Fees & expenses — FA-12

Specialist overlay of [Fund Administration](../fund-administration.md), not a universal fund policy.

## Discovery and roles
Accountant, fund manager, reviewer. Confirm fund type/entity, fund/class/investor context, source of truth, authority, applicable documents and effective date.

## Workflow and rule model
Identify basis → calculate/accrue → review → post/pay → reconcile. Confirm: Management/performance fees, carry, expense allocation, hurdles/high-water marks where applicable, crystallization, period and rounding. Specify actors, fields, guards, state, audit events, recovery and exact approved business rule. Block unresolved material rules.

## Screen archetypes and reuse
Fee schedule, calculation detail, allocation and approval. Operate / Ledger clarity or Controlled workflow. Reuse existing PH-108, PH-111 markup only where task-fit; adapt handlers and approved logic.

## Synthetic fixtures and acceptance
Exercise Changed fee terms, incorrect accrual, duplicate charge, waived fee. Use synthetic two-fund fixtures where applicable; confirm expected values with owner-approved examples. Verify authorized/denied transitions, data/context isolation, repeat/retry and applicable rounding/date boundaries. Trace actual browser behavior and do not claim accounting/compliance accuracy from mock data.

## Evidence and output
Fund agreements, fee/expense policy and verified examples. Verify source/version/effective date and authority at use time. Record rule decisions, scope, exceptions, test IDs and actual evidence. No live integration or real investor records.
