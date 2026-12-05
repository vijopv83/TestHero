# Booking & Scheduling — BIZ-15

**Purpose:** Reusable cross-domain business capability; combine with a relevant industry pack. Not a complete application, pre-approved policy, or live integration.

## Discovery and roles
- Actors: Requester, scheduler, resource owner, supervisor. Confirm goals, allowed actions, ownership and separation of duties.
- Clarify: Entity/tenant, system of record, scope, approval owners and relevant policy for Booking & Scheduling. Reuse known answers; ask only material gaps.

## Workflow and rule model
- Candidate workflow: Search slots → reserve/hold → confirm → reschedule/cancel → complete. Include only approved steps; define triggers, guards, fields, state, side effects, audit history and recovery.
- Confirm: Resource capacity, duration, timezone, conflicts, hold expiry, cancellation and waitlist. Record exact source, version, effective date, applicability and approver. Mark unresolved critical rules blocked; never infer them from the UI.
- Exceptions: Exercise exceptions in the acceptance fixture; define denied, invalid, duplicate and recovery paths for the actual workflow. For each specify permitted actor, visible status, recovery, evidence and test assertion.

## Screen archetypes and reuse
- Suggested screens: Calendar/slot list, reservation form, confirmation and schedule queue.
- Default starting mode: Operate; design direction: Controlled workflow. Choose per actual task, preserve approved tokens and use three application themes with functional parity.
- Existing UI kit patterns: `PH-104`, `PH-105`, `PH-106`. Retrieve only needed markup; adapt scoped handlers, namespaced IDs and business logic. These are general/synthetic examples, not finished Booking & Scheduling components.

## Synthetic fixtures and acceptance
Overlapping reservation, expired hold and reschedule conflict; preserve capacity. Use invented identifiers and values; trace REQ/BR/WF/UI/F/TC IDs. Verify main and alternate paths, invalid and unauthorized actions, duplicate/retry, state persistence/reset and relevant date/unit/rounding boundaries. Record actual expected/observed evidence; no claimed pass from a proposed scenario.

## Evidence and output
Research starting points (verify at use time): Resource calendar, booking policy, service contract. Confirm actual jurisdiction and policy; no claim of verified compliance or expert approval. Produce scoped glossary, rule/exception register, role/state map, screen map, fixture, acceptance tests and unresolved decisions. Return to the six development modules to build runnable static HTML; no new backend, real data, external skills or automatic publication.
