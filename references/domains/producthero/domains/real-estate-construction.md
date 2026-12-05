# Real Estate & Construction — DOM-12

**Purpose:** Industry discovery and prototype guidance. Not a complete application, pre-approved policy, or live integration.

## Discovery and roles
- Actors: Property manager, buyer/tenant, leasing staff, contractor, site supervisor, finance. Confirm goals, allowed actions, ownership and separation of duties.
- Clarify: Property/unit hierarchy, lease/sale terms, project/WBS, milestones, estimates, contractor and permit boundaries. Reuse known answers; ask only material gaps.

## Workflow and rule model
- Candidate workflow: Lead → viewing → agreement → occupancy/renewal/exit; project plan → work package → progress/inspection → approval → handover. Include only approved steps; define triggers, guards, fields, state, side effects, audit history and recovery.
- Confirm: Confirm lease terms, deposit/rent, vacancy, measurement units, change orders, certification, retainage and milestone approval. Record exact source, version, effective date, applicability and approver. Mark unresolved critical rules blocked; never infer them from the UI.
- Exceptions: Double booking; expired offer; delayed milestone; disputed variation; failed inspection; deposit adjustment. For each specify permitted actor, visible status, recovery, evidence and test assertion.

## Screen archetypes and reuse
- Suggested screens: Property/unit register, leasing pipeline, project schedule, site inspection and payment certification.
- Default starting mode: Operate; design direction: Portfolio lens. Choose per actual task, preserve approved tokens and use three application themes with functional parity.
- Existing UI kit patterns: `PH-103`, `PH-104`, `PH-105`, `PH-111`. Retrieve only needed markup; adapt scoped handlers, namespaced IDs and business logic. These are general/synthetic examples, not finished Real Estate & Construction components.

## Synthetic fixtures and acceptance
Synthetic unit U-01 and milestone M-01; test overlapping dates, approved variation and rejected inspection. Use invented identifiers and values; trace REQ/BR/WF/UI/F/TC IDs. Verify main and alternate paths, invalid and unauthorized actions, duplicate/retry, state persistence/reset and relevant date/unit/rounding boundaries. Record actual expected/observed evidence; no claimed pass from a proposed scenario.

## Evidence and output
Research starting points (verify at use time): Signed agreements, approved drawings/BOQ, project contract, property/construction authority. Confirm actual jurisdiction and policy; no claim of verified compliance or expert approval. Produce scoped glossary, rule/exception register, role/state map, screen map, fixture, acceptance tests and unresolved decisions. Return to the six development modules to build runnable static HTML; no new backend, real data, external skills or automatic publication.
