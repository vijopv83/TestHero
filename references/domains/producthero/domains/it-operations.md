# IT Operations — DOM-24

**Purpose:** Industry discovery and prototype guidance. Not a complete application, pre-approved policy, or live integration. Use only for applicable scope.

## Discovery and roles
- Actors: Service desk, SRE/operator, application owner, change manager, security reviewer. Confirm goals, permitted actions, ownership and separation of duties.
- Clarify: Service catalogue, dependencies, environment, configuration item, monitoring source, priority/SLA, change window and recovery objectives. Reuse known decisions; ask only material gaps.

## Workflow and rule model
- Candidate workflow: Detect/request → triage → assign → investigate → change proposal/review → simulated deploy/recovery → verify → close/postmortem. Select approved steps and define triggers, guards, fields, states, side effects, history and recovery.
- Confirm: Confirm service ownership, incident vs problem vs change, maintenance windows, impact, approval, escalation, rollback and SLA pause rules. No actual deployment, credentials or infrastructure action. Record source, version, effective date, applicability and approver. Block unresolved critical rules rather than inventing defaults.
- Exceptions: Duplicate alert, dependency outage, failed change, incomplete rollback, unauthorized production access, SLA breach. Specify owner, status, recovery, evidence and observable test for each applicable case.

## Screen archetypes and reuse
- Suggested screens: Service health board, incident queue, dependency detail, change calendar and post-incident review.
- Starting mode: Operate; design direction: Signal room. Select per actual task, preserve approved identity and ensure Light, Black & White and Dark parity for application prototypes.
- Existing UI kit patterns: `PH-103`, `PH-104`, `PH-108`, `PH-112`. Reuse approved markup and scoped runtime helpers; adapt business logic. These are general examples, not completed IT Operations components.
- Optional cross-domain modules: BIZ-08, BIZ-10, BIZ-12, BIZ-16. Load only those needed; maintain one canonical rule/state model. No duplicate workflows.

## Synthetic fixtures and acceptance
Synthetic service outage and failed change; verify impact status, escalation, rollback state, approval separation and recovery evidence. Use synthetic data only; trace REQ/BR/WF/UI/F/TC identifiers, expected and actual results. Test allowed and denied paths, negative/duplicate/retry, persistence/reset and relevant date/unit/rounding boundaries. These scenarios are proposals, not executed results.

## Evidence and output
Research starting points (verify at use time): Service catalogue, runbook, approved change policy, SLO/SLA and system owner. Confirm actual jurisdiction and applicable obligations before implementing; no verified compliance or expert approval is implied. Produce scoped terminology, role/state map, rule/exception register, screen map, synthetic fixture, acceptance tests and unresolved decisions. Return to the six development modules for actual static HTML. No external skills, new backend, real data or automatic publication.
