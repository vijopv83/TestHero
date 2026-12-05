# Investor onboarding — FA-03

Specialist overlay of [Fund Administration](../fund-administration.md), not a universal fund policy.

## Discovery and roles
Investor, staff, KYC reviewer, fund manager. Confirm fund type/entity, fund/class/investor context, source of truth, authority, applicable documents and effective date.

## Workflow and rule model
Invite → collect details/documents → verify → review → admit or reject. Confirm: Eligibility, identity, beneficial ownership, subscription document version, KYC/AML, applicable approvals. Specify actors, fields, guards, state, audit events, recovery and exact approved business rule. Block unresolved material rules.

## Screen archetypes and reuse
Onboarding checklist, document review, investor record. Operate / Ledger clarity or Controlled workflow. Reuse existing PH-105, PH-108, PH-109 markup only where task-fit; adapt handlers and approved logic.

## Synthetic fixtures and acceptance
Exercise Missing evidence, incomplete KYC, duplicate investor, rejected submission. Use synthetic two-fund fixtures where applicable; confirm expected values with owner-approved examples. Verify authorized/denied transitions, data/context isolation, repeat/retry and applicable rounding/date boundaries. Trace actual browser behavior and do not claim accounting/compliance accuracy from mock data.

## Evidence and output
Subscription documents, administrator policy, applicable compliance rules. Verify source/version/effective date and authority at use time. Record rule decisions, scope, exceptions, test IDs and actual evidence. No live integration or real investor records.
