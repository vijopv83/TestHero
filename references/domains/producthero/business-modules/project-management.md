# Project Management — BIZ-06

**Purpose:** Reusable cross-domain business capability; combine with a relevant industry pack. Not a complete application, pre-approved policy, or live integration.

## Discovery and roles
- Actors: Sponsor, PM, owner, team member, reviewer. Confirm goals, allowed actions, ownership and separation of duties.
- Clarify: Entity/tenant, system of record, scope, approval owners and relevant policy for Project Management. Reuse known answers; ask only material gaps.

## Workflow and rule model
- Candidate workflow: Define scope → plan → assign → track → manage change/risk → accept. Include only approved steps; define triggers, guards, fields, state, side effects, audit history and recovery.
- Confirm: Dependencies, milestone exit, baseline vs actual, estimate range, ownership and approval. Record exact source, version, effective date, applicability and approver. Mark unresolved critical rules blocked; never infer them from the UI.
- Exceptions: Exercise exceptions in the acceptance fixture; define denied, invalid, duplicate and recovery paths for the actual workflow. For each specify permitted actor, visible status, recovery, evidence and test assertion.

## Screen archetypes and reuse
- Suggested screens: Backlog, milestone board, dependency view, RAID and change register.
- Default starting mode: Operate; design direction: Controlled workflow. Choose per actual task, preserve approved tokens and use three application themes with functional parity.
- Existing UI kit patterns: `PH-103`, `PH-104`, `PH-108`. Retrieve only needed markup; adapt scoped handlers, namespaced IDs and business logic. These are general/synthetic examples, not finished Project Management components.

## Synthetic fixtures and acceptance
Blocked predecessor and changed scope; flag impact, no false milestone completion. Use invented identifiers and values; trace REQ/BR/WF/UI/F/TC IDs. Verify main and alternate paths, invalid and unauthorized actions, duplicate/retry, state persistence/reset and relevant date/unit/rounding boundaries. Record actual expected/observed evidence; no claimed pass from a proposed scenario.

## Evidence and output
Research starting points (verify at use time): Approved scope, baseline schedule, owner decisions. Confirm actual jurisdiction and policy; no claim of verified compliance or expert approval. Produce scoped glossary, rule/exception register, role/state map, screen map, fixture, acceptance tests and unresolved decisions. Return to the six development modules to build runnable static HTML; no new backend, real data, external skills or automatic publication.
