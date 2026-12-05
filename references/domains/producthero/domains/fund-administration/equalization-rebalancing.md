# Equalization & rebalancing — FA-07

Specialist overlay of [Fund Administration](../fund-administration.md), not a universal fund policy.

## Discovery and roles
Fund manager, accountant, administrator, reviewer. Confirm fund type/entity, fund/class/investor context, source of truth, authority, applicable documents and effective date.

## Workflow and rule model
Identify late investor or adjustment → select approved method → calculate → compare → review → post/reconcile. Confirm: Distinguish deemed/rolling catch-up from reallocation of prior investors; principal, interest, waiver, offset and rounding depend on approved documents; no universal rule. Specify actors, fields, guards, state, audit events, recovery and exact approved business rule. Block unresolved material rules.

## Screen archetypes and reuse
Before/after allocation, catch-up review, variance and approval. Operate / Ledger clarity or Controlled workflow. Reuse existing PH-110, PH-111, PH-108 markup only where task-fit; adapt handlers and approved logic.

## Synthetic fixtures and acceptance
Exercise Waived interest, late LP, residual allocation, affected investor mismatch. Use synthetic two-fund fixtures where applicable; confirm expected values with owner-approved examples. Verify authorized/denied transitions, data/context isolation, repeat/retry and applicable rounding/date boundaries. Trace actual browser behavior and do not claim accounting/compliance accuracy from mock data.

## Evidence and output
LPA, side letters, approved accounting method and worked SME examples. Verify source/version/effective date and authority at use time. Record rule decisions, scope, exceptions, test IDs and actual evidence. No live integration or real investor records.
