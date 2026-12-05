# Investor relations — FA-02

Specialist overlay of [Fund Administration](../fund-administration.md), not a universal fund policy.

## Discovery and roles
Investor relations, fund manager, prospective investor, staff. Confirm fund type/entity, fund/class/investor context, source of truth, authority, applicable documents and effective date.

## Workflow and rule model
Prospect → communication → invitation → onboarding handoff → investor service. Confirm: Prospect ownership, communication consent, fund access, contact permissions and publication status. Specify actors, fields, guards, state, audit events, recovery and exact approved business rule. Block unresolved material rules.

## Screen archetypes and reuse
Prospect register, contact timeline, investor portal. Operate / Ledger clarity or Controlled workflow. Reuse existing PH-104, PH-105 markup only where task-fit; adapt handlers and approved logic.

## Synthetic fixtures and acceptance
Exercise Duplicate prospect, unapproved disclosure, restricted fund access. Use synthetic two-fund fixtures where applicable; confirm expected values with owner-approved examples. Verify authorized/denied transitions, data/context isolation, repeat/retry and applicable rounding/date boundaries. Trace actual browser behavior and do not claim accounting/compliance accuracy from mock data.

## Evidence and output
CRM records, communication policy, fund offering documents. Verify source/version/effective date and authority at use time. Record rule decisions, scope, exceptions, test IDs and actual evidence. No live integration or real investor records.
