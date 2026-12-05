# Pharma & Life Sciences — DOM-21

**Purpose:** Industry discovery and prototype guidance. Not a complete application, pre-approved policy, or live integration. Use only for applicable scope.

## Discovery and roles
- Actors: Research coordinator, laboratory analyst, quality assurance reviewer, authorized scientist, manufacturing/records owner. Confirm goals, permitted actions, ownership and separation of duties.
- Clarify: Study/product scope, protocol version, sample or batch identity, chain of custody, quality plan, validated systems boundary, responsible clinical/scientific owner. Reuse known decisions; ask only material gaps.

## Workflow and rule model
- Candidate workflow: Register study/sample/batch → approved work instruction → record observations → deviation review → quality disposition → archive; select actual lab or trial workflow only. Select approved steps and define triggers, guards, fields, states, side effects, history and recovery.
- Confirm: Confirm protocol/SOP applicability, specimen/batch traceability, authorized sign-off, deviation and out-of-specification handling, correction history, retention and consent. No generated clinical or experimental procedures, dosage decisions or real release. Record source, version, effective date, applicability and approver. Block unresolved critical rules rather than inventing defaults.
- Exceptions: Mislabelled sample, missing consent, outdated SOP, out-of-spec result, incomplete record, unapproved batch disposition. Specify owner, status, recovery, evidence and observable test for each applicable case.

## Screen archetypes and reuse
- Suggested screens: Study/sample register, laboratory queue, quality review, deviation/CAPA and evidence history.
- Starting mode: Operate; design direction: Controlled workflow. Select per actual task, preserve approved identity and ensure Light, Black & White and Dark parity for application prototypes.
- Existing UI kit patterns: `PH-104`, `PH-105`, `PH-108`, `PH-109`. Reuse approved markup and scoped runtime helpers; adapt business logic. These are general examples, not completed Pharma & Life Sciences components.
- Optional cross-domain modules: BIZ-07, BIZ-09, BIZ-05, BIZ-16. Load only those needed; maintain one canonical rule/state model. No duplicate workflows.

## Synthetic fixtures and acceptance
Synthetic sample IDs and approved disposition fixture; verify chain-of-custody gaps, correction history, restricted sign-off and hold/release state. Use synthetic data only; trace REQ/BR/WF/UI/F/TC identifiers, expected and actual results. Test allowed and denied paths, negative/duplicate/retry, persistence/reset and relevant date/unit/rounding boundaries. These scenarios are proposals, not executed results.

## Evidence and output
Research starting points (verify at use time): Approved protocol/SOP and quality owner, applicable regulator, GxP and study ethics requirements to verify with SME. Confirm actual jurisdiction and applicable obligations before implementing; no verified compliance or expert approval is implied. Produce scoped terminology, role/state map, rule/exception register, screen map, synthetic fixture, acceptance tests and unresolved decisions. Return to the six development modules for actual static HTML. No external skills, new backend, real data or automatic publication.
