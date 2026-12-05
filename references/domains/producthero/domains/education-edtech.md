# Education & EdTech — DOM-08

**Purpose:** Industry discovery and prototype guidance. Not a complete application, pre-approved policy, or live integration.

## Discovery and roles
- Actors: Learner, teacher, trainer, assessor, institution admin, guardian where applicable. Confirm goals, allowed actions, ownership and separation of duties.
- Clarify: Curriculum, cohort, prerequisites, access, grading, attempts, accessibility, minors/privacy, certification authority. Reuse known answers; ask only material gaps.

## Workflow and rule model
- Candidate workflow: Enrollment → lesson → practice → assessment → review → completion/certificate; optional attendance. Include only approved steps; define triggers, guards, fields, state, side effects, audit history and recovery.
- Confirm: Confirm scoring, pass threshold, retakes, prerequisites, submission deadlines, accommodations and certificate conditions. Record exact source, version, effective date, applicability and approver. Mark unresolved critical rules blocked; never infer them from the UI.
- Exceptions: Incomplete lesson; failed attempt; interrupted assessment; late submission; grade correction; revoked access. For each specify permitted actor, visible status, recovery, evidence and test assertion.

## Screen archetypes and reuse
- Suggested screens: Learning pathway, lesson/knowledge check, assessment review, cohort progress, certificate eligibility.
- Default starting mode: Read; design direction: Editorial field guide. Choose per actual task, preserve approved tokens and use three application themes with functional parity.
- Existing UI kit patterns: `PH-103`, `PH-104`, `PH-105`, `PH-107`. Retrieve only needed markup; adapt scoped handlers, namespaced IDs and business logic. These are general/synthetic examples, not finished Education & EdTech components.

## Synthetic fixtures and acceptance
Synthetic course with two lessons and a quiz; use approved scoring fixture; test resume, retry limits and completion condition. Use invented identifiers and values; trace REQ/BR/WF/UI/F/TC IDs. Verify main and alternate paths, invalid and unauthorized actions, duplicate/retry, state persistence/reset and relevant date/unit/rounding boundaries. Record actual expected/observed evidence; no claimed pass from a proposed scenario.

## Evidence and output
Research starting points (verify at use time): Curriculum owner, assessment rubric, institution policy and applicable education/privacy authorities. Confirm actual jurisdiction and policy; no claim of verified compliance or expert approval. Produce scoped glossary, rule/exception register, role/state map, screen map, fixture, acceptance tests and unresolved decisions. Return to the six development modules to build runnable static HTML; no new backend, real data, external skills or automatic publication.
