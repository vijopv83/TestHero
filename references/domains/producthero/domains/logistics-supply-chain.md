# Logistics & Supply Chain — DOM-10

**Purpose:** Industry discovery and prototype guidance. Not a complete application, pre-approved policy, or live integration.

## Discovery and roles
- Actors: Dispatcher, warehouse operator, driver, carrier, customer support, planner. Confirm goals, allowed actions, ownership and separation of duties.
- Clarify: Shipment unit, route, warehouse, capacity, cut-off, carrier, inventory events, proof of delivery and SLA. Reuse known answers; ask only material gaps.

## Workflow and rule model
- Candidate workflow: Receive → put away → pick/pack → dispatch → track → deliver/exception → reconcile; returns as needed. Include only approved steps; define triggers, guards, fields, state, side effects, audit history and recovery.
- Confirm: Confirm allocation, unit conversion, scan identity, custody transfer, cutoff/timezone, proof, exception ownership and charges. Record exact source, version, effective date, applicability and approver. Mark unresolved critical rules blocked; never infer them from the UI.
- Exceptions: Short pick; mis-scan; delayed route; damaged parcel; failed delivery; duplicate delivery event. For each specify permitted actor, visible status, recovery, evidence and test assertion.

## Screen archetypes and reuse
- Suggested screens: Shipment queue, warehouse task view, route/status board, proof of delivery and discrepancy reconciliation.
- Default starting mode: Operate; design direction: Signal room. Choose per actual task, preserve approved tokens and use three application themes with functional parity.
- Existing UI kit patterns: `PH-103`, `PH-104`, `PH-105`, `PH-111`. Retrieve only needed markup; adapt scoped handlers, namespaced IDs and business logic. These are general/synthetic examples, not finished Logistics & Supply Chain components.

## Synthetic fixtures and acceptance
Synthetic shipment with two packages; test partial delivery, failed attempt and duplicate proof event. Use invented identifiers and values; trace REQ/BR/WF/UI/F/TC IDs. Verify main and alternate paths, invalid and unauthorized actions, duplicate/retry, state persistence/reset and relevant date/unit/rounding boundaries. Record actual expected/observed evidence; no claimed pass from a proposed scenario.

## Evidence and output
Research starting points (verify at use time): Warehouse/carrier SOP, service contract, transport/customs owner and applicable rules. Confirm actual jurisdiction and policy; no claim of verified compliance or expert approval. Produce scoped glossary, rule/exception register, role/state map, screen map, fixture, acceptance tests and unresolved decisions. Return to the six development modules to build runnable static HTML; no new backend, real data, external skills or automatic publication.
