# Hospitality & Travel — DOM-15

**Purpose:** Industry discovery and prototype guidance. Not a complete application, pre-approved policy, or live integration.

## Discovery and roles
- Actors: Guest, reservation agent, front desk, housekeeping, operations, finance. Confirm goals, allowed actions, ownership and separation of duties.
- Clarify: Property/service, room/resource type, timezone, capacity, rate/availability, occupancy, cancellation and payment policy. Reuse known answers; ask only material gaps.

## Workflow and rule model
- Candidate workflow: Search → availability → hold → reservation → check-in/service → check-out → settlement/refund; waitlist where approved. Include only approved steps; define triggers, guards, fields, state, side effects, audit history and recovery.
- Confirm: Confirm capacity, rate snapshot, hold expiry, occupancy, cancellation/no-show, deposits, check-in/out and tax. Record exact source, version, effective date, applicability and approver. Mark unresolved critical rules blocked; never infer them from the UI.
- Exceptions: Overbooking; expired hold; no-show; room out of service; early departure; failed payment. For each specify permitted actor, visible status, recovery, evidence and test assertion.

## Screen archetypes and reuse
- Suggested screens: Availability calendar, reservation form, arrivals/departures board, housekeeping status and folio.
- Default starting mode: Operate; design direction: Guided setup. Choose per actual task, preserve approved tokens and use three application themes with functional parity.
- Existing UI kit patterns: `PH-104`, `PH-105`, `PH-106`. Retrieve only needed markup; adapt scoped handlers, namespaced IDs and business logic. These are general/synthetic examples, not finished Hospitality & Travel components.

## Synthetic fixtures and acceptance
Synthetic room R-01 with overlapping dates; test hold expiry, conflicting booking and cancellation. Use invented identifiers and values; trace REQ/BR/WF/UI/F/TC IDs. Verify main and alternate paths, invalid and unauthorized actions, duplicate/retry, state persistence/reset and relevant date/unit/rounding boundaries. Record actual expected/observed evidence; no claimed pass from a proposed scenario.

## Evidence and output
Research starting points (verify at use time): Property operating policy, booking contracts, payment provider and applicable travel/consumer rules. Confirm actual jurisdiction and policy; no claim of verified compliance or expert approval. Produce scoped glossary, rule/exception register, role/state map, screen map, fixture, acceptance tests and unresolved decisions. Return to the six development modules to build runnable static HTML; no new backend, real data, external skills or automatic publication.
