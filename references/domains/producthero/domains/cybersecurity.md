# Cybersecurity — DOM-17

**Purpose:** Industry discovery and prototype guidance. Not a complete application, pre-approved policy, or live integration. Use only for applicable scope.

## Discovery and roles
- Actors: SOC analyst, incident commander, asset owner, security reviewer, compliance officer. Confirm goals, permitted actions, ownership and separation of duties.
- Clarify: Authorized monitoring scope, asset inventory, identity, event source/timezone, severity methodology, response authority, privacy and retention. Reuse known decisions; ask only material gaps.

## Workflow and rule model
- Candidate workflow: Ingest synthetic alert → triage → correlate → assign incident → approve containment recommendation → investigate → recover → review/close. Select approved steps and define triggers, guards, fields, states, side effects, history and recovery.
- Confirm: Distinguish event, alert and incident; severity and escalation from approved playbook; deduplicate without discarding evidence; record timestamps, confidence, asset ownership and authorization. No live attack, scanning, credential or containment execution. Record source, version, effective date, applicability and approver. Block unresolved critical rules rather than inventing defaults.
- Exceptions: Repeated failed login alert, unknown asset, false positive, conflicting severity, overdue response, unauthorized closure and missing evidence. Specify owner, status, recovery, evidence and observable test for each applicable case.

## Screen archetypes and reuse
- Suggested screens: Alert queue, investigation timeline, incident detail, asset context, review and evidence register.
- Starting mode: Operate; design direction: Signal room. Select per actual task, preserve approved identity and ensure Light, Black & White and Dark parity for application prototypes.
- Existing UI kit patterns: `PH-103`, `PH-104`, `PH-108`, `PH-109`. Reuse approved markup and scoped runtime helpers; adapt business logic. These are general examples, not completed Cybersecurity components.
- Optional cross-domain modules: BIZ-07, BIZ-10, BIZ-12, BIZ-16. Load only those needed; maintain one canonical rule/state model. No duplicate workflows.

## Synthetic fixtures and acceptance
Synthetic repeated login events with approved threshold fixture; verify threshold boundary, duplicate events, reviewer separation and evidence retention. Use synthetic data only; trace REQ/BR/WF/UI/F/TC identifiers, expected and actual results. Test allowed and denied paths, negative/duplicate/retry, persistence/reset and relevant date/unit/rounding boundaries. These scenarios are proposals, not executed results.

## Evidence and output
Research starting points (verify at use time): Approved security incident response plan, event schema, asset owner, applicable security/privacy requirements; NIST incident response and CIS guidance as research starting points. Confirm actual jurisdiction and applicable obligations before implementing; no verified compliance or expert approval is implied. Produce scoped terminology, role/state map, rule/exception register, screen map, synthetic fixture, acceptance tests and unresolved decisions. Return to the six development modules for actual static HTML. No external skills, new backend, real data or automatic publication.
