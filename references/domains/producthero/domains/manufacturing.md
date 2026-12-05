# Manufacturing — DOM-09

**Purpose:** Industry discovery and prototype guidance. Not a complete application, pre-approved policy, or live integration.

## Discovery and roles
- Actors: Planner, supervisor, operator, quality inspector, maintenance, stores. Confirm goals, allowed actions, ownership and separation of duties.
- Clarify: Product/BOM revision, routing, units, work centers, capacity, lot/serial, quality plan, equipment and shift. Reuse known answers; ask only material gaps.

## Workflow and rule model
- Candidate workflow: Plan → work order → material issue → operation → inspection → release/rework/scrap → close. Include only approved steps; define triggers, guards, fields, state, side effects, audit history and recovery.
- Confirm: Confirm BOM effectivity, quantity/yield tolerances, traceability, inspection disposition, approval and costing boundaries. Record exact source, version, effective date, applicability and approver. Mark unresolved critical rules blocked; never infer them from the UI.
- Exceptions: Material shortage; machine downtime; failed inspection; obsolete BOM; partial completion; lot recall. For each specify permitted actor, visible status, recovery, evidence and test assertion.

## Screen archetypes and reuse
- Suggested screens: Production schedule, work-order board, operation station, quality hold/rework and maintenance queue.
- Default starting mode: Operate; design direction: Controlled workflow. Choose per actual task, preserve approved tokens and use three application themes with functional parity.
- Existing UI kit patterns: `PH-103`, `PH-104`, `PH-105`, `PH-108`. Retrieve only needed markup; adapt scoped handlers, namespaced IDs and business logic. These are general/synthetic examples, not finished Manufacturing components.

## Synthetic fixtures and acceptance
Synthetic work order 10 units with two rejected; test quantity conservation, hold/release authority and lot trace. Use invented identifiers and values; trace REQ/BR/WF/UI/F/TC IDs. Verify main and alternate paths, invalid and unauthorized actions, duplicate/retry, state persistence/reset and relevant date/unit/rounding boundaries. Record actual expected/observed evidence; no claimed pass from a proposed scenario.

## Evidence and output
Research starting points (verify at use time): Approved BOM/routing, quality plan, plant SOP, safety/standards owner. Confirm actual jurisdiction and policy; no claim of verified compliance or expert approval. Produce scoped glossary, rule/exception register, role/state map, screen map, fixture, acceptance tests and unresolved decisions. Return to the six development modules to build runnable static HTML; no new backend, real data, external skills or automatic publication.
