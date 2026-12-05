# Professional Services — DOM-27

**Purpose:** Industry discovery and prototype guidance. Not a complete application, pre-approved policy, or live integration. Use only for applicable scope.

## Discovery and roles
- Actors: Client sponsor, engagement manager, consultant, resource planner, timesheet reviewer, finance. Confirm goals, permitted actions, ownership and separation of duties.
- Clarify: Engagement scope, contract/rate card, billing model, deliverables, resource capacity, time/expense policy and acceptance authority. Reuse known decisions; ask only material gaps.

## Workflow and rule model
- Candidate workflow: Opportunity → proposal/SOW → engagement setup → staffing → time/expense and delivery → approve → invoice → reconcile/close. Select approved steps and define triggers, guards, fields, states, side effects, history and recovery.
- Confirm: Confirm fixed fee vs time/material, rate effectivity, billable/nonbillable, utilization denominator, expense eligibility, change order and milestone acceptance. No assumed billing terms. Record source, version, effective date, applicability and approver. Block unresolved critical rules rather than inventing defaults.
- Exceptions: Overbooked resource, overlapping time, unapproved expense, out-of-scope request, rejected milestone, disputed invoice. Specify owner, status, recovery, evidence and observable test for each applicable case.

## Screen archetypes and reuse
- Suggested screens: Engagement dashboard, resource calendar, timesheet, change request, billing and profitability review.
- Starting mode: Operate; design direction: Ledger clarity. Select per actual task, preserve approved identity and ensure Light, Black & White and Dark parity for application prototypes.
- Existing UI kit patterns: `PH-103`, `PH-104`, `PH-105`, `PH-111`. Reuse approved markup and scoped runtime helpers; adapt business logic. These are general examples, not completed Professional Services components.
- Optional cross-domain modules: BIZ-01, BIZ-02, BIZ-03, BIZ-06. Load only those needed; maintain one canonical rule/state model. No duplicate workflows.

## Synthetic fixtures and acceptance
Synthetic engagement with approved rate fixture; verify duplicate time entry, scope variation approval, invoice rounding and nonbillable exclusion. Use synthetic data only; trace REQ/BR/WF/UI/F/TC identifiers, expected and actual results. Test allowed and denied paths, negative/duplicate/retry, persistence/reset and relevant date/unit/rounding boundaries. These scenarios are proposals, not executed results.

## Evidence and output
Research starting points (verify at use time): Executed SOW, approved rate card, time/expense policy, resource and finance owners. Confirm actual jurisdiction and applicable obligations before implementing; no verified compliance or expert approval is implied. Produce scoped terminology, role/state map, rule/exception register, screen map, synthetic fixture, acceptance tests and unresolved decisions. Return to the six development modules for actual static HTML. No external skills, new backend, real data or automatic publication.
