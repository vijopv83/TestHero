# Healthcare — DOM-11

**Purpose:** Industry discovery and prototype guidance. Not a complete application, pre-approved policy, or live integration.

## Discovery and roles
- Actors: Patient, receptionist, clinician, nurse, lab staff, billing, authorized records admin. Confirm goals, allowed actions, ownership and separation of duties.
- Clarify: Care setting, patient identity, consent, appointment/encounter scope, clinical responsibility, privacy and integration boundary. Reuse known answers; ask only material gaps.

## Workflow and rule model
- Candidate workflow: Registration → scheduling → check-in → encounter → clinician review → follow-up/billing; lab order/result only if approved. Include only approved steps; define triggers, guards, fields, state, side effects, audit history and recovery.
- Confirm: Confirm patient matching, authorized access, documentation, clinician sign-off, urgency routing, retention and billing; no generated diagnosis or treatment policy. Record exact source, version, effective date, applicability and approver. Mark unresolved critical rules blocked; never infer them from the UI.
- Exceptions: Duplicate identity; no-show; missing consent; unavailable slot; unreviewed result; corrected record. For each specify permitted actor, visible status, recovery, evidence and test assertion.

## Screen archetypes and reuse
- Suggested screens: Appointment board, patient summary with masked data, encounter timeline, review queue and billing.
- Default starting mode: Operate; design direction: Controlled workflow. Choose per actual task, preserve approved tokens and use three application themes with functional parity.
- Existing UI kit patterns: `PH-104`, `PH-105`, `PH-108`, `PH-109`. Retrieve only needed markup; adapt scoped handlers, namespaced IDs and business logic. These are general/synthetic examples, not finished Healthcare components.

## Synthetic fixtures and acceptance
Synthetic patient and appointment; test booking conflict, access restriction and corrected record audit; no real clinical data. Use invented identifiers and values; trace REQ/BR/WF/UI/F/TC IDs. Verify main and alternate paths, invalid and unauthorized actions, duplicate/retry, state persistence/reset and relevant date/unit/rounding boundaries. Record actual expected/observed evidence; no claimed pass from a proposed scenario.

## Evidence and output
Research starting points (verify at use time): Clinical governance owner, approved care protocols, applicable health/privacy regulator and interoperability contract. Confirm actual jurisdiction and policy; no claim of verified compliance or expert approval. Produce scoped glossary, rule/exception register, role/state map, screen map, fixture, acceptance tests and unresolved decisions. Return to the six development modules to build runnable static HTML; no new backend, real data, external skills or automatic publication.
