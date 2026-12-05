# Government & Public Services — DOM-14

**Purpose:** Industry discovery and prototype guidance. Not a complete application, pre-approved policy, or live integration.

## Discovery and roles
- Actors: Applicant/citizen, service officer, reviewer, case worker, grievance officer, administrator. Confirm goals, allowed actions, ownership and separation of duties.
- Clarify: Jurisdiction, service mandate, eligibility, supporting evidence, fees, accessible channels, turnaround and appeal policy. Reuse known answers; ask only material gaps.

## Workflow and rule model
- Candidate workflow: Application → evidence validation → review → decision → issuance → appeal/grievance; service tracking. Include only approved steps; define triggers, guards, fields, state, side effects, audit history and recovery.
- Confirm: Confirm eligibility, authority, statutory deadlines, fee/waiver, exception and appeal rights from governing rules; avoid invented entitlement. Record exact source, version, effective date, applicability and approver. Mark unresolved critical rules blocked; never infer them from the UI.
- Exceptions: Incomplete application; duplicate case; missing document; rejection; overdue service; appeal/reopen. For each specify permitted actor, visible status, recovery, evidence and test assertion.

## Screen archetypes and reuse
- Suggested screens: Citizen application wizard, officer queue, evidence viewer, decision notice and grievance tracker.
- Default starting mode: Operate; design direction: Guided setup. Choose per actual task, preserve approved tokens and use three application themes with functional parity.
- Existing UI kit patterns: `PH-104`, `PH-105`, `PH-108`, `PH-109`. Retrieve only needed markup; adapt scoped handlers, namespaced IDs and business logic. These are general/synthetic examples, not finished Government & Public Services components.

## Synthetic fixtures and acceptance
Synthetic application A-01 with approved eligibility fixture; test missing evidence, denied reviewer and appeal path. Use invented identifiers and values; trace REQ/BR/WF/UI/F/TC IDs. Verify main and alternate paths, invalid and unauthorized actions, duplicate/retry, state persistence/reset and relevant date/unit/rounding boundaries. Record actual expected/observed evidence; no claimed pass from a proposed scenario.

## Evidence and output
Research starting points (verify at use time): Published service rules, responsible agency, official forms, accessibility/privacy authorities. Confirm actual jurisdiction and policy; no claim of verified compliance or expert approval. Produce scoped glossary, rule/exception register, role/state map, screen map, fixture, acceptance tests and unresolved decisions. Return to the six development modules to build runnable static HTML; no new backend, real data, external skills or automatic publication.
