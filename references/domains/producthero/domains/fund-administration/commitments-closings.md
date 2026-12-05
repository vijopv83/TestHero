# Commitments & closings — FA-05

Specialist overlay of [Fund Administration](../fund-administration.md), not a universal fund policy.

## Discovery and roles
GP, LP, administrator, reviewer. Confirm fund type/entity, fund/class/investor context, source of truth, authority, applicable documents and effective date.

## Workflow and rule model
Commitment → initial/subsequent closing → admission/adjustment → ledger. Confirm: Admission basis, commitment effective date, original/additional/adjusted amounts, closing-specific treatment; distinguish closing event from funding. Specify actors, fields, guards, state, audit events, recovery and exact approved business rule. Block unresolved material rules.

## Screen archetypes and reuse
Commitment register, closing comparison, admission review. Operate / Ledger clarity or Controlled workflow. Reuse existing PH-105, PH-108, PH-111 markup only where task-fit; adapt handlers and approved logic.

## Synthetic fixtures and acceptance
Exercise Late admission, overcommitment, invalid effective date, inconsistent ledger. Use synthetic two-fund fixtures where applicable; confirm expected values with owner-approved examples. Verify authorized/denied transitions, data/context isolation, repeat/retry and applicable rounding/date boundaries. Trace actual browser behavior and do not claim accounting/compliance accuracy from mock data.

## Evidence and output
LPA, subscription agreements, side letters, approved closing policy. Verify source/version/effective date and authority at use time. Record rule decisions, scope, exceptions, test IDs and actual evidence. No live integration or real investor records.
